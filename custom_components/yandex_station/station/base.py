import logging
from datetime import datetime, timezone
from typing import Optional

from homeassistant.components.media_player import (
    MediaPlayerEntityFeature,
    MediaPlayerState,
    MediaType,
    RepeatMode,
)
from homeassistant.core import HomeAssistant, callback
from homeassistant.helpers import device_registry as dr
from homeassistant.helpers.device_registry import CONNECTION_NETWORK_MAC
from homeassistant.helpers.entity import DeviceInfo
from homeassistant.helpers.restore_state import (
    ExtraStoredData,
    RestoreEntity,
    RestoredExtraData,
)
from homeassistant.util import slugify

from ..api.glagol import YandexGlagol
from ..api.quasar import YandexQuasar
from ..api.quasar_info import QUASAR_INFO, is_tv
from ..hass.const import DOMAIN
from ..media import commands
from ..media.browser import MediaBrowser
from . import controls
from . import play_media as station_media
from .play_media import RE_MUSIC_ID, SOUND_MODE1, SOUND_MODE2

# Keep existing logger configuration.
_LOGGER = logging.getLogger("custom_components.yandex_station.core.yandex_station")

BASE_FEATURES = (
    MediaPlayerEntityFeature.TURN_OFF
    | MediaPlayerEntityFeature.VOLUME_SET
    | MediaPlayerEntityFeature.VOLUME_STEP
    | MediaPlayerEntityFeature.VOLUME_MUTE
    | MediaPlayerEntityFeature.PLAY_MEDIA
    | MediaPlayerEntityFeature.TURN_ON
    | MediaPlayerEntityFeature.SELECT_SOUND_MODE
    | MediaPlayerEntityFeature.BROWSE_MEDIA
)

