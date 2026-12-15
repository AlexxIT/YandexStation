import asyncio
import copy
from types import SimpleNamespace
from unittest.mock import AsyncMock

import pytest

from custom_components.yandex_station.core.yandex_shopping import YandexShopping, item_key, parse_items
from custom_components.yandex_station.hass import todo_list


@pytest.mark.parametrize('text', ['Окей, поехали.', 'Чтобы продолжить, авторизуйтесь', 'В вашем списке покупок 2 товара:\n1) молоко', 'В вашем списке покупок 2 товара:\n1) Молоко\n2) молоко', '1) молоко'])
def test_reject_unsafe_list(text):
    with pytest.raises(ValueError):
        parse_items(text)


def test_list_and_normalization():
    assert parse_items('В вашем списке покупок сейчас лежит 1 товар:\n1) молоко') == {'молоко': 'молоко'}
    assert parse_items('Ваш список покупок пуст.') == {}
    assert item_key('  МЁД   один ') == 'мед 1'


def test_plan_first_sync_merges():
    items = [{'summary': 'Молоко'}, {'summary': 'Хлеб'}]
    assert todo_list.plan(items, {'молоко': 'молоко'}, {}) == ({'хлеб'}, set(), set())


def test_plan_deletions_and_completion():
    baseline = {'local': ['молоко', 'хлеб', 'сыр'], 'remote': ['молоко', 'хлеб', 'сыр']}
    items = [{'summary': 'Молоко', 'status': 'completed'}, {'summary': 'Сыр'}]
    assert todo_list.plan(items, {'молоко': 'молоко', 'хлеб': 'хлеб'}, baseline) == (set(), {'молоко', 'хлеб'}, {'молоко', 'сыр'})


class FakeShopping:
    def __init__(self, remote):
        self.remote = remote.copy()
        self.calls = []
        self.lock = asyncio.Lock()
        self.error = False
    async def __aenter__(self):
        await self.lock.acquire()
        return self
    async def __aexit__(self, *_):
        self.lock.release()
    async def items(self):
        if self.error:
            raise ValueError('invalid reply')
        return self.remote.copy()
    async def add(self, name):
        self.calls.append(('add', name))
        self.remote[item_key(name)] = name
        return self.remote.copy()
    async def remove(self, name):
        self.calls.append(('remove', name))
        self.remote.pop(item_key(name))
        return self.remote.copy()


def setup(monkeypatch, local, remote):
    items = copy.deepcopy(local)
    storage = {}
    calls = []
    class FakeStore:
        def __init__(self, *_): pass
        async def async_load(self): return copy.deepcopy(storage)
        async def async_save(self, data):
            import json
            json.dumps(data)
            storage.clear()
            storage.update(copy.deepcopy(data))
    monkeypatch.setattr(todo_list, 'Store', FakeStore)
    async def call(domain, service, data, **kwargs):
        assert domain == 'todo'
        if service == 'get_items':
            return {'todo.shopping_list': {'items': copy.deepcopy(items)}}
        calls.append((service, data))
        if service == 'remove_item':
            items[:] = [i for i in items if i['uid'] != data['item']]
        if service == 'add_item':
            items.append({'uid': 'new-' + data['item'], 'summary': data['item'], 'status': 'needs_action'})
    registry = SimpleNamespace(async_get=lambda entity: SimpleNamespace(id="list-id"))
    monkeypatch.setattr(todo_list.er, "async_get", lambda hass: registry)
    hass = SimpleNamespace(
        services=SimpleNamespace(async_call=call), data={},
        config_entries=SimpleNamespace(async_entries=lambda domain: [SimpleNamespace(entry_id="A")]),
    )
    quasar = SimpleNamespace(shopping=FakeShopping(remote), entry_id="A")
    return hass, quasar, items, storage, calls


