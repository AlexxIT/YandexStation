"""Cloud coordinator refresh tests."""

import asyncio
from functools import partial
from types import SimpleNamespace
from unittest import IsolatedAsyncioTestCase
from unittest.mock import AsyncMock, Mock, patch

from custom_components.yandex_station.hass.coordinator import YandexCoordinator
from custom_components.yandex_station.hass.entity import YandexIoTEntity


class TestCoordinator(IsolatedAsyncioTestCase):
    async def test_iot_refresh(self) -> None:
        power = {"type": "devices.capabilities.on_off"}
        temperature = {
            "type": "devices.properties.float",
            "parameters": {"instance": "temperature"},
        }
        rooms = [{"id": "room", "name": "Kitchen"}]
        coordinator = SimpleNamespace(
            quasar=False,
            devices={
                "a": {
                    "id": "a",
                    "state": "offline",
                    "capabilities": [
                        {**power, "state": {"instance": "on", "value": True}}
                    ],
                    "properties": [
                        {
                            **temperature,
                            "state": {"instance": "temperature", "value": 20},
                            "last_updated": 123,
                        }
                    ],
                }
            },
            rooms={"room": "Kitchen"},
            data={"rooms": rooms},
            update_lock=asyncio.Lock(),
            cloud=SimpleNamespace(
                get_user_info=AsyncMock(
                    side_effect=[
                        {
                            "devices": [
                                {
                                    "id": "a",
                                    "capabilities": [power.copy()],
                                    "properties": [temperature.copy()],
                                }
                            ],
                            "rooms": rooms.copy(),
                        },
                        {
                            "devices": [
                                {
                                    "id": "a",
                                    "state": "offline",
                                    "capabilities": [
                                        {
                                            **power,
                                            "state": {"instance": "on", "value": False},
                                        }
                                    ],
                                }
                            ],
                            "rooms": [{"id": "room", "name": "Bedroom"}],
                        },
                    ]
                )
            ),
        )
        old_rooms = coordinator.rooms
        coordinator.data = await YandexCoordinator._async_update_data(coordinator)
        self.assertIs(coordinator.rooms, old_rooms)
        self.assertNotIn("state", coordinator.devices["a"])
        self.assertEqual(coordinator.devices["a"]["capabilities"], [power])
        self.assertEqual(coordinator.devices["a"]["properties"], [temperature])
        self.assertTrue(YandexCoordinator.device_available(coordinator, "a"))

        coordinator.data = await YandexCoordinator._async_update_data(coordinator)
        self.assertEqual(coordinator.rooms, {"room": "Bedroom"})
        self.assertFalse(coordinator.devices["a"]["capabilities"][0]["state"]["value"])
        self.assertTrue(YandexCoordinator.device_available(coordinator, "a"))
        self.assertFalse(YandexCoordinator.device_available(coordinator, "missing"))
        coordinator.quasar = True
        self.assertFalse(YandexCoordinator.device_available(coordinator, "a"))

    async def test_manual_entity_update(self) -> None:
        power = "devices.capabilities.on_off"
        device = {
            "id": "a",
            "name": "Device",
            "capabilities": [{"type": power, "parameters": {"split": False}}],
        }
        coordinator = Mock(spec=YandexCoordinator)
        coordinator.devices = {"a": device}
        coordinator.update_lock = asyncio.Lock()
        coordinator.hass = Mock()
        coordinator.device_signal.return_value = "device_signal"
        coordinator.cloud = SimpleNamespace(get_device=AsyncMock())
        coordinator.async_refresh_device.side_effect = partial(
            YandexCoordinator.async_refresh_device, coordinator
        )
        coordinator.get_room.return_value = None
        coordinator.last_update_success = True
        entity = YandexIoTEntity(coordinator, device, "test")

        for quasar in (False, True):
            with self.subTest(quasar=quasar):
                coordinator.quasar = quasar
                coordinator.async_refresh_device.reset_mock()
                coordinator.cloud.get_device.reset_mock()
                coordinator.cloud.get_device.return_value = {
                    "id": "a",
                    "capabilities": [
                        {"type": power, "state": {"instance": "on", "value": quasar}}
                    ],
                }
                with patch(
                    "custom_components.yandex_station.hass.coordinator.async_dispatcher_send"
                ) as dispatch:
                    await entity.async_update()
                coordinator.async_refresh_device.assert_awaited_once_with("a")
                coordinator.cloud.get_device.assert_awaited_once_with("a")
                coordinator.async_request_refresh.assert_not_awaited()
                dispatch.assert_called_once_with(coordinator.hass, "device_signal")
                self.assertIs(entity.get_value(power, "on"), quasar)
                self.assertEqual(
                    device["capabilities"][0]["parameters"], {"split": False}
                )

        coordinator.async_refresh_device.reset_mock()
        coordinator.last_update_success = False
        await entity.async_update()
        coordinator.async_request_refresh.assert_awaited_once_with()
        coordinator.async_refresh_device.assert_not_awaited()

        coordinator.async_request_refresh.reset_mock()
        coordinator.last_update_success = True
        coordinator.devices.clear()
        await entity.async_update()
        coordinator.async_request_refresh.assert_awaited_once_with()
        coordinator.async_refresh_device.assert_not_awaited()

        coordinator.async_request_refresh.reset_mock()
        entity.registry_entry = SimpleNamespace(disabled=True)
        await entity.async_update()
        coordinator.async_request_refresh.assert_not_awaited()
        coordinator.async_refresh_device.assert_not_awaited()
