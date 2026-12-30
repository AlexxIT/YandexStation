"""Diagnostic entities using the shared local station state."""

from typing import Any

from homeassistant.helpers.device_registry import DeviceInfo
from homeassistant.helpers.dispatcher import async_dispatcher_connect
from homeassistant.helpers.entity import Entity, EntityCategory

from ..api.device import get_device_metadata
from ..hass.const import DOMAIN
from ..hass.coordinator import YandexCoordinator


def station_device_info(
    coordinator: YandexCoordinator, device: dict[str, Any]
) -> DeviceInfo:
    info = device["quasar_info"]
    return DeviceInfo(
        identifiers={(DOMAIN, info["device_id"])},
        name=device["name"],
        suggested_area=coordinator.get_room(device),
        **get_device_metadata(device),
    )


class StationDiagnosticEntity(Entity):
    _attr_has_entity_name = True
    _attr_should_poll = False
    _attr_entity_category = EntityCategory.DIAGNOSTIC

    def __init__(
        self, coordinator: YandexCoordinator, device: dict[str, Any], key: str
    ) -> None:
        self.coordinator = coordinator
        self.device_id = device["id"]

        info = device["quasar_info"]
        self._attr_unique_id = f"{info['device_id']}_{key}"
        self._attr_translation_key = key
        self._attr_device_info = station_device_info(coordinator, device)

    @property
    def station_state(self) -> tuple[bool, str | None]:
        return self.coordinator.get_station_state(self.device_id)

    async def async_added_to_hass(self) -> None:
        await super().async_added_to_hass()

        self.async_on_remove(
            async_dispatcher_connect(
                self.hass,
                self.coordinator.station_signal(self.device_id),
                self.async_write_ha_state,
            )
        )
