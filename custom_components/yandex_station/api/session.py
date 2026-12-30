"""Authentication requests independent of Home Assistant."""

import asyncio
import logging
import re
from collections.abc import Callable
from typing import Any, Literal, overload

from aiohttp import ClientSession, ClientTimeout

_LOGGER = logging.getLogger(__name__)


class InvalidAuth(Exception):
    """Credentials were rejected."""


class YandexSession:
    def __init__(
        self,
        session: ClientSession,
        x_token: str | None = None,
        iot_token: str | None = None,
        save_token: Callable[[str], None] | None = None,
    ) -> None:
        self.session = session
        self.headers = {}
        self.track = {}
        self.x_token = x_token
        self.iot_token = iot_token
        self.save_token = save_token
        self.token_lock = asyncio.Lock()
        self.glagol_tokens = {}

    async def get_iot_token(self) -> str:
        async with self.token_lock:
            if self.iot_token:
                return self.iot_token

            if not self.x_token:
                raise InvalidAuth("IoT token missing")

            result = await self.request(
                "POST",
                "https://oauth.mobile.yandex.net/1/token",
                data={
                    "client_id": "23cabbbdc6cd418abb4b39c32c41195d",
                    "client_secret": "53bc75238f0c4d08a118e51fe9203300",
                    "grant_type": "x-token",
                    "access_token": self.x_token,
                },
            )

            if not (token := result.get("access_token")):
                raise InvalidAuth("IoT token exchange failed")

            if self.save_token:
                self.save_token(token)

            self.iot_token = token
            return token

    @overload
    async def request(
        self,
        method: str,
        url: str,
        *,
        auth: str | None = None,
        raw: Literal[False] = False,
        **kwargs: Any,
    ) -> dict[str, Any]: ...

    @overload
    async def request(
        self,
        method: str,
        url: str,
        *,
        auth: str | None = None,
        raw: Literal[True],
        **kwargs: Any,
    ) -> str: ...

    async def request(
        self,
        method: str,
        url: str,
        *,
        auth: str | None = None,
        raw: bool = False,
        **kwargs: Any,
    ) -> dict[str, Any] | str:
        headers = dict(kwargs.pop("headers", {}))

        if auth:
            headers["Authorization"] = auth

        async with self.session.request(
            method,
            url,
            headers=headers,
            timeout=ClientTimeout(total=15),
            allow_redirects=False,
            **kwargs,
        ) as response:
            if response.status in (401, 403):
                _LOGGER.debug(
                    "Authorization rejected at %s: HTTP %s", url, response.status
                )
                raise InvalidAuth

            response.raise_for_status()

            if response.status >= 300:
                raise ValueError("Unexpected redirect")

            return await response.text() if raw else await response.json()

    async def get_qr(self) -> str:
        base = "https://passport.yandex.ru/pwl-yandex"
        page = await self.request("GET", base, raw=True)
        match = re.search(r'__CSRF__ = "([^"]+)', page)

        if not match:
            raise ValueError("Missing CSRF token")

        self.headers = {"X-CSRF-Token": match[1]}

        self.track = await self.request(
            "POST",
            base + "/api/passport/auth/password/submit",
            headers=self.headers,
            json={"retpath": "https://passport.yandex.ru/"},
        )

        result = await self.request(
            "POST",
            base + "/api/passport/auth/magic/code",
            headers=self.headers,
            data={
                "location_id": "0",
                "magic_track_id": self.track["track_id"],
                "track_id": "",
            },
        )

        return result["link"]

    async def login_qr(self) -> str | None:
        base = "https://passport.yandex.ru/pwl-yandex/api/passport"

        result = await self.request(
            "POST",
            base + "/auth/magic/code/status",
            headers=self.headers,
            json=self.track,
        )

        if result.get("state") != "otp_auth_finished":
            return None

        await self.request(
            "POST",
            base + "/sessions/get_session",
            headers=self.headers,
            data={"track_id": result["trackId"]},
            raw=True,
        )

        cookies = "; ".join(
            f"{c.key}={c.value}"
            for c in self.session.cookie_jar
            if c["domain"].lstrip(".") == "yandex.ru"
            or c["domain"].endswith(".yandex.ru")
        )

        result = await self.request(
            "POST",
            "https://mobileproxy.passport.yandex.net/1/bundle/oauth/token_by_sessionid",
            data={
                "client_id": "c0ebe342af7d48fbbbfcf2d2eedb8f9e",
                "client_secret": "ad0a908f0aa341a182a37ecd75bc319e",
            },
            headers={
                "Ya-Client-Host": "passport.yandex.ru",
                "Ya-Client-Cookie": cookies,
            },
        )

        if not (token := result.get("access_token")):
            _LOGGER.debug("Passport session exchange returned no access token")
            raise InvalidAuth

        return token

    async def validate_full(self, token: str) -> str:
        result = await self.request(
            "GET",
            "https://mobileproxy.passport.yandex.net/1/bundle/account/short_info/?avatar_size=islands-300",
            auth=f"OAuth {token}",
        )

        _LOGGER.debug(
            "Account validation: status=%s",
            result.get("status"),
        )

        if result.get("status") != "ok" or not result.get("display_login"):
            raise InvalidAuth

        return result["display_login"]

    async def validate_iot(self, token: str) -> None:
        result = await self.request(
            "GET",
            "https://api.iot.yandex.net/v1.0/user/info",
            auth=f"Bearer {token}",
        )

        if result.get("status") != "ok":
            raise InvalidAuth
