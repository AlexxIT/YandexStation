"""Local Yandex Station media players."""

import asyncio
from datetime import datetime, timezone

from homeassistant.components.media_player import (
    MediaPlayerDeviceClass,
    MediaPlayerEntity,
    MediaPlayerEntityFeature,
    MediaPlayerState,
    MediaType,
)
from homeassistant.exceptions import HomeAssistantError
from homeassistant.helpers.device_registry import DeviceInfo

from . import DOMAIN
from .api.glagol import YandexGlagol

LOCAL_FEATURES = (
    MediaPlayerEntityFeature.PLAY
    | MediaPlayerEntityFeature.PAUSE
    | MediaPlayerEntityFeature.VOLUME_SET
    | MediaPlayerEntityFeature.PLAY_MEDIA
)


async def async_setup_entry(hass, entry, async_add_entities):
    account = entry.runtime_data
    session = account.session
    data = account.user_info
    stations = {}

    rooms = {room["id"]: room["name"] for room in data.get("rooms", [])}

    for device in account.get_devices(entry.options):
        quasar = device.get("quasar_info") or {}
        device_id = quasar.get("device_id")
        platform = quasar.get("platform")

        if not device_id or not platform:
            continue

        stations[device_id] = YandexStation(
            session,
            device_id,
            platform,
            cloud=device,
            room=rooms.get(device.get("room")),
        )

    async_add_entities(list(stations.values()))

    def discovered(info):
        device_id = info["device_id"]

        if station := stations.get(device_id):
            station.update_address(info["host"], info["port"])

    entry.async_on_unload(hass.data[DOMAIN].subscribe(discovered))


class YandexStation(MediaPlayerEntity):
    _attr_has_entity_name = True
    _attr_name = None
    _attr_should_poll = False
    _attr_available = False
    _attr_device_class = MediaPlayerDeviceClass.SPEAKER
    _attr_supported_features = LOCAL_FEATURES

    def __init__(
        self, session, device_id, platform, host=None, port=None, cloud=None, room=None
    ):
        self.cloud = cloud
        self.host = host
        self.port = port
        self.task = None
        self.glagol = YandexGlagol(session, device_id, platform, self.update_state)
        self._attr_unique_id = device_id
        self._attr_device_info = DeviceInfo(
            identifiers={(DOMAIN, device_id)},
            manufacturer="Yandex",
            model=platform,
            name=(cloud or {}).get("name") or f"Yandex Station {device_id[-6:]}",
            suggested_area=room,
        )

    async def async_added_to_hass(self):
        if self.host and self.port:
            self.start_connection()

    def start_connection(self):
        previous = self.task
        if previous:
            previous.cancel()

        async def connect():
            if previous:
                await asyncio.gather(previous, return_exceptions=True)
            await self.glagol.run(self.host, self.port)

        self.task = self.hass.async_create_background_task(
            connect(), f"Glagol {self.unique_id}"
        )

    def update_address(self, host, port):
        if (host, port) == (self.host, self.port):
            return
        self.host, self.port = host, port
        if self.hass is not None:
            self.start_connection()

    async def async_will_remove_from_hass(self):
        if self.task:
            self.task.cancel()
            await asyncio.gather(self.task, return_exceptions=True)
            self.task = None

    def update_state(self, state):
        self._attr_available = state is not None
        if state is None:
            self.async_write_ha_state()
            return

        self._attr_volume_level = state.get("volume")
        player = state.get("playerState") or {}
        self._attr_media_title = player.get("title")
        self._attr_media_artist = player.get("subtitle")
        self._attr_media_content_id = player.get("id")
        self._attr_media_content_type = MediaType.MUSIC if player else None
        self._attr_media_duration = player.get("duration") or None
        self._attr_media_position = player.get("progress")
        self._attr_media_position_updated_at = datetime.now(timezone.utc)
        cover = (player.get("extra") or {}).get("coverURI")
        if cover and "://" not in cover:
            cover = "https://" + cover.replace("%%", "400x400")
        self._attr_media_image_url = cover
        self._attr_state = (
            MediaPlayerState.PLAYING
            if state.get("playing")
            else MediaPlayerState.PAUSED if player else MediaPlayerState.IDLE
        )
        self._attr_supported_features = LOCAL_FEATURES
        if player.get("hasNext"):
            self._attr_supported_features |= MediaPlayerEntityFeature.NEXT_TRACK
        if player.get("hasPrev"):
            self._attr_supported_features |= MediaPlayerEntityFeature.PREVIOUS_TRACK
        if player.get("duration"):
            self._attr_supported_features |= MediaPlayerEntityFeature.SEEK
        self.async_write_ha_state()

    async def send(self, command, **kwargs):
        try:
            await self.glagol.send({"command": command, **kwargs})
        except (RuntimeError, OSError, asyncio.TimeoutError) as exc:
            raise HomeAssistantError("Station command failed") from exc

    async def async_media_play(self):
        await self.send("play")

    async def async_media_pause(self):
        await self.send("stop")

    async def async_media_next_track(self):
        await self.send("next")

    async def async_media_previous_track(self):
        await self.send("prev")

    async def async_media_seek(self, position):
        await self.send("rewind", position=position)

    async def async_set_volume_level(self, volume):
        await self.send("setVolume", volume=round(volume, 1))

    async def async_play_media(self, media_type, media_id, **kwargs):
        if media_type in ("text", "tts"):
            await self.send("sendText", text=f"Повтори за мной {media_id}")
        elif media_type == "command":
            await self.send("sendText", text=media_id)
        else:
            raise HomeAssistantError("Unsupported media type")
