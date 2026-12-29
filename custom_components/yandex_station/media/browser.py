from homeassistant.components import media_source
from homeassistant.components.media_player import (
    BrowseMedia,
    MediaClass,
    MediaPlayerEntity,
    MediaType,
)
from homeassistant.components.media_source.models import BrowseMediaSource
from yarl import URL

from ..hass.const import DATA_CONFIG, DOMAIN


MEDIA_DEFAULT = [
    {
        "title": "Произнеси текст",
        "media_content_type": "text",
        "thumbnail": "https://brands.home-assistant.io/_/tts/icon.png",
    },
    {
        "title": "Выполни команду",
        "media_content_type": "command",
        "thumbnail": "https://brands.home-assistant.io/_/automation/icon.png",
    },
    {
        "title": "Медиа",
        "thumbnail": "https://brands.home-assistant.io/_/media_source/logo.png",
        "domain": "media_source",
    },
]


# noinspection PyAbstractClass
class YandexSource(BrowseMediaSource):
    def __init__(self, **kwargs):
        query = {}
        if kwargs.get("media_content_id"):
            query["message"] = kwargs.pop("media_content_id")
            kwargs.setdefault("can_expand", False)
        if kwargs.get("media_content_type"):
            query["type"] = kwargs.pop("media_content_type")
        if kwargs.get("template"):
            query["template"] = template = kwargs.pop("template")
            kwargs.setdefault("can_expand", "message" in template)
        if kwargs.get("extra"):
            extra = kwargs.pop("extra")
            query["volume_level"] = extra["volume_level"]
        if query:
            kwargs["identifier"] = (
                DOMAIN + "/" + encode_media_source(query)
            )

        kwargs = {
            "domain": "tts",  # will show message/say dialog
            "identifier": None,
            "media_class": MediaClass.APP,  # needs for icon
            "media_content_type": MediaType.APP,  # important for HA v2025.6
            "can_play": False,  # show play button in
            "can_expand": True,  # true - show window with text input
            **kwargs,  # override all default values
        }
        super().__init__(**kwargs)


# noinspection PyAbstractClass
class MediaBrowser(MediaPlayerEntity):
    media_cache: list = None

    async def async_browse_media(
        self,
        media_content_type: str = None,
        media_content_id: str = None,
    ) -> BrowseMedia:
        if not MediaBrowser.media_cache:
            conf = self.hass.data[DOMAIN][DATA_CONFIG]
            conf = conf.get("media_source") or MEDIA_DEFAULT
            MediaBrowser.media_cache = [YandexSource(**item) for item in conf]

        if media_content_id:
            if not media_content_id.startswith("media-source://tts"):
                return await media_source.async_browse_media(
                    self.hass, media_content_id
                )

            for media in MediaBrowser.media_cache:
                if media.media_content_id == media_content_id:
                    return media

        return BrowseMediaSource(
            title=self.name,
            children=MediaBrowser.media_cache,
            domain=None,
            identifier=None,
            media_class=None,
            media_content_type=None,
            can_play=False,
            can_expand=True,
        )


def encode_media_source(query: dict) -> str:
    """Convert message param as URL query and all other params as hex path."""
    if "message" in query:
        message = query.pop("message")
        return f"{encode_media_source(query)}?message={message}"
    return URL.build(query=query).query_string.encode().hex()


def decode_media_source(media_id: str) -> dict:
    url = URL(media_id)
    try:
        url = URL(f"?{bytes.fromhex(url.name).decode()}&{url.query_string}")
    except Exception:
        pass
    query = dict(url.query)
    query.pop("", None)  # remove empty key in new python versions
    return query
