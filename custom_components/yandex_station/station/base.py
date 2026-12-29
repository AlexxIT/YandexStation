import logging
from typing import Optional

from homeassistant.components.media_player import MediaPlayerState, RepeatMode
from homeassistant.core import callback
from homeassistant.helpers.restore_state import (
    ExtraStoredData,
    RestoreEntity,
    RestoredExtraData,
)

from ..api.quasar import YandexQuasar
from ..api.quasar_info import QUASAR_INFO
from ..core.yandex_glagol import YandexGlagol
from ..hass import frontend
from ..media import commands
from ..media.browser import MediaBrowser
from . import device as station_device
from . import events, hdmi
from . import play_media as station_media
from . import state as station_state
from . import volume as station_volume
from .const import (
    BASE_FEATURES,
    CLOUD_FEATURES,
    LOCAL_FEATURES,
    SOUND_MODE1,
    SOUND_MODE2,
)
from .play_media import RE_MUSIC_ID

# Keep existing logger configuration.
_LOGGER = logging.getLogger("custom_components.yandex_station.core.yandex_station")

# noinspection PyAbstractClass
class YandexStationBase(MediaBrowser, RestoreEntity):
    local_state: Optional[dict] = None
    # для управления громкостью Алисы
    alice_volume: Optional[dict] = None

    # true of false if device has HDMI
    hdmi_audio: Optional[bool] = None

    is_on: bool = None
    """Yandex TV screen state. None if device don't have this state."""

    glagol: YandexGlagol = None

    def __init__(self, quasar: YandexQuasar, device: dict):
        self.quasar = quasar
        self.device = device
        self.requests = {}

        self._attr_assumed_state = True
        self._attr_is_volume_muted = False
        self._attr_media_image_remotely_accessible = True
        self._attr_name = device["name"]
        self._attr_should_poll = True
        self._attr_state = MediaPlayerState.IDLE
        self._attr_sound_mode_list = [SOUND_MODE1, SOUND_MODE2]
        self._attr_sound_mode = SOUND_MODE1
        self._attr_supported_features = CLOUD_FEATURES
        self._attr_volume_level = 0.5
        self._attr_unique_id = device["quasar_info"]["device_id"]

        station_device.init_device_info(self, device)

        self.internal_update_is_on(device)

        on_remove = quasar.subscribe_update(device["id"], self.on_update)
        self.async_on_remove(on_remove)

    @property
    def extra_state_attributes(self):
        data = {}
        if self.local_state:
            data["alice_state"] = self.local_state["aliceState"]
        if self.is_on is not None:
            data["is_on"] = self.is_on
        return data or None

    def internal_update_is_on(self, device: dict):
        """Update is_on attribute for devices with this state."""
        for i in device["capabilities"]:
            if (s := i["state"]) and s.get("instance") == "on":
                self.is_on = s["value"]
                if self.hass:
                    self.async_write_ha_state()
                return

    def on_update(self, device: dict):
        if self.is_on is not None:
            self.internal_update_is_on(device)

        if not self.hass:
            return

        events.dispatch(self, device)

    # ADDITIONAL CLASS FUNCTION

    @property
    def device_platform(self) -> str:
        platform: str = self.device["quasar_info"]["platform"]
        if platform.startswith("yandex_tv"):
            platform = "yandex_tv"
        return platform

    def debug(self, text: str):
        _LOGGER.debug(f"{self.name} | {text}")

    async def init_local_mode(self):
        # self.debug(f"Init local mode (hass: {self.hass is not None})")
        if not self.glagol:
            self.glagol = YandexGlagol(self.quasar.session, self.device)
            self.glagol.update_handler = self.async_set_state

        await self.glagol.start_or_restart()

        await hdmi.init_hdmi_audio(self)

    @callback
    def update_device_info(self, sw_version: str):
        return station_device.update_device_info(self, sw_version)

    @callback
    def async_set_state(self, data: dict):
        if data is None:
            self._set_cloud_state()
            return

        state = data["state"].copy()
        state.pop("timeSinceLastVoiceActivity", None)

        # skip same state
        if self.local_state == state:
            return

        self.local_state = state

        if sw_version := data.get("softwareVersion"):
            self.update_device_info(sw_version)

        if self.alice_volume:
            station_volume.process_alice_volume(self, state["aliceState"])

        # default attributes for local mode
        self._attr_assumed_state = False
        self._attr_available = True
        self._attr_should_poll = False
        self._attr_supported_features = LOCAL_FEATURES

        station_state.update_player_state(self, state)

        volume = state.get("volume")
        if isinstance(volume, (int, float)) and not isinstance(volume, bool):
            if volume > 0:
                self._attr_is_volume_muted = False
                self._attr_volume_level = float(volume)
            else:
                self._attr_is_volume_muted = True

        if self.hass:
            self.async_write_ha_state()

    def _set_cloud_state(self):
        if self._attr_assumed_state:
            return

        self.debug("Возврат в облачный режим")
        self.local_state = None

        self._attr_assumed_state = True
        station_state.clear_media_state(self)
        self._attr_should_poll = True
        self._attr_supported_features = CLOUD_FEATURES

        self.async_write_ha_state()

    # BASE MEDIA PLAYER FUNCTIONS

    @property
    def extra_restore_state_data(self) -> ExtraStoredData | None:
        return RestoredExtraData({"sound_mode": self._attr_sound_mode})

    async def async_added_to_hass(self):
        if extra_data := await self.async_get_last_extra_data():
            data = extra_data.as_dict()
            self._attr_sound_mode = data["sound_mode"]

        if await frontend.has_custom_icons(self.hass) and (
            info := QUASAR_INFO.get(self.device_platform)
        ):
            self._attr_icon = info[0]
            self.debug(f"Установка кастомной иконки: {self._attr_icon}")

        if "host" in self.device:
            await self.init_local_mode()

    async def async_will_remove_from_hass(self):
        if self.glagol:
            await self.glagol.stop()

    async def async_select_sound_mode(self, sound_mode: str):
        self._attr_sound_mode = sound_mode
        self.async_write_ha_state()

    async def async_select_source(self, source):
        self.debug(f"Change source to {source}")

        self._attr_source = source
        self.async_write_ha_state()

        await hdmi.sync_hdmi_audio(self)

    async def async_mute_volume(self, mute: bool):
        volume = 0 if mute else self._attr_volume_level
        await self.async_set_volume_level(volume)

    async def async_set_volume_level(self, volume: float):
        return await station_volume.set_volume_level(self, volume)

    async def async_volume_up(self):
        if self.local_state:
            await self.glagol.send(commands.external_command("sound_louder"))
        else:
            await super().async_volume_up()

    async def async_volume_down(self):
        if self.local_state:
            await self.glagol.send(commands.external_command("sound_quiter"))
        else:
            await super().async_volume_down()

    async def async_media_seek(self, position):
        if self.local_state:
            await self.glagol.send({"command": "rewind", "position": position})

    async def async_media_play(self):
        if self.local_state:
            if self.media_content_id and self.media_content_id.startswith("http"):
                # resume local media
                await self.async_play_media(
                    self.media_content_type,
                    self.media_content_id,
                    {
                        "metadata": {
                            "title": self.media_title,
                            "artist": self.media_artist,
                            "imageUrl": self.entity_picture,
                        }
                    },
                )
                return

            await self.glagol.send({"command": "play"})

        else:
            await self.quasar.send(self.device, "продолжить")
            self._attr_state = MediaPlayerState.PLAYING
            self.async_write_ha_state()

    async def async_media_pause(self):
        if self.local_state:
            await self.glagol.send({"command": "stop"})

        else:
            await self.quasar.send(self.device, "пауза")
            self._attr_state = MediaPlayerState.PAUSED
            self.async_write_ha_state()

    async def async_media_stop(self):
        await self.async_media_pause()

    async def async_media_previous_track(self):
        if self.local_state:
            await self.glagol.send({"command": "prev"})
        else:
            await self.quasar.send(self.device, "прошлый трек")

    async def async_media_next_track(self):
        if self.local_state:
            await self.glagol.send({"command": "next"})
        else:
            await self.quasar.send(self.device, "следующий трек")

    async def async_turn_on(self):
        if self.is_on is not None:
            await self.quasar.device_actions(self.device, on=True)
        elif self.local_state:
            await self.glagol.send(
                commands.update_form("personal_assistant.scenarios.player_continue")
            )
        else:
            await self.async_media_play()

    async def async_turn_off(self):
        if self.is_on is not None:
            await self.quasar.device_actions(self.device, on=False)
        elif self.local_state:
            await self.glagol.send(
                commands.update_form("personal_assistant.scenarios.quasar.go_home")
            )
        else:
            await self.async_media_pause()

    async def async_set_repeat(self, repeat: RepeatMode):
        modes = {RepeatMode.ALL: "All", RepeatMode.ONE: "One"}
        mode = modes.get(repeat, "None")
        await self.glagol.send({"command": "repeat", "mode": mode})

    async def async_set_shuffle(self, shuffle: bool) -> None:
        await self.glagol.send({"command": "shuffle", "enable": shuffle})

    async def async_update(self):
        # update online only while cloud connected
        if self.local_state:
            return
        await self.quasar.update_online_stats()
        self._attr_available = self.device.get("online", False)

    async def async_play_media(
        self, media_type: str, media_id: str, extra: dict = None, **kwargs
    ):
        return await station_media.play_media(
            self, media_type, media_id, extra, **kwargs
        )

    async def _play_media_local(self, media_type: str, media_id: str, extra: dict):
        return await station_media.play_media_local(self, media_type, media_id, extra)

    async def _play_media_cloud(self, media_type: str, media_id: str):
        return await station_media.play_media_cloud(self, media_type, media_id)
