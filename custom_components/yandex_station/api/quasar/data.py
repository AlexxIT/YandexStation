"""Normalize Quasar responses for the shared entity model."""

from colorsys import rgb_to_hsv
from datetime import datetime
from typing import Any

from ..device import COLOR_SETTING

QUASAR = "devices.capabilities.quasar"
SERVER_ACTION = QUASAR + ".server_action"


def normalize_color(item: dict[str, Any]) -> dict[str, Any]:
    parameters = item.get("parameters")
    state = item.get("state")

    if parameters is not None:
        parameters = dict(parameters)
        parameters.pop("instance", None)

        if parameters.get("color_model") in ("rgb", "hsv") or any(
            isinstance(color.get("value"), dict)
            for color in parameters.get("palette") or []
        ):
            parameters["color_model"] = "hsv"

        item["parameters"] = parameters

    if isinstance(state, dict):
        value = state.get("value")

        if state.get("instance") == "color" and isinstance(value, dict):
            value = value.get("value")

            if isinstance(value, dict) and {"h", "s", "v"} <= value.keys():
                item["state"] = {**state, "instance": "hsv", "value": value}
            elif type(value) is int:
                item["state"] = {**state, "instance": "temperature_k", "value": value}
            else:
                item["state"] = None

        elif state.get("instance") == "scene" and isinstance(value, dict):
            item["state"] = {**state, "instance": "scene", "value": value.get("id")}

        elif state.get("instance") == "rgb" and type(value) is int:
            h, s, v = rgb_to_hsv(
                (value >> 16 & 255) / 255, (value >> 8 & 255) / 255, (value & 255) / 255
            )
            item["state"] = {
                **state,
                "instance": "hsv",
                "value": {"h": h * 360, "s": s * 100, "v": v * 100},
            }

    return item


def normalize_item(item: dict[str, Any]) -> dict[str, Any]:
    result = dict(item)

    for key in ("last_updated", "state_changed_at", "last_activated"):
        value = result.get(key)

        if isinstance(value, str):
            try:
                result[key] = datetime.fromisoformat(
                    value.replace("Z", "+00:00")
                ).timestamp()
            except ValueError:
                result[key] = None

    if result.get("type") == COLOR_SETTING:
        return normalize_color(result)

    return result


def normalize_device(device: dict[str, Any]) -> dict[str, Any]:
    """Adapt Quasar data to the public IoT entity schema."""
    result = dict(device)

    if "state" not in result and isinstance(status := result.get("status_info"), dict):
        if "status" in status:
            result["state"] = status["status"]

    if "properties" in device:
        result["properties"] = [normalize_item(item) for item in device["properties"]]

    if "capabilities" not in device:
        return result

    result["capabilities"] = [normalize_item(item) for item in device["capabilities"]]

    return result


def normalize_user_info(
    data: dict[str, Any], scenarios: list[dict[str, Any]]
) -> dict[str, Any]:
    devices = {}
    rooms = []
    households = []

    for household in data["households"]:
        household_id = household["id"]
        households.append({"id": household_id, "name": household["name"]})
        device_rooms = {}

        for room in household["rooms"]:
            rooms.append(
                {"id": room["id"], "name": room["name"], "household_id": household_id}
            )
            for item in room.get("items", []):
                device_rooms[item["id"]] = room["id"]

        for item in household["all"]:
            if item.get("item_type") != "device":
                continue

            device = normalize_device(
                {
                    **item,
                    "household_id": household_id,
                    "room": device_rooms.get(item["id"]),
                }
            )
            devices[device["id"]] = device

    return {
        "status": "ok",
        "households": households,
        "rooms": rooms,
        "devices": list(devices.values()),
        "scenarios": scenarios,
    }


def normalize_flat_devices(
    data: dict[str, Any], previous: dict[str, Any]
) -> list[dict[str, Any]] | None:
    if not isinstance(data.get("devices"), list):
        raise ValueError("Quasar response has no device list")

    old_devices = {device["id"]: device for device in previous["devices"]}
    rooms = {room["id"]: room["name"] for room in previous["rooms"]}
    devices = []

    for item in data["devices"]:
        old = old_devices.get(item["id"])

        # Fetch the full topology if cached device placement may be outdated.
        if old is None or item.get("room_name") != rooms.get(old.get("room")):
            return None

        devices.append(
            normalize_device(
                {**item, "household_id": old["household_id"], "room": old["room"]}
            )
        )

    return devices
