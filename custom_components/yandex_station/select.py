"""Additional operating modes of Yandex Smart Home devices."""

from homeassistant.components.select import SelectEntity

from .hass.entity import (
    FAN_DEVICE_TYPES,
    KETTLE,
    MODE,
    ON_OFF,
    YandexIoTEntity,
    get_capability,
    get_modes,
    get_speed_instance,
    is_media_device,
    make_action,
)

MODE_INSTANCES = {
    "cleanup_mode",
    "coffee_mode",
    "dishwashing",
    "fan_speed",
    "heat",
    "input_source",
    "program",
    "swing",
    "tea_mode",
    "thermostat",
    "ventilation_mode",
    "work_speed",
}


def get_native_modes(device):
    if is_media_device(device):
        return {"input_source"}

    if device.get("type") == KETTLE:
        return {"tea_mode"}

    if get_capability(device, ON_OFF) is None:
        return set()

    device_type = device.get("type")

    if device_type in ("devices.types.thermostat", "devices.types.thermostat.ac"):
        return {"thermostat", "fan_speed", "swing"}

    if device_type in FAN_DEVICE_TYPES or device_type == "devices.types.humidifier":
        return {get_speed_instance(device)}

    if device_type == "devices.types.vacuum_cleaner":
        return {"work_speed"}

    return set()


async def async_setup_entry(hass, entry, async_add_entities):
    account = entry.runtime_data
    entities = []

    for device in account.get_devices(entry.options):
        native_modes = get_native_modes(device)

        for capability in device.get("capabilities", []):
            if capability.get("type") != MODE:
                continue

            instance = (capability.get("parameters") or {}).get("instance")

            if instance not in MODE_INSTANCES or instance in native_modes:
                continue

            if options := get_modes(device, instance):
                entities.append(
                    YandexSelect(account.coordinator, device, instance, options)
                )

    async_add_entities(entities)


class YandexSelect(YandexIoTEntity, SelectEntity):
    def __init__(self, coordinator, device, instance, options):
        super().__init__(coordinator, device, f"mode_{instance}")

        self.instance = instance
        self._attr_translation_key = instance
        self._attr_options = options

    @property
    def current_option(self):
        value = self.get_value(MODE, self.instance)

        return value if value in self.options else None

    async def async_select_option(self, option):
        await self.async_send([make_action(MODE, self.instance, option)])
