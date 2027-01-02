"""Yandex.Station integration."""

from typing import Any

from aiohttp import ClientError, CookieJar
from homeassistant.config_entries import ConfigEntry
from homeassistant.const import Platform
from homeassistant.core import HomeAssistant
from homeassistant.exceptions import ConfigEntryAuthFailed, ConfigEntryNotReady
from homeassistant.helpers import device_registry as dr
from homeassistant.helpers.aiohttp_client import async_create_clientsession

from .api.iot import YandexIoT
from .api.quasar import YandexQuasar
from .api.session import InvalidAuth, YandexSession
from .hass.account import AccountData, get_account_device_info
from .hass.const import DOMAIN
from .hass.coordinator import YandexCoordinator
from .hass.discovery import StationDiscovery
from .hass.services import async_setup_services

PLATFORMS = [
    Platform.ASSIST_SATELLITE,
    Platform.BINARY_SENSOR,
    Platform.BUTTON,
    Platform.CALENDAR,
    Platform.CAMERA,
    Platform.CLIMATE,
    Platform.CONVERSATION,
    Platform.COVER,
    Platform.EVENT,
    Platform.FAN,
    Platform.HUMIDIFIER,
    Platform.LIGHT,
    Platform.LOCK,
    Platform.MEDIA_PLAYER,
    Platform.NUMBER,
    Platform.SELECT,
    Platform.SENSOR,
    Platform.SWITCH,
    Platform.TODO,
    Platform.VACUUM,
    Platform.VALVE,
    Platform.WATER_HEATER,
]


async def async_setup(hass: HomeAssistant, config: dict[str, Any]) -> bool:
    discovery = StationDiscovery(hass)
    await discovery.async_start()
    hass.data[DOMAIN] = discovery

    async_setup_services(hass)

    return True


async def async_setup_entry(
    hass: HomeAssistant, entry: ConfigEntry[AccountData]
) -> bool:
    session = YandexSession(
        async_create_clientsession(hass, cookie_jar=CookieJar(quote_cookie=False)),
        x_token=entry.data.get("x_token"),
        iot_token=entry.data.get("iot_token"),
    )

    if not session.iot_token:
        try:
            session.iot_token = await session.get_iot_token()
        except InvalidAuth as exc:
            raise ConfigEntryAuthFailed("Yandex authorization failed") from exc
        except (ClientError, TimeoutError, ValueError, KeyError) as exc:
            raise ConfigEntryNotReady("Cannot obtain IoT token") from exc

        hass.config_entries.async_update_entry(
            entry, data={**entry.data, "iot_token": session.iot_token}
        )

    if session.iot_token == "demo":
        from .api.demo import YandexDemo

        cloud = await hass.async_add_executor_job(YandexDemo, session)
    elif session.x_token:
        cloud = YandexQuasar(session)
        cloud.alice.timezone = hass.config.time_zone
    else:
        cloud = YandexIoT(session)

    coordinator = YandexCoordinator(hass, entry, cloud)

    await coordinator.async_config_entry_first_refresh()

    entry.runtime_data = AccountData(session, cloud, coordinator)
    async_remove_stale_devices(hass, entry)

    await hass.config_entries.async_forward_entry_setups(entry, PLATFORMS)

    if isinstance(cloud, YandexQuasar):
        cloud.updates.start(coordinator)

    return True


def async_remove_stale_devices(
    hass: HomeAssistant, entry: ConfigEntry[AccountData]
) -> None:
    identifiers = set()
    account = entry.runtime_data

    if account.session.x_token or account.user_info.get("scenarios"):
        identifiers.update(get_account_device_info(entry.entry_id).identifiers)

    for device in account.get_devices(entry.options):
        identifiers.add((DOMAIN, device["id"]))

        if device_id := (device.get("quasar_info") or {}).get("device_id"):
            identifiers.add((DOMAIN, device_id))

    registry = dr.async_get(hass)

    for device in dr.async_entries_for_config_entry(registry, entry.entry_id):
        if device.identifiers.isdisjoint(identifiers):
            registry.async_remove_device(device.id)


async def async_unload_entry(
    hass: HomeAssistant, entry: ConfigEntry[AccountData]
) -> bool:
    cloud = entry.runtime_data.cloud
    if isinstance(cloud, YandexQuasar):
        await cloud.updates.stop()

    return await hass.config_entries.async_unload_platforms(entry, PLATFORMS)
