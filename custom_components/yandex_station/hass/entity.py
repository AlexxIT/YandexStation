"""Common entities for cloud devices."""

from typing import Any

from aiohttp import ClientError
from homeassistant.exceptions import HomeAssistantError
from homeassistant.helpers.device_registry import DeviceInfo
from homeassistant.helpers.dispatcher import async_dispatcher_connect
from homeassistant.helpers.update_coordinator import CoordinatorEntity

from .const import DOMAIN
from .coordinator import YandexCoordinator
from ..api.device import get_capability, get_device_metadata, get_property
from ..api.session import InvalidAuth


def get_device_info(
    coordinator: YandexCoordinator, device: dict[str, Any]
) -> DeviceInfo:
    quasar = device.get("quasar_info") or {}
    identifier = quasar.get("device_id") if quasar.get("platform") else None

    return DeviceInfo(
        identifiers={(DOMAIN, identifier or device["id"])},
        name=device["name"],
        suggested_area=coordinator.get_room(device),
        **get_device_metadata(device),
    )


class YandexIoTEntity(CoordinatorEntity):
    _attr_has_entity_name = True

    def __init__(
        self, coordinator: YandexCoordinator, device: dict[str, Any], suffix: str
    ) -> None:
        super().__init__(coordinator)
        self.device_id = device["id"]

        self._attr_unique_id = f"{self.device_id}_{suffix}"
        self._attr_device_info = get_device_info(coordinator, device)

    async def async_added_to_hass(self) -> None:
        await super().async_added_to_hass()

        self.async_on_remove(
            async_dispatcher_connect(
                self.hass,
                self.coordinator.device_signal(self.device_id),
                self._handle_coordinator_update,
            )
        )

    async def async_update(self) -> None:
        if not self.enabled:
            return

        if (
            self.coordinator.last_update_success
            and self.device_id in self.coordinator.devices
        ):
            await self.coordinator.async_refresh_device(self.device_id)
        else:
            await self.coordinator.async_request_refresh()

    @property
    def device(self) -> dict[str, Any]:
        return self.coordinator.devices.get(self.device_id, {})

    @property
    def available(self) -> bool:
        return super().available and self.coordinator.device_available(self.device_id)

    def get_value(self, capability_type: str, instance: str | None = None) -> Any:
        capability = get_capability(self.device, capability_type, instance) or {}
        state = capability.get("state") or {}

        if instance is None or state.get("instance") == instance:
            return state.get("value")

        return None

    async def async_send(self, capabilities: list[dict[str, Any]]) -> None:
        if self.device_id not in self.coordinator.devices:
            raise HomeAssistantError("Device no longer exists in the Yandex account")

        try:
            await self.coordinator.cloud.device_action(self.device_id, capabilities)
        except InvalidAuth as exc:
            raise HomeAssistantError("Cloud command authorization failed") from exc
        except (
            ClientError,
            TimeoutError,
            RuntimeError,
            ValueError,
            KeyError,
        ) as exc:
            raise HomeAssistantError("Cloud command failed") from exc

        await self.coordinator.async_refresh_device(self.device_id)


class YandexIoTPropertyEntity(YandexIoTEntity):
    def __init__(
        self,
        coordinator: YandexCoordinator,
        device: dict[str, Any],
        property_type: str,
        instance: str,
    ) -> None:
        super().__init__(
            coordinator, device, f"{property_type.rsplit('.', 1)[-1]}_{instance}"
        )
        self.property_type = property_type
        self.instance = instance
        self._attr_translation_key = instance.replace(".", "_")

    @property
    def property_value(self) -> Any:
        prop = get_property(self.device, self.property_type, self.instance) or {}
        return (prop.get("state") or {}).get("value")
