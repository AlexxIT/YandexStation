"""Yandex Smart Home events."""

from math import isfinite
from typing import Any

from homeassistant.components.event import EventDeviceClass, EventEntity
from homeassistant.config_entries import ConfigEntry
from homeassistant.core import HomeAssistant, callback
from homeassistant.helpers.entity_platform import AddEntitiesCallback

from .api.device import EVENT, get_property, get_property_instance
from .api.quasar_info import is_station
from .hass.account import AccountData
from .hass.coordinator import YandexCoordinator
from .hass.entity import YandexIoTPropertyEntity

EVENT_TYPES = {
    "button": EventDeviceClass.BUTTON,
    "door": EventDeviceClass.DOORBELL,
    "noise": None,
    "voice_activity": None,
    "vibration": None,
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
            continue

        for prop in device.get("properties", []):
            if prop.get("type") != EVENT:
                continue

            instance = get_property_instance(prop)

            if instance not in EVENT_TYPES:
                continue

            parameters = prop.get("parameters") or {}
            event_types = [event["value"] for event in parameters.get("events", [])]

            if event_types:
                entities.append(
                    YandexEvent(
                        account.coordinator, device, prop, instance, event_types
                    )
                )

    async_add_entities(entities)


class YandexEvent(YandexIoTPropertyEntity, EventEntity):
    def __init__(
        self,
        coordinator: YandexCoordinator,
        device: dict[str, Any],
        prop: dict[str, Any],
        instance: str,
        event_types: list[str],
    ) -> None:
        super().__init__(coordinator, device, EVENT, instance)

        self._attr_device_class = EVENT_TYPES[instance]
        self._attr_event_types = event_types

        self.last_updated = get_event_timestamp(prop)

        if self.last_updated is None and not prop.get("state"):
            self.last_updated = 0

    @callback
    def _handle_coordinator_update(self) -> None:
        prop = get_property(self.device, EVENT, self.instance) or {}
        timestamp = get_event_timestamp(prop)

        if timestamp is not None:
            if self.last_updated is not None and timestamp > self.last_updated:
                value = (prop.get("state") or {}).get("value")

                if value in self.event_types:
                    self._trigger_event(value, {"source_timestamp": timestamp})

            if self.last_updated is None or timestamp > self.last_updated:
                self.last_updated = timestamp

        super()._handle_coordinator_update()


def get_event_timestamp(prop: dict[str, Any]) -> float | None:
    timestamp = prop.get("last_updated")

    if type(timestamp) in (int, float) and isfinite(timestamp) and timestamp > 0:
        return timestamp

    return None
