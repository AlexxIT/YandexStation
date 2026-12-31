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
    "open": (BinarySensorDeviceClass.OPENING, ("opened",), ("closed",)),
    "motion": (BinarySensorDeviceClass.MOTION, ("detected",), ("not_detected",)),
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
        description: tuple[BinarySensorDeviceClass, tuple[str, ...], tuple[str, ...]],
    ) -> None:
        super().__init__(coordinator, device, EVENT, instance)
        self._attr_device_class, self.on_values, self.off_values = description

        if instance == "battery_level":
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
