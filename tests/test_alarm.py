"""Alarm RPC transport regression tests."""

from unittest import IsolatedAsyncioTestCase
from unittest.mock import AsyncMock, MagicMock, Mock

from aiohttp import ClientResponseError

from custom_components.yandex_station.api.quasar import YandexQuasar
from custom_components.yandex_station.api.quasar.alarm import ALARM_BASE, ALARM_HEADERS
from custom_components.yandex_station.api.session import YandexSession


class TestAlarm(IsolatedAsyncioTestCase):
    def setUp(self) -> None:
        self.session = Mock()
        self.cloud = YandexQuasar(YandexSession(self.session, x_token="test"))
        self.cloud.csrf_token = "csrf"
        self.response = Mock(status=200, json=AsyncMock())
        context = MagicMock()
        context.__aenter__.return_value = self.response
        self.session.request.return_value = context

    def assert_alarm_request(self, path: str, payload: dict) -> None:
        args, kwargs = self.session.request.call_args
        self.assertEqual(args, ("POST", f"{ALARM_BASE}/{path}"))
        self.assertEqual(kwargs["headers"], ALARM_HEADERS)
        self.assertEqual(kwargs["json"], payload)

    async def test_get_alarms_without_status(self) -> None:
        alarms = [{"alarm_id": "alarm", "enabled": True, "time": "07:00"}]
        self.response.json.return_value = {"alarms": alarms}
        self.assertEqual(await self.cloud.alarm.get("station"), alarms)
        self.assert_alarm_request("get_alarms", {"device_ids": ["station"]})

        self.response.json.return_value = {"alarms": []}
        self.assertEqual(await self.cloud.alarm.get("station"), [])

    async def test_invalid_alarm_list(self) -> None:
        for response in ({}, {"alarms": None}, {"alarms": {}}):
            with self.subTest(response=response):
                self.response.json.return_value = response
                with self.assertRaises(ValueError):
                    await self.cloud.alarm.get("station")

    async def test_alarm_writes_without_json(self) -> None:
        self.response.status = 204
        self.response.json.side_effect = ValueError("Empty body")
        device = {
            "type": "devices.types.smart_speaker",
            "quasar_info": {"device_id": "station"},
        }
        alarm = {"enabled": True, "time": "07:00"}

        for alarm_id, path in (("", "create_alarm"), ("alarm", "change_alarm")):
            with self.subTest(path=path):
                data = {**alarm, "alarm_id": alarm_id}
                await self.cloud.alarm.set(device, data)
                self.assert_alarm_request(
                    path,
                    {
                        "alarm": {**data, "device_id": "station"},
                        "device_type": device["type"],
                    },
                )

        await self.cloud.alarm.cancel("station", "alarm")
        self.assert_alarm_request(
            "cancel_alarms",
            {"device_alarm_ids": [{"device_id": "station", "alarm_id": "alarm"}]},
        )
        self.response.json.assert_not_awaited()

    async def test_http_errors_still_raise(self) -> None:
        self.response.status = 500
        self.response.raise_for_status.side_effect = ClientResponseError(
            Mock(), (), status=500
        )
        with self.assertRaises(ClientResponseError):
            await self.cloud.alarm.cancel("station", "alarm")
        self.response.json.assert_not_awaited()

    async def test_regular_quasar_status_required(self) -> None:
        self.response.json.return_value = {}
        with self.assertRaises(RuntimeError):
            await self.cloud.request("GET", "user/devices")

        self.response.json.return_value = {"status": "ok"}
        self.assertEqual(
            await self.cloud.request("GET", "user/devices"), {"status": "ok"}
        )
