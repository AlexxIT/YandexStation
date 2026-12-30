"""Yandex.Station integration."""

from dataclasses import dataclass

from homeassistant.const import Platform
from homeassistant.exceptions import ConfigEntryAuthFailed, ConfigEntryNotReady
from homeassistant.helpers import device_registry as dr
from homeassistant.helpers.aiohttp_client import async_get_clientsession

from .api.iot import YandexIoT
from .api.session import InvalidAuth, YandexSession
from .hass.discovery import StationDiscovery

DOMAIN = "yandex_station"
PLATFORMS = [Platform.MEDIA_PLAYER]


@dataclass
class AccountData:
    session: YandexSession
    iot: YandexIoT
    user_info: dict

    def get_devices(self, options):
        households = set(options.get("households", []))
        excluded = set(options.get("exclude_devices", []))

        for device in self.user_info.get("devices", []):
            if households and device.get("household_id") not in households:
                continue

            if device["id"] in excluded:
                continue

            yield device


async def async_setup(hass, config):
    discovery = StationDiscovery(hass)
    await discovery.async_start()
    hass.data[DOMAIN] = discovery
    return True


async def async_setup_entry(hass, entry):
    def save_token(token):
        hass.config_entries.async_update_entry(
            entry, data={**entry.data, "iot_token": token}
        )

    session = YandexSession(
        async_get_clientsession(hass),
        x_token=entry.data.get("x_token"),
        iot_token=entry.data.get("iot_token"),
        save_token=save_token,
    )

    iot = YandexIoT(session)

    try:
        user_info = await iot.get_user_info()

        if not isinstance(user_info.get("devices"), list):
            raise ValueError("IoT response has no device list")
    except InvalidAuth as exc:
        raise ConfigEntryAuthFailed("IoT authorization failed") from exc
    except Exception as exc:
        raise ConfigEntryNotReady("Cannot discover cloud devices") from exc

    entry.runtime_data = AccountData(session, iot, user_info)

    async_remove_stale_devices(hass, entry)

    await hass.config_entries.async_forward_entry_setups(entry, PLATFORMS)
    return True


def async_remove_stale_devices(hass, entry):
    identifiers = set()

    for device in entry.runtime_data.get_devices(entry.options):
        identifiers.add((DOMAIN, device["id"]))

        if device_id := (device.get("quasar_info") or {}).get("device_id"):
            identifiers.add((DOMAIN, device_id))

    registry = dr.async_get(hass)

    for device in dr.async_entries_for_config_entry(registry, entry.entry_id):
        if device.identifiers.isdisjoint(identifiers):
            registry.async_remove_device(device.id)


async def async_unload_entry(hass, entry):
    return await hass.config_entries.async_unload_platforms(entry, PLATFORMS)
