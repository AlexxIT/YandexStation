"""Shared cloud updates for Yandex Smart Home."""

import asyncio
import logging
from datetime import timedelta
from typing import Any

from aiohttp import ClientError
from homeassistant.config_entries import ConfigEntry
from homeassistant.core import HomeAssistant
from homeassistant.exceptions import ConfigEntryAuthFailed
from homeassistant.helpers.dispatcher import async_dispatcher_send
from homeassistant.helpers.update_coordinator import DataUpdateCoordinator, UpdateFailed

from ..api.device import item_identity, merge_device
from ..api.iot import YandexIoT
from ..api.quasar import YandexQuasar
from ..api.quasar.data import normalize_device
from ..api.session import InvalidAuth

_LOGGER = logging.getLogger(__name__)


class YandexCoordinator(DataUpdateCoordinator):
    def __init__(
        self,
        hass: HomeAssistant,
        entry: ConfigEntry,
        cloud: YandexIoT | YandexQuasar,
    ) -> None:
        self.quasar = isinstance(cloud, YandexQuasar)

        super().__init__(
            hass,
            _LOGGER,
            config_entry=entry,
            name="Yandex Quasar" if self.quasar else "Yandex IoT",
            update_interval=(
                timedelta(minutes=5) if self.quasar else timedelta(seconds=30)
            ),
        )
        self.cloud = cloud
        self.devices = {}
        self.rooms = {}
        self.alice_states: dict[str, str] = {}
        self.update_lock = asyncio.Lock()

    def get_room(self, device: dict[str, Any]) -> str | None:
        return self.rooms.get(device.get("room"))

    def device_available(self, device_id: str) -> bool:
        device = self.devices.get(device_id)

        return device is not None and (
            not self.quasar or device.get("state") in (None, "online", "unknown")
        )

    def device_signal(self, device_id: str) -> str:
        return f"yandex_station_{self.config_entry.entry_id}_{device_id}"

    def set_alice_state(self, device_id: str, value: str | None) -> None:
        if not isinstance(value, str) or not value:
            value = None

        if self.alice_states.get(device_id) == value:
            return

        if value is None:
            self.alice_states.pop(device_id, None)
        else:
            self.alice_states[device_id] = value

        async_dispatcher_send(self.hass, f"{self.device_signal(device_id)}_alice")

    async def _async_update_data(self) -> dict[str, Any]:
        async with self.update_lock:
            try:
                data = await self.cloud.get_user_info()

                if not isinstance(data.get("devices"), list):
                    raise ValueError("Cloud response has no device list")

                devices = {device["id"]: device for device in data["devices"]}
                rooms = {room["id"]: room["name"] for room in data.get("rooms", [])}

                if not self.quasar:
                    for device_id, device in devices.items():
                        if previous := self.devices.get(device_id):
                            if "state" not in device and "state" in previous:
                                device["state"] = previous["state"]

                            for key in ("capabilities", "properties"):
                                old_items = {
                                    item_identity(item): item
                                    for item in previous.get(key, [])
                                }

                                for item in device.get(key, []):
                                    old = old_items.get(item_identity(item), {})

                                    if "state" not in item and "state" in old:
                                        item["state"] = old["state"]

                                        if "last_updated" in old:
                                            item["last_updated"] = old["last_updated"]

            except InvalidAuth as exc:
                raise ConfigEntryAuthFailed("Yandex authorization failed") from exc
            except (
                ClientError,
                TimeoutError,
                RuntimeError,
                ValueError,
                KeyError,
            ) as exc:
                raise UpdateFailed("Cannot fetch cloud devices") from exc

            self.devices = devices
            self.rooms = rooms

            return data

    async def async_refresh_device(self, device_id: str) -> None:
        try:
            async with self.update_lock:
                if device_id not in self.devices:
                    return

                data = await self.cloud.get_device(device_id)

                if data.get("id") != device_id:
                    raise ValueError("Unexpected cloud device ID")

                merge_device(
                    self.devices[device_id],
                    normalize_device(data) if self.quasar else data,
                )

        except (
            ClientError,
            InvalidAuth,
            TimeoutError,
            RuntimeError,
            ValueError,
            KeyError,
        ) as exc:
            _LOGGER.debug(
                "Cannot refresh cloud device %s: %s", device_id, type(exc).__name__
            )
            return

        async_dispatcher_send(self.hass, self.device_signal(device_id))

    async def async_push_device(self, data: dict[str, Any]) -> None:
        device_id = data["id"]

        async with self.update_lock:
            if device_id not in self.devices:
                return

            merge_device(self.devices[device_id], normalize_device(data))

        async_dispatcher_send(self.hass, self.device_signal(device_id))
        async_dispatcher_send(self.hass, f"{self.device_signal(device_id)}_push", data)
