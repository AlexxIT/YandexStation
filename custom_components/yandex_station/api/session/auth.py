import json
import logging
import re

# Keep existing logger configuration.
_LOGGER = logging.getLogger("custom_components.yandex_station.core.yandex_session")


class LoginResponse:
    def __init__(self, resp: dict):
        self.raw = resp

    @property
    def ok(self):
        return self.raw.get("status") == "ok"

    @property
    def errors(self):
        return self.raw.get("errors", [])

    @property
    def error(self):
        return self.raw["errors"][0]

    @property
    def display_login(self):
        return self.raw["display_login"]

    @property
    def x_token(self):
        return self.raw["x_token"]


async def get_qr(session) -> str:
    """Get link to QR-code auth."""
    r = await session._get("https://passport.yandex.ru/pwl-yandex")
    assert r.ok, r.status

    resp = await r.text()
    m = re.search(r'__CSRF__ = "([^"]+)', resp)

    session.auth_headers = {"X-CSRF-Token": m[1]}

    r = await session._post(
        "https://passport.yandex.ru/pwl-yandex/api/passport/auth/password/submit",
        json={"retpath": "https://passport.yandex.ru/"},
        headers=session.auth_headers,
    )
    assert r.ok, r.status
    session.auth_json = await r.json()

    r = await session._post(
        "https://passport.yandex.ru/pwl-yandex/api/passport/auth/magic/code",
        data={
            "location_id": "0",
            "magic_track_id": session.auth_json["track_id"],
            "track_id": "",
        },
        headers=session.auth_headers,
    )
    assert r.ok, r.status
    resp = await r.json()

    return resp["link"]


async def login_qr(session) -> LoginResponse:
    """Check if already logged in."""
    r = await session._post(
        "https://passport.yandex.ru/pwl-yandex/api/passport/auth/magic/code/status",
        json=session.auth_json,
        headers=session.auth_headers,
    )
    assert r.ok, r.status

    resp = await r.json()
    if resp.get("state") != "otp_auth_finished":
        return LoginResponse({})

    r = await session._post(
        "https://passport.yandex.ru/pwl-yandex/api/passport/sessions/get_session",
        data={"track_id": resp["trackId"]},
        headers=session.auth_headers,
    )
    assert r.ok, r.status

    return await session.login_cookies()


async def login_cookies(session, cookies: str = None) -> LoginResponse:
    """Support three formats:
    1. Empty - cookies will be loaded from the session
    2. JSON from Copy Cookies (Google Chrome extension)
       https://chrome.google.com/webstore/detail/copy-cookies/jcbpglbplpblnagieibnemmkiamekcdg
    3. Raw cookie string `key1=value1; key2=value2`

    For JSON format support cookies from different Yandex domains.
    """
    host = "passport.yandex.ru"
    if cookies is None:
        cookies = "; ".join(
            [
                f"{c.key}={c.value}"
                for c in session._session.cookie_jar
                if c["domain"].endswith("yandex.ru")
            ]
        )
    elif cookies[0] == "[":
        # @dext0r: fix cookies auth
        raw = json.loads(cookies)
        host = next(p["domain"] for p in raw if p["domain"].startswith(".yandex."))
        cookies = "; ".join([f"{p['name']}={p['value']}" for p in raw])

    r = await session._post(
        "https://mobileproxy.passport.yandex.net/1/bundle/oauth/token_by_sessionid",
        data={
            "client_id": "c0ebe342af7d48fbbbfcf2d2eedb8f9e",
            "client_secret": "ad0a908f0aa341a182a37ecd75bc319e",
        },
        headers={"Ya-Client-Host": host, "Ya-Client-Cookie": cookies},
    )
    resp = await r.json()
    x_token = resp["access_token"]

    return await session.validate_token(x_token)


async def validate_token(session, x_token: str) -> LoginResponse:
    """Return user info using token."""
    r = await session._get(
        "https://mobileproxy.passport.yandex.net/1/bundle/account/short_info/?avatar_size=islands-300",
        headers={"Authorization": f"OAuth {x_token}"},
    )
    resp = await r.json()
    resp["x_token"] = x_token
    return LoginResponse(resp)


async def login_token(session, x_token: str) -> bool:
    """Login to Yandex with x-token. Usual you should'n call this method.
    Better pass your x-token to construstor and call refresh_cookies to
    check if all fine.
    """
    _LOGGER.debug("Login in Yandex with token")

    payload = {"type": "x-token", "retpath": "https://www.yandex.ru"}
    headers = {"Ya-Consumer-Authorization": f"OAuth {x_token}"}
    r = await session._post(
        "https://mobileproxy.passport.yandex.net/1/bundle/auth/x_token/",
        data=payload,
        headers=headers,
    )
    resp = await r.json()
    if resp["status"] != "ok":
        _LOGGER.error(f"Login with token error: {resp}")
        return False

    host = resp["passport_host"]
    payload = {"track_id": resp["track_id"]}
    r = await session._get(
        f"{host}/auth/session/", params=payload, allow_redirects=False
    )
    location = r.headers.get("Location")
    assert location and "/auth/finish" in location, await r.read()

    return True


async def refresh_cookies(session) -> bool:
    """Checks if cookies ok and updates them if necessary."""
    # check cookies
    r = await session._get("https://yandex.ru/iot?storage=1")
    resp = await r.json()
    if resp["storage"]["user"]["uid"]:
        # if cookies fine - return
        return True

    # refresh cookies
    ok = await session.login_token(session.x_token)
    if ok:
        await session._handle_update()
    return ok


async def get_music_token(session, x_token: str):
    """Get music token using x-token. Usual you should'n call this method."""
    _LOGGER.debug("Get music token")

    payload = {
        # Thanks to https://github.com/MarshalX/yandex-music-api/
        "client_secret": "53bc75238f0c4d08a118e51fe9203300",
        "client_id": "23cabbbdc6cd418abb4b39c32c41195d",
        "grant_type": "x-token",
        "access_token": x_token,
    }
    r = await session._post("https://oauth.mobile.yandex.net/1/token", data=payload)
    resp = await r.json()
    assert "access_token" in resp, resp
    return resp["access_token"]
