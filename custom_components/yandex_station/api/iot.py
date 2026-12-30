"""Yandex Smart Home cloud API."""

from .session import YandexSession


class YandexIoT:
    def __init__(self, session: YandexSession):
        self.session = session

    async def request(self, method, path, **kwargs):
        token = await self.session.get_iot_token()

        result = await self.session.request(
            method,
            f"https://api.iot.yandex.net/v1.0/{path}",
            auth=f"Bearer {token}",
            **kwargs,
        )

        if result.get("status") != "ok":
            raise RuntimeError(
                f"IoT API error: {result.get('code', result.get('status'))}"
            )

        return result

    async def get_user_info(self):
        return await self.request("GET", "user/info")

    async def get_device(self, device_id):
        return await self.request("GET", f"devices/{device_id}")

    async def device_action(self, device_id, capabilities):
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

    async def run_scenario(self, scenario_id):
        return await self.request("POST", f"scenarios/{scenario_id}/actions")
