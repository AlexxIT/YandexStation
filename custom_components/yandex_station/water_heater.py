"""Yandex Smart Home kettles."""

from math import isfinite
from typing import Any

from homeassistant.components.water_heater import (
    WaterHeaterEntity,
    WaterHeaterEntityFeature,
)
from homeassistant.config_entries import ConfigEntry
from homeassistant.const import MAJOR_VERSION, MINOR_VERSION, UnitOfTemperature
from homeassistant.core import HomeAssistant
from homeassistant.exceptions import HomeAssistantError
from homeassistant.helpers.entity_platform import AddEntitiesCallback

from .api.device import (
    FLOAT,
    KETTLE,
    MODE,
    ON_OFF,
    RANGE,
    TEMPERATURE_OFFSETS,
    get_capability,
    get_kettle_temperature,
    get_modes,
    get_property,
    make_action,
)
from .hass.account import AccountData
from .hass.coordinator import YandexCoordinator
from .hass.entity import YandexIoTEntity


async def async_setup_entry(
    hass: HomeAssistant,
    entry: ConfigEntry[AccountData],
    async_add_entities: AddEntitiesCallback,
) -> None:
    account = entry.runtime_data

    async_add_entities(
        YandexKettle(account.coordinator, device)
        for device in account.get_devices(entry.options)
        if device.get("type") == KETTLE
        and (
            get_capability(device, ON_OFF) is not None
            or get_modes(device, "tea_mode")
            or get_kettle_temperature(device) is not None
        )
    )


class YandexKettle(YandexIoTEntity, WaterHeaterEntity):
    _attr_name = None
    _attr_translation_key = "water_heater"
    _attr_native_temperature_unit = UnitOfTemperature.CELSIUS

    if (MAJOR_VERSION, MINOR_VERSION) < (2026, 11):
        _attr_temperature_unit = UnitOfTemperature.CELSIUS

    def __init__(self, coordinator: YandexCoordinator, device: dict[str, Any]) -> None:
        super().__init__(coordinator, device, "water_heater")

        self.power = get_capability(device, ON_OFF) is not None
        self.tea_modes = get_modes(device, "tea_mode")
        self.temperature_range = get_kettle_temperature(device)
        self._attr_operation_list = list(
            dict.fromkeys((["on", "off"] if self.power else []) + self.tea_modes)
        )
        self._attr_supported_features = WaterHeaterEntityFeature(0)

        if self._attr_operation_list:
            self._attr_supported_features |= WaterHeaterEntityFeature.OPERATION_MODE

        if self.power:
            self._attr_supported_features |= WaterHeaterEntityFeature.ON_OFF

        if self.temperature_range is not None:
            (
                self._attr_min_temp,
                self._attr_max_temp,
                _,
                self._attr_target_temperature_step,
            ) = self.temperature_range
            self._attr_supported_features |= WaterHeaterEntityFeature.TARGET_TEMPERATURE

    @property
    def current_operation(self) -> str | None:
        power = self.get_value(ON_OFF, "on")
        mode = self.get_value(MODE, "tea_mode")

        if power is False:
            return "off"

        if mode in self.tea_modes:
            return mode

        if power is True:
            return "on"

        return None

    @property
    def native_current_temperature(self) -> float | None:
        prop = get_property(self.device, FLOAT, "temperature") or {}
        parameters = prop.get("parameters") or {}
        value = (prop.get("state") or {}).get("value")

        if type(value) not in (int, float) or not isfinite(value):
            return None

        offset = TEMPERATURE_OFFSETS.get(parameters.get("unit"))
        if offset is not None:
            return value - offset

        return None

    @property
    def native_target_temperature(self) -> float | None:
        value = self.get_value(RANGE, "temperature")

        if (
            self.temperature_range is not None
            and type(value) in (int, float)
            and isfinite(value)
        ):
            return value - self.temperature_range[2]

        return None

    if (MAJOR_VERSION, MINOR_VERSION) < (2026, 11):
        current_temperature = native_current_temperature
        target_temperature = native_target_temperature

    async def async_set_operation_mode(self, operation_mode: str) -> None:
        if self.power and operation_mode in ("on", "off"):
            await self.async_send([make_action(ON_OFF, "on", operation_mode == "on")])
        elif operation_mode in self.tea_modes:
            await self.async_send([make_action(MODE, "tea_mode", operation_mode)])
        else:
            raise HomeAssistantError("Unsupported kettle mode")

    async def async_turn_on(self, **kwargs: Any) -> None:
        await self.async_set_operation_mode("on")

    async def async_turn_off(self, **kwargs: Any) -> None:
        await self.async_set_operation_mode("off")

    async def async_set_temperature(
        self, temperature: float | None = None, **kwargs: Any
    ) -> None:
        if self.temperature_range is None or temperature is None:
            raise HomeAssistantError("Target temperature is unavailable")

        minimum, maximum, offset, step = self.temperature_range
        if not minimum <= temperature <= maximum:
            raise HomeAssistantError("Temperature outside the supported range")

        temperature = minimum + round((temperature - minimum) / step) * step
        value = round(min(maximum, temperature) + offset, 6)
        await self.async_send([make_action(RANGE, "temperature", value)])
