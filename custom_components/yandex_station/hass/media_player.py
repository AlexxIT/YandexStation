"""Cloud media player for Yandex Smart Home devices."""

from math import isfinite
from typing import Any

from homeassistant.components.media_player import (
    MediaPlayerDeviceClass,
    MediaPlayerEntity,
    MediaPlayerEntityFeature,
    MediaPlayerState,
    MediaType,
)
from homeassistant.exceptions import HomeAssistantError

from .coordinator import YandexCoordinator
from .entity import YandexIoTEntity
from ..api.device import (
    MODE,
    ON_OFF,
    RANGE,
    TOGGLE,
    get_capability,
    get_modes,
    make_action,
)
from ..api.quasar_info import is_station

DEVICE_CLASSES = {
    "devices.types.media_device.tv": MediaPlayerDeviceClass.TV,
    "devices.types.media_device.tv_box": MediaPlayerDeviceClass.TV,
    "devices.types.media_device.receiver": MediaPlayerDeviceClass.RECEIVER,
}


class YandexMediaPlayer(YandexIoTEntity, MediaPlayerEntity):
    _attr_name = None
    _attr_translation_key = "media_player"

    def __init__(self, coordinator: YandexCoordinator, device: dict[str, Any]) -> None:
        super().__init__(coordinator, device, "media_player")

        self._attr_device_class = DEVICE_CLASSES.get(device.get("type"))

        if (device.get("type") or "").startswith("devices.types.smart_speaker"):
            self._attr_device_class = MediaPlayerDeviceClass.SPEAKER

    @property
    def volume_parameters(self) -> dict[str, Any]:
        capability = get_capability(self.device, RANGE, "volume") or {}

        return capability.get("parameters") or {}

    @property
    def cloud_volume_step(self) -> float:
        step = (self.volume_parameters.get("range") or {}).get("precision")

        if type(step) in (int, float) and isfinite(step) and step > 0:
            return step

        return 1

    @property
    def volume_range(self) -> tuple[float, float] | None:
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
    def cloud_features(self) -> MediaPlayerEntityFeature:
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

        if (channel := get_capability(device, RANGE, "channel")) is not None:
            features |= (
                MediaPlayerEntityFeature.NEXT_TRACK
                | MediaPlayerEntityFeature.PREVIOUS_TRACK
            )
            if not is_station(device) and (channel.get("parameters") or {}).get(
                "random_access"
            ):
                features |= MediaPlayerEntityFeature.PLAY_MEDIA

        if self.source_list:
            features |= MediaPlayerEntityFeature.SELECT_SOURCE

        return features

    @property
    def cloud_available(self) -> bool:
        return super().available

    @property
    def available(self) -> bool:
        return self.cloud_available

    @property
    def supported_features(self) -> MediaPlayerEntityFeature:
        return self.cloud_features

    @property
    def state(self) -> MediaPlayerState | None:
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
    def assumed_state(self) -> bool:
        # Keep native HA controls available for devices without a player state.
        return not is_station(self.device) and self.state is None

    @property
    def volume_level(self) -> float | None:
        value = self.get_value(RANGE, "volume")
        limits = self.volume_range

        if type(value) not in (int, float) or not isfinite(value) or limits is None:
            return None

        minimum, maximum = limits
        return max(0, min(1, (value - minimum) / (maximum - minimum)))

    @property
    def is_volume_muted(self) -> bool | None:
        value = self.get_value(TOGGLE, "mute")

        return value if isinstance(value, bool) else self._attr_is_volume_muted

    @property
    def source_list(self) -> list[str]:
        return get_modes(self.device, "input_source")

    @property
    def source(self) -> str | None:
        return self.get_value(MODE, "input_source")

    async def async_cloud_action(
        self, feature: MediaPlayerEntityFeature, action: dict[str, Any]
    ) -> None:
        if not self.cloud_available or not self.cloud_features & feature:
            raise HomeAssistantError("Cloud media player command is unavailable")

        await self.async_send([action])

    async def async_turn_on(self) -> None:
        await self.async_cloud_action(
            MediaPlayerEntityFeature.TURN_ON, make_action(ON_OFF, "on", True)
        )

    async def async_turn_off(self) -> None:
        await self.async_cloud_action(
            MediaPlayerEntityFeature.TURN_OFF, make_action(ON_OFF, "on", False)
        )

    async def async_media_play(self) -> None:
        await self.async_cloud_action(
            MediaPlayerEntityFeature.PLAY, make_action(TOGGLE, "pause", False)
        )

    async def async_media_pause(self) -> None:
        await self.async_cloud_action(
            MediaPlayerEntityFeature.PAUSE, make_action(TOGGLE, "pause", True)
        )

    async def async_media_next_track(self) -> None:
        action = make_action(RANGE, "channel", 1)
        action["state"]["relative"] = True
        await self.async_cloud_action(MediaPlayerEntityFeature.NEXT_TRACK, action)

    async def async_media_previous_track(self) -> None:
        action = make_action(RANGE, "channel", -1)
        action["state"]["relative"] = True
        await self.async_cloud_action(MediaPlayerEntityFeature.PREVIOUS_TRACK, action)

    async def async_play_media(
        self, media_type: str, media_id: str | int, **kwargs: Any
    ) -> None:
        if media_type != MediaType.CHANNEL:
            raise HomeAssistantError("Only channel selection is supported")

        try:
            channel = int(media_id)
        except (ValueError, TypeError) as exc:
            raise HomeAssistantError("Invalid channel number") from exc

        if channel < 0:
            raise HomeAssistantError("Invalid channel number")

        await self.async_cloud_action(
            MediaPlayerEntityFeature.PLAY_MEDIA, make_action(RANGE, "channel", channel)
        )

    async def async_mute_volume(self, mute: bool) -> None:
        await self.async_cloud_action(
            MediaPlayerEntityFeature.VOLUME_MUTE, make_action(TOGGLE, "mute", mute)
        )

        capability = get_capability(self.device, TOGGLE, "mute") or {}

        if (
            not is_station(self.device)
            and not capability.get("retrievable")
            and not capability.get("reportable")
        ):
            self._attr_is_volume_muted = mute
            self.async_write_ha_state()

    async def async_select_source(self, source: str) -> None:
        await self.async_cloud_action(
            MediaPlayerEntityFeature.SELECT_SOURCE,
            make_action(MODE, "input_source", source),
        )

    async def async_set_volume_level(self, volume: float) -> None:
        limits = self.volume_range

        if limits is None or not self.volume_parameters.get("random_access", True):
            raise HomeAssistantError("Cloud volume control is not supported")

        minimum, maximum = limits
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

    async def async_change_volume(self, direction: int) -> None:
        step = self.cloud_volume_step
        action = make_action(RANGE, "volume", direction * step)
        action["state"]["relative"] = True

        await self.async_cloud_action(MediaPlayerEntityFeature.VOLUME_STEP, action)

    async def async_volume_up(self) -> None:
        await self.async_change_volume(1)

    async def async_volume_down(self) -> None:
        await self.async_change_volume(-1)
