"""Additional numeric controls for Yandex Smart Home devices."""

from math import isfinite
from typing import Any

from homeassistant.components.number import NumberEntity
from homeassistant.config_entries import ConfigEntry
from homeassistant.core import HomeAssistant
from homeassistant.helpers.entity import EntityCategory
from homeassistant.helpers.entity_platform import AddEntitiesCallback

from .api.device import (
    KETTLE,
    ON_OFF,
    RANGE,
    RANGE_INSTANCES,
    TEMPERATURE_OFFSETS,
    get_capability,
    get_kettle_temperature,
    get_light_power,
    is_climate_device,
    is_media_device,
    make_action,
)
from .hass.account import AccountData
from .hass.coordinator import YandexCoordinator
from .hass.entity import YandexIoTEntity
from .hass.openable import OPENABLE_TYPES

UNITS = {
    "unit.percent": "%",
    "unit.temperature.celsius": "°C",
    "unit.temperature.kelvin": "K",
}


async def async_setup_entry(
    hass: HomeAssistant,
    entry: ConfigEntry[AccountData],
    async_add_entities: AddEntitiesCallback,
) -> None:
    account = entry.runtime_data
    entities = []

    for device in account.get_devices(entry.options):
        native_ranges = get_native_ranges(device)

        for capability in device.get("capabilities", []):
            if capability.get("type") != RANGE:
                continue

            parameters = capability.get("parameters") or {}
            instance = parameters.get("instance")

            if instance not in RANGE_INSTANCES or instance in native_ranges:
                continue

            if not parameters.get("random_access", True):
                continue

            if limits := get_range_limits(parameters):
                entities.append(
                    YandexNumber(
                        account.coordinator, device, instance, parameters, limits
                    )
                )

    async_add_entities(entities)


class YandexNumber(YandexIoTEntity, NumberEntity):
    def __init__(
        self,
        coordinator: YandexCoordinator,
        device: dict[str, Any],
        instance: str,
        parameters: dict[str, Any],
        limits: tuple[float, float, float],
    ) -> None:
        super().__init__(coordinator, device, f"range_{instance}")

        self.instance = instance
        self._attr_translation_key = instance

        if instance in ("door_lock_auto_relock", "door_lock_doorbell_ringtone"):
            self._attr_entity_category = EntityCategory.CONFIG

        unit = parameters.get("unit")

        if unit is None and instance in ("brightness", "humidity", "open"):
            unit = "unit.percent"

        self._attr_native_unit_of_measurement = UNITS.get(unit)
        (
            self._attr_native_min_value,
            self._attr_native_max_value,
            self._attr_native_step,
        ) = limits

    @property
    def native_value(self) -> float | None:
        value = self.get_value(RANGE, self.instance)

        if type(value) in (int, float) and isfinite(value):
            return value

        return None

    async def async_set_native_value(self, value: float) -> None:
        minimum = self.native_min_value
        maximum = self.native_max_value
        precision = self.native_step

        if value <= minimum:
            value = minimum
        elif value >= maximum:
            value = maximum
        else:
            value = minimum + round((value - minimum) / precision) * precision
            value = round(max(minimum, min(maximum, value)), 6)

        await self.async_send([make_action(RANGE, self.instance, value)])


def get_native_ranges(device: dict[str, Any]) -> set[str]:
    native = set()
    device_type = device.get("type") or ""

    if is_media_device(device):
        native.add("volume")

    if device_type in OPENABLE_TYPES:
        native.add("open")

    if device_type == KETTLE and get_kettle_temperature(device) is not None:
        native.add("temperature")

    if get_light_power(device) is not None:
        native.add("brightness")

    if get_capability(device, ON_OFF) is None:
        return native

    if is_climate_device(device):
        capability = get_capability(device, RANGE, "temperature") or {}
        parameters = capability.get("parameters") or {}

        if parameters.get("unit") in TEMPERATURE_OFFSETS:
            native.add("temperature")

    if device_type == "devices.types.humidifier":
        native.add("humidity")

    return native


def get_range_limits(parameters: dict[str, Any]) -> tuple[float, float, float] | None:
    limits = parameters.get("range") or {}
    minimum = limits.get("min")
    maximum = limits.get("max")

    if parameters.get("instance") in ("brightness", "humidity", "open"):
        if minimum is None:
            minimum = 0

        if maximum is None:
            maximum = 100

    precision = limits.get("precision") or 1

    if not all(
        type(value) in (int, float) and isfinite(value)
        for value in (minimum, maximum, precision)
    ):
        return None

    if minimum >= maximum or precision <= 0:
        return None

    return minimum, maximum, precision
