"""Account data and device selection."""

from collections.abc import Iterator, Mapping
from dataclasses import dataclass
from typing import Any

from homeassistant.helpers.device_registry import DeviceEntryType, DeviceInfo

from .const import DOMAIN
from .coordinator import YandexCoordinator
from ..api.iot import YandexIoT
from ..api.quasar import YandexQuasar
from ..api.quasar_info import is_station
from ..api.session import YandexSession


def get_account_device_info(entry_id: str) -> DeviceInfo:
    return DeviceInfo(
        identifiers={(DOMAIN, f"{entry_id}_service")},
        entry_type=DeviceEntryType.SERVICE,
        name="Дом с Алисой",
        manufacturer="Яндекс",
    )


@dataclass
class AccountData:
    session: YandexSession
    cloud: YandexIoT | YandexQuasar
    coordinator: YandexCoordinator

    @property
    def user_info(self) -> dict[str, Any]:
        return self.coordinator.data

    def get_devices(self, options: Mapping[str, Any]) -> Iterator[dict[str, Any]]:
        homes = set(options.get("include_homes", []))
        rooms = set(options.get("include_rooms", []))
        included = set(options.get("include_devices", []))
        excluded = set(options.get("exclude_devices", []))

        for device in self.user_info.get("devices", []):
            if device["id"] in excluded:
                continue

            if (
                device.get("household_id") in homes
                or device.get("room") in rooms
                or device["id"] in included
                or (not device.get("sharing_info") and is_station(device))
            ):
                yield device
