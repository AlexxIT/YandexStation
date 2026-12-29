import asyncio
from types import SimpleNamespace
from unittest.mock import MagicMock, Mock

from custom_components.yandex_station.api.session import YandexSession


def test_request_releases_response_before_refresh():
    async def test():
        failed = SimpleNamespace(status=401, release=Mock())
        success = SimpleNamespace(status=200, release=Mock())
        responses = iter((failed, success))

        async def get(url, **kwargs):
            return next(responses)

        session = YandexSession(SimpleNamespace(cookie_jar=SimpleNamespace(), get=get))

        async def refresh_cookies():
            failed.release.assert_called_once()
            session.last_ts = 0
            return True

        session.refresh_cookies = refresh_cookies
        response = await session.get("https://example.test")
        assert response is success
        success.release.assert_not_called()

    asyncio.run(test())


def test_glagol_releases_failed_response():
    async def test():
        failed = SimpleNamespace(status=403, release=Mock())
        success = SimpleNamespace(status=200, release=Mock())
        responses = iter((failed, success))

        async def get(url, **kwargs):
            return next(responses)

        session = YandexSession(
            SimpleNamespace(cookie_jar=SimpleNamespace(), get=get),
            x_token="token",
            music_token="old",
        )

        async def get_music_token(token):
            failed.release.assert_called_once()
            return "new"

        session.get_music_token = get_music_token
        response = await session.request_glagol("https://example.test")
        assert response is success
        assert session.music_token == "new"
        success.release.assert_not_called()

    asyncio.run(test())


def test_request_preserves_headers():
    async def test():
        received = []
        response = SimpleNamespace(status=200)

        async def post(url, **kwargs):
            received.append(kwargs["headers"])
            return response

        session = YandexSession(SimpleNamespace(cookie_jar=SimpleNamespace(), post=post))
        session.csrf_token = "csrf"
        headers = {"Accept": "application/json", "X-CSRF-Token": "old"}
        await session.post("https://example.test", headers=headers)
        assert headers == {"Accept": "application/json", "X-CSRF-Token": "old"}
        assert received[0]["accept"] == "application/json"
        assert received[0].getall("x-csrf-token") == ["csrf"]

    asyncio.run(test())


def test_glagol_preserves_headers():
    async def test():
        received = []

        async def get(url, **kwargs):
            received.append(kwargs["headers"])
            return SimpleNamespace(status=200)

        session = YandexSession(
            SimpleNamespace(cookie_jar=SimpleNamespace(), get=get), music_token="token"
        )
        headers = {"Accept": "application/json", "authorization": "old"}
        await session.request_glagol("https://example.test", headers=headers)
        assert headers == {"Accept": "application/json", "authorization": "old"}
        assert received[0]["accept"] == "application/json"
        assert received[0].getall("Authorization") == ["OAuth token"]

    asyncio.run(test())


def test_request_retry_limit():
    async def test():
        from unittest.mock import AsyncMock

        for status, attempts in ((400, 1), (500, 3)):
            response = SimpleNamespace(status=status, release=Mock())
            get = AsyncMock(return_value=response)
            session = YandexSession(SimpleNamespace(cookie_jar=SimpleNamespace(), get=get))
            try:
                await session.get("https://example.test", retry=2)
            except Exception as e:
                assert str(e).endswith(f"return {status} status")
            else:
                raise AssertionError("Expected failed request")
            assert get.await_count == attempts
            assert response.release.call_count == attempts

    asyncio.run(test())


def test_glagol_retry_limit():
    async def test():
        from unittest.mock import AsyncMock

        response = SimpleNamespace(status=500, release=Mock())
        get = AsyncMock(return_value=response)
        session = YandexSession(
            SimpleNamespace(cookie_jar=SimpleNamespace(), get=get), music_token="token"
        )
        try:
            await session.request_glagol("https://example.test", retry=2)
        except Exception as e:
            assert str(e).endswith("return 500 status")
        else:
            raise AssertionError("Expected failed request")
        assert get.await_count == 3
        assert response.release.call_count == 3

    asyncio.run(test())


def test_qr_login_flow():
    from unittest.mock import AsyncMock

    from custom_components.yandex_station.api.session import LoginResponse

    async def test():
        session = YandexSession(SimpleNamespace(cookie_jar=SimpleNamespace()))
        session._get = AsyncMock(return_value=SimpleNamespace(
            ok=True, status=200, text=AsyncMock(return_value='__CSRF__ = "csrf"')
        ))
        response = MagicMock(ok=True, status=200)
        response.__aenter__.return_value = response
        session._post = AsyncMock(side_effect=[
            SimpleNamespace(ok=True, status=200, json=AsyncMock(return_value={
                "track_id": "track"
            })),
            SimpleNamespace(ok=True, status=200, json=AsyncMock(return_value={
                "link": "https://example.test/qr"
            })),
            SimpleNamespace(ok=True, status=200, json=AsyncMock(return_value={
                "state": "pending"
            })),
            SimpleNamespace(ok=True, status=200, json=AsyncMock(return_value={
                "state": "otp_auth_finished", "trackId": "finished"
            })),
            response,
        ])
        result = LoginResponse({"status": "ok", "x_token": "token"})
        session.login_cookies = AsyncMock(return_value=result)

        assert await session.get_qr() == "https://example.test/qr"
        assert session.auth_headers == {"X-CSRF-Token": "csrf"}
        assert session.auth_json == {"track_id": "track"}
        assert not (await session.login_qr()).ok
        session.login_cookies.assert_not_awaited()

        assert await session.login_qr() is result
        response.__aexit__.assert_awaited_once()
        session.login_cookies.assert_awaited_once_with()
        session._post.assert_awaited_with(
            "https://passport.yandex.ru/pwl-yandex/api/passport/sessions/get_session",
            data={"track_id": "finished"}, headers={"X-CSRF-Token": "csrf"},
        )

    asyncio.run(test())


