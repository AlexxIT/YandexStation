"""Yandex Smart Home valves."""

from typing import Any

from homeassistant.components.valve import ValveEntity, ValveEntityFeature
from homeassistant.config_entries import ConfigEntry
from homeassistant.core import HomeAssistant
from homeassistant.helpers.entity_platform import AddEntitiesCallback

from .hass.account import AccountData
from .hass.coordinator import YandexCoordinator
from .hass.entity import RANGE, get_capability
from .hass.openable import YandexOpenable


async def async_setup_entry(
    hass: HomeAssistant,
    entry: ConfigEntry[AccountData],
    async_add_entities: AddEntitiesCallback,
) -> None:
    account = entry.runtime_data
    entities = []

    for device in account.get_devices(entry.options):
        if device.get("type") != "devices.types.openable.valve":
            continue

        entity = YandexValve(account.coordinator, device)

        if entity.on_off or entity.position_control:
            entities.append(entity)

    async_add_entities(entities)


class YandexValve(YandexOpenable, ValveEntity):
    def __init__(self, coordinator: YandexCoordinator, device: dict[str, Any]) -> None:
        super().__init__(coordinator, device, "valve")

        capability = get_capability(device, RANGE, "open")
        self._attr_reports_position = capability is not None and capability.get(
            "retrievable", True
        )
        self._attr_supported_features = (
            ValveEntityFeature.OPEN | ValveEntityFeature.CLOSE
        )

        if self.position_control:
            self._attr_supported_features |= ValveEntityFeature.SET_POSITION

        if self.stop_control:
            self._attr_supported_features |= ValveEntityFeature.STOP

    @property
    def current_valve_position(self) -> int | None:
        return self.current_position

    async def async_open_valve(self) -> None:
        await self.async_open()

    async def async_close_valve(self) -> None:
        await self.async_close()

    async def async_set_valve_position(self, position: int) -> None:
        await self.async_set_position(position)

    async def async_stop_valve(self) -> None:
        await self.async_stop()
