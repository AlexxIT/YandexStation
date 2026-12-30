"""Yandex station with local Glagol and cloud control."""

import asyncio
from datetime import datetime, timezone
from math import isfinite
from typing import Any

from aiohttp import ClientError
from homeassistant.components import media_source
from homeassistant.components.media_player import (
    BrowseMedia,
    MediaPlayerDeviceClass,
    MediaPlayerEntityFeature,
    MediaPlayerState,
    MediaType,
    RepeatMode,
)
from homeassistant.core import callback
from homeassistant.exceptions import HomeAssistantError
from homeassistant.helpers.dispatcher import async_dispatcher_connect

from .entity import station_device_info
from ..api.glagol import YandexGlagol
from ..api.quasar_data import QUASAR, SERVER_ACTION
from ..api.session import InvalidAuth, YandexSession
from ..hass.coordinator import YandexCoordinator
from ..hass.entity import get_capability, make_action
from ..hass.media_player import YandexMediaPlayer
from ..media import commands

TV_PLATFORMS = {
    "goya",
    "magritte",
    "magritte_2",
    "monet",
    "monet_2",
    "levitan",
    "malevich",
}
LOCAL_FEATURES = (
    MediaPlayerEntityFeature.PLAY
    | MediaPlayerEntityFeature.PAUSE
    | MediaPlayerEntityFeature.STOP
    | MediaPlayerEntityFeature.VOLUME_SET
    | MediaPlayerEntityFeature.PLAY_MEDIA
    | MediaPlayerEntityFeature.BROWSE_MEDIA
)


