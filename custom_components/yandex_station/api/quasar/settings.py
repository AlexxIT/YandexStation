"""Quasar API for Alice and station settings."""

import asyncio
from collections.abc import Awaitable, Callable
from typing import Any

from ..quasar_info import CLOCK_PLATFORMS, HDMI_PLATFORMS, VISUALIZATION_PLATFORMS

ACCOUNT_BASE = "https://quasar.yandex.ru"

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


def apply_station_settings(
    config: dict[str, Any], platform: str, settings: dict[str, Any]
) -> None:
    if "hdmi_audio" in settings:
        if platform not in HDMI_PLATFORMS:
            raise ValueError("HDMI audio is unsupported")

        if settings["hdmi_audio"]:
            config["hdmiAudio"] = True
        else:
            config.pop("hdmiAudio", None)

    if "brightness" in settings or "auto_brightness" in settings:
        if platform not in CLOCK_PLATFORMS:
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
        if platform not in VISUALIZATION_PLATFORMS:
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


def apply_equalizer(result: dict[str, Any], option: str) -> None:
    schema = result["equalizer"]
    config = result["quasar_config"]

    if not (eq := config.get("equalizer")):
        config["equalizer"] = eq = {
            "bands": [
                {"gain": 0, "freq": band["freq"], "width": band["width"]}
                for band in schema["bands"]
            ],
            "custom_preset_bands": [0] * len(schema["bands"]),
            "active_preset_id": "custom",
        }

    eq["enabled"] = option != "off"
    if option != "off":
        eq["active_preset_id"] = option
        gains = (
            eq["custom_preset_bands"]
            if option == "custom"
            else schema["presets"][option]["bands_gain"]
        )
        for band, gain in zip(eq["bands"], gains, strict=True):
            band["gain"] = gain


class QuasarSettings:
    def __init__(self, request: Callable[..., Awaitable[dict[str, Any]]]) -> None:
        self.request = request
        self.lock = asyncio.Lock()

    async def set_alice(self, settings: dict[str, Any]) -> None:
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

        async with self.lock:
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

    async def get_station_config(self, device_id: str) -> dict[str, Any]:
        return await self.request("GET", f"v2/user/devices/{device_id}/configuration")

    async def set_station(
        self, device: dict[str, Any], settings: dict[str, Any]
    ) -> None:
        device_id = device["id"]
        platform = device["quasar_info"]["platform"]

        async with self.lock:
            result = await self.get_station_config(device_id)
            config = result["quasar_config"]
            version = result["quasar_config_version"]

            if not isinstance(config, dict):
                raise ValueError("Invalid Station configuration")

            apply_station_settings(config, platform, settings)

            if "equalizer" in settings:
                apply_equalizer(result, settings["equalizer"])

            await self.request(
                "POST",
                f"v3/user/devices/{device_id}/configuration/quasar",
                json={"config": config, "version": version},
            )
