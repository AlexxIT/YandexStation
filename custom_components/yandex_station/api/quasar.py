"""Cookie-authenticated Yandex Smart Home API."""

import asyncio
import json
import re
from collections.abc import AsyncIterator
from typing import Any
from urllib.parse import urlsplit

from aiohttp import ClientTimeout, WSMsgType

from .quasar_data import COLOR, SERVER_ACTION, normalize_user_info
from .session import InvalidAuth, YandexSession

BASE = "https://iot.quasar.yandex.ru/m"
ACCOUNT_BASE = "https://quasar.yandex.ru"
ALARM_BASE = "https://rpc.alice.yandex.ru/gproxy"
ALARM_HEADERS = {
    "accept": "application/json",
    "origin": "https://yandex.ru",
    "x-ya-app-type": "iot-app",
    "x-ya-application": '{"app_id":"unknown","uuid":"unknown","lang":"ru"}',
}

USER_SETTINGS = {
    "short_answers": ("iot", "response_reaction_type"),
    "whisper": ("tts_whisper", None),
    "announce_tracks": ("music", "announce_tracks"),
    "hide_item_names": ("order", "hide_item_names"),
}
ACCOUNT_SETTINGS = {
    "activation_sound": ("jingle", None),
    "smart_activation": ("smartActivation", None),
    "recognize_children": ("useBiometryChildScoring", None),
    "skill_suggestions": ("aliceProactivity", None),
    "adaptive_volume": ("aliceAdaptiveVolume", "enabled"),
    "crossfade": ("audio_player", "crossfadeEnabled"),
    "adult_content": ("contentAccess", None),
    "child_content": ("childContentAccess", None),
    "wake_word": ("spotter", None),
}


def validate_actions(result: dict[str, Any]) -> None:
    for device in result.get("devices", []) or []:
        actions = [device.get("action_result") or {}]
        actions += [
            (item.get("state") or {}).get("action_result") or {}
            for item in device.get("capabilities", []) or []
        ]

        if any(action.get("status") == "ERROR" for action in actions):
            raise RuntimeError("Quasar device action failed")


def apply_station_settings(
    config: dict[str, Any], platform: str, settings: dict[str, Any]
) -> None:
    if "hdmi_audio" in settings:
        if platform not in ("yandexstation", "yandexstation_2"):
            raise ValueError("HDMI audio is unsupported")

        if settings["hdmi_audio"]:
            config["hdmiAudio"] = True
        else:
            config.pop("hdmiAudio", None)

    if "brightness" in settings or "auto_brightness" in settings:
        if platform not in (
            "yandexstation_2",
            "yandexmini_2",
            "cucumber",
            "plum",
            "bergamot",
            "orion",
        ):
            raise ValueError("Display brightness is unsupported")

        brightness = config.setdefault("led", {}).setdefault(
            "brightness", {"auto": True, "value": 0.5}
        )

        if "brightness" in settings:
            value = settings["brightness"]
            if not 0 <= value <= 100:
                raise ValueError("Invalid display brightness")

            brightness["value"] = value / 100
            brightness["auto"] = False

        if "auto_brightness" in settings:
            brightness["auto"] = settings["auto_brightness"]

    if "visualization" in settings:
        if platform not in ("yandexstation_2", "orion"):
            raise ValueError("Display visualization is unsupported")

        visualization = config.setdefault("led", {}).setdefault(
            "music_equalizer_visualization", {"style": "showClock", "auto": False}
        )
        visualization["auto"] = settings["visualization"]

    if "do_not_disturb" in settings:
        if not isinstance(config.get("dndMode"), dict):
            raise ValueError("Do not disturb is unsupported")

        config["dndMode"]["enabled"] = settings["do_not_disturb"]

    if "locale" in settings:
        config["locale"] = settings["locale"]


class YandexQuasar:
    def __init__(self, session: YandexSession) -> None:
        self.session = session.session
        self.x_token = session.x_token
        self.csrf_token = None
        self.lock = asyncio.Lock()
        self.settings_lock = asyncio.Lock()
        self.updates_url = None
        self.ws = None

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
        rpc: bool = False,
        **kwargs: Any,
    ) -> dict[str, Any]:
        url = f"{base}/{path}"
        headers = dict(kwargs.pop("headers", {}))

        if method != "GET":
            headers["x-csrf-token"] = self.csrf_token

        async with self.session.request(
            method,
            url,
            headers=headers,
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

            if rpc:
                return (
                    await response.json(content_type=None)
                    if await response.read()
                    else {}
                )

            result = await response.json()

        if result.get("status") != "ok":
            raise RuntimeError(
                f"Quasar API error: {result.get('code', result.get('status'))}"
            )

        return result

    async def set_alice_settings(self, settings: dict[str, Any]) -> None:
        user_settings = {}
        account_settings = {}

        for name, value in settings.items():
            if name in USER_SETTINGS:
                key, field = USER_SETTINGS[name]

                if name == "short_answers":
                    value = "sound" if value else "nlg"

                user_settings[key] = {field: value} if field else value
            else:
                key, field = ACCOUNT_SETTINGS[name]
                account_settings[key] = {field: value} if field else value

        async with self.settings_lock:
            if account_settings:
                result = await self.request(
                    "GET", "get_account_config", base=ACCOUNT_BASE
                )
                config = result["config"]

                if not isinstance(config, dict):
                    raise ValueError("Invalid Quasar account configuration")

                for key, value in account_settings.items():
                    if isinstance(value, dict) and isinstance(config.get(key), dict):
                        config[key].update(value)
                    else:
                        config[key] = value

                await self.request(
                    "POST", "set_account_config", base=ACCOUNT_BASE, json=config
                )

            for key, value in user_settings.items():
                await self.request("POST", "user/settings", json={key: value})

    async def set_station_settings(
        self, device: dict[str, Any], settings: dict[str, Any]
    ) -> None:
        device_id = device["id"]
        platform = device["quasar_info"]["platform"]

        async with self.settings_lock:
            result = await self.request(
                "GET", f"v2/user/devices/{device_id}/configuration"
            )
            config = result["quasar_config"]
            version = result["quasar_config_version"]

            if not isinstance(config, dict):
                raise ValueError("Invalid Station configuration")

            apply_station_settings(config, platform, settings)

            await self.request(
                "POST",
                f"v3/user/devices/{device_id}/configuration/quasar",
                json={"config": config, "version": version},
            )

    async def alarm_request(self, path: str, payload: dict[str, Any]) -> dict[str, Any]:
        return await self.request(
            "POST", path, base=ALARM_BASE, rpc=True, headers=ALARM_HEADERS, json=payload
        )

    async def get_alarms(self, device_id: str) -> list[dict[str, Any]]:
        result = await self.alarm_request("get_alarms", {"device_ids": [device_id]})
        return result["alarms"]

    async def set_alarm(self, device: dict[str, Any], alarm: dict[str, Any]) -> None:
        alarm = {**alarm, "device_id": device["quasar_info"]["device_id"]}
        path = "change_alarm" if alarm.get("alarm_id") else "create_alarm"
        await self.alarm_request(path, {"alarm": alarm, "device_type": device["type"]})

    async def cancel_alarm(self, device_id: str, alarm_id: str) -> None:
        await self.alarm_request(
            "cancel_alarms",
            {"device_alarm_ids": [{"device_id": device_id, "alarm_id": alarm_id}]},
        )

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
