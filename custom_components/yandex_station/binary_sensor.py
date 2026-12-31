"""Binary properties of Yandex Smart Home devices."""

from typing import Any

from homeassistant.components.binary_sensor import (
    BinarySensorDeviceClass,
    BinarySensorEntity,
)
from homeassistant.config_entries import ConfigEntry
from homeassistant.core import HomeAssistant
from homeassistant.helpers.entity import EntityCategory
from homeassistant.helpers.entity_platform import AddEntitiesCallback

from .api.device import EVENT, get_property_instance
from .api.quasar_info import is_station
from .hass.account import AccountData
from .hass.coordinator import YandexCoordinator
from .hass.entity import YandexIoTPropertyEntity
from .station.entity import StationDiagnosticEntity

# Device class, active values, inactive values.
SENSOR_TYPES = {
    "open": (
        BinarySensorDeviceClass.OPENING,
        ("opened", "opened_for_1m", "opened_for_2m", "opened_for_5m", "opened_for_10m"),
        ("closed",),
    ),
    "motion": (
        BinarySensorDeviceClass.MOTION,
        ("detected", "detected_multiple"),
        (
            "not_detected",
            "not_detected_within_1m",
            "not_detected_within_2m",
            "not_detected_within_5m",
            "not_detected_within_10m",
            "not_detected_within_30m",
        ),
    ),
    "camera_hw_mute": (None, ("hw_mute_enabled",), ("hw_mute_disabled",)),
    "serviceability": (
        BinarySensorDeviceClass.PROBLEM,
        (
            "short_or_open_circuit",
            "radiator_valve_blockage",
            "radiator_valve_too_long",
            "radiator_valve_too_short",
            "radiator_valve_has_no_resistance",
            "button_pressed_for_too_long",
        ),
        ("normal",),
    ),
    "video_detection": (
        BinarySensorDeviceClass.OCCUPANCY,
        ("human_present",),
        (
            "human_not_present",
            "not_present_within_1m",
            "not_present_within_2m",
            "not_present_within_5m",
            "not_present_within_10m",
            "not_present_within_30m",
        ),
    ),
    "smoke": (BinarySensorDeviceClass.SMOKE, ("detected", "high"), ("not_detected",)),
    "gas": (BinarySensorDeviceClass.GAS, ("detected", "high"), ("not_detected",)),
    "battery_level": (BinarySensorDeviceClass.BATTERY, ("low",), ("normal",)),
    "food_level": (BinarySensorDeviceClass.PROBLEM, ("empty", "low"), ("normal",)),
    "water_level": (BinarySensorDeviceClass.PROBLEM, ("empty", "low"), ("normal",)),
    "water_leak": (BinarySensorDeviceClass.MOISTURE, ("leak",), ("dry",)),
}


async def async_setup_entry(
    hass: HomeAssistant,
    entry: ConfigEntry[AccountData],
    async_add_entities: AddEntitiesCallback,
) -> None:
    account = entry.runtime_data
    entities = []

    for device in account.get_devices(entry.options):
        if is_station(device):
            entities.append(
                YandexLocalConnection(account.coordinator, device, "local_connection")
            )

        for prop in device.get("properties", []):
            if prop.get("type") != EVENT:
                continue

            instance = get_property_instance(prop)
            description = SENSOR_TYPES.get(instance)

            if description is not None:
                entities.append(
                    YandexBinarySensor(
                        account.coordinator, device, instance, description
                    )
                )

    async_add_entities(entities)


class YandexBinarySensor(YandexIoTPropertyEntity, BinarySensorEntity):
    def __init__(
        self,
        coordinator: YandexCoordinator,
        device: dict[str, Any],
        instance: str,
        description: tuple[
            BinarySensorDeviceClass | None, tuple[str, ...], tuple[str, ...]
        ],
    ) -> None:
        super().__init__(coordinator, device, EVENT, instance)
        self._attr_device_class, self.on_values, self.off_values = description

        if instance in ("battery_level", "serviceability"):
            self._attr_entity_category = EntityCategory.DIAGNOSTIC

    @property
    def is_on(self) -> bool | None:
        value = self.property_value

        if value in self.on_values:
            return True

        if value in self.off_values:
            return False

        return None


class YandexLocalConnection(StationDiagnosticEntity, BinarySensorEntity):
    _attr_device_class = BinarySensorDeviceClass.CONNECTIVITY

    @property
    def is_on(self) -> bool:
        return self.station_state[0]
