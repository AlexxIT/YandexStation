"""Local and cloud Yandex Smart Home media players."""

import asyncio
import json
import re
from datetime import datetime, timezone
from math import isfinite

from aiohttp import ClientError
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
from .api.quasar_data import QUASAR, SERVER_ACTION
from .api.session import InvalidAuth
from .hass.entity import (
    MODE,
    ON_OFF,
    RANGE,
    TOGGLE,
    YandexIoTEntity,
    get_capability,
    get_device_metadata,
    get_modes,
    is_media_device,
    make_action,
)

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
    | MediaPlayerEntityFeature.VOLUME_SET
    | MediaPlayerEntityFeature.PLAY_MEDIA
)
DEVICE_CLASSES = {
    "devices.types.media_device.tv": MediaPlayerDeviceClass.TV,
    "devices.types.media_device.tv_box": MediaPlayerDeviceClass.TV,
    "devices.types.media_device.receiver": MediaPlayerDeviceClass.RECEIVER,
}


async def async_setup_entry(hass, entry, async_add_entities):
    account = entry.runtime_data
    coordinator = account.coordinator
    entities = []
    stations = {}

    for device in account.get_devices(entry.options):
        if not is_media_device(device):
            continue

        quasar = device.get("quasar_info") or {}
        device_id = quasar.get("device_id")
        platform = quasar.get("platform")

        if device_id and platform:
            station = YandexStation(coordinator, device, account.session)
            stations[device_id] = station
            entities.append(station)

        else:
            player = YandexMediaPlayer(coordinator, device)

            if player.cloud_features:
                entities.append(player)

    async_add_entities(entities)

    def discovered(info):
        if station := stations.get(info["device_id"]):
            station.update_address(info["host"], info["port"])

    entry.async_on_unload(hass.data[DOMAIN].subscribe(discovered))


class YandexMediaPlayer(YandexIoTEntity, MediaPlayerEntity):
    _attr_name = None

    def __init__(self, coordinator, device):
        super().__init__(coordinator, device, "media_player")

        self._attr_device_class = DEVICE_CLASSES.get(device.get("type"))

        if (device.get("type") or "").startswith("devices.types.smart_speaker"):
            self._attr_device_class = MediaPlayerDeviceClass.SPEAKER

    @property
    def volume_parameters(self):
        capability = get_capability(self.device, RANGE, "volume") or {}

        return capability.get("parameters") or {}

    @property
    def cloud_volume_step(self):
        step = (self.volume_parameters.get("range") or {}).get("precision")

        if type(step) in (int, float) and isfinite(step) and step > 0:
            return step

        return 1

    @property
    def volume_range(self):
        parameters = self.volume_parameters
        limits = parameters.get("range") or {}
        minimum = limits.get("min")
        maximum = limits.get("max")

        if parameters.get("unit") == "unit.percent":
            minimum = minimum if minimum is not None else 0
            maximum = maximum if maximum is not None else 100

        if not all(
            type(value) in (int, float) and isfinite(value)
            for value in (minimum, maximum)
        ):
            return None

        if minimum >= maximum:
            return None

        return minimum, maximum

    @property
    def cloud_features(self):
        device = self.device
        features = MediaPlayerEntityFeature(0)

        if get_capability(device, ON_OFF) is not None:
            features |= (
                MediaPlayerEntityFeature.TURN_ON | MediaPlayerEntityFeature.TURN_OFF
            )

        if get_capability(device, TOGGLE, "pause") is not None:
            features |= MediaPlayerEntityFeature.PLAY | MediaPlayerEntityFeature.PAUSE

        if get_capability(device, TOGGLE, "mute") is not None:
            features |= MediaPlayerEntityFeature.VOLUME_MUTE

        if get_capability(device, RANGE, "volume") is not None:
            features |= MediaPlayerEntityFeature.VOLUME_STEP

            if self.volume_parameters.get("random_access", True) and self.volume_range:
                features |= MediaPlayerEntityFeature.VOLUME_SET

        if self.source_list:
            features |= MediaPlayerEntityFeature.SELECT_SOURCE

        return features

    @property
    def cloud_available(self):
        return super().available

    @property
    def available(self):
        return self.cloud_available

    @property
    def supported_features(self):
        return self.cloud_features

    @property
    def state(self):
        power = self.get_value(ON_OFF, "on")

        if power is False:
            return MediaPlayerState.OFF

        pause = self.get_value(TOGGLE, "pause")

        if pause is True:
            return MediaPlayerState.PAUSED

        if pause is False:
            return MediaPlayerState.PLAYING

        if power is True:
            return MediaPlayerState.ON

        return None

    @property
    def volume_level(self):
        value = self.get_value(RANGE, "volume")
        limits = self.volume_range

        if type(value) not in (int, float) or not isfinite(value) or limits is None:
            return None

        minimum, maximum = limits
        return max(0, min(1, (value - minimum) / (maximum - minimum)))

    @property
    def is_volume_muted(self):
        value = self.get_value(TOGGLE, "mute")

        return value if isinstance(value, bool) else None

    @property
    def source_list(self):
        return get_modes(self.device, "input_source")

    @property
    def source(self):
        return self.get_value(MODE, "input_source")

    async def async_cloud_action(self, feature, action):
        if not self.cloud_available or not self.cloud_features & feature:
            raise HomeAssistantError("Cloud media player command is unavailable")

        await self.async_send([action])

    async def async_turn_on(self):
        await self.async_cloud_action(
            MediaPlayerEntityFeature.TURN_ON, make_action(ON_OFF, "on", True)
        )

    async def async_turn_off(self):
        await self.async_cloud_action(
            MediaPlayerEntityFeature.TURN_OFF, make_action(ON_OFF, "on", False)
        )

    async def async_media_play(self):
        await self.async_cloud_action(
            MediaPlayerEntityFeature.PLAY, make_action(TOGGLE, "pause", False)
        )

    async def async_media_pause(self):
        await self.async_cloud_action(
            MediaPlayerEntityFeature.PAUSE, make_action(TOGGLE, "pause", True)
        )

    async def async_mute_volume(self, mute):
        await self.async_cloud_action(
            MediaPlayerEntityFeature.VOLUME_MUTE, make_action(TOGGLE, "mute", mute)
        )

    async def async_select_source(self, source):
        await self.async_cloud_action(
            MediaPlayerEntityFeature.SELECT_SOURCE,
            make_action(MODE, "input_source", source),
        )

    async def async_set_volume_level(self, volume):
        if self.volume_range is None or not self.volume_parameters.get(
            "random_access", True
        ):
            raise HomeAssistantError("Cloud volume control is not supported")

        minimum, maximum = self.volume_range
        step = self.cloud_volume_step
        value = minimum + (maximum - minimum) * volume

        if value <= minimum:
            value = minimum
        elif value >= maximum:
            value = maximum
        else:
            value = minimum + round((value - minimum) / step) * step
            value = round(max(minimum, min(maximum, value)), 6)

        await self.async_cloud_action(
            MediaPlayerEntityFeature.VOLUME_SET, make_action(RANGE, "volume", value)
        )

    async def async_change_volume(self, direction):
        step = self.cloud_volume_step
        action = make_action(RANGE, "volume", direction * step)
        action["state"]["relative"] = True

        await self.async_cloud_action(MediaPlayerEntityFeature.VOLUME_STEP, action)

    async def async_volume_up(self):
        await self.async_change_volume(1)

    async def async_volume_down(self):
        await self.async_change_volume(-1)


