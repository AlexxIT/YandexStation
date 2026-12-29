import asyncio
from types import SimpleNamespace
from unittest.mock import AsyncMock

from custom_components.yandex_station.core import yandex_music
from custom_components.yandex_station.core.yandex_quasar import YandexQuasar
from custom_components.yandex_station.media import resolver
from custom_components.yandex_station.station import hdmi

from . import FakeYandexStation


def test_cancel_cloud_requests():
    async def test():
        request = AsyncMock(side_effect=asyncio.CancelledError)
        session = SimpleNamespace(get=request, post=request)
        quasar = YandexQuasar(session)
        for coro in (
            lambda: quasar.load_local_speakers(),
            lambda: yandex_music.get_playlist_uid(session, "user", "1"),
            lambda: yandex_music.get_playlist_by_uuid(session, "uuid"),
            lambda: resolver.get_media_payload(session, "https://www.kinopoisk.ru/film/1/"),
            lambda: resolver.get_media_payload(session, "https://books.yandex.ru/audiobooks/id"),
        ):
            try:
                await coro()
            except asyncio.CancelledError:
                pass
            else:
                raise AssertionError("Cancellation was swallowed")

    asyncio.run(test())


def test_cancel_hdmi_requests():
    async def test():
        entity = FakeYandexStation()
        entity.device["quasar_info"]["platform"] = "yandexstation"
        entity._attr_source_list = None
        entity.quasar.get_device_config = AsyncMock(side_effect=asyncio.CancelledError)

        try:
            await hdmi.init_hdmi_audio(entity)
        except asyncio.CancelledError:
            pass
        else:
            raise AssertionError("Cancellation was swallowed")

        entity.hdmi_audio = False
        entity._attr_source = "HDMI"
        try:
            await hdmi.sync_hdmi_audio(entity)
        except asyncio.CancelledError:
            pass
        else:
            raise AssertionError("Cancellation was swallowed")

    asyncio.run(test())