def test_sync_roundtrip_stable_ids_and_deletions(monkeypatch):
    async def run():
        h,q,items,store,calls = setup(monkeypatch,[{'uid':'stable','summary':'Молоко','status':'needs_action'}],{'молоко':'молоко'})
        await todo_list.shopping_sync(h,q,'todo.shopping_list')
        await todo_list.shopping_sync(h,q,'todo.shopping_list')
        assert calls == [] and q.shopping.calls == [] and items[0]['uid'] == 'stable'
        items.append({'uid':'bread','summary':'Хлеб','status':'needs_action'})
        await todo_list.shopping_sync(h,q,'todo.shopping_list')
        assert q.shopping.remote == {'молоко':'молоко','хлеб':'Хлеб'}
        items[1]['status'] = 'completed'
        await todo_list.shopping_sync(h,q,'todo.shopping_list')
        assert q.shopping.remote == {'молоко':'молоко'} and len(items) == 1
        q.shopping.remote['сыр'] = 'сыр'
        await todo_list.shopping_sync(h,q,'todo.shopping_list')
        assert len(items) == 2
        items.pop()
        await todo_list.shopping_sync(h,q,'todo.shopping_list')
        assert q.shopping.remote == {'молоко':'молоко'}
        q.shopping.remote.clear()
        await todo_list.shopping_sync(h,q,'todo.shopping_list')
        assert items == []
    asyncio.run(run())


def test_sync_error_preserves_items_and_baseline(monkeypatch):
    async def run():
        h,q,items,store,calls = setup(monkeypatch,[{'uid':'stable','summary':'Молоко','status':'needs_action'}],{'молоко':'молоко'})
        q.shopping.error = True
        with pytest.raises(ValueError): await todo_list.shopping_sync(h,q,'todo.shopping_list')
        assert len(items) == 1 and not store and not calls
    asyncio.run(run())


def test_concurrent_local_edit_is_not_overwritten(monkeypatch):
    async def run():
        h,q,items,store,calls = setup(monkeypatch,[{'uid':'stable','summary':'Молоко','status':'needs_action'}],{})
        original = q.shopping.add
        async def add(name):
            result = await original(name)
            items[0]['summary'] = 'Кефир'
            return result
        q.shopping.add = add
        await todo_list.shopping_sync(h,q,'todo.shopping_list')
        assert items[0]['summary'] == 'Кефир' and not calls
        await todo_list.shopping_sync(h,q,'todo.shopping_list')
        assert q.shopping.remote == {'кефир': 'Кефир'} and not calls
    asyncio.run(run())


def test_failed_connect_releases_lock():
    async def run():
        client = YandexShopping(SimpleNamespace(refresh_cookies=AsyncMock(return_value=True), ws_connect=AsyncMock(side_effect=ConnectionError)))
        with pytest.raises(ConnectionError):
            async with client: pass
        assert not client.lock.locked()
    asyncio.run(run())


def test_client_read_fallback_and_write_confirmation():
    async def run():
        client = YandexShopping(None)
        client.ask = AsyncMock(side_effect=['Окей, поехали.', 'В вашем списке покупок 1 товар:\n1) молоко'])
        assert await client.items() == {'молоко':'молоко'}
        client.ask = AsyncMock(return_value='Готово')
        client.items = AsyncMock(return_value={'молоко':'молоко'})
        with pytest.raises(ValueError): await client.add('хлеб')
        with pytest.raises(ValueError): await client.remove('молоко')
    asyncio.run(run())

def test_user_removal_after_cloud_guard_is_preserved(monkeypatch):
    async def run():
        h,q,items,store,calls = setup(monkeypatch,[{'uid':'stable','summary':'Молоко','status':'needs_action'}],{'молоко':'молоко','сыр':'сыр'})
        original = h.services.async_call
        reads = 0
        async def call(domain, service, data, **kwargs):
            nonlocal reads
            if service == 'get_items':
                reads += 1
                if reads == 3: items.clear()
            return await original(domain,service,data,**kwargs)
        h.services.async_call = call
        await todo_list.shopping_sync(h,q,'todo.shopping_list')
        assert items == [] and calls == [] and store == {}
    asyncio.run(run())


def test_unexpected_or_uncertain_cloud_write_blocks_next_sync():
    async def run():
        client = YandexShopping(None)
        client.items = AsyncMock(side_effect=[{'молоко':'молоко','хлеб':'хлеб'}, {}])
        client.ask = AsyncMock(return_value='Готово')
        with pytest.raises(ValueError): await client.remove('молоко')
        assert client.blocked
        with pytest.raises(ValueError):
            async with client: pass
        assert not client.lock.locked()
        client.blocked = False
        client.items = AsyncMock(return_value={'молоко':'молоко'})
        client.ask = AsyncMock(side_effect=TimeoutError)
        with pytest.raises(TimeoutError): await client.add('хлеб')
        assert client.blocked
    asyncio.run(run())


