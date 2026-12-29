import re

from homeassistant.components import media_source

from ..api.music import get_playlist_by_uuid, get_playlist_uid
from ..api.session import YandexSession
from . import commands, stream
from .commands import play_video_by_descriptor


RE_MEDIA = {
    "youtube": re.compile(
        r"https://(?:youtu\.be/|www\.youtube\.com/.+?v=)([0-9A-Za-z_-]{11})"
    ),
    "kinopoisk": re.compile(r"https://hd\.kinopoisk\.ru/.*([0-9a-z]{32})"),
    "strm": re.compile(r"https://yandex.ru/efir\?.*stream_id=([^&]+)"),
    "music.yandex.playlist": re.compile(
        r"https://music\.yandex\.[a-z]+/users/(.+?)/playlists/(\d+)"
    ),
    "music.yandex.playlist.uuid": re.compile(
        r"https://music\.yandex\.[a-z]+/playlists/([^/]+)"
    ),
    "music.yandex": re.compile(
        r"https://music\.yandex\.[a-z]+/.*(artist|track|album)/(\d+)"
    ),
    "kinopoisk.id": re.compile(r"https?://www\.kinopoisk\.ru/film/(\d+)/"),
    "yavideo": re.compile(
        r"(https?://ok\.ru/video/\d+|https?://vk.com/video-?[0-9_]+)"
    ),
    "vk": re.compile(r"https://vk\.com/.*(video-?[0-9_]+)"),
    "bookmate": re.compile(r"https://books\.yandex\.ru/audiobooks/(\w+)"),
}


async def get_media_payload(session: YandexSession, media_id: str) -> dict | None:
    for k, v in RE_MEDIA.items():
        if m := v.search(media_id):
            if k in ("youtube", "kinopoisk", "strm", "yavideo"):
                return play_video_by_descriptor(k, m[1])

            elif k == "vk":
                url = f"https://vk.com/{m[1]}"
                return play_video_by_descriptor("yavideo", url)

            elif k == "music.yandex.playlist":
                if uid := await get_playlist_uid(session, m[1], m[2]):
                    return {
                        "command": "playMusic",
                        "type": "playlist",
                        "id": f"{uid}:{m[2]}",
                    }

            elif k == "music.yandex.playlist.uuid":
                if playlist := await get_playlist_by_uuid(session, m[1]):
                    return {
                        "command": "playMusic",
                        "type": "playlist",
                        "id": f"{playlist['owner']['uid']}:{playlist['kind']}",
                    }

            elif k == "music.yandex":
                return {
                    "command": "playMusic",
                    "type": m[1],
                    "id": m[2],
                }

            elif k == "kinopoisk.id":
                try:
                    r = await session.get(
                        "https://ott-widget.kinopoisk.ru/ott/api/kp-film-status/",
                        params={"kpFilmId": m[1]},
                    )
                    resp = await r.json()
                    return play_video_by_descriptor("kinopoisk", resp["uuid"])

                except Exception:
                    return None

            elif k == "bookmate":
                try:
                    r = await session.post(
                        "https://api-gateway-rest.bookmate.yandex.net/audiobook/album",
                        json={"audiobook_uuid": m[1]},
                    )
                    resp = await r.json()
                    return {
                        "command": "playMusic",
                        "type": "album",
                        "id": resp["album_id"],
                    }
                except Exception:
                    return None

    return None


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
        payload = await get_media_payload(station.quasar.session, media_id)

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
