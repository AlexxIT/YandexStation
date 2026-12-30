"""Yandex Smart Home curtains, windows and gates."""

from typing import Any

from homeassistant.components.cover import (
    ATTR_POSITION,
    CoverDeviceClass,
    CoverEntity,
    CoverEntityFeature,
)
from homeassistant.config_entries import ConfigEntry
from homeassistant.core import HomeAssistant
from homeassistant.helpers.entity_platform import AddEntitiesCallback

from .hass.account import AccountData
from .hass.coordinator import YandexCoordinator
from .hass.openable import YandexOpenable

DEVICE_TYPES = {
    "devices.types.openable": None,
    "devices.types.openable.curtain": CoverDeviceClass.CURTAIN,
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

        if device_type not in DEVICE_TYPES:
            continue

        entity = YandexCover(account.coordinator, device, DEVICE_TYPES[device_type])

        if entity.on_off or entity.position_control:
            entities.append(entity)

    async_add_entities(entities)


class YandexCover(YandexOpenable, CoverEntity):
    def __init__(
        self,
        coordinator: YandexCoordinator,
        device: dict[str, Any],
        device_class: CoverDeviceClass,
    ) -> None:
        super().__init__(coordinator, device, "cover")
        self._attr_device_class = device_class
        self._attr_supported_features = (
            CoverEntityFeature.OPEN | CoverEntityFeature.CLOSE
        )

        if self.position_control:
            self._attr_supported_features |= CoverEntityFeature.SET_POSITION

        if self.stop_control:
            self._attr_supported_features |= CoverEntityFeature.STOP

    @property
    def current_cover_position(self) -> int | None:
        return self.current_position

    async def async_open_cover(self, **kwargs: Any) -> None:
        await self.async_open()

    async def async_close_cover(self, **kwargs: Any) -> None:
        await self.async_close()

    async def async_set_cover_position(self, **kwargs: Any) -> None:
        await self.async_set_position(kwargs[ATTR_POSITION])

    async def async_stop_cover(self, **kwargs: Any) -> None:
        await self.async_stop()
