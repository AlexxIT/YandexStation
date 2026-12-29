import logging
from datetime import timedelta

from homeassistant.components import persistent_notification
from homeassistant.components.binary_sensor import HomeAssistant  # important for tests
from homeassistant.config_entries import ConfigEntry
from homeassistant.const import CONF_DOMAIN
from homeassistant.exceptions import ConfigEntryNotReady
from homeassistant.helpers import device_registry as dr
from homeassistant.helpers.event import async_track_time_interval

from .api.quasar import YandexQuasar
from .api.session import YandexSession
from .hass import hass_utils
from .hass.config import (
    CONFIG_SCHEMA,
    async_create_clientsession,
    setup_devices,
    setup_entry_from_config,
)
from .hass.const import (
    CONF_CLOUD_UPDATES,
    CONF_LOCAL_UPDATES,
    CONF_PROXY,
    CONF_SSL,
    DATA_CONFIG,
    DATA_SPEAKERS,
    DOMAIN,
)
from .hass.discovery import init_local_discovery, register_speakers, unregister_speakers
from .hass.services import init_services
from .media import stream

_LOGGER = logging.getLogger(__name__)

# only for speakers
SPEAKER_PLATFORMS = [
    "calendar",
    "camera",
    "media_player",
    "select",
]
# for import section
PLATFORMS = [
    "binary_sensor",
    "button",
    "calendar",
    "camera",
    "climate",
    "cover",
    "fan",
    "humidifier",
    "light",
    "lock",
    "media_player",
    "number",
    "remote",
    "select",
    "sensor",
    "switch",
    "vacuum",
    "water_heater",
]


async def async_setup(hass: HomeAssistant, hass_config: dict):
    config: dict = hass_config.get(DOMAIN) or {}
    hass.data[DOMAIN] = {DATA_CONFIG: config, DATA_SPEAKERS: {}}

    YandexSession.domain = config.get(CONF_DOMAIN)
    YandexSession.proxy = config.get(CONF_PROXY)
    YandexSession.ssl = config.get(CONF_SSL)

    if config.get(CONF_LOCAL_UPDATES, True):
        await init_local_discovery(hass)

    await init_services(hass)
    await setup_entry_from_config(hass)

    def import_conversation():
        try:
            from . import conversation

            SPEAKER_PLATFORMS.append("conversation")
            PLATFORMS.append("conversation")
        except ImportError as e:
            _LOGGER.warning(repr(e))

    # using executor, because bug with "Detected blocking call"
    await hass.async_add_executor_job(import_conversation)

    hass.http.register_view(stream.StreamView(hass))

    return True


async def async_setup_entry(hass: HomeAssistant, entry: ConfigEntry):
    async def update_cookie_and_token(**kwargs):
        hass.config_entries.async_update_entry(entry, data=kwargs)

    session = async_create_clientsession(hass)
    yandex = YandexSession(session, **entry.data)
    yandex.add_update_listener(update_cookie_and_token)

    try:
        if not await yandex.refresh_cookies():
            persistent_notification.async_create(
                hass,
                "Необходимо заново авторизоваться в Яндексе. Для этого [добавьте "
                "новую интеграцию](/config/integrations) с тем же логином.",
                title="Yandex.Station",
            )
            return False

        quasar = YandexQuasar(yandex)
        await quasar.init()
    except Exception as e:
        raise ConfigEntryNotReady from e

    await hass_utils.load_fake_devies(hass, quasar)

    # entry.unique_id - user login
    hass.data[DOMAIN][entry.unique_id] = quasar

    try:
        register_speakers(hass, quasar)
        await setup_devices(hass, quasar)

        include_devices = bool(hass_utils.incluce_devices(hass, entry))
        quasar.platforms = list(PLATFORMS if include_devices else SPEAKER_PLATFORMS)
        await hass.config_entries.async_forward_entry_setups(entry, quasar.platforms)
    except BaseException:
        # Don't retain a failed entry in the local discovery cache.
        unregister_speakers(hass, quasar)
        hass.data[DOMAIN].pop(entry.unique_id, None)
        raise

    if include_devices:
        entry.async_on_unload(
            async_track_time_interval(
                hass, quasar.devices_passive_update, timedelta(minutes=5)
            )
        )

    config = hass.data[DOMAIN][DATA_CONFIG]
    if config.get(CONF_CLOUD_UPDATES, True):
        quasar.start()

    entry.async_on_unload(entry.add_update_listener(async_reload_entry))

    return True


async def async_reload_entry(hass: HomeAssistant, config_entry: ConfigEntry):
    await hass.config_entries.async_reload(config_entry.entry_id)


async def async_unload_entry(hass: HomeAssistant, entry: ConfigEntry):
    data = hass.data[DOMAIN]
    quasar: YandexQuasar = data[entry.unique_id]

    if not await hass.config_entries.async_unload_platforms(entry, quasar.platforms):
        return False

    await quasar.stop()
    unregister_speakers(hass, quasar)
    data.pop(entry.unique_id)
    return True


async def async_remove_config_entry_device(
    hass: HomeAssistant, entry: ConfigEntry, device: dr.DeviceEntry
) -> bool:
    """Supported from Hass v2022.3"""
    dr.async_get(hass).async_remove_device(device.id)
    return True
