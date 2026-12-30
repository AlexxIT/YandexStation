"""Play audio URLs on a locally connected station."""

from typing import Any
from urllib.parse import urlsplit

from homeassistant.components import media_source
from homeassistant.components.media_player import async_process_play_media_url
from homeassistant.exceptions import HomeAssistantError

from . import commands
from ..station.speaker import YandexStation


async def play_audio(
    station: YandexStation,
    media_type: str,
    url: str,
    extra: dict[str, Any] | None = None,
    *,
    media_id: str | None = None,
) -> None:
    if not station.local:
        raise HomeAssistantError("Audio playback requires a local station connection")

    url = async_process_play_media_url(station.hass, url)
    parsed = urlsplit(url)

    if parsed.scheme not in ("http", "https") or not parsed.netloc:
        raise HomeAssistantError("Invalid audio URL")

    hls = media_type != "stream.mp3" and (
        parsed.path.lower().endswith(".m3u8")
        or media_type
        in (
            "application/vnd.apple.mpegurl",
            "application/x-mpegurl",
            "audio/mpegurl",
            "audio/x-mpegurl",
            "stream.m3u8",
        )
    )

    extra = extra or {}
    metadata = dict(extra.get("metadata") or extra)

    # Keep the original media ID, not the signed Home Assistant URL.
    # Music Assistant uses this to track the active stream.
    if media_id is not None:
        metadata.setdefault("id", media_id)

    await station.send(**commands.audio_play_command(url, hls, metadata))


async def play_media_source(
    station: YandexStation, media_id: str, extra: dict[str, Any] | None = None
) -> None:
    if not station.local:
        raise HomeAssistantError("Audio playback requires a local station connection")

    try:
        media = await media_source.async_resolve_media(
            station.hass, media_id, station.entity_id
        )
    except media_source.Unresolvable as exc:
        raise HomeAssistantError("Unable to resolve media source") from exc

    # TTS IDs can contain the message itself. Do not copy it to player state.
    if media_id.startswith("media-source://tts/"):
        media_id = None

    await play_audio(station, media.mime_type, media.url, extra, media_id=media_id)
