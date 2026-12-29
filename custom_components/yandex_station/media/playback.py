from homeassistant.components import media_source

from ..core import stream
from . import commands, resolver


async def get_url_payload(
    station, media_type: str, media_id: str, extra: dict
) -> dict | None:
    metadata = dict(extra.get("metadata") or {})
    # We use metadata to pass current media_id to speaker's state
    # This will allow Music Assistant to sync it's state with the speaker
    # Thanks to https://github.com/AlexxIT/YandexStation/pull/809
    metadata["id"] = media_id

    # Media Source to aac/flac/m3u8/mp3/mp4/wav/gif
    # audio/mpeg media-source://media_source/local/esh.mp3 {}
    if media_source.is_media_source_id(media_id):
        sourced_media = await media_source.async_resolve_media(
            station.hass, media_id, station.entity_id
        )
        # We use the sourced_media.url (relative) to reduce the link size
        media_id = sourced_media.url
        # Pass resolved media_id as title to speaker state
        metadata.setdefault("title", media_id)
        # We will resolve this later.
        payload = None

    # Music Assistant streaming mp3 url
    # http://192.168.1.123:8097/single/***/media_player.yandex_station/***/media_player.yandex_station.mp3
    elif media_id.endswith(f"/{station.entity_id}.mp3"):
        # Disabling SEEK becase MA source uses single streaming link
        metadata["duration"] = None

        # We wan't using stream proxy for MA source
        payload = commands.audio_play_command(media_id, "mp3", metadata)

    # Yandex Music, Kinopoisk, YouTube, etc.
    else:
        # Return None if none of this
        payload = await resolver.get_media_payload(station.quasar.session, media_id)

    # Any url, direct (http) or relative (from media source)
    if not payload:
        if media_type.startswith("stream."):
            ext = media_type[7:]  # manual file extension
        else:
            ext = stream.get_ext(media_id)  # auto detect extension

        if not ext and media_id.startswith("http"):
            # Get ext via HEAD or GET requests
            ext = await stream.get_content_type(station.hass, media_id)

        payload = commands.get_stream_url(media_id, ext, metadata)

    return payload