class YandexStation(YandexMediaPlayer):
    _attr_device_class = MediaPlayerDeviceClass.SPEAKER

    def __init__(
        self,
        coordinator: YandexCoordinator,
        device: dict[str, Any],
        session: YandexSession,
    ) -> None:
        super().__init__(coordinator, device)

        quasar = device["quasar_info"]
        device_id = quasar["device_id"]
        platform = quasar["platform"]

        self.platform = platform
        self.host = None
        self.port = None
        self.task = None
        self.local = False
        self.local_features = LOCAL_FEATURES
        self.last_volume = 0.5
        self.tts_lock = asyncio.Lock()
        self.tts_done = None
        self.tts_speaking = False
        self.glagol = YandexGlagol(session, device_id, platform, self.update_state)

        self._attr_unique_id = device_id
        self._attr_device_info = station_device_info(coordinator, device)

    @property
    def cloud_voice(self) -> bool:
        return get_capability(self.device, SERVER_ACTION, "text_action") is not None

    @property
    def cloud_tts(self) -> bool:
        return get_capability(self.device, SERVER_ACTION, "phrase_action") is not None

    @property
    def quasar_volume(self) -> dict[str, Any] | None:
        return get_capability(self.device, QUASAR, "volume")

    @property
    def quasar_volume_max(self) -> int:
        return 100 if self.platform in TV_PLATFORMS else 10

    @property
    def cloud_features(self) -> MediaPlayerEntityFeature:
        features = super().cloud_features

        if self.cloud_voice:
            features |= (
                MediaPlayerEntityFeature.PLAY
                | MediaPlayerEntityFeature.PAUSE
                | MediaPlayerEntityFeature.NEXT_TRACK
                | MediaPlayerEntityFeature.PREVIOUS_TRACK
                | MediaPlayerEntityFeature.PLAY_MEDIA
            )

            if self.quasar_volume is not None:
                features |= (
                    MediaPlayerEntityFeature.VOLUME_SET
                    | MediaPlayerEntityFeature.VOLUME_STEP
                )

        if features & MediaPlayerEntityFeature.PAUSE:
            features |= MediaPlayerEntityFeature.STOP

        if self.cloud_tts:
            features |= MediaPlayerEntityFeature.PLAY_MEDIA

        return features

    @property
    def cloud_audio(self) -> dict[str, Any]:
        if not self.coordinator.quasar:
            return {}

        item = (
            get_capability(
                self.device, "devices.capabilities.audio_player", "audio_player"
            )
            or {}
        )
        return item.get("state") or {}

    @property
    def media_title(self) -> str | None:
        return (
            self._attr_media_title
            if self.local
            else self.cloud_audio.get("title") or None
        )

    @property
    def media_artist(self) -> str | None:
        return (
            self._attr_media_artist
            if self.local
            else self.cloud_audio.get("subtitle") or None
        )

    @property
    def available(self) -> bool:
        return self.local or super().available

    @property
    def supported_features(self) -> MediaPlayerEntityFeature:
        if self.local:
            return self.local_features | (
                self.cloud_features
                if self.cloud_available
                else MediaPlayerEntityFeature(0)
            )

        return self.cloud_features

    @property
    def state(self) -> MediaPlayerState | None:
        if self.local:
            return self._attr_state

        state = self.cloud_audio.get("state_type")

        if isinstance(state, str):
            state = {
                "playing": MediaPlayerState.PLAYING,
                "paused": MediaPlayerState.PAUSED,
                "idle": MediaPlayerState.IDLE,
                "stopped": MediaPlayerState.IDLE,
            }.get(state.lower())

            if state is not None:
                return state

        return super().state

    @property
    def volume_level(self) -> float | None:
        if self.local:
            return self._attr_volume_level

        if self.coordinator.quasar and (capability := self.quasar_volume) is not None:
            value = (capability.get("state") or {}).get("value")

            if isinstance(value, dict):
                value = value.get("value")

            if type(value) in (int, float) and isfinite(value):
                return max(0, min(1, value / self.quasar_volume_max))

        return super().volume_level

    @property
    def is_volume_muted(self) -> bool | None:
        if self.local and self._attr_volume_level is not None:
            return self._attr_volume_level == 0

        return super().is_volume_muted

    async def async_added_to_hass(self) -> None:
        await super().async_added_to_hass()

        self.async_on_remove(
            async_dispatcher_connect(
                self.hass,
                f"{self.coordinator.device_signal(self.device_id)}_push",
                self.on_cloud_push,
            )
        )

        if self.host and self.port:
            self.start_connection()

    @callback
    def on_cloud_push(self, data: dict[str, Any]) -> None:
        for item in data.get("capabilities", []):
            if item.get("type") != SERVER_ACTION:
                continue

            state = item.get("state")

            if isinstance(state, dict) and "instance" in state and "value" in state:
                self.hass.bus.async_fire(
                    "yandex_speaker",
                    {**state, "entity_id": self.entity_id, "name": self.name},
                )

    def start_connection(self) -> None:
        previous = self.task
        if previous:
            previous.cancel()

        async def connect() -> None:
            if previous:
                await asyncio.gather(previous, return_exceptions=True)
            await self.glagol.run(self.host, self.port)

        self.task = self.hass.async_create_background_task(
            connect(), f"Glagol {self.unique_id}"
        )

    def update_address(self, host: str, port: int) -> None:
        if (host, port) == (self.host, self.port):
            return

        self.host, self.port = host, port

        if self.hass is not None:
            self.start_connection()

    async def async_will_remove_from_hass(self) -> None:
        if self.task:
            self.task.cancel()
            await asyncio.gather(self.task, return_exceptions=True)
            self.task = None

        await super().async_will_remove_from_hass()

    @property
    def extra_state_attributes(self) -> dict[str, str] | None:
        _, alice_state = self.coordinator.get_station_state(self.device_id)
        return {"alice_state": alice_state} if alice_state is not None else None

    def update_state(self, state: dict[str, Any] | None) -> None:
        self.local = state is not None
        self.coordinator.set_station_state(self.device_id, state)

        state = state or {}

        if self.tts_done is not None:
            alice_state = state.get("aliceState")

            if alice_state in ("SPEAKING", "NONE"):
                self.tts_speaking = True
            elif not self.local or (self.tts_speaking and alice_state == "IDLE"):
                self.tts_done.set()

        player = state.get("playerState") or {}

        volume = state.get("volume")
        self._attr_volume_level = (
            volume if type(volume) in (int, float) and 0 <= volume <= 1 else None
        )
        self._attr_media_title = player.get("title") or None
        self._attr_media_artist = player.get("subtitle") or None
        self._attr_media_content_id = player.get("id")
        self._attr_media_content_type = MediaType.MUSIC if player else None
        self._attr_media_channel = None
        self._attr_media_series_title = None

        if player.get("type") == "FmRadio":
            self._attr_media_content_type = "radio"

        elif player.get("liveStreamText") == "Прямой эфир":
            self._attr_media_content_type = MediaType.CHANNEL
            self._attr_media_channel = self._attr_media_artist
            self._attr_media_artist = None

        elif (
            player.get("type") != "Track"
            and player.get("playerType") == "ru.yandex.quasar.app"
        ):
            self._attr_media_content_type = MediaType.TVSHOW
            self._attr_media_series_title = self._attr_media_artist
            self._attr_media_artist = None

        self._attr_media_playlist = {
            "Track": MediaType.TRACK,
            "Artist": MediaType.ARTIST,
            "Album": MediaType.ALBUM,
            "Playlist": MediaType.PLAYLIST,
            "FmRadio": "radio",
        }.get(player.get("playlistType"))

        duration = player.get("duration")
        position = player.get("progress")

        self._attr_media_duration = (
            duration
            if type(duration) in (int, float)
            and isfinite(duration)
            and duration > 0
            and self._attr_media_content_type != "radio"
            else None
        )
        self._attr_media_position = (
            position
            if self._attr_media_duration is not None
            and type(position) in (int, float)
            and isfinite(position)
            and position >= 0
            else None
        )
        self._attr_media_position_updated_at = (
            datetime.now(timezone.utc)
            if self._attr_media_position is not None
            else None
        )

        cover = (player.get("extra") or {}).get("coverURI")
        if isinstance(cover, str) and cover:
            cover = cover.replace("%%", "400x400")
            if cover.startswith("//"):
                cover = "https:" + cover
            elif "://" not in cover:
                cover = "https://" + cover
        else:
            cover = None

        self._attr_media_image_url = cover

        self._attr_state = (
            MediaPlayerState.PLAYING
            if state.get("playing")
            else MediaPlayerState.PAUSED if player else MediaPlayerState.IDLE
        )

        self.local_features = LOCAL_FEATURES

        if self._attr_volume_level is not None:
            self.local_features |= (
                MediaPlayerEntityFeature.VOLUME_MUTE
                | MediaPlayerEntityFeature.VOLUME_STEP
            )

            if self._attr_volume_level > 0 and self.tts_done is None:
                self.last_volume = self._attr_volume_level

        entity = player.get("entityInfo") or {}
        self._attr_repeat = {"All": "all", "One": "one", "None": "off"}.get(
            entity.get("repeatMode")
        )
        self._attr_shuffle = entity.get("shuffled")

        if self._attr_repeat is not None:
            self.local_features |= MediaPlayerEntityFeature.REPEAT_SET

        if isinstance(self._attr_shuffle, bool):
            self.local_features |= MediaPlayerEntityFeature.SHUFFLE_SET

        if player.get("hasNext"):
            self.local_features |= MediaPlayerEntityFeature.NEXT_TRACK

        if player.get("hasPrev"):
            self.local_features |= MediaPlayerEntityFeature.PREVIOUS_TRACK

        if self._attr_media_duration is not None:
            self.local_features |= MediaPlayerEntityFeature.SEEK

        self.async_write_ha_state()

    async def send(self, command: str, **kwargs: Any) -> None:
        if not self.local:
            raise HomeAssistantError("Local station connection is unavailable")

        try:
            await self.glagol.send({"command": command, **kwargs})
        except InvalidAuth as exc:
            raise HomeAssistantError(
                "Local station token authorization failed"
            ) from exc
        except (
            ClientError,
            RuntimeError,
            OSError,
            TimeoutError,
            ValueError,
            KeyError,
        ) as exc:
            raise HomeAssistantError("Station command failed") from exc

    async def send_cloud(self, text: str, is_tts: bool = False) -> None:
        if not self.cloud_available or not (
            self.cloud_tts if is_tts else self.cloud_voice
        ):
            raise HomeAssistantError("Cloud station command is unavailable")

        instance = "phrase_action" if is_tts else "text_action"

        if not self.coordinator.quasar:
            await self.async_send([make_action(SERVER_ACTION, instance, text)])
            return

        try:
            await self.coordinator.cloud.send(self.device_id, instance, text)
        except InvalidAuth as exc:
            raise HomeAssistantError("Quasar command authorization failed") from exc
        except (ClientError, TimeoutError, RuntimeError, ValueError, KeyError) as exc:
            raise HomeAssistantError("Cloud station command failed") from exc

        await self.coordinator.async_refresh_device(self.device_id)

    async def async_media_play(self) -> None:
        if self.local:
            await self.send("play")
        elif self.cloud_voice:
            await self.send_cloud("продолжить")
        else:
            await super().async_media_play()

    async def async_media_pause(self) -> None:
        if self.local:
            await self.send("stop")
        elif self.cloud_voice:
            await self.send_cloud("пауза")
        else:
            await super().async_media_pause()

    async def async_media_stop(self) -> None:
        await self.async_media_pause()

    async def async_media_next_track(self) -> None:
        if self.local and self.local_features & MediaPlayerEntityFeature.NEXT_TRACK:
            await self.send("next")
        else:
            await self.send_cloud("следующий трек")

    async def async_media_previous_track(self) -> None:
        if self.local and self.local_features & MediaPlayerEntityFeature.PREVIOUS_TRACK:
            await self.send("prev")
        else:
            await self.send_cloud("прошлый трек")

    async def async_media_seek(self, position: float) -> None:
        await self.send("rewind", position=position)

    async def async_set_repeat(self, repeat: RepeatMode) -> None:
        await self.send(
            "repeat", mode={"all": "All", "one": "One", "off": "None"}[repeat]
        )

    async def async_set_shuffle(self, shuffle: bool) -> None:
        await self.send("shuffle", enable=shuffle)

    async def async_set_volume_level(self, volume: float) -> None:
        if self.local:
            await self.send("setVolume", volume=round(volume, 1))
        elif self.cloud_voice and self.quasar_volume is not None:
            value = round(max(0, min(1, volume)) * self.quasar_volume_max)
            await self.send_cloud(f"громкость на {value}")
        else:
            await super().async_set_volume_level(volume)

    async def async_mute_volume(self, mute: bool) -> None:
        if self.local and self._attr_volume_level is not None:
            if mute != self.is_volume_muted:
                await self.async_set_volume_level(0 if mute else self.last_volume)
        else:
            await super().async_mute_volume(mute)

    async def async_change_volume(self, direction: int) -> None:
        if self.local and self.volume_level is not None:
            volume = max(0, min(1, self.volume_level + direction * 0.1))
            await self.async_set_volume_level(volume)
        elif self.cloud_voice and self.quasar_volume is not None:
            if self.volume_level is None:
                await self.send_cloud("громче" if direction > 0 else "тише")
            else:
                volume = self.volume_level + direction / self.quasar_volume_max
                await self.async_set_volume_level(max(0, min(1, volume)))
        else:
            await super().async_change_volume(direction)

    async def update_form(self, name: str, **slots: str) -> None:
        await self.send(**commands.update_form(name, **slots))

    async def async_speak(self, form: str, volume: float | None, **slots: str) -> None:
        if volume is None:
            await self.update_form(form, **slots)
            return

        if type(volume) not in (int, float) or not 0 <= volume <= 1:
            raise HomeAssistantError("TTS volume must be between 0 and 1")

        async with self.tts_lock:
            if not self.local:
                raise HomeAssistantError(
                    "Temporary TTS volume requires a local station"
                )

            previous = self.volume_level
            if previous is None:
                raise HomeAssistantError("Station volume is unavailable")

            if round(volume, 1) == round(previous, 1):
                await self.update_form(form, **slots)
                return

            self.tts_done = asyncio.Event()
            self.tts_speaking = False

            try:
                await self.async_set_volume_level(volume)
                await self.update_form(form, **slots)

                try:
                    await asyncio.wait_for(self.tts_done.wait(), 30)
                except TimeoutError:
                    pass
            finally:
                self.tts_done = None

                if self.local:
                    await self.async_set_volume_level(previous)

    async def async_play_media(
        self, media_type: str, media_id: str | int, **kwargs: Any
    ) -> None:
        from .play_media import play_media

        await play_media(self, media_type, media_id, **kwargs)

    async def async_browse_media(
        self, media_content_type: str | None = None, media_content_id: str | None = None
    ) -> BrowseMedia:
        return await media_source.async_browse_media(
            self.hass,
            media_content_id,
            content_filter=lambda item: item.media_content_type.startswith("audio/"),
        )