def test_login_cookies_formats():
    from http.cookies import SimpleCookie
    from unittest.mock import AsyncMock

    from custom_components.yandex_station.api.session import LoginResponse

    async def test():
        jar = SimpleCookie("key=value; domain=.yandex.ru")
        class CookieJar(list):
            pass

        session = YandexSession(SimpleNamespace(cookie_jar=CookieJar(jar.values())))
        response = SimpleNamespace(json=AsyncMock(return_value={"access_token": "token"}))
        session._post = AsyncMock(return_value=response)
        expected = LoginResponse({"status": "ok", "x_token": "token"})
        session.validate_token = AsyncMock(return_value=expected)

        for cookies, host, header in (
            (None, "passport.yandex.ru", "key=value"),
            ("key=value", "passport.yandex.ru", "key=value"),
            ('[{"domain":".yandex.com","name":"key","value":"value"}]',
             ".yandex.com", "key=value"),
        ):
            assert await session.login_cookies(cookies) is expected
            assert session._post.call_args.kwargs["headers"] == {
                "Ya-Client-Host": host, "Ya-Client-Cookie": header,
            }
            session.validate_token.assert_awaited_with("token")

    asyncio.run(test())


def test_cookie_storage():
    import base64
    import pickle

    stored = {"test": {"key": "value"}}
    cookie = base64.b64encode(pickle.dumps(stored, pickle.HIGHEST_PROTOCOL)).decode()
    jar = SimpleNamespace(_cookies={}, clear=Mock())
    session = YandexSession(SimpleNamespace(cookie_jar=jar), cookie=cookie)

    assert jar._quote_cookie is False
    assert jar._cookies == stored
    assert session.cookie == cookie
    jar.clear.assert_called_once()
    assert jar.clear.call_args.args[0](None) is False

    original = jar._cookies
    YandexSession(SimpleNamespace(cookie_jar=jar), cookie="!")
    assert jar._cookies is original

    jar.clear.side_effect = ValueError
    YandexSession(SimpleNamespace(cookie_jar=jar), cookie=cookie)
    assert jar._cookies is original


def test_refresh_cookies_notifies_listeners():
    from unittest.mock import AsyncMock

    async def test():
        jar = SimpleNamespace(_cookies={})
        session = YandexSession(SimpleNamespace(cookie_jar=jar), x_token="token")
        session.login_token = AsyncMock(return_value=True)
        listener = AsyncMock()
        session.add_update_listener(listener)
        session._get = AsyncMock(return_value=SimpleNamespace(json=AsyncMock(
            return_value={"storage": {"user": {"uid": "id"}}}
        )))

        assert await session.refresh_cookies()
        session.login_token.assert_not_awaited()
        listener.assert_not_awaited()

        session._get.return_value.json.return_value = {"storage": {"user": {"uid": ""}}}
        assert await session.refresh_cookies()
        session.login_token.assert_awaited_once_with("token")
        listener.assert_awaited_once_with(
            x_token="token", music_token=None, cookie=session.cookie
        )

    asyncio.run(test())


def test_request_transport_options():
    from unittest.mock import AsyncMock

    async def test():
        client = SimpleNamespace(
            cookie_jar=SimpleNamespace(), get=AsyncMock(),
            ws_connect=AsyncMock(),
        )
        session = YandexSession(client)
        session.domain = "example.test"
        session.proxy = "http://proxy.test"
        session.ssl = False

        assert await session._get("https://yandex.ru/iot") is client.get.return_value
        client.get.assert_awaited_once_with(
            "https://example.test/iot", proxy="http://proxy.test",
            ssl=False, timeout=5.0,
        )
        await session.ws_connect("wss://updates")
        client.ws_connect.assert_awaited_with(
            "wss://updates", proxy="http://proxy.test", ssl=False
        )
        await session.ws_connect("wss://updates", ssl=True)
        client.ws_connect.assert_awaited_with("wss://updates", ssl=True)

    asyncio.run(test())

def test_login_token_releases_redirect_response():
    from unittest.mock import AsyncMock

    async def test():
        session = YandexSession(SimpleNamespace(cookie_jar=SimpleNamespace()))
        session._post = AsyncMock(return_value=SimpleNamespace(
            json=AsyncMock(return_value={
                "status": "ok",
                "passport_host": "https://example.test",
                "track_id": "track",
            }),
        ))
        for location in ("/auth/finish", None):
            response = MagicMock(headers={"Location": location}, read=AsyncMock())
            response.__aenter__.return_value = response
            session._get = AsyncMock(return_value=response)

            if location:
                assert await session.login_token("token")
                response.read.assert_not_awaited()
            else:
                try:
                    await session.login_token("token")
                except AssertionError:
                    pass
                else:
                    raise AssertionError("Invalid redirect accepted")
                response.read.assert_awaited_once()

            response.__aexit__.assert_awaited_once()

    asyncio.run(test())
