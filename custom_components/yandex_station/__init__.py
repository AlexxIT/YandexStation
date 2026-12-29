"""Yandex.Station integration."""

from dataclasses import dataclass

from homeassistant.const import Platform
from homeassistant.exceptions import ConfigEntryAuthFailed, ConfigEntryNotReady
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
    except InvalidAuth as exc:
        raise ConfigEntryAuthFailed("IoT authorization failed") from exc
    except Exception as exc:
        raise ConfigEntryNotReady("Cannot discover cloud devices") from exc

    entry.runtime_data = AccountData(session, iot, user_info)

    await hass.config_entries.async_forward_entry_setups(entry, PLATFORMS)
    return True


async def async_unload_entry(hass, entry):
    return await hass.config_entries.async_unload_platforms(entry, PLATFORMS)
