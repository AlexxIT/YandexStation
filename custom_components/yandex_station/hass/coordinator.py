"""Shared cloud updates for Yandex Smart Home."""

import asyncio
import logging
from datetime import timedelta

from aiohttp import ClientError
from homeassistant.exceptions import ConfigEntryAuthFailed
from homeassistant.helpers.dispatcher import async_dispatcher_send
from homeassistant.helpers.update_coordinator import DataUpdateCoordinator, UpdateFailed

from ..api.session import InvalidAuth

_LOGGER = logging.getLogger(__name__)


class YandexIoTCoordinator(DataUpdateCoordinator):
    def __init__(self, hass, entry, iot):
        super().__init__(
            hass,
            _LOGGER,
            config_entry=entry,
            name="Yandex IoT",
            update_interval=timedelta(seconds=30),
        )
        self.iot = iot
        self.devices = {}
        self.rooms = {}
        self.update_lock = asyncio.Lock()

    def get_room(self, device):
        return self.rooms.get(device.get("room"))

    def device_signal(self, device_id):
        return f"yandex_station_{self.config_entry.entry_id}_{device_id}"

    async def _async_update_data(self):
        async with self.update_lock:
            try:
                data = await self.iot.get_user_info()

                if not isinstance(data.get("devices"), list):
                    raise ValueError("IoT response has no device list")

                devices = {device["id"]: device for device in data["devices"]}
                rooms = {room["id"]: room["name"] for room in data.get("rooms", [])}

            except InvalidAuth as exc:
                raise ConfigEntryAuthFailed("IoT authorization failed") from exc
            except (RuntimeError, ValueError, KeyError) as exc:
                raise UpdateFailed("Cannot fetch cloud devices") from exc

            self.devices = devices
            self.rooms = rooms

            return data

    async def async_refresh_device(self, device_id):
        try:
            async with self.update_lock:
                data = await self.iot.get_device(device_id)
                device = self.devices.get(device_id)

                if device is None:
                    return

                if data.get("id") != device_id:
                    raise ValueError("Unexpected IoT device ID")

                for key in ("capabilities", "properties"):
                    if key not in data:
                        continue

                    items = {
                        (item["type"], item.get("parameters", {}).get("instance")): item
                        for item in device.get(key, [])
                    }

                    for item in data[key]:
                        identity = (
                            item["type"],
                            item.get("parameters", {}).get("instance"),
                        )
                        if identity in items:
                            items[identity].update(item)
                        else:
                            device.setdefault(key, []).append(item)
                            items[identity] = item

        except (
            ClientError,
            InvalidAuth,
            TimeoutError,
            RuntimeError,
            ValueError,
            KeyError,
        ) as exc:
            _LOGGER.debug("Cannot refresh IoT device %s: %s", device_id, exc)
            return

        async_dispatcher_send(self.hass, self.device_signal(device_id))
