import logging
import re
import secrets
import time
from urllib.parse import urljoin, urlparse

import jwt
from aiohttp import ClientSession, ClientTimeout, hdrs, web
from homeassistant.components.http import HomeAssistantView
from homeassistant.components.media_player import async_process_play_media_url
from homeassistant.core import HomeAssistant
from homeassistant.helpers import network
from homeassistant.helpers.aiohttp_client import async_get_clientsession

# Keep existing logger configuration.
_LOGGER = logging.getLogger("custom_components.yandex_station.core.stream")

MIME_TYPES = {
    "flac": "audio/x-flac",
    "aac": "audio/aac",
    "he.aac": "audio/aac",
    "mp3": "audio/mpeg",
    # https://www.rfc-editor.org/rfc/rfc4337.txt
    "flac.mp4": "audio/mp4",
    "aac.mp4": "audio/mp4",
    "he.aac.mp4": "audio/mp4",
    # application/vnd.apple.mpegurl
    "m3u8": "application/x-mpegURL",
    "ts": "video/MP2T",
    "gif": "image/gif",
    "mp4": "video/mp4",
    "wav": "audio/wav",
}


def get_ext(url: str) -> str | None:
    path = urlparse(url).path
    if m := re.search(r"\.([a-z0-9]{3,4})$", path):
        return m[1]
    return None


def get_url(url: str, ext: str = None, expires: int = 3600) -> str:
    assert StreamView.hass_url
    assert url.startswith(("http://", "https://", "/")), url

    ext = ext.replace("-", ".") if ext else get_ext(url)
    assert ext in MIME_TYPES, ext

    # using token for security reason
    payload: dict[str, str | int] = {"url": url}
    if expires:
        payload["exp"] = int(time.time()) + expires
    token = jwt.encode(payload, StreamView.key, "HS256")
    return f"{StreamView.hass_url}/api/yandex_station/{token}.{ext}"


async def get_hls(session: ClientSession, url: str) -> str:
    async with session.get(url) as r:
        r.raise_for_status()
        lines = (await r.text()).splitlines()
        for i, item in enumerate(lines):
            item = item.strip()
            if not item or item.startswith("#"):
                continue
            # should use r.url, not url, because redirects
            item = urljoin(str(r.url), item)
            lines[i] = get_url(item)
        return "\n".join(lines)


def copy_headers(headers: dict, names: tuple) -> dict:
    return {k: v for k in names if (v := headers.get(k))}


CONTENT_TYPES = {
    "audio/aac": "aac",
    "audio/mpeg": "mp3",
    "audio/x-flac": "flac",
    "application/vnd.apple.mpegurl": "m3u8",
    "application/x-mpegURL": "m3u8",
}

REQUEST_HEADERS = (hdrs.RANGE,)
RESPONSE_HEADERS = (hdrs.ACCEPT_RANGES, hdrs.CONTENT_LENGTH, hdrs.CONTENT_RANGE)
STREAM_TIMEOUT = ClientTimeout(sock_connect=10, sock_read=300)  # 10sec/5min


async def get_content_type(hass: HomeAssistant, url: str) -> str | None:
    try:
        session = async_get_clientsession(hass)
        async with session.head(url) as r:
            if r.content_type.startswith("text/html"):
                # fix Icecast bug - return text/html on HEAD
                # https://github.com/AlexxIT/YandexStation/issues/696
                async with session.get(url) as r2:
                    return CONTENT_TYPES.get(r2.content_type)
            return CONTENT_TYPES.get(r.content_type)
    except Exception as e:
        _LOGGER.debug(f"Can't get content type: {repr(e)}")
        return None


class StreamView(HomeAssistantView):
    requires_auth = False

    url = "/api/yandex_station/{token:[\\w-]+.[\\w-]+.[\\w-]+}.{ext}"
    name = "api:yandex_station"

    hass: HomeAssistant = None
    hass_url: str = None
    key: str = None

    def __init__(self, hass: HomeAssistant):
        self.session = async_get_clientsession(hass)

        StreamView.hass = hass
        StreamView.key = secrets.token_hex()

        try:
            StreamView.hass_url = network.get_url(hass, allow_external=False)
            _LOGGER.debug(f"Локальный адрес Home Assistant: {StreamView.hass_url}")
        except Exception as e:
            _LOGGER.warning(f"Ошибка получения локального адреса Home Assistant: {e}")

    def get_url(self, url: str) -> str:
        if url[0] != "/":
            return url
        return async_process_play_media_url(self.hass, url)

    async def head(self, request: web.Request, token: str, ext: str):
        try:
            data = jwt.decode(token, StreamView.key, "HS256")
        except jwt.InvalidTokenError:
            return web.HTTPNotFound()

        if ext not in MIME_TYPES:
            return web.HTTPNotFound()

        _LOGGER.debug(f"Stream.{ext} HEAD {data}")

        try:
            url = self.get_url(data["url"])
            headers = copy_headers(request.headers, REQUEST_HEADERS)
            async with self.session.head(url, headers=headers) as r:
                headers = copy_headers(r.headers, RESPONSE_HEADERS)
                headers[hdrs.CONTENT_TYPE] = MIME_TYPES[ext]
                return web.Response(status=r.status, headers=headers)
        except TimeoutError:
            return web.HTTPGatewayTimeout()
        except Exception as e:
            _LOGGER.debug(f"Streaming HEAD error: {repr(e)}")
            return web.HTTPBadGateway()

    async def get(self, request: web.Request, token: str, ext: str):
        try:
            data = jwt.decode(token, StreamView.key, "HS256")
        except jwt.InvalidTokenError:
            return web.HTTPNotFound()

        if ext not in MIME_TYPES:
            return web.HTTPNotFound()

        _LOGGER.debug(f"Stream.{ext} GET {data}")

        response = None
        try:
            url = self.get_url(data["url"])
            if ext == "m3u8":
                body = await get_hls(self.session, url)
                return web.Response(
                    body=body,
                    headers={
                        hdrs.ACCESS_CONTROL_ALLOW_HEADERS: "*",
                        hdrs.ACCESS_CONTROL_ALLOW_ORIGIN: "*",
                        hdrs.CONTENT_TYPE: MIME_TYPES[ext],
                    },
                )

            headers = copy_headers(request.headers, REQUEST_HEADERS)
            async with self.session.get(
                url, headers=headers, timeout=STREAM_TIMEOUT
            ) as r:
                headers = copy_headers(r.headers, RESPONSE_HEADERS)
                headers[hdrs.CONTENT_TYPE] = MIME_TYPES[ext]

                if ext == "ts":
                    headers[hdrs.ACCESS_CONTROL_ALLOW_HEADERS] = "*"
                    headers[hdrs.ACCESS_CONTROL_ALLOW_ORIGIN] = "*"

                response = web.StreamResponse(status=r.status, headers=headers)
                response.force_close()

                await response.prepare(request)

                while data := await r.content.readany():
                    await response.write(data)

                return response
        except Exception as e:
            _LOGGER.debug(f"Streaming error: {repr(e)}")
            if response is not None and response.prepared:
                # The headers have already been sent; do not send another response.
                return response
            if isinstance(e, TimeoutError):
                return web.HTTPGatewayTimeout()
            return web.HTTPBadGateway()
