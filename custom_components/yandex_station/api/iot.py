"""Yandex Smart Home cloud API."""

import logging
from typing import Any

from .session import YandexSession

_LOGGER = logging.getLogger(__name__)


class YandexIoT:
    def __init__(self, session: YandexSession) -> None:
        self.session = session

    async def request(self, method: str, path: str, **kwargs: Any) -> dict[str, Any]:
        if method != "GET":
            _LOGGER.debug("IoT %s %s: %s", method, path, kwargs.get("json"))

        result = await self.session.request(
            method,
            f"https://api.iot.yandex.net/v1.0/{path}",
            auth=f"Bearer {self.session.iot_token}",
            **kwargs,
        )

        if result.get("status") != "ok":
            raise RuntimeError(
                f"IoT API error: {result.get('code', result.get('status'))}"
            )

        return result

    async def get_user_info(self) -> dict[str, Any]:
        return await self.request("GET", "user/info")

    async def get_device(self, device_id: str) -> dict[str, Any]:
        return await self.request("GET", f"devices/{device_id}")

    async def device_action(
        self, device_id: str, capabilities: list[dict[str, Any]]
    ) -> dict[str, Any]:
        result = await self.request(
            "POST",
            "devices/actions",
            json={"devices": [{"id": device_id, "actions": capabilities}]},
        )

        for device in result["devices"]:
            action = device.get("action_result") or {}
            if action.get("status") == "ERROR":
                raise RuntimeError(
                    f"IoT device action failed: {action.get('error_code', 'ERROR')}"
                )

            for capability in device.get("capabilities", []):
                action = (capability.get("state") or {}).get("action_result") or {}
                if action.get("status") == "ERROR":
                    raise RuntimeError(
                        f"IoT capability action failed: {action.get('error_code', 'ERROR')}"
                    )

        return result

    async def run_scenario(self, scenario_id: str) -> dict[str, Any]:
        return await self.request("POST", f"scenarios/{scenario_id}/actions")
