"""Yandex Smart Home robot vacuum cleaners."""

from typing import Any

from homeassistant.components.vacuum import (
    StateVacuumEntity,
    VacuumActivity,
    VacuumEntityFeature,
)
from homeassistant.config_entries import ConfigEntry
from homeassistant.core import HomeAssistant
from homeassistant.helpers.entity_platform import AddEntitiesCallback

from .api.device import MODE, ON_OFF, TOGGLE, get_capability, get_modes, make_action
from .hass.account import AccountData
from .hass.coordinator import YandexCoordinator
from .hass.entity import YandexIoTEntity


async def async_setup_entry(
    hass: HomeAssistant,
    entry: ConfigEntry[AccountData],
    async_add_entities: AddEntitiesCallback,
) -> None:
    account = entry.runtime_data
    entities = []

    for device in account.get_devices(entry.options):
        if device.get("type") != "devices.types.vacuum_cleaner":
            continue

        if get_capability(device, ON_OFF) is None:
            continue

        entities.append(YandexVacuum(account.coordinator, device))

    async_add_entities(entities)


class YandexVacuum(YandexIoTEntity, StateVacuumEntity):
    _attr_name = None
    _attr_translation_key = "vacuum"

    def __init__(self, coordinator: YandexCoordinator, device: dict[str, Any]) -> None:
        super().__init__(coordinator, device, "vacuum")

        self._attr_supported_features = (
            VacuumEntityFeature.STATE
            | VacuumEntityFeature.START
            | VacuumEntityFeature.RETURN_HOME
        )

        if get_capability(device, TOGGLE, "pause") is not None:
            self._attr_supported_features |= VacuumEntityFeature.PAUSE

        self._attr_fan_speed_list = get_modes(device, "work_speed")

        if self._attr_fan_speed_list:
            self._attr_supported_features |= VacuumEntityFeature.FAN_SPEED

    @property
    def activity(self) -> VacuumActivity | None:
        if self.get_value(TOGGLE, "pause") is True:
            return VacuumActivity.PAUSED

        power = self.get_value(ON_OFF, "on")

        if power is True:
            return VacuumActivity.CLEANING

        if power is False:
            return VacuumActivity.IDLE

        return None

    @property
    def fan_speed(self) -> str | None:
        return self.get_value(MODE, "work_speed")

    async def async_start(self) -> None:
        if self.get_value(TOGGLE, "pause") is True:
            action = make_action(TOGGLE, "pause", False)
        else:
            action = make_action(ON_OFF, "on", True)

        await self.async_send([action])

    async def async_pause(self) -> None:
        await self.async_send([make_action(TOGGLE, "pause", True)])

    async def async_return_to_base(self, **kwargs: Any) -> None:
        await self.async_send([make_action(ON_OFF, "on", False)])

    async def async_set_fan_speed(self, fan_speed: str, **kwargs: Any) -> None:
        await self.async_send([make_action(MODE, "work_speed", fan_speed)])
