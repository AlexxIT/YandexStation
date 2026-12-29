import asyncio
from types import SimpleNamespace
from unittest.mock import AsyncMock, Mock, call, patch

from homeassistant.components.media_player import MediaPlayerState, MediaType
from homeassistant.const import CONTENT_TYPE_MULTIPART

from custom_components.yandex_station import camera
from custom_components.yandex_station.hass import lyrics
from custom_components.yandex_station.media import lyrics as lyrics_stream
from custom_components.yandex_station.media.mjpeg import write_to_mjpeg_stream


def make_camera(entity=None):
    device = {
        "name": "Station",
        "quasar_info": {"device_id": "id"},
        "entity": entity,
    }
    result = lyrics.YandexLyrics(SimpleNamespace(session=object()), device)
    result.hass = SimpleNamespace()
    return result


def test_lyrics_camera_exports():
    assert camera.YandexLyrics is lyrics.YandexLyrics
    assert camera.RE_LYRICS is lyrics_stream.RE_LYRICS
    assert camera.write_to_mjpeg_stream is write_to_mjpeg_stream


def test_mjpeg_frame():
    async def test():
        response = SimpleNamespace(write=AsyncMock())
        await write_to_mjpeg_stream(response, b"jpeg")

        frame = (
            b"--frameboundary\r\nContent-Type: image/jpeg\r\nContent-Length: 4\r\n"
            b"\r\njpeg\r\n"
        )
        assert response.write.await_args_list == [call(frame), call(frame)]

    asyncio.run(test())


def test_lyrics_and_cover_cache():
    async def test():
        entity = SimpleNamespace(
            media_content_id="first",
            media_content_type=MediaType.MUSIC,
            media_image_url="https://example.test/cover.jpg",
            media_title="Title",
            media_artist="Artist",
        )
        cam = make_camera()
        assert await cam.get_cover() is None
        assert await cam.get_lyrics() is None
        cam.device["entity"] = entity
        response = SimpleNamespace(read=AsyncMock(return_value=b"source"))
        session = SimpleNamespace(get=AsyncMock(return_value=response))

        with (
            patch.object(lyrics, "async_get_clientsession", return_value=session),
            patch.object(lyrics, "draw_cover", return_value=b"cover") as draw,
            patch.object(lyrics, "get_lyrics", new=AsyncMock(return_value="test")) as get,
        ):
            assert await cam.async_camera_image() == b"cover"
            assert await cam.get_cover() == b"cover"
            assert await cam.get_lyrics() == "test"
            assert await cam.get_lyrics() == "test"

            session.get.assert_awaited_once_with(entity.media_image_url, timeout=15)
            draw.assert_called_once_with("Title", "Artist", b"source")
            get.assert_awaited_once_with(cam.quasar.session, "first")

            entity.media_content_id = "second"
            entity.media_content_type = MediaType.TVSHOW
            entity.media_image_url = None
            assert await cam.get_cover() is None
            assert await cam.get_lyrics() is None
            get.assert_awaited_once_with(cam.quasar.session, "first")
            session.get.assert_awaited_once()

    asyncio.run(test())


def test_timed_lyrics_frames():
    async def test():
        entity = SimpleNamespace(
            media_content_id="track",
            media_position=0.5,
            media_duration=10,
            state=MediaPlayerState.PAUSED,
        )
        cam = make_camera(entity)
        response = SimpleNamespace(write=AsyncMock())
        positions = iter((1.5, 3.5, None))

        async def advance(delay):
            assert delay == 1
            if (position := next(positions)) is None:
                entity.media_content_id = "next"
            else:
                entity.media_position = position

        # Synthetic text; no music service or image rendering is used.
        with (
            patch.object(lyrics_stream, "draw_lyrics", return_value=b"frame") as draw,
            patch.object(lyrics_stream.asyncio, "sleep", side_effect=advance),
        ):
            await cam.handle_lyrics(
                response, "[00:01.00] line one\n[00:03.00] line two", "track"
            )

        assert draw.call_args_list == [
            call(None, "line one"),
            call("line one", "line two"),
            call("line two", None),
        ]
        assert response.write.await_count == 6

    asyncio.run(test())


def test_cover_frame_waits_for_content_change():
    async def test():
        entity = SimpleNamespace(media_content_id="track")
        cam = make_camera(entity)
        response = SimpleNamespace(write=AsyncMock())

        async def advance(delay):
            assert delay == 1
            entity.media_content_id = "next"

        with patch.object(lyrics_stream.asyncio, "sleep", side_effect=advance) as sleep:
            await cam.handle_cover(response, b"cover", "track")

        assert sleep.call_count == 1
        assert response.write.await_count == 2

    asyncio.run(test())


def test_stream_client_cleanup():
    async def test():
        cam = make_camera()
        cam._async_write_ha_state = Mock()
        cam.get_lyrics = AsyncMock(return_value="test")
        cam.lyrics_content_id = "track"
        cam.handle_lyrics = AsyncMock(side_effect=asyncio.CancelledError)
        request = object()
        response = SimpleNamespace(prepare=AsyncMock())

        with patch.object(lyrics.web, "StreamResponse", return_value=response):
            try:
                await cam.handle_async_mjpeg_stream(request)
            except asyncio.CancelledError:
                pass
            else:
                raise AssertionError("Cancellation was swallowed")

        response.prepare.assert_awaited_once_with(request)
        assert response.content_type == CONTENT_TYPE_MULTIPART.format("--frameboundary")
        cam.handle_lyrics.assert_awaited_once_with(response, "test", "track")
        assert cam.stream_clients == 0
        assert cam._attr_is_streaming is False
        assert cam._async_write_ha_state.call_count == 2

    asyncio.run(test())
