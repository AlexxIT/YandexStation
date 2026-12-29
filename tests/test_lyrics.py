import asyncio
from types import SimpleNamespace
from unittest.mock import AsyncMock, MagicMock, Mock, call, patch

from homeassistant.components.media_player import MediaPlayerState, MediaType
from homeassistant.const import CONTENT_TYPE_MULTIPART

from custom_components.yandex_station import camera


def make_camera(entity=None):
    device = {
        "name": "Station",
        "quasar_info": {"device_id": "id"},
        "entity": entity,
    }
    result = camera.YandexLyrics(SimpleNamespace(session=object()), device)
    result.hass = SimpleNamespace()
    return result


def test_lyrics_pattern():
    assert camera.RE_LYRICS.findall("[00:01.00] line one") == [
        ("00", "01", "00", "line one")
    ]


def test_mjpeg_frame():
    async def test():
        response = SimpleNamespace(write=AsyncMock())
        await camera.write_to_mjpeg_stream(response, b"jpeg")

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
        response = MagicMock(read=AsyncMock(return_value=b"source"))
        response.__aenter__.return_value = response
        session = SimpleNamespace(get=Mock(return_value=response))

        with (
            patch.object(camera, "async_get_clientsession", return_value=session),
            patch.object(camera, "draw_cover", return_value=b"cover") as draw,
            patch.object(camera, "get_lyrics", new=AsyncMock(return_value="test")) as get,
        ):
            assert await cam.async_camera_image() == b"cover"
            assert await cam.get_cover() == b"cover"
            assert await cam.get_lyrics() == "test"
            assert await cam.get_lyrics() == "test"

            session.get.assert_called_once_with(entity.media_image_url, timeout=15)
            response.__aexit__.assert_awaited_once()
            draw.assert_called_once_with("Title", "Artist", b"source")
            get.assert_awaited_once_with(cam.quasar.session, "first")

            entity.media_content_id = "second"
            entity.media_content_type = MediaType.TVSHOW
            entity.media_image_url = None
            assert await cam.get_cover() is None
            assert await cam.get_lyrics() is None
            get.assert_awaited_once_with(cam.quasar.session, "first")
            session.get.assert_called_once()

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
            patch.object(camera, "draw_lyrics", return_value=b"frame") as draw,
            patch.object(camera.asyncio, "sleep", side_effect=advance),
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

        with patch.object(camera.asyncio, "sleep", side_effect=advance) as sleep:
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

        with patch.object(camera.web, "StreamResponse", return_value=response):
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

def test_lyrics_unavailable_falls_back_to_cover():
    async def test():
        for entity, lyrics in (
            (None, "[00:01.00] line one"),
            (
                SimpleNamespace(media_position=None, media_content_id="track"),
                "[00:01.00] line one",
            ),
            (SimpleNamespace(media_position=0, media_content_id="track"), "invalid"),
        ):
            cam = make_camera(entity)
            cam._async_write_ha_state = Mock()
            cam.lyrics_content_id = "track"
            # A second iteration without sleeping is a regression.
            cam.get_lyrics = AsyncMock(side_effect=[lyrics, AssertionError("busy loop")])
            cam.get_cover = AsyncMock(return_value=b"cover")
            response = SimpleNamespace(prepare=AsyncMock(), write=AsyncMock())

            with (
                patch.object(camera.web, "StreamResponse", return_value=response),
                patch.object(
                    camera.asyncio, "sleep", side_effect=asyncio.CancelledError
                ) as sleep,
            ):
                try:
                    await cam.handle_async_mjpeg_stream(object())
                except asyncio.CancelledError:
                    pass
                else:
                    raise AssertionError("Cancellation was swallowed")

            sleep.assert_awaited_once_with(1)
            assert response.write.await_count == 2
            assert cam.stream_clients == 0

    asyncio.run(test())


def test_lyrics_position_disappears():
    async def test():
        entity = SimpleNamespace(
            media_content_id="track",
            media_position=1,
            state=MediaPlayerState.PAUSED,
        )
        cam = make_camera(entity)
        response = SimpleNamespace(write=AsyncMock())

        async def advance(delay):
            entity.media_position = None

        with (
            patch.object(camera, "draw_lyrics", return_value=b"frame") as draw,
            patch.object(camera.asyncio, "sleep", side_effect=advance) as sleep,
        ):
            assert not await cam.handle_lyrics(
                response, "[00:01.00] line one\n[00:03.00] line two", "track"
            )

        draw.assert_called_once_with("line one", "line two")
        sleep.assert_awaited_once_with(1)

    asyncio.run(test())


