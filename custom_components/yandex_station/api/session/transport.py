import asyncio
import logging
import re
import time
from typing import Awaitable

from aiohttp import ClientResponse, ClientSession
from multidict import CIMultiDict

# Keep existing logger configuration.
_LOGGER = logging.getLogger("custom_components.yandex_station.core.yandex_session")


class BasicSession:
    _session: ClientSession

    domain: str = None
    proxy: str = None
    ssl: bool = None

    def _request(self, method: str, url: str, **kwargs) -> Awaitable[ClientResponse]:
        """Internal request function with global support proxy ans ssl options."""
        if self.domain:
            url = url.replace("yandex.ru", self.domain)
        kwargs["proxy"] = self.proxy
        kwargs["ssl"] = self.ssl
        kwargs.setdefault("timeout", 5.0)
        return getattr(self._session, method)(url, **kwargs)

    def _get(self, url: str, **kwargs) -> Awaitable[ClientResponse]:
        return self._request("get", url, **kwargs)

    def _post(self, url: str, **kwargs) -> Awaitable[ClientResponse]:
        return self._request("post", url, **kwargs)

    @property
    def closed(self):
        return self._session.closed

    @property
    def client_session(self):
        return self._session


async def request(session, /, method: str, url: str, retry: int = 2, **kwargs):
    """Public request function"""
    while True:
        # DDoS protection for Yandex servers
        while (delay := session.last_ts + 0.2 - time.monotonic()) > 0:
            await asyncio.sleep(delay)
        session.last_ts = time.monotonic()

        # all except GET should contain CSRF token
        if method != "get" and not url.startswith("https://rpc.alice.yandex.ru"):
            if session.csrf_token is None:
                _LOGGER.debug(f"Обновление CSRF-токена, proxy: {session.proxy}")
                r = await session._get(
                    "https://yandex.ru/iot", proxy=session.proxy, ssl=session.ssl
                )
                raw = await r.text()
                m = re.search('"csrfToken2":"(.+?)"', raw)
                assert m, raw
                session.csrf_token = m[1]

            headers = CIMultiDict(kwargs.get("headers") or {})
            headers["x-csrf-token"] = session.csrf_token
            kwargs["headers"] = headers

        r = await session._request(method, url, **kwargs)
        status = r.status
        if status == 200:
            return r

        r.release()
        if status == 400:
            retry = 0
        elif status == 401:
            # 401 - no cookies
            await session.refresh_cookies()
        elif status == 403:
            # 403 - no x-csrf-token
            session.csrf_token = None
        elif not url.endswith("/get_alarms"):
            _LOGGER.warning(f"{url} return {status} status")

        if retry <= 0:
            raise Exception(f"{url} return {status} status")

        retry -= 1
        _LOGGER.debug(f"Retry {method} {url}")


async def request_glagol(session, /, url: str, retry: int = 2, **kwargs):
    while True:
        # update music token if needed
        if not session.music_token:
            assert session.x_token, "x-token required"
            session.music_token = await session.get_music_token(session.x_token)
            await session._handle_update()

        # OAuth should be capitalize, or music will be 128 bitrate quality
        headers = CIMultiDict(kwargs.get("headers") or {})
        headers["Authorization"] = f"OAuth {session.music_token}"
        kwargs["headers"] = headers
        r = await session._get(url, **kwargs)
        status = r.status
        if status == 200:
            return r

        r.release()
        if status == 403:
            # clear music token if problem
            session.music_token = None

        if retry <= 0:
            raise Exception(f"{url} return {status} status")

        retry -= 1
        _LOGGER.debug(f"Retry {url}")
