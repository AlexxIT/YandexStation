from homeassistant.const import MAJOR_VERSION, MINOR_VERSION
from homeassistant.core import HomeAssistant
from homeassistant.helpers import aiohttp_client as ac


async def get_zeroconf_singleton(hass: HomeAssistant):
    try:
        # Home Assistant 0.110.0 and above
        from homeassistant.components.zeroconf import async_get_instance

        return await async_get_instance(hass)
    except Exception:
        from zeroconf import Zeroconf

        return Zeroconf()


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
