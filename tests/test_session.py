import asyncio
from types import SimpleNamespace
from unittest.mock import Mock

from custom_components.yandex_station.core.yandex_session import YandexSession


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
