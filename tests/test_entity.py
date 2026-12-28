from custom_components.yandex_station.core.entity import (
    YandexEntity,
    extract_parameters,
    extract_state,
)

from . import FakeQuasar


def test_partial_state():
    items = [
        {"type": "devices.capabilities.on_off", "state": {"value": False}},
        {"type": "devices.capabilities.lock", "state": None},
        {"type": "devices.capabilities.toggle", "parameters": {"instance": "mute"}},
        {"type": "devices.capabilities.unknown"},
    ]
    assert extract_state(items) == {"on": False, "lock": None}


def test_missing_parameters():
    items = [
        {"type": "devices.capabilities.on_off", "retrievable": False},
        {"type": "devices.capabilities.unknown"},
        {"type": "devices.capabilities.toggle", "parameters": {"instance": "mute"}},
    ]
    assert extract_parameters(items) == {
        "on": {"retrievable": False},
        "mute": {"retrievable": None, "instance": "mute"},
    }


def test_entity_partial_update():
    class TestEntity(YandexEntity):
        def internal_update(self, capabilities, properties):
            self.received = (capabilities, properties)

    entity = TestEntity(FakeQuasar(), {"id": "id", "name": "Test", "state": "online"})
    assert entity.received == ({}, {})
    entity.on_update({"capabilities": [
        {"type": "devices.capabilities.on_off", "state": {"value": False}},
    ]})
    assert entity.available
    assert entity.received == ({"on": False}, {})
    entity.on_update({"state": "offline"})
    assert not entity.available