class YandexStation(YandexMediaPlayer):
    _attr_device_class = MediaPlayerDeviceClass.SPEAKER

    def __init__(self, coordinator, device, session):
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
        self.glagol = YandexGlagol(session, device_id, platform, self.update_state)

        self._attr_device_class = MediaPlayerDeviceClass.SPEAKER
        self._attr_unique_id = device_id
        metadata = {
            "manufacturer": "Yandex",
            "model": platform,
            **get_device_metadata(device),
        }
        self._attr_device_info = DeviceInfo(
            identifiers={(DOMAIN, device_id)},
            name=device["name"],
            suggested_area=coordinator.get_room(device),
            **metadata,
        )

    @property
    def cloud_voice(self):
        return get_capability(self.device, SERVER_ACTION, "text_action") is not None

    @property
    def cloud_tts(self):
        return get_capability(self.device, SERVER_ACTION, "phrase_action") is not None

    @property
    def quasar_volume(self):
        return get_capability(self.device, QUASAR, "volume")

    @property
    def quasar_volume_max(self):
        return 100 if self.platform in TV_PLATFORMS else 10

    @property
    def cloud_features(self):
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

        if self.cloud_tts:
            features |= MediaPlayerEntityFeature.PLAY_MEDIA

        return features

    @property
    def cloud_audio(self):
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
    def media_title(self):
        return (
            self._attr_media_title
            if self.local
            else self.cloud_audio.get("title") or None
        )

    @property
    def media_artist(self):
        return (
            self._attr_media_artist
            if self.local
            else self.cloud_audio.get("subtitle") or None
        )

    @property
    def available(self):
        return self.local or super().available

    @property
    def supported_features(self):
        if self.local:
            return self.local_features | (
                self.cloud_features
                if self.cloud_available
                else MediaPlayerEntityFeature(0)
            )

        return self.cloud_features

    @property
    def state(self):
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
    def volume_level(self):
        if self.local:
            return self._attr_volume_level

        if self.coordinator.quasar and self.quasar_volume is not None:
            value = (self.quasar_volume.get("state") or {}).get("value")

            if isinstance(value, dict):
                value = value.get("value")

            if type(value) in (int, float) and isfinite(value):
                return max(0, min(1, value / self.quasar_volume_max))

        return super().volume_level

    async def async_added_to_hass(self):
        await super().async_added_to_hass()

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

        await super().async_will_remove_from_hass()

    def update_state(self, state):
        self.local = state is not None
        player = (state or {}).get("playerState") or {}

        self._attr_volume_level = (state or {}).get("volume")
        self._attr_media_title = player.get("title")
        self._attr_media_artist = player.get("subtitle")
        self._attr_media_content_id = player.get("id")
        self._attr_media_content_type = MediaType.MUSIC if player else None
        self._attr_media_duration = player.get("duration") or None
        self._attr_media_position = player.get("progress")
        self._attr_media_position_updated_at = (
            datetime.now(timezone.utc) if player else None
        )

        cover = (player.get("extra") or {}).get("coverURI")
        if cover and "://" not in cover:
            cover = "https://" + cover.replace("%%", "400x400")
        self._attr_media_image_url = cover

        self._attr_state = (
            MediaPlayerState.PLAYING
            if (state or {}).get("playing")
            else MediaPlayerState.PAUSED if player else MediaPlayerState.IDLE
        )

        self.local_features = LOCAL_FEATURES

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

        if player.get("duration"):
            self.local_features |= MediaPlayerEntityFeature.SEEK

        self.async_write_ha_state()

    async def send(self, command, **kwargs):
        if not self.local:
            raise HomeAssistantError("Local station connection is unavailable")

        try:
            await self.glagol.send({"command": command, **kwargs})
        except (RuntimeError, OSError, asyncio.TimeoutError) as exc:
            raise HomeAssistantError("Station command failed") from exc

    async def send_cloud(self, text, is_tts=False):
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

    async def async_media_play(self):
        if self.local:
            await self.send("play")
        elif self.cloud_voice:
            await self.send_cloud("продолжить")
        else:
            await super().async_media_play()

    async def async_media_pause(self):
        if self.local:
            await self.send("stop")
        elif self.cloud_voice:
            await self.send_cloud("пауза")
        else:
            await super().async_media_pause()

    async def async_media_next_track(self):
        if self.local and self.local_features & MediaPlayerEntityFeature.NEXT_TRACK:
            await self.send("next")
        else:
            await self.send_cloud("следующий трек")

    async def async_media_previous_track(self):
        if self.local and self.local_features & MediaPlayerEntityFeature.PREVIOUS_TRACK:
            await self.send("prev")
        else:
            await self.send_cloud("прошлый трек")

    async def async_media_seek(self, position):
        await self.send("rewind", position=position)

    async def async_set_repeat(self, repeat):
        await self.send("repeat", mode={"all": "All", "one": "One", "off": "None"}[repeat])

    async def async_set_shuffle(self, shuffle):
        await self.send("shuffle", enable=shuffle)

    async def async_set_volume_level(self, volume):
        if self.local:
            await self.send("setVolume", volume=round(volume, 1))
        elif self.cloud_voice and self.quasar_volume is not None:
            value = round(max(0, min(1, volume)) * self.quasar_volume_max)
            await self.send_cloud(f"громкость на {value}")
        else:
            await super().async_set_volume_level(volume)

    async def async_change_volume(self, direction):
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

    async def update_form(self, name, **slots):
        await self.send(
            "serverAction",
            serverActionEventPayload={
                "type": "server_action",
                "name": "update_form",
                "payload": {
                    "form_update": {
                        "name": name,
                        "slots": [
                            {"type": "string", "name": k, "value": v}
                            for k, v in slots.items()
                        ],
                    },
                    "resubmit": True,
                },
            },
        )

    async def async_play_media(self, media_type, media_id, **kwargs):
        if media_type in ("text", "tts"):
            if self.local:
                await self.update_form(
                    "personal_assistant.scenarios.quasar.iot.repeat_phrase",
                    phrase_to_repeat=media_id,
                )
            else:
                await self.send_cloud(media_id, is_tts=True)

        elif media_type == "command":
            if self.local:
                await self.send("sendText", text=media_id)
            else:
                await self.send_cloud(media_id)

        elif media_type == "dialog":
            await self.update_form(
                "personal_assistant.scenarios.repeat_after_me",
                request=re.sub("[а-яё]+", lambda m: m.group(0).upper(), media_id),
            )

        elif media_type == "json":
            try:
                payload = json.loads(media_id)
                command = payload.pop("command")
                if not isinstance(command, str):
                    raise ValueError("Invalid command")
            except (ValueError, TypeError, KeyError, AttributeError) as exc:
                raise HomeAssistantError("Invalid Glagol JSON payload") from exc

            await self.send(command, **payload)

        elif re.fullmatch(r"\d+(?::\d+)?", media_id):
            payload = {"id": media_id, "type": media_type}
            extra = kwargs.get("extra") or {}

            if (shuffle := extra.get("shuffle")) is not None:
                payload["shuffle"] = bool(shuffle)

            await self.send("playMusic", **payload)

        else:
            raise HomeAssistantError("Unsupported media type")
