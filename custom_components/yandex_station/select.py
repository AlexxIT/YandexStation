"""Additional operating modes of Yandex Smart Home devices."""

import logging
from datetime import timedelta
from typing import Any

from homeassistant.components.select import SelectEntity
from homeassistant.config_entries import ConfigEntry
from homeassistant.core import HomeAssistant
from homeassistant.exceptions import HomeAssistantError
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
from .api.quasar_info import EQUALIZER_PLATFORMS, is_station
from .hass.account import AccountData
from .hass.coordinator import YandexCoordinator
from .hass.entity import YandexIoTEntity, get_device_info

_LOGGER = logging.getLogger(__name__)

SCAN_INTERVAL = timedelta(minutes=15)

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
        if (
            account.coordinator.quasar
            and is_station(device)
            and device["quasar_info"]["platform"] in EQUALIZER_PLATFORMS
        ):
            entities.append(YandexEqualizer(account.coordinator, device))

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


class YandexEqualizer(SelectEntity):
    _attr_has_entity_name = True
    _attr_entity_registry_enabled_default = False
    _attr_icon = "mdi:equalizer"
    _attr_translation_key = "equalizer"
    _attr_options: list[str] = []

    def __init__(
        self,
        coordinator: YandexCoordinator,
        device: dict[str, Any],
    ) -> None:
        self.settings = coordinator.cloud.settings
        self.device = device
        self._attr_unique_id = f"{device['quasar_info']['device_id']}_equalizer"
        self._attr_device_info = get_device_info(coordinator, device)
        self.presets: dict[str, str] = {}

    def update_config(self, result: dict[str, Any]) -> None:
        if not result.get("equalizer"):
            self.presets = {}
            self._attr_options = []
            self._attr_current_option = None
            self._attr_available = False
            return

        self.presets = {"off": "off", "custom": "custom"}
        self.presets.update(
            (key, preset["name"])
            for key, preset in result["equalizer"]["presets"].items()
        )
        self._attr_options = list(self.presets.values())
        eq = result["quasar_config"].get("equalizer") or {}
        self._attr_current_option = (
            self.presets.get(eq["active_preset_id"]) if eq.get("enabled") else "off"
        )
        self._attr_available = True

    async def async_added_to_hass(self) -> None:
        await super().async_added_to_hass()
        await self.async_update()

    async def async_update(self) -> None:
        if not self.enabled:
            return

        try:
            self.update_config(
                await self.settings.get_station_config(self.device["id"])
            )
        except Exception:
            _LOGGER.debug("Cannot fetch station equalizer", exc_info=True)
            self._attr_available = False

    async def async_select_option(self, option: str) -> None:
        try:
            preset = next(key for key, name in self.presets.items() if name == option)
            await self.settings.set_station(self.device, {"equalizer": preset})
        except Exception as exc:
            raise HomeAssistantError("Cannot change station equalizer") from exc

        self._attr_current_option = option
        self._attr_available = True
        self.async_write_ha_state()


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
