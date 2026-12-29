import asyncio
import base64
import logging
import pickle
import re
import time
from typing import Awaitable

from aiohttp import ClientResponse, ClientSession
from multidict import CIMultiDict

from . import auth
from .auth import LoginResponse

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


# noinspection PyPep8
class YandexSession(BasicSession):
    """Class for login in yandex via username, token, capcha."""

    auth_headers: dict = None
    auth_json: dict = None
    csrf_token = None

    last_ts: float = 0

    def __init__(
        self,
        session: ClientSession,
        x_token: str = None,
        music_token: str = None,
        cookie: str = None,
    ):
        """
        :param x_token: optional x-token
        :param music_token: optional token for glagol API
        :param cookie: optional base64 cookie from last session
        """
        self._session = session

        # fix bug with wrong CSRF token response
        setattr(session.cookie_jar, "_quote_cookie", False)

        self.x_token = x_token
        self.music_token = music_token
        if cookie:
            cookie_jar = session.cookie_jar
            # https://github.com/aio-libs/aiohttp/issues/7216
            _cookies = cookie_jar._cookies
            try:
                raw = base64.b64decode(cookie)
                cookie_jar._cookies = pickle.loads(raw)
                # same as CookieJar._do_expiration()
                cookie_jar.clear(lambda x: False)
            except:
                cookie_jar._cookies = _cookies

        self._update_listeners = []

    def add_update_listener(self, coro):
        """Listeners to handle automatic cookies update."""
        self._update_listeners.append(coro)

    async def get_qr(self) -> str:
        """Get link to QR-code auth."""
        return await auth.get_qr(self)

    async def login_qr(self) -> LoginResponse:
        """Check if already logged in."""
        return await auth.login_qr(self)

    async def login_cookies(self, cookies: str = None) -> LoginResponse:
        """Support three formats:
        1. Empty - cookies will be loaded from the session
        2. JSON from Copy Cookies (Google Chrome extension)
           https://chrome.google.com/webstore/detail/copy-cookies/jcbpglbplpblnagieibnemmkiamekcdg
        3. Raw cookie string `key1=value1; key2=value2`

        For JSON format support cookies from different Yandex domains.
        """
        return await auth.login_cookies(self, cookies)

    async def validate_token(self, x_token: str) -> LoginResponse:
        """Return user info using token."""
        return await auth.validate_token(self, x_token)

    async def login_token(self, x_token: str) -> bool:
        """Login to Yandex with x-token. Usual you should'n call this method.
        Better pass your x-token to construstor and call refresh_cookies to
        check if all fine.
        """
        return await auth.login_token(self, x_token)

    async def refresh_cookies(self) -> bool:
        """Checks if cookies ok and updates them if necessary."""
        return await auth.refresh_cookies(self)

    async def get_music_token(self, x_token: str):
        """Get music token using x-token. Usual you should'n call this method."""
        return await auth.get_music_token(self, x_token)

    async def get(self, url: str, **kwargs):
        if url.startswith(
            ("https://quasar.yandex.net/glagol/", "https://api.music.yandex.net/")
        ):
            return await self.request_glagol(url, **kwargs)
        return await self.request("get", url, **kwargs)

    async def post(self, url, **kwargs):
        return await self.request("post", url, **kwargs)

    async def put(self, url, **kwargs):
        return await self.request("put", url, **kwargs)

    async def ws_connect(self, *args, **kwargs):
        if "ssl" not in kwargs:
            kwargs.setdefault("proxy", self.proxy)
            kwargs.setdefault("ssl", self.ssl)
        return await self._session.ws_connect(*args, **kwargs)

    async def request(self, method: str, url: str, retry: int = 2, **kwargs):
        """Public request function"""
        while True:
            # DDoS protection for Yandex servers
            while (delay := self.last_ts + 0.2 - time.monotonic()) > 0:
                await asyncio.sleep(delay)
            self.last_ts = time.monotonic()

            # all except GET should contain CSRF token
            if method != "get" and not url.startswith("https://rpc.alice.yandex.ru"):
                if self.csrf_token is None:
                    _LOGGER.debug(f"Обновление CSRF-токена, proxy: {self.proxy}")
                    r = await self._get(
                        "https://yandex.ru/iot", proxy=self.proxy, ssl=self.ssl
                    )
                    raw = await r.text()
                    m = re.search('"csrfToken2":"(.+?)"', raw)
                    assert m, raw
                    self.csrf_token = m[1]

                headers = CIMultiDict(kwargs.get("headers") or {})
                headers["x-csrf-token"] = self.csrf_token
                kwargs["headers"] = headers

            r = await self._request(method, url, **kwargs)
            status = r.status
            if status == 200:
                return r

            r.release()
            if status == 400:
                retry = 0
            elif status == 401:
                # 401 - no cookies
                await self.refresh_cookies()
            elif status == 403:
                # 403 - no x-csrf-token
                self.csrf_token = None
            elif not url.endswith("/get_alarms"):
                _LOGGER.warning(f"{url} return {status} status")

            if retry <= 0:
                raise Exception(f"{url} return {status} status")

            retry -= 1
            _LOGGER.debug(f"Retry {method} {url}")

    async def request_glagol(self, url: str, retry: int = 2, **kwargs):
        while True:
            # update music token if needed
            if not self.music_token:
                assert self.x_token, "x-token required"
                self.music_token = await self.get_music_token(self.x_token)
                await self._handle_update()

            # OAuth should be capitalize, or music will be 128 bitrate quality
            headers = CIMultiDict(kwargs.get("headers") or {})
            headers["Authorization"] = f"OAuth {self.music_token}"
            kwargs["headers"] = headers
            r = await self._get(url, **kwargs)
            status = r.status
            if status == 200:
                return r

            r.release()
            if status == 403:
                # clear music token if problem
                self.music_token = None

            if retry <= 0:
                raise Exception(f"{url} return {status} status")

            retry -= 1
            _LOGGER.debug(f"Retry {url}")

    @property
    def cookie(self):
        raw = pickle.dumps(
            getattr(self._session.cookie_jar, "_cookies"), pickle.HIGHEST_PROTOCOL
        )
        return base64.b64encode(raw).decode()

    async def _handle_update(self):
        for coro in self._update_listeners:
            await coro(
                x_token=self.x_token, music_token=self.music_token, cookie=self.cookie
            )
