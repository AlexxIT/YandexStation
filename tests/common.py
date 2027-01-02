"""Regression tests for the complete entity layout of cloud devices.

Export-derived examples preserve device types and capability/property descriptors;
identifiers and state values are synthetic. Only include publicly released devices
and omit unconfirmed hardware platforms from exports.

Run with Home Assistant installed: python -m unittest discover -s tests -t . -v
"""

import importlib
import unittest
from copy import deepcopy
from types import SimpleNamespace
from typing import Any
from unittest.mock import AsyncMock, Mock

from custom_components import yandex_station
from custom_components.yandex_station.api.iot import YandexIoT
from custom_components.yandex_station.api.quasar import YandexQuasar
from custom_components.yandex_station.api.quasar.data import normalize_device
from custom_components.yandex_station.api.session import YandexSession
from custom_components.yandex_station.hass.account import AccountData
from custom_components.yandex_station.hass.const import DOMAIN
from custom_components.yandex_station.hass.coordinator import YandexCoordinator

ENTITY_CLASSES = {
    "assist_satellite": "AssistSatelliteEntity",
    "binary_sensor": "BinarySensorEntity",
    "button": "ButtonEntity",
    "calendar": "CalendarEntity",
    "camera": "Camera",
    "climate": "ClimateEntity",
    "conversation": "ConversationEntity",
    "cover": "CoverEntity",
    "event": "EventEntity",
    "fan": "FanEntity",
    "humidifier": "HumidifierEntity",
    "light": "LightEntity",
    "lock": "LockEntity",
    "media_player": "MediaPlayerEntity",
    "number": "NumberEntity",
    "select": "SelectEntity",
    "sensor": "SensorEntity",
    "switch": "SwitchEntity",
    "todo": "TodoListEntity",
    "vacuum": "StateVacuumEntity",
    "valve": "ValveEntity",
    "water_heater": "WaterHeaterEntity",
}


async def create_entities(
    data: dict[str, Any], quasar: bool, station_config: dict | None = None
) -> dict[str, list[Any]]:
    device = {"id": "device", "name": "Device", **deepcopy(data)}
    if quasar:
        device = normalize_device(device)

    session = YandexSession(Mock(), iot_token="test")
    cloud = YandexQuasar(session) if quasar else YandexIoT(session)
    if quasar:
        cloud.settings.request = AsyncMock(return_value=station_config or {})

    discovery = Mock()
    hass = SimpleNamespace(data={DOMAIN: discovery})
    entry = SimpleNamespace(
        entry_id="test",
        options={"include_devices": [device["id"]]},
        async_on_unload=Mock(),
    )
    coordinator = Mock(spec=YandexCoordinator)
    coordinator.hass = hass
    coordinator.config_entry = entry
    coordinator.quasar = quasar
    coordinator.cloud = cloud
    coordinator.devices = {device["id"]: device}
    coordinator.data = {"devices": [device], "scenarios": []}
    coordinator.last_update_success = True
    coordinator.get_room.return_value = None
    coordinator.device_available.return_value = True
    coordinator.alice_states = {}
    entry.runtime_data = AccountData(session, cloud, coordinator)

    result = {}
    for platform in yandex_station.PLATFORMS:
        module = importlib.import_module(f"{yandex_station.__name__}.{platform}")
        entities = []

        def add_entities(new_entities, update_before_add=False):
            # Test entity discovery without starting cloud polling.
            entities.extend(new_entities)

        await module.async_setup_entry(hass, entry, add_entities)

        if entities:
            result[str(platform)] = entities

    return result


def entity_layout(entities: dict[str, list[Any]]) -> list[str]:
    result = []
    for platform, members in entities.items():
        for entity in members:
            result.append(f"{platform}:{entity.unique_id}")

    return sorted(result)


def without_states(source: dict[str, Any], missing: bool) -> dict[str, Any]:
    data = deepcopy(source)
    data.pop("state", None)
    for item in data.get("capabilities", []) + data.get("properties", []):
        if missing:
            item.pop("state", None)
        else:
            item["state"] = None

    return data


def device(
    type_: str,
    capabilities: list[dict[str, Any]] | None = None,
    properties: list[dict[str, Any]] | None = None,
    **kwargs: Any,
) -> dict[str, Any]:
    return {
        "type": f"devices.types.{type_}",
        "capabilities": capabilities or [],
        "properties": properties or [],
        **kwargs,
    }


