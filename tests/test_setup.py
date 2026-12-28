import asyncio
from types import SimpleNamespace

from custom_components.yandex_station import (
    _register_speakers,
    _unregister_speakers,
    async_unload_entry,
)
from custom_components.yandex_station.core.const import DATA_SPEAKERS, DOMAIN


def test_register_speakers():
    stale = {"host": "192.0.2.1", "port": 1961, "name": "Old", "entity": object()}
    fresh = {"name": "New", "quasar_info": {"device_id": "id"}}
    speakers = {"id": stale}
    hass = SimpleNamespace(data={DOMAIN: {DATA_SPEAKERS: speakers}})
    quasar = SimpleNamespace(speakers=[fresh], modules=[])

    _register_speakers(hass, quasar)
    assert speakers["id"] is fresh
    assert fresh["name"] == "New"
    assert fresh["host"] == "192.0.2.1"
    assert fresh["port"] == 1961
    assert "entity" not in fresh

    fresh["entity"] = object()
    _unregister_speakers(hass, quasar)
    assert speakers == {"id": {"host": "192.0.2.1", "port": 1961}}
    assert "entity" not in fresh


def test_unload_entry():
    async def test():
        result = False
        stopped = False

        async def unload_platforms(entry, platforms):
            return result

        async def stop():
            nonlocal stopped
            stopped = True

        device = {"quasar_info": {"device_id": "id"}, "entity": object()}
        quasar = SimpleNamespace(
            speakers=[device], modules=[], platforms=["media_player"], stop=stop
        )
        other = object()
        speakers = {"id": device, "other": other}
        data = {DATA_SPEAKERS: speakers, "account": quasar}
        hass = SimpleNamespace(
            data={DOMAIN: data},
            config_entries=SimpleNamespace(async_unload_platforms=unload_platforms),
        )
        entry = SimpleNamespace(unique_id="account")

        assert not await async_unload_entry(hass, entry)
        assert not stopped
        assert data["account"] is quasar
        assert speakers["id"] is device

        result = True
        assert await async_unload_entry(hass, entry)
        assert stopped
        assert "account" not in data
        assert "id" not in speakers
        assert speakers["other"] is other

    asyncio.run(test())


def test_entity_subscription():
    from custom_components.yandex_station.core.entity import YandexEntity
    from custom_components.yandex_station.core.yandex_quasar import YandexQuasar
    from custom_components.yandex_station.core.yandex_station import YandexStationBase

    quasar = YandexQuasar(None)
    device = {
        "id": "id",
        "name": "Station",
        "quasar_info": {"device_id": "id", "platform": "yandexstation"},
        "capabilities": [],
        "properties": [],
    }

    for cls in (YandexEntity, YandexStationBase):
        entity = cls(quasar, device)
        assert quasar.dispatcher["id"] == [entity.on_update]

        # HA also invokes on-remove callbacks when an entity is not added.
        entity.add_to_platform_abort()
        assert quasar.dispatcher == {}
