"""Cloud commands for Yandex Station using the web API."""

import asyncio
import re
from urllib.parse import urlsplit

from aiohttp import ClientTimeout

from .session import InvalidAuth

SERVER_ACTION = "devices.capabilities.quasar.server_action"
BASE_URL = "https://iot.quasar.yandex.ru/m/user"


class YandexQuasar:
    def __init__(self, session):
        self.session = session.session
        self.x_token = session.x_token
        self.csrf_token = None
        self.lock = asyncio.Lock()

    async def authorize(self):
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

    async def send(self, device_id, instance, text):
        async with self.lock:
            if self.csrf_token is None:
                self.session.cookie_jar.clear()
                await self.authorize()

            action = {
                "type": SERVER_ACTION,
                "state": {"instance": instance, "value": text},
            }

            async with self.session.post(
                f"{BASE_URL}/devices/{device_id}/actions",
                json={"actions": [action]},
                headers={"x-csrf-token": self.csrf_token},
                allow_redirects=False,
                timeout=ClientTimeout(total=15),
            ) as response:
                if response.status in (401, 403):
                    self.csrf_token = None
                    raise InvalidAuth("Quasar session authorization rejected")

                response.raise_for_status()

                if response.status >= 300:
                    raise RuntimeError("Unexpected Quasar redirect")

                result = await response.json()

            if result.get("status") != "ok":
                raise RuntimeError("Quasar command failed")

            for device in result.get("devices", []):
                if (device.get("action_result") or {}).get("status") == "ERROR":
                    raise RuntimeError("Quasar device command failed")

                for capability in device.get("capabilities", []):
                    state = capability.get("state") or {}

                    if (state.get("action_result") or {}).get("status") == "ERROR":
                        raise RuntimeError("Quasar capability command failed")
