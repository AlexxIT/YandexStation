"""Yandex Smart Home valves."""

from typing import Any

from homeassistant.components.valve import ValveEntity, ValveEntityFeature
from homeassistant.config_entries import ConfigEntry
from homeassistant.core import HomeAssistant
from homeassistant.helpers.entity_platform import AddEntitiesCallback

from .api.device import RANGE, get_capability, make_action
from .hass.account import AccountData
from .hass.coordinator import YandexCoordinator
from .hass.openable import YandexOpenable, is_relative_valve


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

        if entity.on_off or entity.position_control or entity.relative_control:
            entities.append(entity)

    async_add_entities(entities)


class YandexValve(YandexOpenable, ValveEntity):
    def __init__(self, coordinator: YandexCoordinator, device: dict[str, Any]) -> None:
        super().__init__(coordinator, device, "valve")

        self.relative_control = is_relative_valve(device)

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
    def assumed_state(self) -> bool:
        return self.relative_control or self.state is None

    @property
    def current_valve_position(self) -> int | None:
        return self.current_position

    async def async_open_valve(self) -> None:
        if self.relative_control:
            await self.async_relative_position(100)
        else:
            await self.async_open()

    async def async_close_valve(self) -> None:
        if self.relative_control:
            await self.async_relative_position(-100)
        else:
            await self.async_close()

    async def async_relative_position(self, value: int) -> None:
        action = make_action(RANGE, "open", value)
        action["state"]["relative"] = True

        await self.async_send([action])

    async def async_set_valve_position(self, position: int) -> None:
        await self.async_set_position(position)

    async def async_stop_valve(self) -> None:
        await self.async_stop()