CLOUD_FEATURES = (
    BASE_FEATURES
    | MediaPlayerEntityFeature.PLAY
    | MediaPlayerEntityFeature.PAUSE
    | MediaPlayerEntityFeature.PREVIOUS_TRACK
    | MediaPlayerEntityFeature.NEXT_TRACK
)
LOCAL_FEATURES = (
    BASE_FEATURES
    | MediaPlayerEntityFeature.PLAY
    | MediaPlayerEntityFeature.PAUSE
    | MediaPlayerEntityFeature.STOP
    | MediaPlayerEntityFeature.SELECT_SOURCE
    | MediaPlayerEntityFeature.REPEAT_SET
    | MediaPlayerEntityFeature.SHUFFLE_SET
)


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

        self._init_device_info(device)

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

        if "scenario_name" in device:
            for item in device["capabilities"]:
                event_data = item["state"].copy()
                event_data["entity_id"] = self.entity_id
                event_data["name"] = self.name
                event_data["scenario_name"] = device["scenario_name"]
                self.debug(f"yandex_scenario: {event_data}")
                self.hass.bus.async_fire("yandex_scenario", event_data)
        elif "capabilities" in device:
            for item in device["capabilities"]:
                if (
                    item["type"] != "devices.capabilities.quasar.server_action"
                    or not item["state"]
                ):
                    continue

                event_data = item["state"].copy()
                event_data["entity_id"] = self.entity_id
                event_data["name"] = self.name
                self.debug(f"yandex_speaker: {event_data}")
                self.hass.bus.async_fire("yandex_speaker", event_data)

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

        await controls.init_hdmi_audio(self)

    def _init_device_info(self, device: dict):
        extra_info = {}
        if custom := QUASAR_INFO.get(self.device_platform):
            extra_info["manufacturer"] = custom[1]
            extra_info["model"] = custom[2]
        if mac := device.get("mac"):
            extra_info["connections"] = {(CONNECTION_NETWORK_MAC, mac)}

        self._attr_device_info = DeviceInfo(
            identifiers={(DOMAIN, self.unique_id)},
            name=self.device["name"],
            **extra_info,
        )

        # backward compatibility
        self.entity_id = "media_player."
        if self.device_platform in ("yandexmodule", "yandexmodule_2"):
            self.entity_id += "yandex_module"
        elif self.device_platform == "yandex_tv" or is_tv(self.device):
            self.entity_id += "yandex_tv"
        else:
            self.entity_id += "yandex_station"
        self.entity_id += f"_{slugify(self._attr_unique_id)}"

    @callback
    def update_device_info(self, sw_version: str):
        try:
            device_registry = dr.async_get(self.hass)
            device_entry = device_registry.async_get_device_by_identifier(
                (DOMAIN, self._attr_unique_id), self.platform.config_entry.entry_id
            )
            device_registry.async_update_device(device_entry.id, sw_version=sw_version)
        except:  # noqa
            pass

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
            controls.process_alice_volume(self, state["aliceState"])

        # default attributes for local mode
        self._attr_assumed_state = False
        self._attr_available = True
        self._attr_should_poll = False
        self._attr_supported_features = LOCAL_FEATURES

        self._update_player_state(state)

        volume = state.get("volume")
        if isinstance(volume, (int, float)) and not isinstance(volume, bool):
            if volume > 0:
                self._attr_is_volume_muted = False
                self._attr_volume_level = float(volume)
            else:
                self._attr_is_volume_muted = True

        if self.hass:
            self.async_write_ha_state()

    def _clear_media_state(self):
        self._attr_media_artist = None
        self._attr_media_channel = None
        self._attr_media_content_id = None
        self._attr_media_content_type = None
        self._attr_media_duration = None
        self._attr_media_image_url = None
        self._attr_media_playlist = None
        self._attr_media_position = None
        self._attr_media_position_updated_at = None
        self._attr_media_series_title = None
        self._attr_media_title = None
        self._attr_repeat = None
        self._attr_shuffle = None

    def _update_player_state(self, state: dict):
        self._clear_media_state()

        if player_state := state.get("playerState"):
            if player_state["hasPrev"]:
                self._attr_supported_features |= MediaPlayerEntityFeature.PREVIOUS_TRACK
            if player_state["hasNext"]:
                self._attr_supported_features |= MediaPlayerEntityFeature.NEXT_TRACK
            if player_state["duration"]:
                self._attr_supported_features |= MediaPlayerEntityFeature.SEEK

            # https://github.com/home-assistant/frontend/blob/dev/src/data/media-player.ts
            # supported computeMediaDescription: music/image/playlist/tvshow/channel
            if player_state["type"] == "Track":
                self._attr_media_artist = player_state["subtitle"] or None
                self._attr_media_content_type = MediaType.MUSIC
            elif player_state["type"] == "FmRadio":
                self._attr_media_content_type = "radio"
            elif player_state["liveStreamText"] == "Прямой эфир":
                self._attr_media_channel = player_state["subtitle"] or None
                self._attr_media_content_type = MediaType.CHANNEL
            elif player_state["playerType"] == "ru.yandex.quasar.app":
                self._attr_media_content_type = MediaType.TVSHOW
                self._attr_media_series_title = player_state["subtitle"] or None

            if player_state["playlistType"] == "Track":
                self._attr_media_playlist = MediaType.TRACK
            elif player_state["playlistType"] == "Artist":
                self._attr_media_playlist = MediaType.ARTIST
            elif player_state["playlistType"] == "Album":
                self._attr_media_playlist = MediaType.ALBUM
            elif player_state["playlistType"] == "Playlist":
                self._attr_media_playlist = MediaType.PLAYLIST
            elif player_state["playlistType"] == "FmRadio":
                self._attr_media_playlist = "radio"

            if extra := player_state["extra"]:
                if url := extra.get("coverURI"):
                    if "://" not in url:
                        # link from YandexMusic without scheme
                        url = "https://" + url.replace("%%", "400x400")
                    self._attr_media_image_url = url

            if repeat := player_state["entityInfo"].get("repeatMode"):
                if repeat == "None":
                    self._attr_repeat = RepeatMode.OFF
                elif repeat == "All":
                    self._attr_repeat = RepeatMode.ALL
                elif repeat == "One":
                    self._attr_repeat = RepeatMode.ONE

            if "shuffled" in player_state["entityInfo"]:
                self._attr_shuffle = player_state["entityInfo"]["shuffled"]

            # main attributes for local mode
            self._attr_media_content_id = player_state["id"]
            self._attr_media_duration = player_state["duration"] or None
            self._attr_media_position = player_state["progress"]
            self._attr_media_position_updated_at = datetime.now(timezone.utc)
            self._attr_media_title = player_state["title"]
            self._attr_state = (
                MediaPlayerState.PLAYING
                if state["playing"]
                else MediaPlayerState.PAUSED
            )
        else:
            self._attr_state = MediaPlayerState.IDLE

    def _set_cloud_state(self):
        if self._attr_assumed_state:
            return

        self.debug("Возврат в облачный режим")
        self.local_state = None

        self._attr_assumed_state = True
        self._clear_media_state()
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

        if await has_custom_icons(self.hass) and (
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

        await controls.sync_hdmi_audio(self)

    async def async_mute_volume(self, mute: bool):
        volume = 0 if mute else self._attr_volume_level
        await self.async_set_volume_level(volume)

    async def async_set_volume_level(self, volume: float):
        return await controls.set_volume_level(self, volume)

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


async def has_custom_icons(hass: HomeAssistant):
    lovelace = hass.data.get("lovelace")

    # GUI off mode
    if not lovelace:
        return False

    resources = (
        lovelace.resources if hasattr(lovelace, "resources") else lovelace["resources"]
    )
    await resources.async_get_info()

    return any(
        "/yandex-icons.js" in resource["url"] for resource in resources.async_items()
    )
