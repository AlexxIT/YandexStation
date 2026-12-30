"""Yandex Smart Home humidifiers."""

from homeassistant.components.humidifier import (
    HumidifierDeviceClass,
    HumidifierEntity,
    HumidifierEntityFeature,
)
from homeassistant.exceptions import HomeAssistantError

from .hass.entity import (
    FLOAT,
    MODE,
    ON_OFF,
    RANGE,
    YandexIoTEntity,
    get_capability,
    get_modes,
    get_property,
    get_speed_instance,
    make_action,
)


async def async_setup_entry(hass, entry, async_add_entities):
    account = entry.runtime_data
    entities = []

    for device in account.get_devices(entry.options):
        if device.get("type") != "devices.types.humidifier":
            continue

        if get_capability(device, ON_OFF) is None:
            continue

        entities.append(YandexHumidifier(account.coordinator, device))

    async_add_entities(entities)


class YandexHumidifier(YandexIoTEntity, HumidifierEntity):
    _attr_name = None
    _attr_device_class = HumidifierDeviceClass.HUMIDIFIER

    def __init__(self, coordinator, device):
        super().__init__(coordinator, device, "humidifier")

        self._attr_supported_features = HumidifierEntityFeature(0)

        self.mode_instance = get_speed_instance(device)
        self._attr_available_modes = get_modes(device, self.mode_instance)

        if self._attr_available_modes:
            self._attr_supported_features |= HumidifierEntityFeature.MODES

        capability = get_capability(device, RANGE, "humidity")
        parameters = (capability or {}).get("parameters") or {}
        limits = parameters.get("range") or {}

        self.humidity_control = capability is not None and parameters.get(
            "random_access", True
        )

        if self.humidity_control:
            self._attr_min_humidity = limits.get("min", 0)
            self._attr_max_humidity = limits.get("max", 100)
            self._attr_target_humidity_step = limits.get("precision") or 1

    @property
    def is_on(self):
        value = self.get_value(ON_OFF, "on")

        return value if isinstance(value, bool) else None

    @property
    def current_humidity(self):
        prop = get_property(self.device or {}, FLOAT, "humidity") or {}

        return (prop.get("state") or {}).get("value")

    @property
    def target_humidity(self):
        return self.get_value(RANGE, "humidity")

    @property
    def mode(self):
        return self.get_value(MODE, self.mode_instance)

    async def async_turn_on(self, **kwargs):
        await self.async_send([make_action(ON_OFF, "on", True)])

    async def async_turn_off(self, **kwargs):
        await self.async_send([make_action(ON_OFF, "on", False)])

    async def async_set_humidity(self, humidity):
        if not self.humidity_control:
            raise HomeAssistantError("Target humidity control is not supported")

        minimum = self.min_humidity
        maximum = self.max_humidity
        precision = self.target_humidity_step

        value = minimum + round((humidity - minimum) / precision) * precision
        value = round(max(minimum, min(maximum, value)), 6)

        await self.async_send([make_action(RANGE, "humidity", value)])

    async def async_set_mode(self, mode):
        await self.async_send([make_action(MODE, self.mode_instance, mode)])
