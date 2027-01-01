"""Cloud coordinator refresh tests."""

import asyncio
from types import SimpleNamespace
from unittest import IsolatedAsyncioTestCase
from unittest.mock import AsyncMock

from custom_components.yandex_station.hass.coordinator import YandexCoordinator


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
