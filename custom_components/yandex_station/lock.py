"""Yandex Smart Home locks."""

from homeassistant.components.lock import LockEntity

from .hass.entity import LOCK, YandexIoTEntity, get_capability, make_action


async def async_setup_entry(hass, entry, async_add_entities):
    account = entry.runtime_data

    async_add_entities(
        YandexLock(account.coordinator, device, "lock")
        for device in account.get_devices(entry.options)
        if get_capability(device, LOCK) is not None
    )


class YandexLock(YandexIoTEntity, LockEntity):
    _attr_name = None

    @property
    def is_locked(self):
        value = self.get_value(LOCK)

        if value in ("closed", "open"):
            return value == "closed"

        return None

    async def async_lock(self, **kwargs):
        await self.async_send([make_action(LOCK, "lock", "closed")])

    async def async_unlock(self, **kwargs):
        await self.async_send([make_action(LOCK, "lock", "open")])
