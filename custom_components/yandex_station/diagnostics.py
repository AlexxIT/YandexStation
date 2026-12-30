"""Privacy-preserving diagnostics from the existing integration cache."""

from typing import Any

from homeassistant.config_entries import ConfigEntry
from homeassistant.core import HomeAssistant
from homeassistant.helpers.device_registry import DeviceEntry

from .api.glagol import TOKENS
from .hass.account import AccountData
from .hass.const import DOMAIN
from .hass.coordinator import YandexCoordinator


def describe_item(item: dict[str, Any]) -> dict[str, Any]:
    parameters = item.get("parameters") or {}
    state = item.get("state") or {}

    return {
        "type": item.get("type"),
        "instance": parameters.get("instance"),
        "retrievable": item.get("retrievable"),
        "reportable": item.get("reportable"),
        "has_state": bool(state),
        "has_value": "value" in state,
        "unit": parameters.get("unit"),
        "random_access": parameters.get("random_access"),
    }


def describe_device(
    coordinator: YandexCoordinator, device: dict[str, Any], included: bool
) -> dict[str, Any]:
    info = device.get("quasar_info") or {}

    return {
        "type": device.get("type"),
        "platform": info.get("platform"),
        "included": included,
        "available": (
            coordinator.last_update_success
            and coordinator.device_available(device["id"])
        ),
        "reported_state": (
            device.get("state")
            if device.get("state") in ("online", "offline", "unknown")
            else None
        ),
        "local_connected": coordinator.get_station_state(device["id"])[0],
        "capabilities": [
            describe_item(item) for item in device.get("capabilities", [])
        ],
        "properties": [describe_item(item) for item in device.get("properties", [])],
    }


def summarize(entry: ConfigEntry[AccountData], included: set[str]) -> dict[str, Any]:
    account = entry.runtime_data
    coordinator = account.coordinator

    return {
        "authorization": "quasar" if coordinator.quasar else "iot",
        "iot_token_available": bool(account.session.iot_token),
        "cloud_update_success": coordinator.last_update_success,
        "cloud_error_type": (
            type(coordinator.last_exception).__name__
            if coordinator.last_exception is not None
            else None
        ),
        "cloud_push_connected": (
            account.cloud.updates.connected if coordinator.quasar else False
        ),
        "device_count": len(coordinator.devices),
        "selected_device_count": len(included),
        "cached_glagol_token_count": len(
            TOKENS.keys()
            & {
                (device.get("quasar_info") or {}).get("device_id")
                for device in coordinator.devices.values()
            }
        ),
    }


async def async_get_config_entry_diagnostics(
    hass: HomeAssistant, config_entry: ConfigEntry[AccountData]
) -> dict[str, Any]:
    account = config_entry.runtime_data
    coordinator = account.coordinator
    included = {device["id"] for device in account.get_devices(config_entry.options)}

    return {
        **summarize(config_entry, included),
        "devices": [
            describe_device(coordinator, device, device["id"] in included)
            for device in coordinator.devices.values()
        ],
    }


async def async_get_device_diagnostics(
    hass: HomeAssistant, config_entry: ConfigEntry[AccountData], device: DeviceEntry
) -> dict[str, Any]:
    account = config_entry.runtime_data
    coordinator = account.coordinator
    included = {item["id"] for item in account.get_devices(config_entry.options)}
    devices = []

    for item in coordinator.devices.values():
        quasar = item.get("quasar_info") or {}

        if (DOMAIN, item["id"]) in device.identifiers or (
            DOMAIN,
            quasar.get("device_id"),
        ) in device.identifiers:
            devices.append(describe_device(coordinator, item, item["id"] in included))

    return {**summarize(config_entry, included), "devices": devices}
