"""Yandex Smart Home thermostats and air conditioners."""

from math import isfinite
from typing import Any

from homeassistant.components.climate import (
    ATTR_HVAC_MODE,
    ClimateEntity,
    ClimateEntityFeature,
    HVACMode,
)
from homeassistant.config_entries import ConfigEntry
from homeassistant.const import ATTR_TEMPERATURE, UnitOfTemperature
from homeassistant.core import HomeAssistant
from homeassistant.helpers.entity_platform import AddEntitiesCallback

from .api.device import (
    FLOAT,
    HVAC_MODE_VALUES,
    MODE,
    ON_OFF,
    RANGE,
    TEMPERATURE_OFFSETS,
    get_capability,
    get_hvac_mode_instance,
    get_modes,
    get_property,
    is_climate_device,
    make_action,
)
from .hass.account import AccountData
from .hass.coordinator import YandexCoordinator
from .hass.entity import YandexIoTEntity

HVAC_MODES = {mode: HVACMode(mode) for mode in HVAC_MODE_VALUES}
SWING_MODES = {
    "auto": "on",
    "horizontal": "horizontal",
    "stationary": "off",
    "vertical": "vertical",
}


async def async_setup_entry(
    hass: HomeAssistant,
    entry: ConfigEntry[AccountData],
    async_add_entities: AddEntitiesCallback,
) -> None:
    account = entry.runtime_data
    entities = []

    for device in account.get_devices(entry.options):
        if not is_climate_device(device):
            continue

        default_mode = (
            HVACMode.COOL
            if device["type"] == "devices.types.thermostat.ac"
            else HVACMode.HEAT
        )
        entities.append(YandexClimate(account.coordinator, device, default_mode))

    async_add_entities(entities)


