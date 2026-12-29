from aiohttp import web
from homeassistant.components.camera import Camera
from homeassistant.components.media_player import MediaType
from homeassistant.const import CONTENT_TYPE_MULTIPART
from homeassistant.helpers.aiohttp_client import async_get_clientsession
from homeassistant.helpers.entity import DeviceInfo
from homeassistant.util import slugify

from ..api.music import get_lyrics
from ..api.quasar import YandexQuasar
from ..media import lyrics as lyrics_stream
from ..media.image import draw_cover, draw_none
from ..station.speaker import YandexStation
from .const import DOMAIN


class YandexLyrics(Camera):
    _attr_entity_registry_enabled_default = False

    stream_clients: int = 0

    def __init__(self, quasar: YandexQuasar, device: dict):
        super().__init__()
        self.quasar = quasar
        self.device = device

        self._attr_device_info = DeviceInfo(
            identifiers={(DOMAIN, device["quasar_info"]["device_id"])},
            name=self.device["name"],
        )
        self._attr_name = device["name"] + " Текст"
        self._attr_unique_id = device["quasar_info"]["device_id"] + f"_lyrics"

        self.entity_id = f"camera.yandex_station_{slugify(self._attr_unique_id)}"

    async def async_camera_image(
        self, width: int | None = None, height: int | None = None
    ) -> bytes | None:
        return await self.get_cover()

    async def handle_async_mjpeg_stream(
        self, request: web.Request
    ) -> web.StreamResponse | None:
        response = web.StreamResponse()
        response.content_type = CONTENT_TYPE_MULTIPART.format("--frameboundary")
        await response.prepare(request)

        try:
            if self.stream_clients == 0:
                self._attr_is_streaming = True
                self._async_write_ha_state()
            self.stream_clients += 1

            while True:
                if lyrics := await self.get_lyrics():
                    await self.handle_lyrics(response, lyrics, self.lyrics_content_id)
                    continue

                if cover := await self.get_cover():
                    await self.handle_cover(response, cover, self.cover_content_id)
                    continue

                await self.handle_cover(response, draw_none(), self.cover_content_id)

        finally:
            self.stream_clients -= 1
            if self.stream_clients == 0:
                self._attr_is_streaming = False
                self._async_write_ha_state()

        return response

    async def handle_lyrics(
        self, response: web.StreamResponse, lyrics: str, content_id: str
    ):
        return await lyrics_stream.handle_lyrics(self, response, lyrics, content_id)

    async def handle_cover(
        self, response: web.StreamResponse, image: bytes, content_id: str
    ):
        return await lyrics_stream.handle_cover(self, response, image, content_id)

    cover: bytes | None = None
    cover_content_id: str = None

    async def get_cover(self) -> bytes | None:
        entity: YandexStation = self.device.get("entity")
        if not entity:
            return None

        if self.cover_content_id != entity.media_content_id:
            if entity.media_image_url:
                session = async_get_clientsession(self.hass)
                r = await session.get(entity.media_image_url, timeout=15)
                image = await r.read()

                self.cover = draw_cover(entity.media_title, entity.media_artist, image)
            else:
                self.cover = None

            self.cover_content_id = entity.media_content_id

        return self.cover

    lyrics: str | None = None
    lyrics_content_id: str = None

    async def get_lyrics(self) -> str | None:
        entity: YandexStation = self.device.get("entity")
        if not entity:
            return None

        if self.lyrics_content_id != entity.media_content_id:
            if entity.media_content_type == MediaType.MUSIC:
                self.lyrics = await get_lyrics(
                    self.quasar.session, entity.media_content_id
                )
            else:
                self.lyrics = None

            self.lyrics_content_id = entity.media_content_id

        return self.lyrics
