import asyncio
import binascii
import json
import logging
import re

from homeassistant.core import callback
from homeassistant.helpers.template import Template

from ..hass import shopping_list, todo_list
from ..hass.const import DOMAIN
from ..media import commands, playback
from ..media.browser import decode_media_source
from . import controls

# Keep existing logger configuration.
_LOGGER = logging.getLogger("custom_components.yandex_station.core.yandex_station")

SOUND_MODE1 = "Произнеси текст"
SOUND_MODE2 = "Выполни команду"

RE_MUSIC_ID = re.compile(r"^\d+(:\d+)?$")


async def play_media(
    station, /, media_type: str, media_id: str, extra: dict = None, **kwargs
):
    station.debug(f"play_media: {media_type} {media_id} {extra}")
    extra = dict(extra or {})

    # Format:  media-source://{domain}/{identifier}?message={user_input}
    # Example: media-source://tts/yandex_station/747970653d74657874?message=123
    if media_id.startswith(f"media-source://tts/{DOMAIN}/"):
        # starting from HA v2025.5, "media_type" will always be "audio/mp3"
        query = decode_media_source(media_id)
        if template := query.pop("template", ""):
            media_id = Template(template, station.hass).async_render(query)
        else:
            media_id = query["message"]
        if volume_level := query.get("volume_level"):
            extra.setdefault("volume_level", float(volume_level))
        if query_type := query.get("type"):
            media_type = query_type
        else:
            media_type = "text"  # for support Google TTS, etc.

    if not media_id:
        _LOGGER.warning("Получено пустое media_id")
        return

    # tts for backward compatibility and mini-media-player support
    if media_type == "tts":
        media_type = "text" if station._attr_sound_mode == SOUND_MODE1 else "command"
    elif media_type == "brightness":
        await controls.set_led(station, brightness=media_id)
        return
    elif media_type == "visualization":
        await controls.set_led(station, visualization=media_id)
        return
    elif media_type == "dnd_mode":
        await controls.set_dnd_mode(station, media_id)
        return
    elif media_type == "beta":
        await controls.set_beta(station, media_id)
        return
    elif media_type == "locale":
        await controls.set_locale(station, media_id)
        return
    elif media_type == "settings":
        await controls.set_settings(station, media_id)
        return
    elif media_type == "update_scenario":
        await station.quasar.update_scenario(media_id)
        return

    if station.local_state:
        await station._play_media_local(media_type, media_id, extra)
    else:
        await station._play_media_cloud(media_type, media_id)


async def play_media_local(station, media_type: str, media_id: str, extra: dict):
    if "://" in media_id:
        payload = await playback.get_url_payload(station, media_type, media_id, extra)

    elif media_type.startswith(("text:", "dialog:")):
        payload = {
            "command": "sendText",
            "text": yandex_dialog(station, media_type, media_id),
        }

    elif media_type == "text":
        if extra and extra.get("volume_level") is not None:
            controls.check_set_alice_volume(station, extra["volume_level"])
        payload = commands.update_form(
            "personal_assistant.scenarios.quasar.iot.repeat_phrase",
            phrase_to_repeat=media_id,
        )

    elif media_type == "command":
        payload = {"command": "sendText", "text": media_id}

    elif media_type == "dialog":
        if extra and extra.get("volume_level") is not None:
            controls.check_set_alice_volume(station, extra["volume_level"])
        payload = commands.update_form(
            "personal_assistant.scenarios.repeat_after_me",
            request=commands.fix_dialog_text(media_id),
        )

    elif media_type == "draw_animation":
        payload = commands.draw_animation_command(media_id)

    elif media_type == "json":
        payload = json.loads(media_id)

    elif media_type == "shopping_list":
        # media_id == "update" — легаси команда для интеграции Shopping List
        coro = (
            shopping_list.shopping_sync(station.hass, station.glagol)
            if media_id == "update"
            else todo_list.shopping_sync(station.hass, station.glagol, media_id)
        )

        await station.hass.async_create_background_task(coro, station.name)
        return

    elif media_type.startswith("question"):
        card = await station.glagol.send({"command": "sendText", "text": media_id})
        request_id = media_type.split(":", 1)[1] if ":" in media_type else None
        await response(station, card, request_id)
        return

    elif media_type == "restart":
        await station.glagol.stop()
        await asyncio.sleep(float(media_id))
        await station.glagol.start_or_restart()
        return

    elif RE_MUSIC_ID.match(media_id):
        payload = {"command": "playMusic", "id": media_id, "type": media_type}

    else:
        payload = None

    if not payload:
        _LOGGER.warning(f"Unsupported local media: {media_id} {media_type}")
        return

    # The station accepts an optional `shuffle` flag inside the
    # `playMusic` payload, which starts the queue shuffled in the same
    # directive. Home Assistant's `play_media` service passes it via
    # the `extra` dict: `extra: {shuffle: true}`.
    if payload.get("command") == "playMusic" and extra:
        if (shuffle := extra.get("shuffle")) is not None:
            payload["shuffle"] = bool(shuffle)

    await station.glagol.send(payload)


async def play_media_cloud(station, media_type: str, media_id: str):
    if media_type.startswith(("text:", "dialog:")):
        media_id = yandex_dialog(station, media_type, media_id)
        await station.quasar.send(station.device, media_id)

    elif media_type == "text":
        media_id = commands.fix_cloud_text(media_id)
        await station.quasar.send(station.device, media_id, is_tts=True)

    elif media_type == "command":
        media_id = commands.fix_cloud_text(media_id)
        await station.quasar.send(station.device, media_id)

    else:
        _LOGGER.warning(f"Unsupported cloud media: {media_type}")
        return


async def response(station, card: dict, request_id: str):
    if not card:
        station.debug(f"Empty response on request: {request_id}")
        return

    station.debug(f"{card['text']} | {request_id}")

    if card["type"] == "simple_text":
        text = card["text"]

    elif card["type"] == "text_with_button":
        text = card["text"]

        for button in card["buttons"]:
            assert button["type"] == "action"
            for directive in button["directives"]:
                if directive["name"] == "open_uri":
                    title = button["title"]
                    uri = directive["payload"]["uri"]
                    text += f"\n[{title}]({uri})"

    else:
        _LOGGER.error(f"Неизвестный тип ответа: {card['type']}")
        return

    station.hass.bus.async_fire(
        f"{DOMAIN}_response",
        {
            "entity_id": station.entity_id,
            "name": station.name,
            "text": text,
            "request_id": request_id,
        },
    )


@callback
def yandex_dialog(station, media_type: str, media_id: str):
    """Passes TTS data to YandexDialogs component and return text command to
    start dialog with data CRC-hash as ID.
    """
    if media_type.startswith("dialog"):
        _, name, tag = media_type.split(":")
        payload = {
            "tts": media_id,
            "session": {"dialog": tag},
            "end_session": False,
        }
    else:
        _, name = media_type.split(":")
        payload = {"tts": media_id}

    crc = str(binascii.crc32(f"{station.entity_id}.{media_id}".encode()))
    try:
        dialog = station.hass.data["yandex_dialogs"]
        dialog.dialogs[crc] = payload
    except:
        _LOGGER.warning("Компонент Яндекс Диалогов не подключен")

    return f"СКАЖИ НАВЫКУ {name} {crc}"