class YandexClimate(YandexIoTEntity, ClimateEntity):
    _attr_name = None
    _attr_translation_key = "climate"
    _attr_native_temperature_unit = UnitOfTemperature.CELSIUS

    def __init__(
        self,
        coordinator: YandexCoordinator,
        device: dict[str, Any],
        default_mode: HVACMode,
    ) -> None:
        super().__init__(coordinator, device, "climate")
        self.default_mode = default_mode
        self.mode_instance = get_hvac_mode_instance(device)

        modes = get_modes(device, self.mode_instance)
        self.thermostat_modes = [
            HVAC_MODES[mode] for mode in modes if mode in HVAC_MODES
        ]
        self.extra_modes = [mode for mode in modes if mode not in HVAC_MODES]
        self._attr_preset_modes = (
            ["none", *self.extra_modes] if self.extra_modes else []
        )
        # The API reports a preset instead of the underlying HVAC mode.
        self.preset_hvac_mode = (
            HVACMode.AUTO
            if HVACMode.AUTO in self.thermostat_modes
            else (self.thermostat_modes or [default_mode])[0]
        )
        self._attr_hvac_modes = [
            HVACMode.OFF,
            *(self.thermostat_modes or [default_mode]),
        ]
        self._attr_supported_features = (
            ClimateEntityFeature.TURN_ON | ClimateEntityFeature.TURN_OFF
        )

        if self.extra_modes:
            self._attr_supported_features |= ClimateEntityFeature.PRESET_MODE

        capability = get_capability(device, RANGE, "temperature") or {}
        parameters = capability.get("parameters") or {}
        limits = parameters.get("range") or {}

        self.temperature_offset = TEMPERATURE_OFFSETS.get(parameters.get("unit"))
        self.temperature_range = limits

        if (
            capability
            and parameters.get("random_access", True)
            and self.temperature_offset is not None
        ):
            self._attr_min_temp = round(
                limits.get("min", 7 + self.temperature_offset)
                - self.temperature_offset,
                2,
            )
            self._attr_max_temp = round(
                limits.get("max", 35 + self.temperature_offset)
                - self.temperature_offset,
                2,
            )
            self._attr_target_temperature_step = limits.get("precision") or 1
            self._attr_supported_features |= ClimateEntityFeature.TARGET_TEMPERATURE

        self._attr_fan_modes = get_modes(device, "fan_speed")

        if self._attr_fan_modes:
            self._attr_supported_features |= ClimateEntityFeature.FAN_MODE

        self.swing_modes_map = {
            SWING_MODES.get(mode, mode): mode for mode in get_modes(device, "swing")
        }
        self._attr_swing_modes = list(self.swing_modes_map)

        if self._attr_swing_modes:
            self._attr_supported_features |= ClimateEntityFeature.SWING_MODE

    @property
    def hvac_mode(self) -> HVACMode | None:
        power = self.get_value(ON_OFF, "on")

        if power is False:
            return HVACMode.OFF

        if power is not True:
            return None

        if not self.thermostat_modes:
            return self.default_mode

        mode = self.get_value(MODE, self.mode_instance)

        if mode in self.extra_modes:
            return self.preset_hvac_mode

        return HVAC_MODES.get(mode)

    @property
    def preset_mode(self) -> str | None:
        if not self.extra_modes:
            return None

        power = self.get_value(ON_OFF, "on")
        mode = self.get_value(MODE, self.mode_instance)

        if power is False:
            return "none"

        if power is not True or mode is None:
            return None

        return mode if mode in self.extra_modes else "none"

    @property
    def native_current_temperature(self) -> float | None:
        prop = get_property(self.device, FLOAT, "temperature") or {}
        value = (prop.get("state") or {}).get("value")
        offset = TEMPERATURE_OFFSETS.get((prop.get("parameters") or {}).get("unit"))

        if type(value) in (int, float) and isfinite(value) and offset is not None:
            return round(value - offset, 2)

        return None

    @property
    def native_target_temperature(self) -> float | None:
        value = self.get_value(RANGE, "temperature")

        if (
            type(value) in (int, float)
            and isfinite(value)
            and self.temperature_offset is not None
        ):
            return round(value - self.temperature_offset, 2)

        return None

    @property
    def fan_mode(self) -> str | None:
        return self.get_value(MODE, "fan_speed")

    @property
    def swing_mode(self) -> str | None:
        mode = self.get_value(MODE, "swing")
        return SWING_MODES.get(mode, mode)

    def mode_actions(self, hvac_mode: HVACMode) -> list[dict[str, Any]]:
        if hvac_mode == HVACMode.OFF:
            return [make_action(ON_OFF, "on", False)]

        actions = []

        if self.get_value(ON_OFF, "on") is not True:
            actions.append(make_action(ON_OFF, "on", True))

        if hvac_mode in self.thermostat_modes:
            actions.append(make_action(MODE, self.mode_instance, str(hvac_mode)))

        return actions

    def temperature_action(self, temperature: float) -> dict[str, Any]:
        offset = self.temperature_offset
        limits = self.temperature_range
        minimum = limits.get("min", self.min_temp + offset)
        maximum = limits.get("max", self.max_temp + offset)
        precision = self.target_temperature_step

        value = temperature + offset
        value = minimum + round((value - minimum) / precision) * precision
        value = round(max(minimum, min(maximum, value)), 6)

        return make_action(RANGE, "temperature", value)

    async def async_set_hvac_mode(self, hvac_mode: HVACMode) -> None:
        if actions := self.mode_actions(hvac_mode):
            await self.async_send(actions)

    async def async_set_temperature(self, **kwargs: Any) -> None:
        actions = []

        if (hvac_mode := kwargs.get(ATTR_HVAC_MODE)) is not None:
            actions.extend(self.mode_actions(hvac_mode))

        if (temperature := kwargs.get(ATTR_TEMPERATURE)) is not None:
            actions.append(self.temperature_action(temperature))

        if actions:
            await self.async_send(actions)

    async def async_set_preset_mode(self, preset_mode: str) -> None:
        if preset_mode == "none":
            if self.preset_mode in self.extra_modes:
                await self.async_set_hvac_mode(self.preset_hvac_mode)
            return

        actions = []
        if self.get_value(ON_OFF, "on") is not True:
            actions.append(make_action(ON_OFF, "on", True))
        actions.append(make_action(MODE, self.mode_instance, preset_mode))

        await self.async_send(actions)

    async def async_set_fan_mode(self, fan_mode: str) -> None:
        await self.async_send([make_action(MODE, "fan_speed", fan_mode)])

    async def async_set_swing_mode(self, swing_mode: str) -> None:
        await self.async_send(
            [make_action(MODE, "swing", self.swing_modes_map[swing_mode])]
        )

    async def async_turn_on(self) -> None:
        await self.async_send([make_action(ON_OFF, "on", True)])

    async def async_turn_off(self) -> None:
        await self.async_send([make_action(ON_OFF, "on", False)])
