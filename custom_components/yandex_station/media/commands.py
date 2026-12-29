import base64
import json
import re

from ..core import protobuf
from . import stream


def fix_dialog_text(text: str) -> str:
    # known problem words: запа, таблетк, трусы
    return re.sub("[а-яё]+", lambda m: m.group(0).upper(), text)


def update_form(name: str, **kwargs):
    return {
        "command": "serverAction",
        "serverActionEventPayload": {
            "type": "server_action",
            "name": "update_form",
            "payload": {
                "form_update": {
                    "name": name,
                    "slots": [
                        {"type": "string", "name": k, "value": v}
                        for k, v in kwargs.items()
                    ],
                },
                "resubmit": True,
            },
        },
    }


def play_video_by_descriptor(provider: str, item_id: str):
    return {
        "command": "serverAction",
        "serverActionEventPayload": {
            "type": "server_action",
            "name": "bass_action",
            "payload": {
                "data": {
                    "video_descriptor": {
                        "provider_item_id": item_id,
                        "provider_name": provider,
                    }
                },
                "name": "quasar.play_video_by_descriptor",
            },
        },
    }


def audio_play_command(url: str, ext: str, metadata: dict = None) -> dict:
    """Play any URL via the `audio_play` directive - the same one Yandex cloud
    uses for music. Station firmware since ~July 2026 ignores the payload of the
    legacy `radio_play` directive and falls back to a random Yandex radio.

    Station detects the codec from the content, so `format` only has to be a
    valid enum value: HLS for playlists and MP3 for everything else (verified
    with real aac/flac/wav files). An unknown value makes the station drop the
    directive without a single request to the URL.
    """
    hls = ext == "m3u8"
    # `Track` gives a progress bar and artist, `FmRadio` - a radio UI
    payload = {
        "stream": {
            "url": url,
            "format": "HLS" if hls else "MP3",
            "type": "FmRadio" if hls else "Track",
            # "offset_ms": 0,
            # "duration_ms": 2147483647,
        },
        "metadata": {},
        # "set_pause": False,
    }
    if metadata:
        if stream_id := metadata.get("id"):
            payload["stream"]["id"] = stream_id
        if title := metadata.get("title"):
            payload["metadata"]["title"] = title
        if subtitle := metadata.get("artist"):
            payload["metadata"]["subtitle"] = subtitle
        if image := metadata.get("imageUrl"):
            payload["metadata"]["art_image_url"] = image

    return external_command("audio_play", payload)


def get_stream_url(
    media_id: str, ext: str | None, metadata: dict = None
) -> dict | None:
    if ext in ("aac", "flac", "m3u8", "mp3", "mp4", "wav"):
        # station can't handle links without extension
        stream_url = stream.get_url(media_id, ext)
        return audio_play_command(stream_url, ext, metadata)

    if ext == "gif":
        # maximum link size ~250 symbols
        if media_id[0] == "/":
            media_id = stream.get_url(media_id, ext)
        payload = {"animation_sequence": [{"frontal_led_image": media_id}]}
        return external_command("draw_led_screen", payload)

    return None


def external_command(name: str, payload: dict | str = None) -> dict:
    data = {1: name}
    if payload:
        data[2] = json.dumps(payload) if isinstance(payload, dict) else payload
    return {
        "command": "externalCommandBypass",
        "data": base64.b64encode(protobuf.dumps(data)).decode(),
    }


def draw_animation_command(data: str) -> dict:
    payload = {
        "animation_stop_policy": "PlayOnce",
        "animations": [
            {"base64_encoded_value": base64.b64encode(bytes.fromhex(data)).decode()}
        ],
    }
    return external_command("draw_scled_animations", payload)


def get_radio_info(data: dict) -> dict:
    state = protobuf.loads(data["extra"]["appState"])
    metaw = json.loads(state[6][3][7])
    item = protobuf.loads(metaw["scenario_meta"]["queue_item"])
    return {"url": item[7][1].decode(), "codec": "m3u8"}


def fix_cloud_text(text: str) -> str:
    # на июнь 2023 единственное ограничение - 100 символов
    text = re.sub(r"  +", " ", text)
    return text.strip()[:100]
