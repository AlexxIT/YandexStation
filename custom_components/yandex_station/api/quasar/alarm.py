"""Quasar API for alarms and reminders."""

from collections.abc import Awaitable, Callable
from typing import Any

ALARM_BASE = "https://rpc.alice.yandex.ru/gproxy"
ALARM_HEADERS = {
    "accept": "application/json",
    "origin": "https://yandex.ru",
    "x-ya-app-type": "iot-app",
    "x-ya-application": '{"app_id":"unknown","uuid":"unknown","lang":"ru"}',
}


class QuasarAlarm:
    def __init__(self, request: Callable[..., Awaitable[dict[str, Any]]]) -> None:
        self._request = request

    async def request(
        self, path: str, payload: dict[str, Any] | None = None
    ) -> dict[str, Any]:
        return await self._request(
            "GET" if payload is None else "POST",
            path,
            base=ALARM_BASE,
            headers=ALARM_HEADERS,
            **({"json": payload} if payload is not None else {}),
            check_json_status=False,
        )

    async def get(self, device_id: str) -> list[dict[str, Any]]:
        result = await self.request("get_alarms", {"device_ids": [device_id]})
        return result["alarms"]

    async def set(self, device: dict[str, Any], alarm: dict[str, Any]) -> None:
        alarm = {**alarm, "device_id": device["quasar_info"]["device_id"]}
        path = "change_alarm" if alarm.get("alarm_id") else "create_alarm"
        await self.request(path, {"alarm": alarm, "device_type": device["type"]})

    async def cancel(self, device_id: str, alarm_id: str) -> None:
        await self.request(
            "cancel_alarms",
            {"device_alarm_ids": [{"device_id": device_id, "alarm_id": alarm_id}]},
        )

    async def get_reminders(self) -> list[dict[str, Any]]:
        result = await self.request("get_reminders")
        return result["reminders"]

    async def set_reminder(self, reminder: dict[str, Any]) -> None:
        path = "update_reminder" if reminder.get("id") else "create_reminder"
        await self.request(path, reminder)

    async def cancel_reminder(self, reminder_id: str) -> None:
        await self.request(
            "cancel_reminders", {"cancel_selected": {"reminder_ids": [reminder_id]}}
        )
