"""Common control for covers and valves."""

from typing import Any

from .coordinator import YandexCoordinator
from .entity import YandexIoTEntity
from ..api.device import (
    EVENT,
    ON_OFF,
    RANGE,
    TOGGLE,
    get_capability,
    get_property,
    make_action,
)

OPENABLE_TYPES = {
    "devices.types.openable",
    "devices.types.openable.curtain",
    "devices.types.openable.valve",
}


def get_openable_controls(device: dict[str, Any]) -> tuple[bool, dict[str, Any] | None]:
    capability = get_capability(device, RANGE, "open") or {}
    parameters = capability.get("parameters") or {}

    position_range = None

    if capability and parameters.get("random_access", True):
        position_range = parameters.get("range") or {}

    capability = get_capability(device, ON_OFF)
    on_off = capability is not None

    if capability and capability.get("retrievable") is False:
        parameters = capability.get("parameters") or {}
        on_off = parameters.get("split", False)

    return on_off, position_range


def is_relative_valve(device: dict[str, Any]) -> bool:
    if device.get("type") != "devices.types.openable.valve":
        return False

    on_off, position_range = get_openable_controls(device)
    capability = get_capability(device, RANGE, "open") or {}
    parameters = capability.get("parameters") or {}

    return (
        not on_off
        and position_range is None
        and parameters.get("random_access") is False
    )


class YandexOpenable(YandexIoTEntity):
    _attr_name = None

    def __init__(
        self, coordinator: YandexCoordinator, device: dict[str, Any], suffix: str
    ) -> None:
        super().__init__(coordinator, device, suffix)

        self.on_off, self.position_range = get_openable_controls(device)
        self.position_control = self.position_range is not None
        self.stop_control = get_capability(device, TOGGLE, "pause") is not None

    @property
    def current_position(self) -> int | None:
        value = self.get_value(RANGE, "open")

        if type(value) in (int, float):
            return round(max(0, min(100, value)))

        return None

    @property
    def is_closed(self) -> bool | None:
        position = self.current_position

        if position is not None:
            return position == 0

        prop = get_property(self.device, EVENT, "open") or {}
        value = (prop.get("state") or {}).get("value")

        if value in ("opened", "closed"):
            return value == "closed"

        power = self.get_value(ON_OFF, "on")

        return not power if isinstance(power, bool) else None

    def position_action(self, position: int) -> dict[str, Any]:
        limits = self.position_range
        minimum = limits.get("min", 0)
        maximum = limits.get("max", 100)
        precision = limits.get("precision") or 1

        if position <= minimum:
            value = minimum
        elif position >= maximum:
            value = maximum
        else:
            value = minimum + round((position - minimum) / precision) * precision
            value = round(max(minimum, min(maximum, value)), 6)

        return make_action(RANGE, "open", value)

    async def async_open(self) -> None:
        if self.on_off:
            action = make_action(ON_OFF, "on", True)
        else:
            action = self.position_action(100)

        await self.async_send([action])

    async def async_close(self) -> None:
        if self.on_off:
            action = make_action(ON_OFF, "on", False)
        else:
            action = self.position_action(0)

        await self.async_send([action])

    async def async_set_position(self, position: int) -> None:
        await self.async_send([self.position_action(position)])

    async def async_stop(self) -> None:
        await self.async_send([make_action(TOGGLE, "pause", True)])