def test_cover_without_entity():
    async def test():
        cam = make_camera()
        response = SimpleNamespace(write=AsyncMock())
        with patch.object(camera.asyncio, "sleep", new=AsyncMock()) as sleep:
            await cam.handle_cover(response, b"cover", None)

        sleep.assert_awaited_once_with(1)
        assert response.write.await_count == 2

    asyncio.run(test())


def test_snapshot_releases_response_on_error():
    async def test():
        entity = SimpleNamespace(
            device={"parameters": {"snapshot_url": "https://example.test"}},
            quasar=SimpleNamespace(),
        )
        response = MagicMock(read=AsyncMock(side_effect=OSError))
        response.__aenter__.return_value = response
        entity.quasar.session = SimpleNamespace(get=AsyncMock(return_value=response))

        assert await camera.YandexSnapshotCamera.async_camera_image(entity) is None
        response.__aexit__.assert_awaited_once()

    asyncio.run(test())

def test_lyrics_track_changes_during_request():
    async def test():
        entity = SimpleNamespace(
            media_content_id="first", media_content_type=MediaType.MUSIC
        )
        cam = make_camera(entity)

        async def fetch(session, content_id):
            if content_id == "first":
                # A second client fetched the new track before the first finished.
                entity.media_content_id = "second"
                assert await cam.get_lyrics() == "second lyrics"
            return f"{content_id} lyrics"

        with patch.object(camera, "get_lyrics", side_effect=fetch) as get:
            assert await cam.get_lyrics() is None
            assert await cam.get_lyrics() == "second lyrics"
            assert get.await_count == 2

        assert cam.lyrics_content_id == "second"

    asyncio.run(test())


def test_cover_track_changes_during_request():
    async def test():
        entity = SimpleNamespace(
            media_content_id="first",
            media_image_url="https://example.test/first.jpg",
            media_title="First",
            media_artist="Artist",
        )
        cam = make_camera(entity)

        async def read():
            entity.media_content_id = "second"
            entity.media_image_url = "https://example.test/second.jpg"
            entity.media_title = "Second"
            return b"first image"

        first = MagicMock(read=AsyncMock(side_effect=read))
        second = MagicMock(read=AsyncMock(return_value=b"second image"))
        first.__aenter__.return_value = first
        second.__aenter__.return_value = second
        session = SimpleNamespace(get=Mock(side_effect=(first, second)))

        with (
            patch.object(camera, "async_get_clientsession", return_value=session),
            patch.object(camera, "draw_cover", return_value=b"second cover") as draw,
        ):
            assert await cam.get_cover() is None
            draw.assert_not_called()
            assert await cam.get_cover() == b"second cover"
            assert await cam.get_cover() == b"second cover"
            draw.assert_called_once_with("Second", "Artist", b"second image")

        assert cam.cover_content_id == "second"
        assert session.get.call_count == 2
        first.__aexit__.assert_awaited_once()

    asyncio.run(test())


def test_stream_retries_lyrics_after_track_change():
    async def test():
        entity = SimpleNamespace(
            media_content_id="first", media_content_type=MediaType.MUSIC
        )
        cam = make_camera(entity)
        cam._async_write_ha_state = Mock()
        response = SimpleNamespace(prepare=AsyncMock())
        cam.get_cover = AsyncMock()
        cam.handle_lyrics = AsyncMock(side_effect=asyncio.CancelledError)

        async def fetch(session, content_id):
            if content_id == "first":
                entity.media_content_id = "second"
            return f"{content_id} lyrics"

        with (
            patch.object(camera, "get_lyrics", side_effect=fetch),
            patch.object(camera.web, "StreamResponse", return_value=response),
        ):
            try:
                await cam.handle_async_mjpeg_stream(object())
            except asyncio.CancelledError:
                pass
            else:
                raise AssertionError("Cancellation swallowed")

        cam.get_cover.assert_not_awaited()
        cam.handle_lyrics.assert_awaited_once_with(response, "second lyrics", "second")

    asyncio.run(test())
