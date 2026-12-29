import asyncio
import logging

# Keep existing logger configuration.
_LOGGER = logging.getLogger("custom_components.yandex_station.core.yandex_quasar")


IOT_TYPES = {
    "on": "devices.capabilities.on_off",
    "lock": "devices.capabilities.lock",
    "temperature": "devices.capabilities.range",
    "fan_speed": "devices.capabilities.mode",
    "thermostat": "devices.capabilities.mode",
    "program": "devices.capabilities.mode",
    "heat": "devices.capabilities.mode",
    "volume": "devices.capabilities.range",
    "pause": "devices.capabilities.toggle",
    "mute": "devices.capabilities.toggle",
    "channel": "devices.capabilities.range",
    "input_source": "devices.capabilities.mode",
    "brightness": "devices.capabilities.range",
    "color": "devices.capabilities.color_setting",
    "work_speed": "devices.capabilities.mode",
    "humidity": "devices.capabilities.range",
    "ionization": "devices.capabilities.toggle",
    "backlight": "devices.capabilities.toggle",
    # fan
    "oscillation": "devices.capabilities.toggle",
    "controls_locked": "devices.capabilities.toggle",
    # climate
    "swing": "devices.capabilities.mode",
    # kettle:
    "keep_warm": "devices.capabilities.toggle",
    "tea_mode": "devices.capabilities.mode",
    # cover
    "open": "devices.capabilities.range",
    # camera
    "camera_pan": "devices.capabilities.range",
    "camera_tilt": "devices.capabilities.range",
    "get_stream": "devices.capabilities.video_stream",
    # devices.types.remote_car.seat
    "heating_mode": "devices.capabilities.range",
    # devices.types.smart_speaker.yandex.station.orion
    "led_array": "devices.capabilities.led_mask",
    "color_animation": "devices.capabilities.color_animation",
    # don't work
    "hsv": "devices.capabilities.color_setting",
    "rgb": "devices.capabilities.color_setting",
    "scene": "devices.capabilities.color_setting",
    "temperature_k": "devices.capabilities.color_setting",
}


def parse_device(data: dict) -> dict:
    return {
        "id": data["id"],
        "capabilities": [
            {"type": i["type"], "state": i["state"]} for i in data["capabilities"]
        ],
        "directives": data["directives"],
    }


async def load_speaker_config(session, device: dict):
    """Загружаем device_id и platform для колонок. Они не приходят с полным
    списком устройств.
    """
    r = await session.get(
        f"https://iot.quasar.yandex.ru/m/user/devices/{device['id']}/configuration"
    )
    resp = await r.json()
    assert resp["status"] == "ok", resp
    # device_id and platform
    device.update(resp["quasar_info"])


async def load_local_speakers(session):
    """Загружает список локальных колонок. Не используется."""
    try:
        r = await session.get("https://quasar.yandex.net/glagol/device_list")
        resp = await r.json()
        return [
            {"device_id": d["id"], "name": d["name"], "platform": d["platform"]}
            for d in resp["devices"]
        ]

    except Exception:
        _LOGGER.exception("Load local speakers")
        return None


async def get_device_config(session, device: dict) -> (dict, str):
    did = device["id"]
    r = await session.get(
        f"https://iot.quasar.yandex.ru/m/v2/user/devices/{did}/configuration"
    )
    resp = await r.json()
    assert resp["status"] == "ok", resp
    return resp["quasar_config"], resp["quasar_config_version"]


async def set_device_config(session, device: dict, config: dict, version: str):
    _LOGGER.debug(f"Меняем конфиг станции: {config}")

    did = device["id"]
    r = await session.post(
        f"https://iot.quasar.yandex.ru/m/v3/user/devices/{did}/configuration/quasar",
        json={"config": config, "version": version},
    )
    resp = await r.json()
    assert resp["status"] == "ok", resp


async def get_device(session, device: dict):
    r = await session.get(
        f"https://iot.quasar.yandex.ru/m/user/{device['item_type']}s/{device['id']}"
    )
    resp = await r.json()
    assert resp["status"] == "ok", resp
    return resp


async def device_action(quasar, device: dict, instance: str, value, relative=False):
    action = {
        "state": {"instance": instance, "value": value},
        "type": IOT_TYPES.get(instance, "devices.capabilities.custom.button"),
    }

    if relative:
        action["state"]["relative"] = True

    await quasar._device_actions(device, [action])

    await asyncio.sleep(1)
    await quasar._refresh_device(device)


async def get_device_action(quasar, device: dict, instance: str, value) -> list[dict]:
    _LOGGER.debug(f"Device action: {instance}={value}")

    action = {
        "state": {"instance": instance, "value": value},
        "type": IOT_TYPES[instance],
    }

    resp = await quasar._device_actions(device, [action])

    return resp["devices"]


async def device_actions(quasar, /, device: dict, **kwargs):
    _LOGGER.debug(f"Device action: {kwargs}")

    actions = []
    for k, v in kwargs.items():
        type_ = (
            "devices.capabilities.custom.button" if k.isdecimal() else IOT_TYPES[k]
        )
        state = (
            {"instance": k, "value": v, "relative": True}
            if k in ("volume", "channel")
            else {"instance": k, "value": v}
        )
        actions.append({"type": type_, "state": state})

    await quasar._device_actions(device, actions)
    await quasar._refresh_device(device)


async def _device_actions(session, device: dict, actions: list[dict]) -> dict:
    url = f"https://iot.quasar.yandex.ru/m/user/{device['item_type']}s/{device['id']}/actions"
    r = await session.post(url, json={"actions": actions})
    resp = await r.json()
    assert resp["status"] == "ok", resp
    return resp


async def device_color(quasar, /, device: dict, **kwargs):
    _LOGGER.debug(f"Device color: {kwargs}")

    r = await quasar.session.post(
        f"https://iot.quasar.yandex.ru/m/v3/user/custom/group/color/apply",
        json={"device_ids": [device["id"]], **kwargs},
    )
    resp = await r.json()
    assert resp["status"] == "ok", resp

    await quasar._refresh_device(device)


async def _refresh_device(quasar, device: dict):
    device = await quasar.get_device(device)
    quasar.dispatch_update(device["id"], device)


async def update_online_stats(quasar):
    if not quasar.online_updated.is_set():
        await quasar.online_updated.wait()
        return

    quasar.online_updated.clear()

    # _LOGGER.debug(f"Update speakers online status")

    try:
        r = await quasar.session.get("https://quasar.yandex.ru/devices_online_stats")
        resp = await r.json()
        assert resp["status"] == "ok", resp
    except Exception:
        return
    finally:
        quasar.online_updated.set()

    for speaker in resp["items"]:
        for device in quasar.devices:
            if (
                "quasar_info" not in device
                or device["quasar_info"]["device_id"] != speaker["id"]
            ):
                continue
            device["online"] = speaker["online"]
            break
