"""Build station command payloads."""

import base64
import json

from ..api import protobuf


def update_form(name, **slots):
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
                        for k, v in slots.items()
                    ],
                    "resubmit": True,
                },
            },
        },
    }


def external_command(name, payload):
    data = protobuf.dumps({1: name, 2: json.dumps(payload)})
    return {"command": "externalCommandBypass", "data": base64.b64encode(data).decode()}


def audio_play_command(url, hls, metadata):
    payload = {
        "stream": {
            "url": url,
            "format": "HLS" if hls else "MP3",
            "type": "FmRadio" if hls else "Track",
        },
        "metadata": {},
    }

    if stream_id := metadata.get("id"):
        payload["stream"]["id"] = stream_id

    for key, target in (
        ("title", "title"),
        ("artist", "subtitle"),
        ("imageUrl", "art_image_url"),
    ):
        if value := metadata.get(key):
            payload["metadata"][target] = value

    return external_command("audio_play", payload)
