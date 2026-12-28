import re

from ..core.yandex_music import get_playlist_by_uuid, get_playlist_uid
from ..core.yandex_session import YandexSession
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
