import asyncio
import re
from datetime import datetime, timezone
from typing import TYPE_CHECKING

from aiohttp import web
from homeassistant.components.media_player import MediaPlayerState

from .image import draw_lyrics, draw_none
from .mjpeg import write_to_mjpeg_stream

if TYPE_CHECKING:
    from ..station.speaker import YandexStation


RE_LYRICS = re.compile(
    r"^\[([0-9]{2}):([0-9]{2})\.([0-9]{2})] (.+)$", flags=re.MULTILINE
)


async def handle_lyrics(
    camera, response: web.StreamResponse, lyrics: str, content_id: str
):
    entity: YandexStation = camera.device.get("entity")
    if entity.media_position is None:
        return

    times: list[float] = []
    lines: list[str] = []
    for line in RE_LYRICS.findall(lyrics):
        ts = int(line[0]) * 60 + int(line[1]) + int(line[2]) / 100
        times.append(ts)
        lines.append(line[3])

    lyric_pos = lyric_pos_next = 0

    while entity.media_content_id == content_id:
        media_position = entity.media_position
        if entity.state == MediaPlayerState.PLAYING:
            dt = datetime.now(timezone.utc) - entity.media_position_updated_at
            media_position += dt.total_seconds()
            delay = min(lyric_pos_next - media_position, 1)
        else:
            delay = 1

        if not (lyric_pos <= media_position < lyric_pos_next):
            if media_position < times[0]:
                lyric_pos = 0
                lyric_pos_next = times[0]
                image = draw_lyrics(None, lines[0])  # before first
            elif media_position > times[-1]:
                lyric_pos = times[-1]
                lyric_pos_next = entity.media_duration or 65535
                image = draw_lyrics(lines[-1], None)  # last
            else:
                for i, ts in enumerate(times):
                    if ts >= media_position:
                        lyric_pos = times[i - 1]
                        lyric_pos_next = ts
                        image = draw_lyrics(lines[i - 1], lines[i])
                        break
                else:
                    image = draw_none()

            await write_to_mjpeg_stream(response, image)

        await asyncio.sleep(delay)


async def handle_cover(
    camera, response: web.StreamResponse, image: bytes, content_id: str
):
    await write_to_mjpeg_stream(response, image)

    entity: YandexStation = camera.device.get("entity")
    while entity.media_content_id == content_id:
        await asyncio.sleep(1)
