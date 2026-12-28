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