def test_delayed_confirmation_never_repeats_write():
    async def run():
        client = YandexShopping(None)
        client.items = AsyncMock(side_effect=[{}, {}, {"сыр": "Сыр"}])
        client.ask = AsyncMock(return_value="Готово")
        assert await client.add("Сыр") == {"сыр": "Сыр"}
        client.ask.assert_awaited_once()
        assert not client.blocked
    asyncio.run(run())


def test_changed_target_and_unexpected_addition():
    async def run():
        client = YandexShopping(None)
        client.items = AsyncMock(side_effect=[{"сыр": "Сыр"}, {}, {}, {"рис": "Рис"}])
        client.ask = AsyncMock(return_value="Готово")
        assert await client.add("Сыр") == {"сыр": "Сыр"}
        assert await client.remove("Сыр") == {}
        client.ask.assert_not_awaited()
        with pytest.raises(ValueError, match="missing=.*сыр.*extra=.*рис"):
            await client.add("Сыр")
        with pytest.raises(ValueError, match="missing=.*сыр.*extra=.*рис"):
            async with client:
                pass
        client.ask.assert_awaited_once()
    asyncio.run(run())


def test_invisible_marks():
    assert item_key("\ufeffСы\u200bр") == "сыр"


@pytest.mark.parametrize("local", [False, True])
@pytest.mark.parametrize("media_id", ["update", "todo.groceries"])
def test_shopping_dispatch_without_speaker_commands(monkeypatch, local, media_id):
    from custom_components.yandex_station.core.yandex_station import YandexStationBase

    sync = AsyncMock()
    monkeypatch.setattr(todo_list, "shopping_sync", sync)
    from custom_components.yandex_station.hass import shopping_list
    monkeypatch.setattr(shopping_list, "todo_sync", sync)
    registry = SimpleNamespace(entities={
        "renamed": SimpleNamespace(entity_id="todo.renamed", platform="shopping_list", disabled_by=None),
        "other": SimpleNamespace(entity_id="todo.shopping_list", platform="other", disabled_by=None),
    })
    monkeypatch.setattr(shopping_list.er, "async_get", lambda hass: registry)
    hass = SimpleNamespace(async_create_background_task=lambda coro, name: asyncio.create_task(coro))
    station = SimpleNamespace(local_state=local, hass=hass, quasar=object(),
                              name="Station", debug=lambda message: None)
    asyncio.run(YandexStationBase.async_play_media(station, "shopping_list", media_id))
    entity_id = "todo.renamed" if media_id == "update" else media_id
    sync.assert_awaited_once_with(hass, station.quasar, entity_id)


def test_inflections_keep_distinct_products_separate():
    assert item_key("Мыло с алое") == item_key("мыло с алоэ")
    assert item_key("Алое яблоко") != item_key("Алоэ яблоко")
    assert item_key("Зубную пасту") == item_key("Зубная паста")
    assert item_key("Томатную пасту") != item_key("Зубная паста")
    assert item_key("Молоко 1 л") != item_key("Молоко 2 л")
    with pytest.raises(ValueError, match="duplicate"):
        parse_items("В списке покупок 2 товара:\n1) томатная паста\n2) томатную пасту")


def test_old_keys_still_propagate_deletions():
    baseline = {"local": ["пену с алое"], "remote": ["томатную пасту"]}
    local = [{"summary": "Томатная паста"}]
    remote = {"пену с алоэ": "Пену с алоэ"}
    assert todo_list.plan(local, remote, baseline) == (set(), set(remote), {"томатная паста"})


def test_confirm_inflected_addition_and_preserve_local_name(monkeypatch):
    async def run():
        original = {"uid": "stable", "summary": "Томатная паста", "status": "needs_action"}
        hass, quasar, items, store, calls = setup(monkeypatch, [original], {})
        client = YandexShopping(None)
        reply = "В списке покупок 1 товар:\n1) томатную пасту"
        client.ask = AsyncMock(side_effect=["Список покупок пуст", "Готово", reply])
        quasar.shopping.add = client.add
        await todo_list.shopping_sync(hass, quasar, "todo.shopping_list")
        quasar.shopping.remote = parse_items(reply)
        await todo_list.shopping_sync(hass, quasar, "todo.shopping_list")
        assert items == [original] and not calls and not client.blocked
        assert client.ask.await_count == 3
    asyncio.run(run())


