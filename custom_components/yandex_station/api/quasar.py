"""Cookie-authenticated Yandex Smart Home API."""

import asyncio
import json
import re
from collections.abc import AsyncIterator
from typing import Any
from urllib.parse import urlsplit

from aiohttp import ClientTimeout, WSMsgType

from .alarm import QuasarAlarm
from .quasar_data import COLOR, SERVER_ACTION, normalize_user_info
from .session import InvalidAuth, YandexSession
from .settings import QuasarSettings

BASE = "https://iot.quasar.yandex.ru/m"


def validate_actions(result: dict[str, Any]) -> None:
    for device in result.get("devices", []) or []:
        actions = [device.get("action_result") or {}]
        actions += [
            (item.get("state") or {}).get("action_result") or {}
            for item in device.get("capabilities", []) or []
        ]

        if any(action.get("status") == "ERROR" for action in actions):
            raise RuntimeError("Quasar device action failed")


class YandexQuasar:
    def __init__(self, session: YandexSession) -> None:
        self.session = session.session
        self.x_token = session.x_token
        self.csrf_token = None
        self.lock = asyncio.Lock()
        self.updates_url = None
        self.ws = None

        self.alarm = QuasarAlarm(self.request)
        self.settings = QuasarSettings(self.request)

    @property
    def updates_connected(self) -> bool:
        return self.ws is not None and not self.ws.closed

    async def authorize(self) -> None:
        async with self.session.post(
            "https://mobileproxy.passport.yandex.net/1/bundle/auth/x_token/",
            data={"type": "x-token", "retpath": "https://www.yandex.ru"},
            headers={"Ya-Consumer-Authorization": f"OAuth {self.x_token}"},
            allow_redirects=False,
            timeout=ClientTimeout(total=15),
        ) as response:
            if response.status in (401, 403):
                raise InvalidAuth

            response.raise_for_status()
            data = await response.json()

        if data.get("status") != "ok":
            raise InvalidAuth("Quasar session authorization failed")

        host = urlsplit(data["passport_host"])

        if (
            host.scheme != "https"
            or host.netloc not in ("passport.yandex.ru", "passport.yandex.com")
            or host.path not in ("", "/")
            or host.query
            or host.fragment
        ):
            raise InvalidAuth("Unexpected Passport host")

        async with self.session.get(
            f"{host.scheme}://{host.netloc}/auth/session/",
            params={"track_id": data["track_id"]},
            allow_redirects=False,
            timeout=ClientTimeout(total=15),
        ) as response:
            if response.status in (401, 403):
                raise InvalidAuth

            response.raise_for_status()

            if "/auth/finish" not in response.headers.get("Location", ""):
                raise InvalidAuth("Quasar session was not established")

        async with self.session.get(
            "https://yandex.ru/iot", timeout=ClientTimeout(total=15)
        ) as response:
            if response.status in (401, 403):
                raise InvalidAuth

            response.raise_for_status()
            page = await response.text()

        match = re.search(r'"csrfToken2"\s*:\s*"([^"]+)"', page)

        if not match:
            raise InvalidAuth("Quasar CSRF token is unavailable")

        self.csrf_token = match[1]

    async def request(self, method: str, path: str, **kwargs: Any) -> dict[str, Any]:
        async with self.lock:
            if self.csrf_token is None:
                self.session.cookie_jar.clear()
                await self.authorize()

            try:
                return await self._request(method, path, **kwargs)
            except InvalidAuth:
                self.session.cookie_jar.clear()
                await self.authorize()

            return await self._request(method, path, **kwargs)

    async def _request(
        self,
        method: str,
        path: str,
        *,
        base: str = BASE,
        **kwargs: Any,
    ) -> dict[str, Any]:
        url = f"{base}/{path}"

        if method != "GET" and "headers" not in kwargs:
            kwargs["headers"] = {"x-csrf-token": self.csrf_token}

        async with self.session.request(
            method,
            url,
            timeout=ClientTimeout(total=15),
            allow_redirects=False,
            **kwargs,
        ) as response:
            if response.status in (401, 403):
                self.csrf_token = None
                raise InvalidAuth("Quasar session authorization rejected")

            response.raise_for_status()

            if response.status >= 300:
                raise RuntimeError("Unexpected Quasar redirect")

            result = await response.json()

        if result.get("status") != "ok":
            raise RuntimeError(
                f"Quasar API error: {result.get('code', result.get('status'))}"
            )

        return result

    async def get_scenarios(self) -> list[dict[str, Any]]:
        result = await self.request("GET", "user/scenarios")
        return result["scenarios"]

    async def get_user_info(self) -> dict[str, Any]:
        result = await self.request("GET", "v3/user/devices")
        scenarios = await self.get_scenarios()

        data = normalize_user_info(result, scenarios)
        self.updates_url = result.get("updates_url")
        return data

    async def get_device(self, device_id: str) -> dict[str, Any]:
        # The coordinator normalizes partial responses using cached device metadata.
        return await self.request("GET", f"user/devices/{device_id}")

    async def get_stream(self, device_id: str) -> str:
        result = await self.request(
            "POST",
            f"user/devices/{device_id}/actions",
            json={
                "actions": [
                    {
                        "type": "devices.capabilities.video_stream",
                        "state": {
                            "instance": "get_stream",
                            "value": {"protocols": ["hls"]},
                        },
                    }
                ]
            },
        )
        validate_actions(result)

        for device in result["devices"]:
            if device.get("id", device_id) != device_id:
                continue

            for capability in device.get("capabilities", []):
                state = capability.get("state") or {}
                value = state.get("value") or {}

                if isinstance(value, dict) and (url := value.get("stream_url")):
                    parsed = urlsplit(url)
                    if parsed.scheme in ("https", "http") and parsed.hostname:
                        return url

        raise RuntimeError("Quasar did not return an HLS stream")

    async def device_action(
        self, device_id: str, capabilities: list[dict[str, Any]]
    ) -> None:
        actions = []
        colors = {}

        for action in capabilities:
            state = action["state"]

            if action["type"] == COLOR and state["instance"] in (
                "hsv",
                "temperature_k",
            ):
                colors[state["instance"]] = state["value"]
            else:
                actions.append(action)

        if actions:
            result = await self.request(
                "POST",
                f"user/devices/{device_id}/actions",
                json={"actions": actions},
            )
            validate_actions(result)

        if colors:
            result = await self.request(
                "POST",
                "v3/user/custom/group/color/apply",
                json={"device_ids": [device_id], **colors},
            )
            validate_actions(result)

    async def run_scenario(self, scenario_id: str) -> None:
        await self.request("POST", f"user/scenarios/{scenario_id}/actions")

    async def send(self, device_id: str, instance: str, text: str) -> None:
        await self.device_action(
            device_id,
            [
                {
                    "type": SERVER_ACTION,
                    "state": {"instance": instance, "value": text},
                }
            ],
        )

    async def updates(self) -> AsyncIterator[dict[str, Any]]:
        if not self.updates_url:
            raise RuntimeError("Quasar updates URL missing")

        try:
            async with self.session.ws_connect(self.updates_url, heartbeat=60) as ws:
                self.ws = ws

                async for msg in ws:
                    if msg.type != WSMsgType.TEXT:
                        if msg.type == WSMsgType.ERROR:
                            raise RuntimeError("Quasar update connection failed")
                        continue

                    try:
                        data = msg.json()

                        if not isinstance(data, dict):
                            continue

                        if data.get("operation") == "update_states":
                            message = data["message"]
                            if isinstance(message, str):
                                message = json.loads(message)

                            for device in message["updated_devices"]:
                                if isinstance(device, dict) and device.get("id"):
                                    yield device

                    except (ValueError, KeyError, TypeError):
                        continue
        finally:
            self.ws = None
