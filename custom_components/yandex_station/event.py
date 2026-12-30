"""Yandex Smart Home button and vibration events."""

from math import isfinite

from homeassistant.components.event import EventDeviceClass, EventEntity
from homeassistant.core import callback

from .hass.entity import (
    EVENT,
    YandexIoTPropertyEntity,
    get_property,
    get_property_instance,
)

EVENT_TYPES = {
    "button": EventDeviceClass.BUTTON,
    "vibration": None,
}


def get_event_timestamp(prop):
    timestamp = prop.get("last_updated")

    if type(timestamp) in (int, float) and isfinite(timestamp) and timestamp > 0:
        return timestamp

    return None


async def async_setup_entry(hass, entry, async_add_entities):
    account = entry.runtime_data
    entities = []

    for device in account.get_devices(entry.options):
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
    def __init__(self, coordinator, device, prop, instance, event_types):
        super().__init__(coordinator, device, EVENT, instance)

        self._attr_device_class = EVENT_TYPES[instance]
        self._attr_event_types = event_types

        self.last_updated = get_event_timestamp(prop)

        if self.last_updated is None and not prop.get("state"):
            self.last_updated = 0

    @callback
    def _handle_coordinator_update(self):
        prop = get_property(self.device or {}, EVENT, self.instance) or {}
        timestamp = get_event_timestamp(prop)

        if timestamp is not None:
            if self.last_updated is not None and timestamp > self.last_updated:
                value = (prop.get("state") or {}).get("value")

                if value in self.event_types:
                    self._trigger_event(value, {"source_timestamp": timestamp})

            if self.last_updated is None or timestamp > self.last_updated:
                self.last_updated = timestamp

        super()._handle_coordinator_update()
