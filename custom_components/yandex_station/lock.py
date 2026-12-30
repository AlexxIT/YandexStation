"""Yandex Smart Home locks."""

from typing import Any

from homeassistant.components.lock import LockEntity
from homeassistant.config_entries import ConfigEntry
from homeassistant.core import HomeAssistant
from homeassistant.helpers.entity_platform import AddEntitiesCallback

from .api.device import LOCK, get_capability, make_action
from .hass.account import AccountData
from .hass.entity import YandexIoTEntity


async def async_setup_entry(
    hass: HomeAssistant,
    entry: ConfigEntry[AccountData],
    async_add_entities: AddEntitiesCallback,
) -> None:
    account = entry.runtime_data

    async_add_entities(
        YandexLock(account.coordinator, device, "lock")
        for device in account.get_devices(entry.options)
        if get_capability(device, LOCK) is not None
    )


class YandexLock(YandexIoTEntity, LockEntity):
    _attr_name = None

    @property
    def is_locked(self) -> bool | None:
        value = self.get_value(LOCK)

        if value in ("closed", "open"):
            return value == "closed"

        return None

    async def async_lock(self, **kwargs: Any) -> None:
        await self.async_send([make_action(LOCK, "lock", "closed")])

    async def async_unlock(self, **kwargs: Any) -> None:
        await self.async_send([make_action(LOCK, "lock", "open")])
