"""Binary properties of Yandex Smart Home devices."""

from homeassistant.components.binary_sensor import (
    BinarySensorDeviceClass,
    BinarySensorEntity,
)

from .hass.entity import EVENT, YandexIoTPropertyEntity, get_property_instance
from .station.entity import StationDiagnosticEntity, is_station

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


async def async_setup_entry(hass, entry, async_add_entities):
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
    def __init__(self, coordinator, device, instance, description):
        super().__init__(coordinator, device, EVENT, instance)
        self._attr_device_class, self.on_values, self.off_values = description

    @property
    def is_on(self):
        value = self.property_value

        if value in self.on_values:
            return True

        if value in self.off_values:
            return False

        return None


class YandexLocalConnection(StationDiagnosticEntity, BinarySensorEntity):
    _attr_device_class = BinarySensorDeviceClass.CONNECTIVITY

    @property
    def is_on(self):
        return self.station_state[0]
