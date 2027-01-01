"""Shared device data and actions for both cloud APIs."""

from math import isfinite
from typing import Any

from .quasar_info import MODELS, NON_STATION_PLATFORMS, is_station

ON_OFF = "devices.capabilities.on_off"
RANGE = "devices.capabilities.range"
MODE = "devices.capabilities.mode"
TOGGLE = "devices.capabilities.toggle"
COLOR_SETTING = "devices.capabilities.color_setting"
FLOAT = "devices.properties.float"
EVENT = "devices.properties.event"
LOCK = "devices.capabilities.lock"
IDENTIFY = "devices.capabilities.identify"
KETTLE = "devices.types.cooking.kettle"

HVAC_MODE_VALUES = {"auto", "cool", "dry", "fan_only", "heat"}

TEMPERATURE_OFFSETS = {
    "unit.temperature.celsius": 0,
    "unit.temperature.kelvin": 273.15,
}

RANGE_INSTANCES = {
    "brightness",
    "camera_pan",
    "camera_tilt",
    "channel",
    "door_lock_auto_relock",
    "door_lock_doorbell_ringtone",
    "humidity",
    "open",
    "temperature",
    "volume",
}

SWITCH_TYPES = {
    "devices.types.switch",
    "devices.types.switch.relay",
    "devices.types.socket",
    "devices.types.cooking.multicooker",
    "devices.types.washing_machine",
    "devices.types.other",
    "devices.types.pet_drinking_fountain",
    "unknown",
}

FAN_DEVICE_TYPES = {
    "devices.types.ventilation",
    "devices.types.ventilation.fan",
    "devices.types.purifier",
}


def get_capability(
    device: dict[str, Any], capability_type: str, instance: str | None = None
) -> dict[str, Any] | None:
    for capability in device.get("capabilities", []):
        if capability.get("type") != capability_type:
            continue

        if instance is not None and instance not in (
            (capability.get("parameters") or {}).get("instance"),
            (capability.get("state") or {}).get("instance"),
        ):
            continue

        return capability

    return None


def is_media_device(device: dict[str, Any]) -> bool:
    quasar = device.get("quasar_info") or {}

    if quasar.get("platform") in NON_STATION_PLATFORMS:
        return False

    if is_station(device):
        return True

    device_type = device.get("type") or ""

    return device_type in (
        "devices.types.media_device",
        "devices.types.smart_speaker",
    ) or device_type.startswith(
        ("devices.types.media_device.", "devices.types.smart_speaker.")
    )


def get_light_power(device: dict[str, Any]) -> tuple[str, str] | None:
    device_type = device.get("type") or ""
    brightness = get_capability(device, RANGE, "brightness")
    color = get_capability(device, COLOR_SETTING)

    if is_station(device):
        if get_capability(device, "devices.capabilities.color_animation") is not None:
            color = None

        if get_capability(device, TOGGLE, "backlight") is not None and (
            brightness is not None or color is not None
        ):
            return TOGGLE, "backlight"

        return None

    if device.get("quasar_info") or get_capability(device, ON_OFF) is None:
        return None

    if device_type == "devices.types.light" or device_type.startswith(
        "devices.types.light."
    ):
        return ON_OFF, "on"

    if device_type in (
        "devices.types.switch",
        "devices.types.switch.relay",
    ) and (brightness is not None or color is not None):
        return ON_OFF, "on"

    return None


def is_stateless_switch(device: dict[str, Any]) -> bool:
    capability = get_capability(device, ON_OFF) or {}
    parameters = capability.get("parameters") or {}

    return (
        capability.get("retrievable") is False
        and not capability.get("reportable")
        and not parameters.get("split")
    )


def get_modes(device: dict[str, Any], instance: str) -> list[str]:
    capability = get_capability(device, MODE, instance) or {}
    parameters = capability.get("parameters") or {}

    return list(dict.fromkeys(mode["value"] for mode in parameters.get("modes") or []))


def get_hvac_mode_instance(device: dict[str, Any]) -> str:
    if get_modes(device, "thermostat"):
        return "thermostat"

    modes = get_modes(device, "program")

    if modes and HVAC_MODE_VALUES.issuperset(modes):
        return "program"

    return "thermostat"


