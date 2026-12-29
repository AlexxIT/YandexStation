"""Three-way synchronization with Alice's native list using public HA To-do services."""
import asyncio
import logging

from homeassistant.helpers import entity_registry as er
from homeassistant.helpers.storage import Store

from ..core.const import DOMAIN
from ..core.yandex_shopping import item_key

_LOGGER = logging.getLogger(__package__)
STORE_KEY = "yandex_station.native_shopping"


async def get_todo_items(hass, entity_id):
    response = await hass.services.async_call(
        "todo", "get_items", {"entity_id": entity_id}, blocking=True, return_response=True,
    )
    if not response or entity_id not in response or "items" not in response[entity_id]:
        raise ValueError("HA did not return the requested To-do list; no changes applied")
    return response[entity_id]["items"]


def plan(items, remote, baseline):
    active = {item_key(i["summary"]) for i in items if i.get("status") != "completed"}
    completed = {item_key(i["summary"]) for i in items if i.get("status") == "completed"}
    # Earlier versions stored keys before spelling and case normalization.
    previous_local = {item_key(key) for key in baseline.get("local", [])}
    previous_remote = {item_key(key) for key in baseline.get("remote", [])}
    remote_deleted = previous_remote - set(remote)
    remove_remote = (completed | (previous_local - active - completed)) & set(remote)
    add_remote = active - set(remote) - remote_deleted
    remove_local = (remote_deleted & active) | completed
    return add_remote, remove_remote, remove_local


async def shopping_sync(hass, quasar, entity_id):
    # Serialize read/modify/write of the shared store across config entries.
    lock = hass.data.setdefault(STORE_KEY, asyncio.Lock())
    async with lock, quasar.shopping as shopping:
        try:
            items = await get_todo_items(hass, entity_id)
            originals = {item_key(i["summary"]): i for i in items}
            if len(originals) != len(items):
                raise ValueError("Duplicate HA shopping item names; automatic sync paused")
            remote = await shopping.items()
            store = Store(hass, 1, STORE_KEY)
            store_data = await store.async_load() or {}
            entity = er.async_get(hass).async_get(entity_id)
            list_id = entity.id if entity else entity_id
            accounts = {entry.entry_id for entry in hass.config_entries.async_entries(DOMAIN)}
            baseline = store_data.get(list_id, {})
            owner = baseline.get("entry_id")
            if owner and owner != quasar.entry_id:
                if owner in accounts:
                    raise ValueError("To-do list is bound to another Yandex account")
                # A replacement account must never inherit deletion history.
                baseline = {}
            elif not owner:
                legacy = store_data.pop(entity_id, {})
                baseline = legacy if accounts == {quasar.entry_id} else {}
            baseline["entry_id"] = quasar.entry_id
            add, remove, remove_local = plan(items, remote, baseline)

            async def checkpoint(key, present):
                # Commit only this confirmed operation. Other keys may still have
                # pending changes in either list, even if the next request fails.
                for side in ("local", "remote"):
                    keys = {item_key(k) for k in baseline.get(side, [])}
                    if present:
                        keys.add(key)
                    else:
                        keys.discard(key)
                    baseline[side] = sorted(keys)
                store_data[list_id] = baseline
                await store.async_save(store_data)

            for key in sorted(remove):
                if await get_todo_items(hass, entity_id) != items:
                    return
                remote = await shopping.remove(remote[key])
                await checkpoint(key, False)
            for key in sorted(add):
                if await get_todo_items(hass, entity_id) != items:
                    return
                try:
                    remote = await shopping.add(originals[key]["summary"])
                except ValueError as exc:
                    if getattr(shopping, "failure", ""):
                        shopping.failure += f"; Alice-only before request={sorted(remote.keys() - originals.keys())!r}"
                        raise ValueError(shopping.failure) from exc
                    raise

                await checkpoint(key, True)

            # Replan from confirmed writes if HA changed while we were waiting.
            if await get_todo_items(hass, entity_id) != items:
                _LOGGER.info("Shopping list changed during sync; deferring HA reconciliation")
                return

            async def call(service, **data):
                await hass.services.async_call(
                    "todo", service, {"entity_id": entity_id, **data}, blocking=True,
                )

            expected = items
            for key in sorted(remove_local):
                if key not in remote:
                    if await get_todo_items(hass, entity_id) != expected:
                        return
                    await call("remove_item", item=originals[key]["uid"])
                    expected = [i for i in expected if i["uid"] != originals[key]["uid"]]
            for key, name in remote.items():
                if key not in {item_key(i["summary"]) for i in expected}:
                    if await get_todo_items(hass, entity_id) != expected:
                        return
                    await call("add_item", item=name)
                    actual = await get_todo_items(hass, entity_id)
                    additions = [i for i in actual if i["uid"] not in {v["uid"] for v in expected}]
                    if (len(additions) != 1 or item_key(additions[0]["summary"]) != key
                            or additions[0].get("status") == "completed"
                            or [i for i in actual if i not in additions] != expected):
                        return
                    expected = actual
            final = await get_todo_items(hass, entity_id)
            if final != expected:
                return
            # Never persist sets: HA storage is JSON, and stable HA UIDs are retained.
            store_data[list_id] = {
                "entry_id": quasar.entry_id,
                "local": sorted(item_key(i["summary"]) for i in final),
                "remote": sorted(remote),
            }
            await store.async_save(store_data)
        except Exception:
            _LOGGER.exception("Native Alice shopping sync failed; no empty-list fallback")
            raise