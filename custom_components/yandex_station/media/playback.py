"""Play audio URLs on a locally connected station."""

from urllib.parse import urlsplit

from homeassistant.components import media_source
from homeassistant.components.media_player import async_process_play_media_url
from homeassistant.exceptions import HomeAssistantError

from . import commands


async def play_audio(station, media_type, url, extra=None):
    if not station.local:
        raise HomeAssistantError("Audio playback requires a local station connection")

    url = async_process_play_media_url(station.hass, url)
    parsed = urlsplit(url)

    if parsed.scheme not in ("http", "https") or not parsed.netloc:
        raise HomeAssistantError("Invalid audio URL")

    hls = parsed.path.lower().endswith(".m3u8") or media_type in (
        "application/vnd.apple.mpegurl",
        "application/x-mpegurl",
        "audio/mpegurl",
        "audio/x-mpegurl",
        "stream.m3u8",
    )

    extra = extra or {}
    metadata = dict(extra.get("metadata") or extra)

    await station.send(**commands.audio_play_command(url, hls, metadata))


async def play_media_source(station, media_id, extra=None):
    if not station.local:
        raise HomeAssistantError("Audio playback requires a local station connection")

    try:
        media = await media_source.async_resolve_media(
            station.hass, media_id, station.entity_id
        )
    except media_source.Unresolvable as exc:
        raise HomeAssistantError("Unable to resolve media source") from exc

    await play_audio(station, media.mime_type, media.url, extra)
