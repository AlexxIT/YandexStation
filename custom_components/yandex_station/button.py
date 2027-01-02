"""Yandex Smart Home stateless controls and scenarios."""

from math import isfinite
from typing import Any

from aiohttp import ClientError
from homeassistant.components.button import ButtonDeviceClass, ButtonEntity
from homeassistant.config_entries import ConfigEntry
from homeassistant.core import HomeAssistant
from homeassistant.exceptions import HomeAssistantError
from homeassistant.helpers.entity import EntityCategory
from homeassistant.helpers.entity_platform import AddEntitiesCallback
from homeassistant.helpers.update_coordinator import CoordinatorEntity

from .api.device import (
    IDENTIFY,
    ON_OFF,
    RANGE,
    RANGE_INSTANCES,
    SWITCH_TYPES,
    get_capability,
    get_light_power,
    is_media_device,
    is_stateless_switch,
    make_action,
)
from .api.session import InvalidAuth
from .hass.account import AccountData, get_account_device_info
from .hass.coordinator import YandexCoordinator
from .hass.entity import YandexIoTEntity
from .hass.openable import is_relative_valve


async def async_setup_entry(
    hass: HomeAssistant,
    entry: ConfigEntry[AccountData],
    async_add_entities: AddEntitiesCallback,
) -> None:
    account = entry.runtime_data
    coordinator = account.coordinator
    entities = []

    for device in account.get_devices(entry.options):
        quasar = device.get("quasar_info") or {}

        if (
            not quasar
            and device.get("type") in SWITCH_TYPES
            and get_light_power(device) is None
            and is_stateless_switch(device)
        ):
            entities.append(YandexButton(coordinator, device))

        if get_capability(device, IDENTIFY, "identify") is not None:
            entities.append(YandexIdentify(coordinator, device, "identify"))

        for capability in device.get("capabilities", []):
            if capability.get("type") != RANGE:
                continue

            parameters = capability.get("parameters") or {}
            instance = parameters.get("instance")

            if instance not in RANGE_INSTANCES or parameters.get("random_access", True):
                continue

            if instance in ("volume", "channel") and is_media_device(device):
                continue

            if instance == "open" and is_relative_valve(device):
                continue

            step = (parameters.get("range") or {}).get("precision") or 1

            if type(step) not in (int, float) or not isfinite(step) or step <= 0:
                continue

            entities.extend(
                (
                    YandexRangeButton(coordinator, device, instance, "increase", step),
                    YandexRangeButton(coordinator, device, instance, "decrease", -step),
                )
            )

    for scenario in account.user_info.get("scenarios", []):
        entities.append(YandexScenario(coordinator, scenario))

    async_add_entities(entities)


class YandexButton(YandexIoTEntity, ButtonEntity):
    _attr_name = None

    def __init__(self, coordinator: YandexCoordinator, device: dict[str, Any]) -> None:
        super().__init__(coordinator, device, "button")

    async def async_press(self) -> None:
        await self.async_send([make_action(ON_OFF, "on", True)])


class YandexIdentify(YandexIoTEntity, ButtonEntity):
    _attr_device_class = ButtonDeviceClass.IDENTIFY
    _attr_entity_category = EntityCategory.DIAGNOSTIC
    _attr_translation_key = "identify"

    async def async_press(self) -> None:
        capability = get_capability(self.device, IDENTIFY, "identify") or {}
        bounds = (capability.get("parameters") or {}).get("time_range_sec") or {}
        duration = max(bounds.get("min", 0), min(bounds.get("max", 45), 45))

        await self.async_send([make_action(IDENTIFY, "identify", duration)])


class YandexRangeButton(YandexIoTEntity, ButtonEntity):
    def __init__(
        self,
        coordinator: YandexCoordinator,
        device: dict[str, Any],
        instance: str,
        direction: str,
        step: float,
    ) -> None:
        super().__init__(coordinator, device, f"range_{instance}_{direction}")

        self.instance = instance
        self.step = step
        self._attr_translation_key = f"{instance}_{direction}"

    async def async_press(self) -> None:
        action = make_action(RANGE, self.instance, self.step)
        action["state"]["relative"] = True

        await self.async_send([action])


class YandexScenario(CoordinatorEntity, ButtonEntity):
    def __init__(
        self, coordinator: YandexCoordinator, scenario: dict[str, Any]
    ) -> None:
        super().__init__(coordinator)

        self.scenario_id = scenario["id"]
        self._attr_unique_id = f"scenario_{self.scenario_id}"
        self._attr_name = scenario["name"]
        self._attr_icon = "mdi:play"
        self._attr_device_info = get_account_device_info(
            coordinator.config_entry.entry_id
        )

    @property
    def available(self) -> bool:
        if not super().available:
            return False

        return any(
            scenario["id"] == self.scenario_id and scenario.get("is_active") is True
            for scenario in self.coordinator.data.get("scenarios", [])
        )

    async def async_press(self) -> None:
        try:
            await self.coordinator.cloud.run_scenario(self.scenario_id)
        except InvalidAuth as exc:
            raise HomeAssistantError("Cloud command authorization failed") from exc
        except (ClientError, TimeoutError, RuntimeError, ValueError, KeyError) as exc:
            raise HomeAssistantError("Cloud command failed") from exc

        await self.coordinator.async_request_refresh()