@pytest.mark.parametrize("text", [
    "Я не знаю, почему ваш список покупок пуст.",
    "Ваш список покупок пуст? Повторите запрос.",
    "Список покупок пуст.\n1. молоко",
    "В списке покупок 1 товар:\n1) \n2) хлеб",
    "В списке покупок 1 товар:\n1) \u200b",
    "В списке покупок 1 товар:\n1) сыр\n2. хлеб",
    "В списке покупок 1 товар:\n1) сыр\nи ещё несколько товаров",
])
def test_reject_ambiguous_replies(text):
    with pytest.raises(ValueError):
        parse_items(text)


def test_known_alice_replies():
    assert parse_items("В вашем списке покупок пока ничего нет!") == {}
    assert parse_items("В списке покупок 2 товара:\r\n1) сыр\r\n2) хлеб") == {
        "сыр": "сыр", "хлеб": "хлеб",
    }


@pytest.mark.parametrize("adding", [False, True])
def test_local_change_wins_on_next_run(monkeypatch, adding):
    async def run():
        entity = "todo.shopping_list"
        milk = {"uid": "stable", "summary": "Молоко", "status": "needs_action"}
        h, q, items, store, calls = setup(monkeypatch, [milk], {} if adding else {"молоко": "Молоко"})
        if adding:
            add = q.shopping.add

            async def delete_during_add(name):
                result = await add(name)
                items.clear()
                return result

            q.shopping.add = delete_during_add
        else:
            await todo_list.shopping_sync(h, q, entity)
            items[0]["status"] = "completed"
            remove = q.shopping.remove

            async def undo_during_remove(name):
                result = await remove(name)
                items[0]["status"] = "needs_action"
                return result

            q.shopping.remove = undo_during_remove

        await todo_list.shopping_sync(h, q, entity)
        await todo_list.shopping_sync(h, q, entity)
        assert not calls
        assert items == ([] if adding else [milk])
        assert q.shopping.remote == ({} if adding else {"молоко": "Молоко"})

    asyncio.run(run())


def test_other_account_cannot_claim_bound_list(monkeypatch):
    async def run():
        h, q, items, store, calls = setup(monkeypatch, [{"uid": "1", "summary": "Сыр"}], {"сыр": "Сыр"})
        other = SimpleNamespace(shopping=FakeShopping({}), entry_id="B")
        h.config_entries.async_entries = lambda domain: [q, other]
        await todo_list.shopping_sync(h, q, "todo.shopping_list")
        saved = copy.deepcopy(store)
        with pytest.raises(ValueError, match="another"):
            await todo_list.shopping_sync(h, other, "todo.shopping_list")
        assert store == saved and len(items) == 1
        assert not calls and not other.shopping.calls

    asyncio.run(run())


@pytest.mark.parametrize("accounts", [1, 2])
def test_migrate_only_unambiguous_history(monkeypatch, accounts):
    async def run():
        entity = "todo.shopping_list"
        h, q, items, store, calls = setup(monkeypatch, [{"uid": "1", "summary": "Сыр"}], {})
        store[entity] = {"local": ["сыр"], "remote": ["сыр"]}
        if accounts == 2:
            h.config_entries.async_entries = lambda domain: [q, SimpleNamespace(entry_id="B")]
        await todo_list.shopping_sync(h, q, entity)
        assert entity not in store and store["list-id"]["entry_id"] == "A"
        assert len(items) == accounts - 1
        assert len(q.shopping.remote) == accounts - 1

    asyncio.run(run())


@pytest.mark.parametrize("count", [0, 2])
def test_update_rejects_missing_or_ambiguous_list(monkeypatch, count):
    from custom_components.yandex_station.hass import shopping_list

    registry = SimpleNamespace(entities={
        i: SimpleNamespace(entity_id=f"todo.list_{i}", platform="shopping_list", disabled_by=None)
        for i in range(count)
    })
    monkeypatch.setattr(shopping_list.er, "async_get", lambda hass: registry)
    sync = AsyncMock()
    monkeypatch.setattr(shopping_list, "todo_sync", sync)
    with pytest.raises(ValueError, match="Shopping List"):
        asyncio.run(shopping_list.shopping_sync(None, None))
    sync.assert_not_awaited()