def get_kettle_temperature(
    device: dict[str, Any],
) -> tuple[float, float, float, float] | None:
    capability = get_capability(device, RANGE, "temperature") or {}
    parameters = capability.get("parameters") or {}
    limits = parameters.get("range") or {}
    offset = TEMPERATURE_OFFSETS.get(parameters.get("unit"))
    minimum = limits.get("min")
    maximum = limits.get("max")
    step = limits.get("precision") or 1

    if (
        parameters.get("random_access", True)
        and offset is not None
        and all(
            type(value) in (int, float) and isfinite(value)
            for value in (minimum, maximum, step)
        )
        and minimum < maximum
        and step > 0
    ):
        return minimum - offset, maximum - offset, offset, step

    return None


def is_climate_device(device: dict[str, Any]) -> bool:
    return (
        device.get("type")
        in (
            "devices.types.thermostat",
            "devices.types.thermostat.ac",
            "devices.types.thermostat.heater",
        )
        and get_capability(device, ON_OFF) is not None
    )


def is_humidifier_device(device: dict[str, Any]) -> bool:
    return (
        device.get("type") == "devices.types.humidifier"
        and get_capability(device, ON_OFF) is not None
    )


def is_water_heater_device(device: dict[str, Any]) -> bool:
    return device.get("type") == KETTLE and (
        get_capability(device, ON_OFF) is not None
        or bool(get_modes(device, "tea_mode"))
        or get_kettle_temperature(device) is not None
    )


def get_speed_instance(device: dict[str, Any]) -> str:
    return "fan_speed" if get_modes(device, "fan_speed") else "work_speed"


def make_action(
    capability_type: str, instance: str | None, value: Any
) -> dict[str, Any]:
    return {"type": capability_type, "state": {"instance": instance, "value": value}}


def get_property_instance(prop: dict[str, Any]) -> str | None:
    return (prop.get("parameters") or {}).get("instance") or (
        prop.get("state") or {}
    ).get("instance")


def get_property(
    device: dict[str, Any], property_type: str, instance: str
) -> dict[str, Any] | None:
    for prop in device.get("properties", []):
        if (
            prop.get("type") == property_type
            and get_property_instance(prop) == instance
        ):
            return prop

    return None


def get_device_metadata(device: dict[str, Any]) -> dict[str, str]:
    # `.device_info` for IoT API, `.parameters.device_info` for Quasar API
    info = (
        device.get("device_info")
        or (device.get("parameters") or {}).get("device_info")
        or {}
    )

    metadata = {
        key: value
        for key in ("manufacturer", "model", "sw_version")
        if (value := info.get(key)) and isinstance(value, str)
    }

    platform = (device.get("quasar_info") or {}).get("platform")
    if platform in MODELS:
        manufacturer, model = MODELS[platform]
        cloud_model = metadata.get("model")

        metadata["manufacturer"] = manufacturer
        metadata["model"] = f"{model} {cloud_model}" if cloud_model else model

    return metadata


def item_identity(item: dict[str, Any]) -> tuple[str, str | None]:
    type_ = item["type"]

    if type_ in (ON_OFF, COLOR_SETTING, LOCK):
        return type_, None

    instance = (item.get("parameters") or {}).get("instance")

    if instance is None:
        instance = (item.get("state") or {}).get("instance")

    return type_, instance


def merge_device(device: dict[str, Any], data: dict[str, Any]) -> None:
    """Merge a partial update without losing discovery metadata."""
    if "status_info" in data:
        device["status_info"] = {
            **(device.get("status_info") or {}),
            **(data["status_info"] or {}),
        }

    if "state" in data:
        device["state"] = data["state"]

    for key in ("capabilities", "properties"):
        if key not in data:
            continue

        items = {item_identity(item): item for item in device.get(key, [])}

        for item in data[key]:
            identity = item_identity(item)
            previous = items.pop(identity, None)

            if previous is None:
                matches = [
                    (key_, value)
                    for key_, value in items.items()
                    if key_[0] == identity[0]
                    and (key_[1] is None or identity[1] is None)
                ]

                if len(matches) == 1:
                    previous_key, previous = matches[0]
                    items.pop(previous_key)
                elif len(matches) > 1:
                    continue

            if previous is None:
                device.setdefault(key, []).append(item)
                items[identity] = item
            else:
                # Partial updates must not discard discovery metadata.
                if isinstance(item.get("parameters"), dict):
                    item = {
                        **item,
                        "parameters": {
                            **(previous.get("parameters") or {}),
                            **item["parameters"],
                        },
                    }

                previous.update(item)
                items[item_identity(previous)] = previous
