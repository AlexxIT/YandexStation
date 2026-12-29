import binascii
import logging

from homeassistant.core import callback

from ..core.const import DOMAIN

# Keep existing logger configuration.
_LOGGER = logging.getLogger("custom_components.yandex_station.core.yandex_station")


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
