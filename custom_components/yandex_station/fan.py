"""Yandex Smart Home fans and air purifiers."""

from typing import Any

from homeassistant.components.fan import FanEntity, FanEntityFeature
from homeassistant.config_entries import ConfigEntry
from homeassistant.core import HomeAssistant
from homeassistant.exceptions import HomeAssistantError
from homeassistant.helpers.entity_platform import AddEntitiesCallback
from homeassistant.util.percentage import (
    ordered_list_item_to_percentage,
    percentage_to_ordered_list_item,
)

from .api.device import (
    FAN_DEVICE_TYPES,
    MODE,
    ON_OFF,
    TOGGLE,
    get_capability,
    get_modes,
    get_speed_instance,
    make_action,
)
from .hass.account import AccountData
from .hass.coordinator import YandexCoordinator
from .hass.entity import YandexIoTEntity

SPEEDS = ("min", "quiet", "low", "medium", "high", "max", "turbo")


async def async_setup_entry(
    hass: HomeAssistant,
    entry: ConfigEntry[AccountData],
    async_add_entities: AddEntitiesCallback,
) -> None:
    account = entry.runtime_data
    entities = []

    for device in account.get_devices(entry.options):
        if device.get("type") not in FAN_DEVICE_TYPES:
            continue

        if get_capability(device, ON_OFF) is None:
            continue

        entities.append(YandexFan(account.coordinator, device))

    async_add_entities(entities)


class YandexFan(YandexIoTEntity, FanEntity):
    _attr_name = None
    _attr_translation_key = "fan"

    def __init__(self, coordinator: YandexCoordinator, device: dict[str, Any]) -> None:
        super().__init__(coordinator, device, "fan")

        self._attr_supported_features = (
            FanEntityFeature.TURN_ON | FanEntityFeature.TURN_OFF
        )

        self.speed_instance = get_speed_instance(device)
        modes = get_modes(device, self.speed_instance)

        self.speeds = [speed for speed in SPEEDS if speed in modes]
        self._attr_speed_count = len(self.speeds)
        self._attr_preset_modes = [mode for mode in modes if mode not in self.speeds]

        if self.speeds:
            self._attr_supported_features |= FanEntityFeature.SET_SPEED

        if self._attr_preset_modes:
            self._attr_supported_features |= FanEntityFeature.PRESET_MODE

        if get_capability(device, TOGGLE, "oscillation"):
            self._attr_supported_features |= FanEntityFeature.OSCILLATE

    @property
    def is_on(self) -> bool | None:
        value = self.get_value(ON_OFF, "on")

        return value if isinstance(value, bool) else None

    @property
    def percentage(self) -> int | None:
        if self.is_on is False:
            return 0

        speed = self.get_value(MODE, self.speed_instance)

        if speed in self.speeds:
            return ordered_list_item_to_percentage(self.speeds, speed)

        return None

    @property
    def preset_mode(self) -> str | None:
        mode = self.get_value(MODE, self.speed_instance)

        return mode if mode in self.preset_modes else None

    @property
    def oscillating(self) -> bool | None:
        return self.get_value(TOGGLE, "oscillation")

    async def async_turn_on(
        self,
        percentage: int | None = None,
        preset_mode: str | None = None,
        **kwargs: Any,
    ) -> None:
        if percentage == 0:
            await self.async_turn_off()
            return

        actions = []

        if self.is_on is not True:
            actions.append(make_action(ON_OFF, "on", True))

        if preset_mode is not None:
            if preset_mode not in self.preset_modes:
                raise HomeAssistantError("Unsupported fan preset mode")

            actions.append(make_action(MODE, self.speed_instance, preset_mode))

        elif percentage is not None:
            if not self.speeds:
                raise HomeAssistantError("Fan speed control is not supported")

            speed = percentage_to_ordered_list_item(self.speeds, percentage)
            actions.append(make_action(MODE, self.speed_instance, speed))

        if actions:
            await self.async_send(actions)

    async def async_turn_off(self, **kwargs: Any) -> None:
        await self.async_send([make_action(ON_OFF, "on", False)])

    async def async_set_percentage(self, percentage: int | None) -> None:
        await self.async_turn_on(percentage=percentage)

    async def async_set_preset_mode(self, preset_mode: str | None) -> None:
        await self.async_turn_on(preset_mode=preset_mode)

    async def async_oscillate(self, oscillating: bool) -> None:
        await self.async_send([make_action(TOGGLE, "oscillation", oscillating)])
