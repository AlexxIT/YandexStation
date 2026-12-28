import logging

from aiohttp import web
from homeassistant.components import frontend
from homeassistant.core import HomeAssistant

# Keep the existing logger name.
_LOGGER = logging.getLogger("custom_components.yandex_station.core.utils")


async def has_custom_icons(hass: HomeAssistant):
    lovelace = hass.data.get("lovelace")

    # GUI off mode
    if not lovelace:
        return False

    resources = (
        lovelace.resources if hasattr(lovelace, "resources") else lovelace["resources"]
    )
    await resources.async_get_info()

    return any(
        "/yandex-icons.js" in resource["url"] for resource in resources.async_items()
    )


# noinspection PyProtectedMember
def fix_recognition_lang(hass: HomeAssistant, folder: str, lng: str):
    path = frontend._frontend_root(None).joinpath(folder)
    for child in path.iterdir():
        # find all chunc.xxxx.js files
        if child.suffix != ".js" and "chunk." not in child.name:
            continue

        with open(child, "rb") as f:
            raw = f.read()

        # find chunk file with recognition code
        if b"this.recognition.lang=" not in raw:
            continue

        raw = raw.replace(b"en-US", lng.encode())

        async def recognition_lang(request):
            _LOGGER.debug("Send fixed recognition lang to client")
            return web.Response(body=raw, content_type="application/javascript")

        hass.http.app.router.add_get(f"/frontend_latest/{child.name}", recognition_lang)

        resource = hass.http.app.router._resources.pop()
        hass.http.app.router._resources.insert(40, resource)

        _LOGGER.debug(f"Fix recognition lang in {folder} to {lng}")

        return