def capability(
    type_: str, instance: str, value: Any, **parameters: Any
) -> dict[str, Any]:
    return {
        "type": f"devices.capabilities.{type_}",
        "retrievable": True,
        "parameters": {"instance": instance, **parameters},
        "state": {"instance": instance, "value": value},
    }


def numeric_range(
    instance: str, value: float = 50, random_access: bool = True, **kwargs: Any
) -> dict[str, Any]:
    return capability(
        "range",
        instance,
        value,
        random_access=random_access,
        **{
            "unit": "unit.percent",
            "range": {"min": 0, "max": 100, "precision": 1},
            **kwargs,
        },
    )


def mode(instance: str, *values: str) -> dict[str, Any]:
    return capability(
        "mode", instance, values[0], modes=[{"value": value} for value in values]
    )


def float_property(
    instance: str, unit: str | None, value: float = 42
) -> dict[str, Any]:
    return {
        "type": "devices.properties.float",
        "parameters": {"instance": instance, "unit": unit},
        "state": {"instance": instance, "value": value},
    }


def event_property(instance: str, *values: str) -> dict[str, Any]:
    return {
        "type": "devices.properties.event",
        "parameters": {
            "instance": instance,
            "events": [{"value": value} for value in values],
        },
        "state": {"instance": instance, "value": values[0] if values else None},
    }


POWER = capability("on_off", "on", True, split=False)
STATELESS = {**POWER, "retrievable": False, "reportable": False, "state": None}


class DeviceTestCase(unittest.IsolatedAsyncioTestCase):
    async def assert_layout(
        self, device: dict[str, Any], expected: list[str], quasar: bool
    ) -> dict[str, list[Any]]:
        entities = await create_entities(device, quasar)
        self.assertEqual(entity_layout(entities), sorted(expected))

        hardware_id = (device.get("quasar_info") or {}).get("device_id", "device")
        self.assertEqual(
            set(ENTITY_CLASSES), {str(p) for p in yandex_station.PLATFORMS}
        )

        for platform, members in entities.items():
            entity_class = getattr(
                importlib.import_module(f"homeassistant.components.{platform}"),
                ENTITY_CLASSES[platform],
            )
            unique_ids = [entity.unique_id for entity in members]
            self.assertEqual(len(unique_ids), len(set(unique_ids)))

            for entity in members:
                self.assertIsInstance(entity, entity_class)
                self.assertEqual(
                    entity.device_info.identifiers, {(DOMAIN, hardware_id)}
                )

        return entities

    async def check_release_devices(self, release_devices, expected_release) -> None:
        self.assertEqual(set(expected_release), set(release_devices))

        for name, device in release_devices.items():
            for quasar in (False, True):
                expected = expected_release[name]
                if not quasar:
                    expected = [
                        entity
                        for entity in expected
                        if not entity.startswith(("camera:", "calendar:"))
                        and entity != "select:station_equalizer"
                    ]

                with self.subTest(device=name, quasar=quasar):
                    await self.assert_layout(device, expected, quasar)

    async def check_missing_states(self, release_devices, expected_release) -> None:
        # Discovery metadata alone must determine the same entities as the
        # complete response, including when a device is offline.
        for name, source in release_devices.items():
            for missing in (True, False):
                data = without_states(source, missing)
                with self.subTest(device=name, missing=missing):
                    await self.assert_layout(data, expected_release[name], quasar=True)

    async def check_synthetic_devices(self, synthetic_devices) -> None:
        for name, (device, expected) in synthetic_devices.items():
            for quasar in (False, True):
                layout = (
                    expected
                    if quasar
                    else [
                        entity
                        for entity in expected
                        if entity != "select:station_equalizer"
                    ]
                )
                for state in ("present", "missing", "null"):
                    data = (
                        device
                        if state == "present"
                        else without_states(device, state == "missing")
                    )
                    with self.subTest(device=name, quasar=quasar, state=state):
                        await self.assert_layout(data, layout, quasar)

    async def check_release_states(self, release_devices, checks) -> None:
        for name, expected in checks.items():
            with self.subTest(device=name):
                entities = await create_entities(release_devices[name], True)
                by_id = {
                    entity.unique_id: entity
                    for members in entities.values()
                    for entity in members
                }
                for uid, attributes in expected.items():
                    for attribute, value in attributes.items():
                        self.assertEqual(
                            getattr(by_id[uid], attribute), value, (uid, attribute)
                        )
