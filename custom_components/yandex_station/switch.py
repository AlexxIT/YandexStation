"""Yandex Smart Home switches, sockets and additional toggles."""

from typing import Any

from homeassistant.components.switch import SwitchDeviceClass, SwitchEntity
from homeassistant.config_entries import ConfigEntry
from homeassistant.core import HomeAssistant
from homeassistant.helpers.entity import EntityCategory
from homeassistant.helpers.entity_platform import AddEntitiesCallback

from .api.device import (
    FAN_DEVICE_TYPES,
    ON_OFF,
    SWITCH_TYPES,
    TOGGLE,
    get_capability,
    get_light_power,
    is_media_device,
    is_stateless_switch,
    make_action,
)
from .hass.account import AccountData
from .hass.coordinator import YandexCoordinator
from .hass.entity import YandexIoTEntity
from .hass.openable import OPENABLE_TYPES, get_openable_controls, is_relative_valve

TOGGLE_INSTANCES = {
    "backlight",
    "camera_sw_mute",
    "controls_locked",
    "ionization",
    "keep_warm",
    "mute",
    "oscillation",
    "partial_lock_enabled",
    "pause",
    "reverse",
}


async def async_setup_entry(
    hass: HomeAssistant,
    entry: ConfigEntry[AccountData],
    async_add_entities: AddEntitiesCallback,
) -> None:
    account = entry.runtime_data
    entities = []

    for device in account.get_devices(entry.options):
        device_type = device.get("type")

        if (
            not device.get("quasar_info")
            and device_type in SWITCH_TYPES
            and get_capability(device, ON_OFF) is not None
            and get_light_power(device) is None
            and not is_stateless_switch(device)
        ):
            device_class = (
                SwitchDeviceClass.OUTLET
                if device_type == "devices.types.socket"
                else SwitchDeviceClass.SWITCH
            )
            entities.append(YandexSwitch(account.coordinator, device, device_class))

        native_toggles = get_native_toggles(device)

        for capability in device.get("capabilities", []):
            if capability.get("type") != TOGGLE:
                continue

            instance = (capability.get("parameters") or {}).get("instance")

            if instance not in TOGGLE_INSTANCES or instance in native_toggles:
                continue

            entities.append(YandexToggle(account.coordinator, device, instance))

    async_add_entities(entities)


class YandexSwitch(YandexIoTEntity, SwitchEntity):
    _attr_name = None

    def __init__(
        self,
        coordinator: YandexCoordinator,
        device: dict[str, Any],
        device_class: SwitchDeviceClass,
    ) -> None:
        super().__init__(coordinator, device, "on")
        self._attr_device_class = device_class

    @property
    def is_on(self) -> bool | None:
        value = self.get_value(ON_OFF, "on")

        return value if isinstance(value, bool) else None

    async def async_turn_on(self, **kwargs: Any) -> None:
        await self.async_set_on(True)

    async def async_turn_off(self, **kwargs: Any) -> None:
        await self.async_set_on(False)

    async def async_set_on(self, value: bool) -> None:
        await self.async_send([make_action(ON_OFF, "on", value)])


class YandexToggle(YandexIoTEntity, SwitchEntity):
    def __init__(
        self, coordinator: YandexCoordinator, device: dict[str, Any], instance: str
    ) -> None:
        super().__init__(coordinator, device, f"toggle_{instance}")

        self.instance = instance
        self._attr_translation_key = instance

        if instance in (
            "backlight",
            "controls_locked",
            "mute",
            "partial_lock_enabled",
            "reverse",
        ):
            self._attr_entity_category = EntityCategory.CONFIG

    @property
    def is_on(self) -> bool | None:
        value = self.get_value(TOGGLE, self.instance)

        return value if isinstance(value, bool) else None

    async def async_turn_on(self, **kwargs: Any) -> None:
        await self.async_send([make_action(TOGGLE, self.instance, True)])

    async def async_turn_off(self, **kwargs: Any) -> None:
        await self.async_send([make_action(TOGGLE, self.instance, False)])


def get_native_toggles(device: dict[str, Any]) -> set[str]:
    device_type = device.get("type")
    if is_media_device(device):
        native = {"pause", "mute"}
        if get_light_power(device) is not None:
            native.add("backlight")
        return native

    if device_type in OPENABLE_TYPES:
        on_off, position_range = get_openable_controls(device)

        if on_off or position_range is not None or is_relative_valve(device):
            return {"pause"}

    if get_capability(device, ON_OFF) is not None:
        if device_type in FAN_DEVICE_TYPES:
            return {"oscillation"}

        if device_type == "devices.types.vacuum_cleaner":
            return {"pause"}

    return set()
