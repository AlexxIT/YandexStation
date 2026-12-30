"""Handle media player requests for a Yandex station."""

import json
import re

from homeassistant.components import media_source
from homeassistant.exceptions import HomeAssistantError

from ..media import playback


async def play_media(station, media_type, media_id, **kwargs):
    extra = kwargs.get("extra") or {}

    if media_source.is_media_source_id(media_id):
        await playback.play_media_source(station, media_id, kwargs.get("extra"))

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

    elif media_id.startswith(("http://", "https://")):
        await playback.play_audio(
            station, media_type, media_id, kwargs.get("extra"), media_id=media_id
        )

    elif re.fullmatch(r"\d+(?::\d+)?", media_id):
        payload = {"id": media_id, "type": media_type}
        if (shuffle := extra.get("shuffle")) is not None:
            payload["shuffle"] = bool(shuffle)

        await station.send("playMusic", **payload)

    else:
        raise HomeAssistantError("Unsupported media type")
