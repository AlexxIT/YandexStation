"""Build station command payloads."""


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
