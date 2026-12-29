from homeassistant.helpers import device_registry as dr
from homeassistant.helpers.device_registry import CONNECTION_NETWORK_MAC
from homeassistant.helpers.entity import DeviceInfo
from homeassistant.util import slugify

from ..api.quasar_info import QUASAR_INFO, is_tv
from ..hass.const import DOMAIN


def init_device_info(station, device: dict):
    extra_info = {}
    if custom := QUASAR_INFO.get(station.device_platform):
        extra_info["manufacturer"] = custom[1]
        extra_info["model"] = custom[2]
    if mac := device.get("mac"):
        extra_info["connections"] = {(CONNECTION_NETWORK_MAC, mac)}

    station._attr_device_info = DeviceInfo(
        identifiers={(DOMAIN, station.unique_id)},
        name=station.device["name"],
        **extra_info,
    )

    # backward compatibility
    station.entity_id = "media_player."
    if station.device_platform in ("yandexmodule", "yandexmodule_2"):
        station.entity_id += "yandex_module"
    elif station.device_platform == "yandex_tv" or is_tv(station.device):
        station.entity_id += "yandex_tv"
    else:
        station.entity_id += "yandex_station"
    station.entity_id += f"_{slugify(station._attr_unique_id)}"


def update_device_info(station, sw_version: str):
    try:
        device_registry = dr.async_get(station.hass)
        device_entry = device_registry.async_get_device_by_identifier(
            (DOMAIN, station._attr_unique_id), station.platform.config_entry.entry_id
        )
        device_registry.async_update_device(device_entry.id, sw_version=sw_version)
    except:  # noqa
        pass
