import asyncio
from typing import Optional

from homeassistant.components.media_player import (
    MediaPlayerDeviceClass,
    MediaPlayerEntityFeature,
)
from homeassistant.core import callback
from homeassistant.helpers.template import Template

from ..core import stream
from ..core.yandex_music import get_file_info
from ..hass import media as hass_media
from ..media import commands
from .base import YandexStationBase
from .hdmi import SOURCE_STATION


class YandexStation(YandexStationBase):
    # {name: entity_id} pairs
    sync_sources: dict = None

    sync_enabled: bool = False

    sync_id: Optional[str] = None
    sync_playing: Optional[bool] = None
    sync_volume: Optional[float] = None
    sync_mute: Optional[bool] = None

    async def init_local_mode(self):
        await super().init_local_mode()

        # init sources only once
        if self.sync_sources is not None:
            return

        self.sync_sources = {
            src["name"]: src.copy()
            for src in hass_media.get_media_players(self.hass, self.entity_id)
        }

        if not self.sync_sources:
            return

        if not self._attr_source_list:
            self._attr_device_class = MediaPlayerDeviceClass.TV
            self._attr_source_list = [SOURCE_STATION]
            self._attr_source = SOURCE_STATION

        self._attr_source_list += list(self.sync_sources.keys())

    async def async_select_source(self, source: str):
        if self.sync_mute is True:
            # включаем звук колонке, если выключали его
            self.hass.create_task(self.async_mute_volume(False))

        if self.sync_playing:
            # сбрасываем синхронизацию
            self.sync_playing = self.sync_id = self.sync_volume = self.sync_mute = None
            # останавливаем внешний медиаплеер
            self.sync_service_call("media_pause")

        await super().async_select_source(source)

        if self.sync_sources and (source := self.sync_sources.get(source)):
            self.sync_enabled = True
            if "platform" not in source:
                if entity := hass_media.get_entity(self.hass, source["entity_id"]):
                    source["platform"] = entity.platform.platform_name
        else:
            self.sync_enabled = False

    async def async_media_seek(self, position):
        await super().async_media_seek(position)

        if self.sync_enabled:
            entity_id = self.sync_sources[self._attr_source]["entity_id"]
            if entity := hass_media.get_entity(self.hass, entity_id):
                if entity.supported_features & MediaPlayerEntityFeature.SEEK:
                    await self.hass.services.async_call(
                        "media_player",
                        "media_seek",
                        {"entity_id": entity_id, "seek_position": position},
                    )

    @callback
    def async_set_state(self, data: dict):
        super().async_set_state(data)

        if not self.sync_enabled or data is None or "playerState" not in data["state"]:
            return

        state = data["state"]
        player_state = state["playerState"]

        if self.sync_playing != data["state"]["playing"]:
            self.sync_playing = data["state"]["playing"]
            if self.sync_playing:
                if self.sync_id == player_state["id"]:
                    # продолжаем играть, если ID не изменился
                    self.sync_service_call("media_play")
            else:
                # останавливаем, если ничего не играет
                self.sync_service_call("media_pause")

        # Состояние проверяем для исправления бага Станция Макс 2020
        # https://github.com/AlexxIT/YandexStation/issues/819
        # https://github.com/AlexxIT/YandexStation/issues/835
        if self.sync_id != player_state["id"] and data["state"]["playing"]:
            self.sync_id = player_state["id"]
            self.hass.create_task(self.sync_play_media(data))

        if state["volume"] and self.sync_volume != state["volume"]:
            self.sync_volume = state["volume"]
            self.sync_mute = None
            self.sync_service_call("volume_set", volume_level=state["volume"])

        # если музыка играет - глушим колонку Яндекса
        if self.sync_mute is True:
            # включаем громкость колонки, когда с ней разговариваем
            if state["aliceState"] != "IDLE":
                self.sync_mute = False
                self.hass.create_task(self.async_mute_volume(False))
        elif state["aliceState"] == "IDLE":
            self.sync_mute = True
            self.hass.create_task(self.async_mute_volume(True))

    async def sync_play_media(self, data: dict):
        self.debug("Sync state: play_media")

        source = self.sync_sources[self._attr_source]

        if source.get("platform") == "apple_tv":
            # For AirPlay receivers is not possible to change media_content_id, while
            # streaming to device is in progress. So we need to send media_stop command
            # to media_player instance and after streaming is stopped we can send to
            # device new media_content_id. If we don't do this we got error "already
            # streaming to device".
            # Error provided by pyatv component https://github.com/postlund/pyatv
            await self.hass.services.async_call(
                "media_player",
                "media_stop",
                {"entity_id": source["entity_id"]},
            )
            # After command is sended, we need to wait while receiver accept command and
            # stop streaming.
            await asyncio.sleep(1)

        try:
            player_state = data["state"]["playerState"]

            if player_state["type"] == "FmRadio":
                info = commands.get_radio_info(data)
            else:
                info = await get_file_info(
                    self.quasar.session,
                    player_state["id"],
                    source.get("quality", "lossless"),
                    source.get("codecs", "mp3"),
                )

            data = {
                "media_content_id": stream.get_url(info["url"], info["codec"]),
                "media_content_type": source.get("media_content_type", "music"),
                "entity_id": source["entity_id"],
            }

            if source.get("platform") == "cast":
                if data["media_content_id"].endswith(".m3u8"):
                    data["media_content_type"] = "application/vnd.apple.mpegurl"

                data["extra"] = {
                    "stream_type": "BUFFERED",
                    "metadata": {
                        "metadataType": 3,
                        "title": self._attr_media_title,
                        "artist": self._attr_media_artist,
                        "images": [{"url": self._attr_media_image_url}],
                    },
                }

        except Exception as e:
            self.debug("Failed to get track url: " + str(e))
            return

        await self.async_media_seek(0)
        await self.hass.services.async_call("media_player", "play_media", data)

    def sync_service_call(self, service: str, **kwargs):
        source = self.sync_sources[self._attr_source]

        kwargs["entity_id"] = source["entity_id"]

        if service == "volume_set" and "sync_volume" in source:
            if source["sync_volume"] is False:
                return
            if isinstance(source["sync_volume"], str):
                source["sync_volume"] = Template(source["sync_volume"], self.hass)
            if isinstance(source["sync_volume"], Template):
                v = source["sync_volume"].async_render(kwargs, False)
                kwargs["volume_level"] = float(v)

        self.debug(f"Sync state: {service}")

        self.hass.create_task(
            self.hass.services.async_call("media_player", service, kwargs)
        )
