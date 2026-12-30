"""Yandex.Station integration."""

from dataclasses import dataclass

from aiohttp import CookieJar
from homeassistant.const import Platform
from homeassistant.helpers import device_registry as dr
from homeassistant.helpers.aiohttp_client import async_create_clientsession

from .api.iot import YandexIoT
from .api.quasar import YandexQuasar
from .api.session import YandexSession
from .hass.coordinator import YandexCoordinator
from .hass.discovery import StationDiscovery

DOMAIN = "yandex_station"
PLATFORMS = [
    Platform.MEDIA_PLAYER,
    Platform.SWITCH,
    Platform.LIGHT,
    Platform.SENSOR,
    Platform.BINARY_SENSOR,
    Platform.CLIMATE,
    Platform.FAN,
    Platform.HUMIDIFIER,
    Platform.COVER,
    Platform.VACUUM,
    Platform.VALVE,
    Platform.SELECT,
    Platform.NUMBER,
    Platform.BUTTON,
    Platform.EVENT,
]


@dataclass
class AccountData:
    session: YandexSession
    cloud: YandexIoT | YandexQuasar
    coordinator: YandexCoordinator

    @property
    def user_info(self):
        return self.coordinator.data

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
        async_create_clientsession(hass, cookie_jar=CookieJar(quote_cookie=False)),
        x_token=entry.data.get("x_token"),
        iot_token=entry.data.get("iot_token"),
        save_token=save_token,
    )

    cloud = YandexQuasar(session) if session.x_token else YandexIoT(session)
    coordinator = YandexCoordinator(hass, entry, cloud)

    await coordinator.async_config_entry_first_refresh()

    entry.runtime_data = AccountData(session, cloud, coordinator)
    async_remove_stale_devices(hass, entry)

    await hass.config_entries.async_forward_entry_setups(entry, PLATFORMS)

    coordinator.start_updates()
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
    if not await hass.config_entries.async_unload_platforms(entry, PLATFORMS):
        return False

    await entry.runtime_data.coordinator.stop_updates()
    return True
