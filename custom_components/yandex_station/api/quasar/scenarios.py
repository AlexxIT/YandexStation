import logging

# Keep existing logger configuration.
_LOGGER = logging.getLogger("custom_components.yandex_station.core.yandex_quasar")


MASK_EN = "0123456789abcdef-"
MASK_RU = "оеаинтсрвлкмдпуяы"


def encode(uid: str) -> str:
    """Кодируем UID в рус. буквы. Яндекс привередливый."""
    return "".join([MASK_RU[MASK_EN.index(s)] for s in uid])


def parse_scenario(data: dict) -> dict:
    result = {
        k: v
        for k, v in data.items()
        if k in ("name", "icon", "steps", "effective_time", "settings")
    }
    result["triggers"] = [parse_trigger(i) for i in data["triggers"]]
    return result


def parse_trigger(data: dict) -> dict:
    result = {k: v for k, v in data.items() if k == "filters"}

    value = data["trigger"]["value"]
    if isinstance(value, dict):
        value = {
            k: v
            for k, v in value.items()
            if k in ("instance", "property_type", "condition")
        }
        value["device_id"] = data["trigger"]["value"]["device"]["id"]

    result["trigger"] = {"type": data["trigger"]["type"], "value": value}
    return result


def _scenario_speaker(
    name: str, trigger: str, device_id: str, capability: dict
) -> dict:
    return {
        "name": name,
        "icon": "home",
        "triggers": [
            {
                "trigger": {"type": "scenario.trigger.voice", "value": trigger},
            }
        ],
        "steps": [
            {
                "type": "scenarios.steps.actions.v2",
                "parameters": {
                    "items": [
                        {
                            "id": device_id,
                            "type": "step.action.item.device",
                            "value": {
                                "id": device_id,
                                "item_type": "device",
                                "capabilities": [capability],
                            },
                        }
                    ]
                },
            }
        ],
    }


def scenario_speaker_tts(name: str, trigger: str, device_id: str, text: str) -> dict:
    return _scenario_speaker(
        name,
        trigger,
        device_id,
        {
            "type": "devices.capabilities.quasar",
            "state": {"instance": "tts", "value": {"text": text}},
        },
    )


def scenario_speaker_action(
    name: str, trigger: str, device_id: str, action: str
) -> dict:
    return _scenario_speaker(
        name,
        trigger,
        device_id,
        {
            "type": "devices.capabilities.quasar.server_action",
            "state": {"instance": "text_action", "value": action},
        },
    )


async def load_speakers(quasar):
    hashes = {}
    for scenario in quasar.scenarios:
        try:
            hash = scenario["triggers"][0]["value"]
            hashes[hash] = scenario["id"]
        except Exception:
            pass

    for speaker in quasar.speakers:
        device_id: str = speaker["id"]
        hash = encode(device_id)
        speaker["scenario_id"] = (
            hashes[hash]
            if hash in hashes
            else await quasar.add_scenario(device_id, hash)
        )


async def load_scenarios(quasar):
    """Получает список сценариев, которые мы ранее создали."""
    r = await quasar.session.get(f"https://iot.quasar.yandex.ru/m/user/scenarios")
    resp = await r.json()
    assert resp["status"] == "ok", resp

    quasar.scenarios = resp["scenarios"]


async def update_scenario(quasar, name: str):
    # check if we known scenario name
    sid = next((i["id"] for i in quasar.scenarios if i["name"] == name), None)

    if sid is None:
        # reload scenarios list
        await quasar.load_scenarios()
        sid = next(i["id"] for i in quasar.scenarios if i["name"] == name)

    # load scenario info
    r = await quasar.session.get(
        f"https://iot.quasar.yandex.ru/m/v4/user/scenarios/{sid}/edit"
    )
    resp = await r.json()
    assert resp["status"] == "ok"

    # convert to scenario patch
    payload = parse_scenario(resp["scenario"])
    r = await quasar.session.put(
        f"https://iot.quasar.yandex.ru/m/v3/user/scenarios/{sid}", json=payload
    )
    resp = await r.json()
    assert resp["status"] == "ok", resp


async def add_scenario(session, device_id: str, hash: str) -> str:
    """Добавляет сценарий-пустышку."""
    payload = scenario_speaker_tts("ХА " + device_id, hash, device_id, "пустышка")
    r = await session.post(
        f"https://iot.quasar.yandex.ru/m/v4/user/scenarios", json=payload
    )
    resp = await r.json()
    assert resp["status"] == "ok", resp
    return resp["scenario_id"]


async def send(session, device: dict, text: str, is_tts: bool = False):
    """Запускает сценарий на выполнение команды или TTS."""
    # skip send for yandex modules
    if "scenario_id" not in device:
        return
    _LOGGER.debug(f"{device['name']} => cloud | {text}")

    device_id = device["id"]
    name = "ХА " + device_id
    trigger = encode(device_id)
    payload = (
        scenario_speaker_tts(name, trigger, device_id, text)
        if is_tts
        else scenario_speaker_action(name, trigger, device_id, text)
    )

    sid = device["scenario_id"]

    r = await session.put(
        f"https://iot.quasar.yandex.ru/m/v4/user/scenarios/{sid}", json=payload
    )
    resp = await r.json()
    assert resp["status"] == "ok", resp

    r = await session.post(
        f"https://iot.quasar.yandex.ru/m/user/scenarios/{sid}/actions"
    )
    resp = await r.json()
    assert resp["status"] == "ok", resp
