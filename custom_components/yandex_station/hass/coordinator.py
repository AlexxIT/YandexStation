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

from ..api.iot import YandexIoT
from ..api.quasar import YandexQuasar
from ..api.quasar_data import normalize_device
from ..api.session import InvalidAuth

_LOGGER = logging.getLogger(__name__)


def item_identity(item: dict[str, Any]) -> tuple[str, str | None]:
    type_ = item["type"]

    if type_ in (
        "devices.capabilities.on_off",
        "devices.capabilities.color_setting",
        "devices.capabilities.lock",
    ):
        return type_, None

    instance = (item.get("parameters") or {}).get("instance")

    if instance is None:
        instance = (item.get("state") or {}).get("instance")

    return type_, instance


def merge_device(
    device: dict[str, Any], data: dict[str, Any], quasar: bool = False
) -> None:
    """Merge a partial update without losing discovery metadata."""
    if quasar:
        data = normalize_device(data)
        if "status_info" in data:
            device["status_info"] = {
                **(device.get("status_info") or {}),
                **(data["status_info"] or {}),
            }

    if "state" in data:
        device["state"] = data["state"]

    for key in ("capabilities", "properties"):
        if key not in data:
            continue

        items = {item_identity(item): item for item in device.get(key, [])}

        for item in data[key]:
            identity = item_identity(item)
            previous = items.pop(identity, None)

            if previous is None:
                matches = [
                    (key_, value)
                    for key_, value in items.items()
                    if key_[0] == identity[0]
                    and (key_[1] is None or identity[1] is None)
                ]

                if len(matches) == 1:
                    previous_key, previous = matches[0]
                    items.pop(previous_key)
                elif len(matches) > 1:
                    continue

            if previous is None:
                device.setdefault(key, []).append(item)
                items[identity] = item
            else:
                # Partial updates must not discard discovery metadata.
                if isinstance(item.get("parameters"), dict):
                    item = {
                        **item,
                        "parameters": {
                            **(previous.get("parameters") or {}),
                            **item["parameters"],
                        },
                    }

                previous.update(item)
                items[item_identity(previous)] = previous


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
        self.station_states = {}
        self.update_lock = asyncio.Lock()
        self.updates_task = None

    def get_room(self, device: dict[str, Any]) -> str | None:
        return self.rooms.get(device.get("room"))

    def device_available(self, device_id: str) -> bool:
        device = self.devices.get(device_id)

        return device is not None and (
            not self.quasar or device.get("state") in (None, "online", "unknown")
        )

    def device_signal(self, device_id: str) -> str:
        return f"yandex_station_{self.config_entry.entry_id}_{device_id}"

    def station_signal(self, device_id: str) -> str:
        return f"{self.device_signal(device_id)}_station"

    def get_station_state(self, device_id: str) -> tuple[bool, str | None]:
        return self.station_states.get(device_id, (False, None))

    def set_station_state(self, device_id: str, state: dict[str, Any] | None) -> None:
        alice_state = state.get("aliceState") if state is not None else None
        values = (
            state is not None,
            alice_state if isinstance(alice_state, str) else None,
        )

        if values == self.get_station_state(device_id):
            return

        self.station_states[device_id] = values
        async_dispatcher_send(self.hass, self.station_signal(device_id))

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
        if self.quasar and self.cloud.updates_connected:
            return

        try:
            async with self.update_lock:
                if device_id not in self.devices:
                    return

                data = await self.cloud.get_device(device_id)

                if data.get("id") != device_id:
                    raise ValueError("Unexpected cloud device ID")

                merge_device(self.devices[device_id], data, self.quasar)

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

            merge_device(self.devices[device_id], data, True)

        async_dispatcher_send(self.hass, self.device_signal(device_id))
        async_dispatcher_send(self.hass, f"{self.device_signal(device_id)}_push", data)

    async def run_updates(self) -> None:
        while True:
            try:
                async for data in self.cloud.updates():
                    await self.async_push_device(data)

            except (
                ClientError,
                InvalidAuth,
                TimeoutError,
                RuntimeError,
                ValueError,
                KeyError,
            ) as exc:
                _LOGGER.debug("Quasar updates disconnected: %s", type(exc).__name__)

            await asyncio.sleep(30)
            await self.async_refresh()

    def start_updates(self) -> None:
        if self.quasar and self.updates_task is None:
            self.updates_task = self.hass.async_create_background_task(
                self.run_updates(), "Yandex Quasar updates"
            )

    async def stop_updates(self) -> None:
        if self.updates_task is not None:
            self.updates_task.cancel()
            await asyncio.gather(self.updates_task, return_exceptions=True)
            self.updates_task = None
