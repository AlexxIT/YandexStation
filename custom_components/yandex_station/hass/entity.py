"""Common entities for cloud devices."""

from math import isfinite
from typing import Any

from aiohttp import ClientError
from homeassistant.exceptions import HomeAssistantError
from homeassistant.helpers.device_registry import DeviceInfo
from homeassistant.helpers.dispatcher import async_dispatcher_connect
from homeassistant.helpers.update_coordinator import CoordinatorEntity

from .const import DOMAIN
from .coordinator import YandexCoordinator
from ..api.session import InvalidAuth

ON_OFF = "devices.capabilities.on_off"
RANGE = "devices.capabilities.range"
MODE = "devices.capabilities.mode"
TOGGLE = "devices.capabilities.toggle"
COLOR_SETTING = "devices.capabilities.color_setting"
FLOAT = "devices.properties.float"
EVENT = "devices.properties.event"
LOCK = "devices.capabilities.lock"
KETTLE = "devices.types.cooking.kettle"

TEMPERATURE_OFFSETS = {
    "unit.temperature.celsius": 0,
    "unit.temperature.kelvin": 273.15,
}

RANGE_INSTANCES = {"brightness", "channel", "humidity", "open", "temperature", "volume"}

FAN_DEVICE_TYPES = {
    "devices.types.ventilation",
    "devices.types.ventilation.fan",
    "devices.types.purifier",
}


def get_capability(
    device: dict[str, Any], capability_type: str, instance: str | None = None
) -> dict[str, Any] | None:
    for capability in device.get("capabilities", []):
        if capability.get("type") != capability_type:
            continue

        if instance is not None and instance not in (
            (capability.get("parameters") or {}).get("instance"),
            (capability.get("state") or {}).get("instance"),
        ):
            continue

        return capability

    return None


def is_media_device(device: dict[str, Any]) -> bool:
    quasar = device.get("quasar_info") or {}

    if quasar.get("platform") in ("saturn", "mike", "cherry"):
        return False

    if quasar.get("device_id") and quasar.get("platform"):
        return True

    device_type = device.get("type") or ""

    return device_type in (
        "devices.types.media_device",
        "devices.types.smart_speaker",
    ) or device_type.startswith(
        ("devices.types.media_device.", "devices.types.smart_speaker.")
    )


def is_stateless_switch(device: dict[str, Any]) -> bool:
    capability = get_capability(device, ON_OFF) or {}
    parameters = capability.get("parameters") or {}

    return (
        capability.get("retrievable") is False
        and not capability.get("reportable")
        and not parameters.get("split")
    )


def get_modes(device: dict[str, Any], instance: str) -> list[str]:
    capability = get_capability(device, MODE, instance) or {}
    parameters = capability.get("parameters") or {}

    return list(dict.fromkeys(mode["value"] for mode in parameters.get("modes") or []))


def get_kettle_temperature(
    device: dict[str, Any],
) -> tuple[float, float, float, float] | None:
    capability = get_capability(device, RANGE, "temperature") or {}
    parameters = capability.get("parameters") or {}
    limits = parameters.get("range") or {}
    offset = TEMPERATURE_OFFSETS.get(parameters.get("unit"))
    minimum = limits.get("min")
    maximum = limits.get("max")
    step = limits.get("precision") or 1

    if (
        parameters.get("random_access", True)
        and offset is not None
        and all(
            type(value) in (int, float) and isfinite(value)
            for value in (minimum, maximum, step)
        )
        and minimum < maximum
        and step > 0
    ):
        return minimum - offset, maximum - offset, offset, step

    return None


def get_speed_instance(device: dict[str, Any]) -> str:
    return "fan_speed" if get_modes(device, "fan_speed") else "work_speed"


def make_action(
    capability_type: str, instance: str | None, value: Any
) -> dict[str, Any]:
    return {"type": capability_type, "state": {"instance": instance, "value": value}}


def get_property_instance(prop: dict[str, Any]) -> str | None:
    return (prop.get("parameters") or {}).get("instance") or (
        prop.get("state") or {}
    ).get("instance")


def get_property(
    device: dict[str, Any], property_type: str, instance: str
) -> dict[str, Any] | None:
    for prop in device.get("properties", []):
        if (
            prop.get("type") == property_type
            and get_property_instance(prop) == instance
        ):
            return prop

    return None


def get_device_metadata(device: dict[str, Any]) -> dict[str, str]:
    info = (device.get("parameters") or {}).get("device_info") or {}

    return {
        key: info[key]
        for key in ("manufacturer", "model", "sw_version")
        if isinstance(info.get(key), str) and info[key]
    }


class YandexIoTEntity(CoordinatorEntity):
    _attr_has_entity_name = True

    def __init__(
        self, coordinator: YandexCoordinator, device: dict[str, Any], suffix: str
    ) -> None:
        super().__init__(coordinator)
        self.device_id = device["id"]

        quasar = device.get("quasar_info") or {}
        identifier = quasar.get("device_id") if quasar.get("platform") else None

        self._attr_unique_id = f"{self.device_id}_{suffix}"
        self._attr_device_info = DeviceInfo(
            identifiers={(DOMAIN, identifier or self.device_id)},
            name=device["name"],
            suggested_area=coordinator.get_room(device),
            **get_device_metadata(device),
        )

    async def async_added_to_hass(self) -> None:
        await super().async_added_to_hass()

        self.async_on_remove(
            async_dispatcher_connect(
                self.hass,
                self.coordinator.device_signal(self.device_id),
                self._handle_coordinator_update,
            )
        )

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
            message = (
                "Quasar command authorization failed"
                if self.coordinator.quasar
                else "IoT command authorization failed: check that the token is valid "
                "and has the iot:control scope"
            )
            raise HomeAssistantError(message) from exc
        except (
            ClientError,
            TimeoutError,
            RuntimeError,
            ValueError,
            KeyError,
        ) as exc:
            message = (
                "Quasar device command failed"
                if self.coordinator.quasar
                else "IoT device command failed"
            )
            raise HomeAssistantError(message) from exc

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
