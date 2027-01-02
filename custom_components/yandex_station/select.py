"""Additional operating modes of Yandex Smart Home devices."""

from typing import Any

from homeassistant.components.select import SelectEntity
from homeassistant.config_entries import ConfigEntry
from homeassistant.core import HomeAssistant
from homeassistant.helpers.entity import EntityCategory
from homeassistant.helpers.entity_platform import AddEntitiesCallback

from .api.device import (
    FAN_DEVICE_TYPES,
    KETTLE,
    MODE,
    ON_OFF,
    get_capability,
    get_hvac_mode_instance,
    get_modes,
    get_speed_instance,
    is_climate_device,
    is_media_device,
    make_action,
)
from .hass.account import AccountData
from .hass.coordinator import YandexCoordinator
from .hass.entity import YandexIoTEntity

MODE_INSTANCES = {
    "cleanup_mode",
    "close_direction",
    "coffee_mode",
    "dishwashing",
    "doorbell_volume",
    "error_volume",
    "fan_speed",
    "heat",
    "input_source",
    "noise_canceling",
    "program",
    "swing",
    "tea_mode",
    "thermostat",
    "unlock_volume",
    "ventilation_mode",
    "video_resolution",
    "work_speed",
}


async def async_setup_entry(
    hass: HomeAssistant,
    entry: ConfigEntry[AccountData],
    async_add_entities: AddEntitiesCallback,
) -> None:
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
    def __init__(
        self,
        coordinator: YandexCoordinator,
        device: dict[str, Any],
        instance: str,
        options: list[str],
    ) -> None:
        super().__init__(coordinator, device, f"mode_{instance}")

        self.instance = instance
        self._attr_translation_key = instance
        self._attr_options = options

        if instance in (
            "close_direction",
            "doorbell_volume",
            "error_volume",
            "unlock_volume",
            "video_resolution",
        ):
            self._attr_entity_category = EntityCategory.CONFIG

    @property
    def current_option(self) -> str | None:
        value = self.get_value(MODE, self.instance)

        return value if value in self.options else None

    async def async_select_option(self, option: str) -> None:
        await self.async_send([make_action(MODE, self.instance, option)])


def get_native_modes(device: dict[str, Any]) -> set[str]:
    if is_media_device(device):
        return {"input_source"}

    if device.get("type") == KETTLE:
        return {"tea_mode"}

    if get_capability(device, ON_OFF) is None:
        return set()

    device_type = device.get("type")

    if is_climate_device(device):
        return {"thermostat", "fan_speed", "swing", get_hvac_mode_instance(device)}

    if device_type in FAN_DEVICE_TYPES or device_type == "devices.types.humidifier":
        return {get_speed_instance(device)}

    if device_type == "devices.types.vacuum_cleaner":
        return {"work_speed"}

    return set()
