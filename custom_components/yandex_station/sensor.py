"""Numeric properties of Yandex Smart Home devices."""

from math import isfinite
from typing import Any

from homeassistant.components.sensor import (
    SensorDeviceClass,
    SensorEntity,
    SensorStateClass,
)
from homeassistant.config_entries import ConfigEntry
from homeassistant.core import HomeAssistant
from homeassistant.helpers.dispatcher import async_dispatcher_connect
from homeassistant.helpers.entity import EntityCategory
from homeassistant.helpers.entity_platform import AddEntitiesCallback

from .api.device import (
    EVENT,
    FLOAT,
    get_property_instance,
    is_climate_device,
    is_humidifier_device,
    is_water_heater_device,
)
from .api.quasar_info import is_station
from .hass.account import AccountData
from .hass.coordinator import YandexCoordinator
from .hass.entity import YandexIoTPropertyEntity, get_device_info

SENSOR_TYPES = {
    ("amperage", "unit.ampere"): (SensorDeviceClass.CURRENT, "A"),
    ("battery_level", "unit.percent"): (SensorDeviceClass.BATTERY, "%"),
    ("co2_level", "unit.ppm"): (SensorDeviceClass.CO2, "ppm"),
    ("electricity_meter", "unit.kilowatt_hour"): (SensorDeviceClass.ENERGY, "kWh"),
    ("food_level", "unit.percent"): (None, "%"),
    ("gas_meter", "unit.cubic_meter"): (SensorDeviceClass.GAS, "m³"),
    ("heat_meter", "unit.gigacalorie"): (SensorDeviceClass.ENERGY, "Gcal"),
    ("humidity", "unit.percent"): (SensorDeviceClass.HUMIDITY, "%"),
    ("illumination", "unit.illumination.lux"): (SensorDeviceClass.ILLUMINANCE, "lx"),
    ("meter", None): (None, None),
    ("occupancy", "unit.object_quantity"): (None, None),
    ("pm1_density", "unit.density.mcg_m3"): (SensorDeviceClass.PM1, "μg/m³"),
    ("pm2.5_density", "unit.density.mcg_m3"): (SensorDeviceClass.PM25, "μg/m³"),
    ("pm10_density", "unit.density.mcg_m3"): (SensorDeviceClass.PM10, "μg/m³"),
    ("power", "unit.watt"): (SensorDeviceClass.POWER, "W"),
    ("pressure", "unit.pressure.atm"): (SensorDeviceClass.PRESSURE, "atm"),
    ("pressure", "unit.pressure.pascal"): (SensorDeviceClass.PRESSURE, "Pa"),
    ("pressure", "unit.pressure.bar"): (SensorDeviceClass.PRESSURE, "bar"),
    ("pressure", "unit.pressure.mmhg"): (SensorDeviceClass.PRESSURE, "mmHg"),
    ("signal_level", "unit.percent"): (None, "%"),
    ("temperature", "unit.temperature.celsius"): (SensorDeviceClass.TEMPERATURE, "°C"),
    ("temperature", "unit.temperature.kelvin"): (SensorDeviceClass.TEMPERATURE, "K"),
    ("tvoc", "unit.density.mcg_m3"): (
        SensorDeviceClass.VOLATILE_ORGANIC_COMPOUNDS,
        "μg/m³",
    ),
    ("tvoc", "unit.ppb"): (SensorDeviceClass.VOLATILE_ORGANIC_COMPOUNDS_PARTS, "ppb"),
    ("voltage", "unit.volt"): (SensorDeviceClass.VOLTAGE, "V"),
    ("water_level", "unit.percent"): (None, "%"),
    ("water_meter", "unit.cubic_meter"): (SensorDeviceClass.WATER, "m³"),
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
            entities.append(YandexAliceState(account.coordinator, device))

        for prop in device.get("properties", []):
            instance = get_property_instance(prop)

            if prop.get("type") == EVENT and instance == "charging_status":
                options = [
                    event["value"]
                    for event in (prop.get("parameters") or {}).get("events", [])
                ]
                if options:
                    entities.append(
                        YandexChargingStatus(
                            account.coordinator, device, instance, options
                        )
                    )

            if prop.get("type") != FLOAT:
                continue

            if instance == "temperature" and (
                is_climate_device(device) or is_water_heater_device(device)
            ):
                continue

            if instance == "humidity" and is_humidifier_device(device):
                continue

            unit = (prop.get("parameters") or {}).get("unit")
            description = SENSOR_TYPES.get((instance, unit))

            if description is not None:
                entities.append(
                    YandexSensor(account.coordinator, device, instance, description)
                )

    async_add_entities(entities)


class YandexSensor(YandexIoTPropertyEntity, SensorEntity):
    def __init__(
        self,
        coordinator: YandexCoordinator,
        device: dict[str, Any],
        instance: str,
        description: tuple[SensorDeviceClass | None, str | None],
    ) -> None:
        super().__init__(coordinator, device, FLOAT, instance)

        self._attr_device_class, self._attr_native_unit_of_measurement = description
        self._attr_state_class = (
            SensorStateClass.TOTAL_INCREASING
            if instance == "meter" or instance.endswith("_meter")
            else SensorStateClass.MEASUREMENT
        )

        if instance in ("battery_level", "signal_level"):
            self._attr_entity_category = EntityCategory.DIAGNOSTIC

    @property
    def native_value(self) -> float | None:
        value = self.property_value

        if type(value) in (int, float) and isfinite(value):
            return value

        return None


class YandexChargingStatus(YandexIoTPropertyEntity, SensorEntity):
    _attr_device_class = SensorDeviceClass.ENUM
    _attr_entity_category = EntityCategory.DIAGNOSTIC

    def __init__(
        self,
        coordinator: YandexCoordinator,
        device: dict[str, Any],
        instance: str,
        options: list[str],
    ) -> None:
        super().__init__(coordinator, device, EVENT, instance)
        self._attr_options = options

    @property
    def native_value(self) -> str | None:
        value = self.property_value

        return value if value in self.options else None


class YandexAliceState(SensorEntity):
    _attr_has_entity_name = True
    _attr_should_poll = False
    _attr_entity_category = EntityCategory.DIAGNOSTIC
    _attr_translation_key = "alice_state"
    _attr_icon = "mdi:account-voice"

    def __init__(
        self, coordinator: YandexCoordinator, device: dict[str, Any]
    ) -> None:
        self.coordinator = coordinator
        self.device_id = device["id"]
        self._attr_unique_id = f"{device['quasar_info']['device_id']}_alice_state"
        self._attr_device_info = get_device_info(coordinator, device)

    async def async_added_to_hass(self) -> None:
        await super().async_added_to_hass()

        self.async_on_remove(
            self.coordinator.async_add_listener(self.async_write_ha_state)
        )
        self.async_on_remove(
            async_dispatcher_connect(
                self.hass,
                self.coordinator.device_signal(self.device_id),
                self.async_write_ha_state,
            )
        )
        self.async_on_remove(
            async_dispatcher_connect(
                self.hass,
                f"{self.coordinator.device_signal(self.device_id)}_alice",
                self.async_write_ha_state,
            )
        )

    @property
    def available(self) -> bool:
        return self.native_value is not None or (
            self.coordinator.last_update_success
            and self.coordinator.device_available(self.device_id)
        )

    @property
    def native_value(self) -> str | None:
        return self.coordinator.alice_states.get(self.device_id)
