import asyncio
import logging
from typing import List, Optional

from homeassistant.components.media_player import (
    MediaPlayerDeviceClass,
    MediaPlayerEntityFeature,
)
from homeassistant.core import HomeAssistant, callback
from homeassistant.helpers.entity import Entity
from homeassistant.helpers.entity_component import EntityComponent
from homeassistant.helpers.template import Template

from ..api.music import get_file_info
from ..api.quasar import YandexQuasar
from ..hass.const import CONF_MEDIA_PLAYERS, DATA_CONFIG, DOMAIN
from ..media import commands, stream
from .base import YandexStationBase
from .controls import SOURCE_STATION


# Keep the existing logger name.
_LOGGER = logging.getLogger("custom_components.yandex_station.core.utils")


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
            for src in get_media_players(self.hass, self.entity_id)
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
                if entity := get_entity(self.hass, source["entity_id"]):
                    source["platform"] = entity.platform.platform_name
        else:
            self.sync_enabled = False

    async def async_media_seek(self, position):
        await super().async_media_seek(position)

        if self.sync_enabled:
            entity_id = self.sync_sources[self._attr_source]["entity_id"]
            if entity := get_entity(self.hass, entity_id):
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


# noinspection PyAbstractClass
class YandexModule(YandexStationBase):
    """YandexModule support only local control."""

    def __init__(self, quasar: YandexQuasar, device: dict):
        super().__init__(quasar, device)

        self._attr_available = False
        self._attr_should_poll = False

        # both yandex modules don't support music sync
        if self.device_platform == "yandexmodule":
            self.sync_sources = {}

        try:
            self.support_on = any(
                cap["state"]["instance"] == "on" for cap in self.device["capabilities"]
            )
        except Exception:
            self.support_on = False

    def async_set_state(self, data: dict):
        super().async_set_state(data)

        if self._attr_available and self.local_state is None:
            self._attr_available = False

    async def async_update(self):
        pass

    async def async_media_play(self):
        if self.device_platform != "yandexmodule":
            await self.glagol.send({"command": "sendText", "text": "продолжить"})
        else:
            await super().async_media_play()

    async def async_play_media(
        self, media_type: str, media_id: str, extra: dict = None, **kwargs
    ):
        if extra is None:
            extra = {}
        extra.setdefault("force_local", True)
        await super().async_play_media(media_type, media_id, extra, **kwargs)

    async def async_turn_on(self):
        if self.support_on:
            await self.quasar.device_actions(self.device, on=True)
        else:
            await super().async_turn_on()

    async def async_turn_off(self):
        if self.support_on:
            await self.quasar.device_actions(self.device, on=False)
        else:
            await super().async_turn_off()


@callback
def get_media_players(hass: HomeAssistant, speaker_id: str) -> List[dict]:
    """Get all Hass media_players not from yandex_station with support
    play_media service.
    """
    # check entity_components because MPD not in entity_registry and DLNA has
    # wrong supported_features
    try:
        if conf := hass.data[DOMAIN][DATA_CONFIG].get(CONF_MEDIA_PLAYERS):
            if isinstance(conf, dict):
                return [{"entity_id": k, "name": v} for k, v in conf.items()]
            if isinstance(conf, list):
                # conf item should have entity_id and name
                # conf item may have speaker_id filter
                return [
                    item
                    for item in conf
                    if "entity_id" in item
                    and "name" in item
                    and speaker_id in item.get("speaker_id", speaker_id)
                ]

        ec: EntityComponent = hass.data["entity_components"]["media_player"]
        return [
            {
                "entity_id": entity.entity_id,
                "name": (
                    (entity.registry_entry and entity.registry_entry.name)
                    or entity.name
                    or entity.entity_id
                ),
            }
            for entity in ec.entities
            if (
                entity.platform.platform_name != DOMAIN
                and entity.supported_features & MediaPlayerEntityFeature.PLAY_MEDIA
            )
        ]
    except Exception as e:
        _LOGGER.warning("Can't get media_players", exc_info=e)
        return []


def get_entity(hass: HomeAssistant, entity_id: str) -> Entity | None:
    try:
        ec: EntityComponent = hass.data["entity_components"]["media_player"]
        return next(e for e in ec.entities if e.entity_id == entity_id)
    except:
        pass
    return None
