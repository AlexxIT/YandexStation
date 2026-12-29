import asyncio
from types import SimpleNamespace

from custom_components.yandex_station import async_unload_entry
from custom_components.yandex_station.hass.discovery import (
    register_speakers,
    unregister_speakers,
)
from custom_components.yandex_station.hass.const import DATA_SPEAKERS, DOMAIN


def test_register_speakers():
    stale = {"host": "192.0.2.1", "port": 1961, "name": "Old", "entity": object()}
    fresh = {"name": "New", "quasar_info": {"device_id": "id"}}
    speakers = {"id": stale}
    hass = SimpleNamespace(data={DOMAIN: {DATA_SPEAKERS: speakers}})
    quasar = SimpleNamespace(speakers=[fresh], modules=[])

    register_speakers(hass, quasar)
    assert speakers["id"] is fresh
    assert fresh["name"] == "New"
    assert fresh["host"] == "192.0.2.1"
    assert fresh["port"] == 1961
    assert "entity" not in fresh

    fresh["entity"] = object()
    unregister_speakers(hass, quasar)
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
    from custom_components.yandex_station.hass.entity import YandexEntity
    from custom_components.yandex_station.api.quasar import YandexQuasar
    from custom_components.yandex_station.station.base import YandexStationBase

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


def test_setup_failure_does_not_start_updates():
    from unittest.mock import AsyncMock, Mock, patch

    import custom_components.yandex_station as integration
    from custom_components.yandex_station.hass.const import DATA_CONFIG

    async def test():
        device = {"quasar_info": {"device_id": "id"}, "host": "192.0.2.1"}
        quasar = SimpleNamespace(
            speakers=[device], modules=[], init=AsyncMock(), start=Mock()
        )
        yandex = SimpleNamespace(
            refresh_cookies=AsyncMock(return_value=True), add_update_listener=Mock()
        )
        entry = SimpleNamespace(unique_id="account", data={}, async_on_unload=Mock())
        forward = AsyncMock(side_effect=RuntimeError("Platform failed"))
        data = {DATA_CONFIG: {}, DATA_SPEAKERS: {}}
        hass = SimpleNamespace(
            data={DOMAIN: data},
            config_entries=SimpleNamespace(async_forward_entry_setups=forward),
        )

        with (
            patch.object(integration, "async_create_clientsession"),
            patch.object(integration, "YandexSession", return_value=yandex),
            patch.object(integration, "YandexQuasar", return_value=quasar),
            patch.object(integration.hass_utils, "load_fake_devies", new=AsyncMock()),
            patch.object(integration.hass_utils, "incluce_devices", return_value=[]),
        ):
            try:
                await integration.async_setup_entry(hass, entry)
            except RuntimeError as e:
                assert str(e) == "Platform failed"
            else:
                raise AssertionError("Expected failed setup")

        quasar.start.assert_not_called()
        entry.async_on_unload.assert_not_called()
        assert "account" not in data
        assert data[DATA_SPEAKERS] == {"id": {"host": "192.0.2.1"}}

    asyncio.run(test())


def test_setup_ignores_legacy_yaml_auth():
    from unittest.mock import AsyncMock, Mock, patch

    import custom_components.yandex_station as integration
    from custom_components.yandex_station.hass.const import (
        CONF_LOCAL_UPDATES,
        DATA_CONFIG,
    )

    async def test():
        config = {
            "username": "legacy",
            "password": "unused",
            "token": "unused",
            "x_token": "unused",
            CONF_LOCAL_UPDATES: False,
            "media_players": {"media_player.test": "Test"},
        }
        flow = SimpleNamespace(async_init=AsyncMock())
        hass = SimpleNamespace(
            data={},
            config_entries=SimpleNamespace(
                flow=flow, async_entries=Mock(return_value=[])
            ),
            config=SimpleNamespace(path=Mock()),
            async_create_task=Mock(),
            async_add_executor_job=AsyncMock(),
            http=SimpleNamespace(register_view=Mock()),
        )

        with (
            patch.object(integration, "YandexSession"),
            patch.object(
                integration, "init_local_discovery", new=AsyncMock()
            ) as discovery,
            patch.object(integration, "init_services", new=AsyncMock()) as services,
            patch.object(integration.stream, "StreamView"),
        ):
            assert await integration.async_setup(hass, {DOMAIN: config})

        flow.async_init.assert_not_called()
        hass.config_entries.async_entries.assert_not_called()
        hass.config.path.assert_not_called()
        hass.async_create_task.assert_not_called()
        discovery.assert_not_called()
        services.assert_awaited_once_with(hass)
        assert hass.data[DOMAIN][DATA_CONFIG] == config
        hass.http.register_view.assert_called_once()

    asyncio.run(test())
