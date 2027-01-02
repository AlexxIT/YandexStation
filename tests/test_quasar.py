"""Quasar device list refresh tests."""

from typing import Any
from unittest import IsolatedAsyncioTestCase
from unittest.mock import AsyncMock, Mock, call

from custom_components.yandex_station.api.quasar import YandexQuasar
from custom_components.yandex_station.api.session import YandexSession


def device(device_id: str, room_name: str | None = None) -> dict[str, Any]:
    data = {"id": device_id, "item_type": "device", "state": "online"}
    if room_name is not None:
        data["room_name"] = room_name
    return data


def household(house_id: str, room_name: str, *devices: dict) -> dict[str, Any]:
    return {
        "id": house_id,
        "name": house_id,
        "rooms": [
            {
                "id": f"room-{house_id}",
                "name": room_name,
                "items": [item for item in devices if "room_name" in item],
            }
        ],
        "all": list(devices),
    }


class TestQuasar(IsolatedAsyncioTestCase):
    def setUp(self) -> None:
        self.cloud = YandexQuasar(YandexSession(Mock(), x_token="test"))
        self.cloud.request = AsyncMock()

    async def test_flat_refresh(self) -> None:
        a, b, c = device("a", "Kitchen"), device("b", "Kitchen"), device("c")
        self.cloud.request.side_effect = [
            {
                "households": [
                    household("home-a", "Kitchen", a, c),
                    household("home-b", "Kitchen", b),
                ],
                "updates_url": "wss://example.test/updates",
            },
            {"scenarios": [{"id": "old"}]},
            {
                "devices": [
                    {**b, "state": "offline"},
                    {**a, "properties": [{"last_updated": "2025-01-01T00:00:00Z"}]},
                    c,
                ],
                "aggregates": [],
            },
            {"devices": [a], "aggregates": []},
        ]

        first = await self.cloud.get_user_info()
        households, rooms, scenarios = (
            first["households"],
            first["rooms"],
            first["scenarios"],
        )
        second = await self.cloud.get_user_info()

        self.assertIs(second["households"], households)
        self.assertIs(second["rooms"], rooms)
        self.assertIs(second["scenarios"], scenarios)
        self.assertEqual(
            [
                (item["id"], item["household_id"], item["room"], item["state"])
                for item in second["devices"]
            ],
            [
                ("b", "home-b", "room-home-b", "offline"),
                ("a", "home-a", "room-home-a", "online"),
                ("c", "home-a", None, "online"),
            ],
        )
        self.assertEqual(
            second["devices"][1]["properties"][0]["last_updated"], 1735689600
        )
        third = await self.cloud.get_user_info()
        self.assertIs(third["scenarios"], scenarios)
        self.assertEqual([item["id"] for item in third["devices"]], ["a"])
        self.assertEqual(self.cloud.updates.url, "wss://example.test/updates")
        self.assertEqual(
            self.cloud.request.await_args_list,
            [
                call("GET", "v3/user/devices"),
                call("GET", "user/scenarios"),
                call("GET", "v3/user/devices/flat"),
                call("GET", "v3/user/devices/flat"),
            ],
        )

    async def test_refresh_topology(self) -> None:
        a = device("a", "Kitchen")
        b = device("b", "Kitchen")
        moved = device("a", "Bedroom")
        self.cloud.request.side_effect = [
            {"households": [household("home", "Kitchen", a)]},
            {"scenarios": []},
            {"devices": [a, b]},
            {"households": [household("home", "Kitchen", a, b)]},
            {"scenarios": []},
            {"devices": [moved, b]},
            {
                "households": [
                    household("home", "Kitchen", b),
                    household("other", "Bedroom", moved),
                ]
            },
            {"scenarios": []},
        ]

        await self.cloud.get_user_info()
        second = await self.cloud.get_user_info()
        third = await self.cloud.get_user_info()

        self.assertEqual(len(second["devices"]), 2)
        self.assertEqual(third["devices"][1]["household_id"], "other")
        self.assertEqual(third["devices"][1]["room"], "room-other")
        self.assertEqual(
            self.cloud.request.await_args_list,
            [
                call("GET", "v3/user/devices"),
                call("GET", "user/scenarios"),
                call("GET", "v3/user/devices/flat"),
                call("GET", "v3/user/devices"),
                call("GET", "user/scenarios"),
                call("GET", "v3/user/devices/flat"),
                call("GET", "v3/user/devices"),
                call("GET", "user/scenarios"),
            ],
        )

    async def test_full_refresh_updates_scenarios(self) -> None:
        a = device("a", "Kitchen")
        b = device("b", "Kitchen")
        self.cloud.request.side_effect = [
            {"households": [household("home", "Kitchen", a)]},
            {"scenarios": [{"id": "old"}]},
            {"devices": [a, b]},
            {"households": [household("home", "Kitchen", a, b)]},
            {"scenarios": [{"id": "new"}]},
        ]
        await self.cloud.get_user_info()
        data = await self.cloud.get_user_info()
        self.assertEqual(data["scenarios"], [{"id": "new"}])
        self.assertEqual(
            self.cloud.request.await_args_list,
            [
                call("GET", "v3/user/devices"),
                call("GET", "user/scenarios"),
                call("GET", "v3/user/devices/flat"),
                call("GET", "v3/user/devices"),
                call("GET", "user/scenarios"),
            ],
        )
