import voluptuous as vol
from homeassistant.const import (
    CONF_DEVICES,
    CONF_DOMAIN,
    CONF_HOST,
    CONF_INCLUDE,
    CONF_PORT,
    MAJOR_VERSION,
    MINOR_VERSION,
)
from homeassistant.core import HomeAssistant
from homeassistant.helpers import aiohttp_client as ac
from homeassistant.helpers import config_validation as cv

from ..api.quasar import YandexQuasar
from .const import (
    CONF_CLOUD_UPDATES,
    CONF_LOCAL_UPDATES,
    CONF_MEDIA_PLAYERS,
    CONF_PROXY,
    CONF_SSL,
    CONF_TTS_NAME,
    DATA_CONFIG,
    DOMAIN,
)

CONFIG_SCHEMA = vol.Schema(
    {
        DOMAIN: vol.Schema(
            {
                vol.Optional(CONF_TTS_NAME): cv.string,
                vol.Optional(CONF_INCLUDE): cv.ensure_list,
                vol.Optional(CONF_DEVICES): {
                    cv.string: vol.Schema(
                        {
                            vol.Optional(CONF_HOST): cv.string,
                            vol.Optional(CONF_PORT, default=1961): cv.port,
                            vol.Optional("ping"): cv.boolean,
                        },
                        extra=vol.ALLOW_EXTRA,
                    ),
                },
                vol.Optional(CONF_MEDIA_PLAYERS): vol.Any(dict, list),
                vol.Optional(CONF_DOMAIN): cv.string,
                vol.Optional(CONF_PROXY): cv.string,
                vol.Optional(CONF_SSL): cv.boolean,
                vol.Optional(CONF_CLOUD_UPDATES): cv.boolean,
                vol.Optional(CONF_LOCAL_UPDATES): cv.boolean,
            },
            extra=vol.ALLOW_EXTRA,
        ),
    },
    extra=vol.ALLOW_EXTRA,
)


async def setup_devices(hass: HomeAssistant, quasar: YandexQuasar):
    """Set speakers additional config from YAML."""
    config = hass.data[DOMAIN][DATA_CONFIG]
    if CONF_DEVICES not in config:
        return

    confdevices = config[CONF_DEVICES]

    for device in quasar.speakers + quasar.modules:
        did = device["quasar_info"]["device_id"]
        if upd := confdevices.get(did) or confdevices.get(did.lower()):
            device.update(upd)


def async_create_clientsession(hass: HomeAssistant):
    if (MAJOR_VERSION, MINOR_VERSION) < (2023, 5):
        return ac.async_create_clientsession(hass)

    from homeassistant.util.ssl import SSLCipherList

    # It's important to use a custom SSL context because Yandex blocks:
    #     ssl_context = ssl.create_default_context(purpose=ssl.Purpose.SERVER_AUTH)
    # Latest HA fine, because they add this by default:
    #     ssl_context.set_alpn_protocols(["http/1.1"])
    # You can get HTTP 400 and captcha on some Yandex URLs just because wrong SSL.
    return ac.async_create_clientsession(hass, ssl_cipher=SSLCipherList.INTERMEDIATE)
