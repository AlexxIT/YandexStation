import asyncio
from datetime import datetime
from types import SimpleNamespace
from unittest.mock import AsyncMock, MagicMock, Mock, patch

from homeassistant.components import media_source

from custom_components.yandex_station.media import browser, commands, stream
from custom_components.yandex_station.media.stream import get_ext
from custom_components.yandex_station.hass.shopping_list import RE_SHOPPING


def test_media_source():
    query1 = {"template": "{{message}}"}
    id1 = browser.encode_media_source(query1)
    assert id1 == "74656d706c6174653d7b7b6d6573736167657d7d"

    query2 = {"message": "Привет?!"}
    id2 = browser.encode_media_source({**query2})
    assert id2 == "?message=Привет?!"

    id3 = browser.encode_media_source(query1 | query2)
    assert id3 == id1 + id2

    media_id = media_source.generate_media_source_id("tts", id1)
    assert browser.decode_media_source(media_id) == query1

    media_id = media_source.generate_media_source_id("tts", id2)
    assert browser.decode_media_source(media_id) == query2

    media_id = media_source.generate_media_source_id("tts", id1 + id2)
    assert browser.decode_media_source(media_id) == query1 | query2


def test_parse_date():
    s1 = "Tue, 16 Jan 2024 04:57:06 GMT"  # RFC 822
    s2 = "2024-01-16T04:57:05Z"  # RFC 3339
    d1 = datetime.strptime(s1, "%a, %d %b %Y %H:%M:%S %Z")
    d2 = datetime.strptime(s2, "%Y-%m-%dT%H:%M:%SZ")
    dt = (d1 - d2).total_seconds()
    assert dt < 5


def test_shopping_list():
    s = "В вашем списке покупок сейчас лежит 3 товара:\n1) хлеб\n2) 3 йогурта\n3) колбаса"
    m = RE_SHOPPING.findall(s)
    assert m == ["хлеб", "3 йогурта", "колбаса"]


def test_fix_dialog_text():
    src = '<speaker effect="megaphone">Ехал Грека через реку <speaker effect="-">видит Грека в реке рак'
    dst = '<speaker effect="megaphone">ЕХАЛ ГРЕКА ЧЕРЕЗ РЕКУ <speaker effect="-">ВИДИТ ГРЕКА В РЕКЕ РАК'
    assert commands.fix_dialog_text(src) == dst


def test_ext():
    ext = get_ext("https://example/test/song.mp3?a=b#c=d")
    assert ext == "mp3"

    ext = get_ext("https://listen10.myradio24.com/atmo")
    assert ext is None

def test_stream_upstream_errors():
    async def test():
        request = SimpleNamespace(headers={})
        view = SimpleNamespace(
            get_url=lambda url: url,
            session=SimpleNamespace(
                get=Mock(side_effect=OSError),
                head=Mock(side_effect=TimeoutError),
            ),
        )

        with (
            patch.object(
                stream.jwt, "decode", return_value={"url": "https://example.test"}
            ),
            patch.object(stream, "get_hls", new=AsyncMock(side_effect=TimeoutError)),
        ):
            for method, ext, status in (
                (stream.StreamView.get, "m3u8", 504),
                (stream.StreamView.get, "mp3", 502),
                (stream.StreamView.head, "mp3", 504),
                (stream.StreamView.get, "unknown", 404),
            ):
                assert (await method(view, request, "token", ext)).status == status

    asyncio.run(test())


def test_stream_error_after_headers():
    async def test():
        upstream = MagicMock(status=200, headers={})
        upstream.__aenter__.return_value = upstream
        upstream.content.readany = AsyncMock(side_effect=[b"data", TimeoutError])
        view = SimpleNamespace(
            get_url=lambda url: url,
            session=SimpleNamespace(get=Mock(return_value=upstream)),
        )
        response = SimpleNamespace(
            force_close=Mock(), prepare=AsyncMock(), write=AsyncMock(), prepared=True
        )

        with (
            patch.object(
                stream.jwt, "decode", return_value={"url": "https://example.test"}
            ),
            patch.object(stream.web, "StreamResponse", return_value=response),
        ):
            result = await stream.StreamView.get(
                view, SimpleNamespace(headers={}), "token", "mp3"
            )

        assert result is response
        response.prepare.assert_awaited_once()
        response.write.assert_awaited_once_with(b"data")
        upstream.__aexit__.assert_awaited_once()

    asyncio.run(test())

def test_stream_hls_error_releases_response():
    async def test():
        upstream = MagicMock(raise_for_status=Mock(side_effect=OSError))
        upstream.__aenter__.return_value = upstream
        session = SimpleNamespace(get=Mock(return_value=upstream))
        view = SimpleNamespace(get_url=lambda url: url, session=session)

        with patch.object(
            stream.jwt, "decode", return_value={"url": "https://example.test"}
        ):
            response = await stream.StreamView.get(
                view, SimpleNamespace(headers={}), "token", "m3u8"
            )

        assert response.status == 502
        upstream.text.assert_not_called()
        upstream.__aexit__.assert_awaited_once()

    asyncio.run(test())


def test_stream_cancellation():
    async def test():
        view = SimpleNamespace(
            get_url=lambda url: url,
            session=SimpleNamespace(get=Mock(side_effect=asyncio.CancelledError)),
        )
        with patch.object(
            stream.jwt, "decode", return_value={"url": "https://example.test"}
        ):
            try:
                await stream.StreamView.get(
                    view, SimpleNamespace(headers={}), "token", "mp3"
                )
            except asyncio.CancelledError:
                pass
            else:
                raise AssertionError("Cancellation swallowed")

    asyncio.run(test())
