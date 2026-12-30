"""Handle media player requests for a Yandex station."""

import json
import re
from typing import Any

from homeassistant.components import media_source
from homeassistant.exceptions import HomeAssistantError

from .speaker import YandexStation
from ..media import playback


async def play_media(
    station: YandexStation, media_type: str, media_id: str | int, **kwargs: Any
) -> None:
    if type(media_id) is int:
        media_id = str(media_id)

    if not isinstance(media_id, str) or not media_id:
        raise HomeAssistantError("Media ID is required")

    extra = kwargs.get("extra") or {}

    if media_source.is_media_source_id(media_id):
        await playback.play_media_source(station, media_id, extra)

    elif media_type in ("text", "tts"):
        if station.local:
            await station.async_speak(
                "personal_assistant.scenarios.quasar.iot.repeat_phrase",
                extra.get("volume_level"),
                phrase_to_repeat=media_id,
            )
        else:
            await station.send_cloud(media_id, is_tts=True)

    elif media_type == "command":
        if station.local:
            await station.send("sendText", text=media_id)
        else:
            await station.send_cloud(media_id)

    elif media_type == "dialog":
        await station.async_speak(
            "personal_assistant.scenarios.repeat_after_me",
            extra.get("volume_level"),
            request=re.sub("[а-яё]+", lambda m: m.group(0).upper(), media_id),
        )

    elif media_type == "json":
        try:
            payload = json.loads(media_id)
            command = payload.pop("command")
            if not isinstance(command, str):
                raise ValueError("Invalid command")
        except (ValueError, TypeError, KeyError, AttributeError) as exc:
            raise HomeAssistantError("Invalid Glagol JSON payload") from exc

        await station.send(command, **payload)

    elif media_type in ("brightness", "visualization", "dnd_mode", "locale"):
        raise HomeAssistantError("Use the yandex_station.set_station_settings action")

    elif media_type == "settings":
        raise HomeAssistantError("Use the yandex_station.set_alice_settings action")

    elif media_id.startswith(("http://", "https://", "/local/", "/media/")):
        await playback.play_audio(
            station, media_type, media_id, extra, media_id=media_id
        )

    elif re.fullmatch(r"\d+(?::\d+)?", media_id):
        payload = {"id": media_id, "type": media_type}
        if (shuffle := extra.get("shuffle")) is not None:
            payload["shuffle"] = bool(shuffle)

        await station.send("playMusic", **payload)

    else:
        raise HomeAssistantError("Unsupported media type")
