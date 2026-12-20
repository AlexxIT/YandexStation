import asyncio
import copy

from homeassistant.core import HomeAssistant

from custom_components.yandex_station.core.cooking import (
    INTERRUPT,
    SET_STATUS,
    START_CUSTOM,
    START_PROGRAM,
    UPDATE_PROGRAM,
    clear_controllers,
    cooking_buttons,
    cooking_numbers,
    cooking_selects,
    cooking_sensors,
    cooking_switches,
)
from custom_components.yandex_station.core.yandex_quasar import (
    YandexQuasar,
    operation_ok,
)
from custom_components.yandex_station.hass.hass_utils import build_include_config
from . import FakeQuasar, false, null, true


def test_cooking():
    device = {
        "id": "xxx",
        "name": "Мультиварка",
        "type": "devices.types.cooking.multicooker",
        "icon_url": "https://avatars.mds.yandex.net/get-iot/icons-devices-devices.types.cooking.multicooker.svg/orig",
        "capabilities": [
            {
                "reportable": false,
                "retrievable": true,
                "type": "devices.capabilities.on_off",
                "state": {"instance": "on", "value": false},
                "parameters": {"split": false},
            },
            {
                "reportable": false,
                "retrievable": true,
                "type": "devices.capabilities.range",
                "state": {"instance": "temperature", "value": 100},
                "parameters": {
                    "instance": "temperature",
                    "name": "температура",
                    "unit": "unit.temperature.celsius",
                    "random_access": true,
                    "looped": false,
                    "range": {"min": 35, "max": 160, "precision": 5},
                },
            },
            {
                "reportable": false,
                "retrievable": false,
                "type": "devices.capabilities.mode",
                "state": {"instance": "program", "value": "aspic"},
                "parameters": {
                    "instance": "program",
                    "name": "программа",
                    "modes": [
                        {"value": "baking", "name": "Выпечка"},
                        {"value": "frying", "name": "Жарка"},
                        {"value": "cereals", "name": "Крупы"},
                        {"value": "milk_porridge", "name": "Молочная каша"},
                        {"value": "multicooker", "name": "Мультиповар"},
                        {"value": "steam", "name": "Пар"},
                        {"value": "pilaf", "name": "Плов"},
                        {"value": "soup", "name": "Суп"},
                        {"value": "stewing", "name": "Тушение"},
                        {"value": "aspic", "name": "Холодец"},
                    ],
                },
            },
            {
                "reportable": false,
                "retrievable": true,
                "type": "devices.capabilities.toggle",
                "state": {"instance": "controls_locked", "value": false},
                "parameters": {
                    "instance": "controls_locked",
                    "name": "блокировка управления",
                },
            },
            {
                "reportable": false,
                "retrievable": true,
                "type": "devices.capabilities.toggle",
                "state": {"instance": "keep_warm", "value": true},
                "parameters": {
                    "instance": "keep_warm",
                    "name": "поддержание тепла",
                },
            },
        ],
        "properties": [],
        "item_type": "device",
        "skill_id": "xxx",
        "room_name": "Спальня",
        "state": "online",
        "created": "2023-12-20T11:53:53Z",
        "parameters": {
            "device_info": {
                "manufacturer": "polaris",
                "model": "PMC-0524WIFI",
                "hw_version": "",
                "sw_version": "",
            }
        },
    }


class RecordingQuasar(FakeQuasar):
    def __init__(self, data=None):
        super().__init__(data)
        self.operations = []
        self.actions = []

    async def device_operation(self, device, operation_type, payload=None):
        self.operations.append((operation_type, payload))

    async def device_action(self, device, instance, value, relative=False):
        self.actions.append((instance, value, relative))


def setup_function():
    clear_controllers()


def aerogrill():
    return {
        "id": "b2e6c39d-650a-418a-ad10-10041940c7cc",
        "name": "Аэрогриль",
        "type": "devices.types.cooking.grill.aero",
        "capabilities": [
            {
                "retrievable": true,
                "type": "devices.capabilities.on_off",
                "state": {"instance": "on", "value": false},
                "parameters": {"split": false},
            },
            {
                "retrievable": true,
                "type": "devices.capabilities.toggle",
                "state": {"instance": "backlight", "value": false},
                "parameters": {"instance": "backlight", "name": "подсветка"},
            },
            {
                "retrievable": true,
                "type": "devices.capabilities.cooking",
                "state": {
                    "value": {
                        "current_program": null,
                        "remaining_time": null,
                        "status": "idle",
                    }
                },
                "parameters": {
                    "instance": "cooking",
                    "cooking_program_presets": [
                        {
                            "mode": "fries",
                            "default_temperature": 200,
                            "default_duration": 1020,
                            "temperature_range": {"min": 40, "max": 200, "precision": 5},
                            "duration_range": {"min": 60, "max": 7200, "precision": 60},
                        },
                        {
                            "mode": "drying",
                            "default_temperature": 40,
                            "default_duration": 28800,
                            "temperature_range": {"min": 30, "max": 70, "precision": 5},
                            "duration_range": {
                                "min": 60,
                                "max": 36000,
                                "precision": 60,
                            },
                        },
                    ],
                    "available_statuses": ["idle", "running", "paused"],
                    "temperature_range": {"min": 30, "max": 200, "precision": 5},
                    "program_duration_range": {
                        "min": 60,
                        "max": 36000,
                        "precision": 60,
                    },
                },
                "meta": {
                    "supported_operations": [
                        {"type": "capabilities.cooking.operations.start_program"},
                        {
                            "type": "capabilities.cooking.operations.start_custom_program"
                        },
                        {
                            "type": "capabilities.cooking.operations.update_current_program"
                        },
                        {
                            "type": "capabilities.cooking.operations.interrupt_current_program"
                        },
                        {"type": "capabilities.cooking.operations.set_status"},
                    ]
                },
            },
        ],
        "properties": [],
        "item_type": "device",
        "state": "online",
    }


def attach(entity):
    asyncio.get_running_loop = lambda: asyncio.new_event_loop()
    try:
        entity.hass = HomeAssistant("")
    except TypeError:
        entity.hass = HomeAssistant()
    entity.entity_id = "domain.object_id"
    return entity


def run(entity, coro):
    attach(entity)
    entity.hass.loop.run_until_complete(coro)


def entities(device=None):
    device = device or aerogrill()
    quasar = RecordingQuasar(device)
    switches = cooking_switches(quasar, device)
    numbers = cooking_numbers(quasar, device)
    selects = cooking_selects(quasar, device)
    buttons = cooking_buttons(quasar, device)
    sensors = cooking_sensors(quasar, device)
    by_suffix = {}
    for entity in switches + numbers + selects + buttons + sensors:
        suffix = entity.suffix or "on"
        by_suffix[suffix] = entity
    return by_suffix, quasar


def test_include_keeps_only_unhandled_cooking_capabilities():
    device = aerogrill()
    assert build_include_config(device) == {"capabilities": [], "properties": []}

    device = copy.deepcopy(device)
    device["capabilities"].append(
        {
            "retrievable": true,
            "type": "devices.capabilities.toggle",
            "state": {"instance": "keep_warm", "value": false},
            "parameters": {"instance": "keep_warm", "name": "тепло"},
        }
    )
    assert build_include_config(device)["capabilities"] == ["keep_warm"]


def test_aerogrill_idle_state():
    found, _ = entities()
    assert set(found) == {
        "on",
        "backlight",
        "pause",
        "temperature",
        "duration",
        "program",
        "start",
        "stop",
        "status",
        "remaining",
    }
    assert found["on"].is_on is false
    assert found["backlight"].is_on is false
    assert found["pause"].is_on is false
    assert found["temperature"].native_value == 180
    assert found["temperature"].native_min_value == 30
    assert found["temperature"].native_max_value == 200
    assert found["temperature"].native_step == 5
    assert found["duration"].native_value == 15
    assert found["duration"].native_min_value == 1
    assert found["duration"].native_max_value == 600
    assert found["program"].current_option is None
    assert found["program"].options == ["fries", "drying"]
    assert found["status"].native_value == "idle"
    assert found["remaining"].native_value is None
    assert found["temperature"].cooking is found["duration"].cooking
    assert found["on"].name == "Аэрогриль"
    assert found["temperature"].name == "Аэрогриль температура"


def test_custom_program_stages_until_start():
    found, quasar = entities()
    temperature = found["temperature"]
    duration = found["duration"]
    run(temperature, temperature.async_set_native_value(182))
    run(duration, duration.async_set_native_value(20))
    assert quasar.operations == []
    assert temperature.native_value == 180
    assert duration.native_value == 20

    run(found["start"], found["start"].async_press())
    assert quasar.operations == [
        (START_CUSTOM, {"temperature": 180, "duration": 1200})
    ]
    assert found["start"].cooking.mode is None


def test_running_program_updates_temperature_and_time():
    found, quasar = entities()
    found["status"].on_update(
        {
            "state": "online",
            "capabilities": [
                {
                    "type": "devices.capabilities.cooking",
                    "state": {
                        "value": {
                            "current_program": {
                                "mode": "drying",
                                "temperature": 40,
                                "duration": 28800,
                            },
                            "remaining_time": 600,
                            "status": "running",
                        }
                    },
                    "parameters": {"instance": "cooking"},
                }
            ],
        }
    )
    found["temperature"].on_update(
        {
            "state": "online",
            "capabilities": [
                {
                    "type": "devices.capabilities.cooking",
                    "state": {
                        "value": {
                            "current_program": {
                                "mode": "drying",
                                "temperature": 40,
                                "duration": 28800,
                            },
                            "remaining_time": 600,
                            "status": "running",
                        }
                    },
                    "parameters": {"instance": "cooking"},
                }
            ],
        }
    )
    assert found["temperature"].native_max_value == 70
    assert found["temperature"].native_value == 40
    assert found["duration"].native_max_value == 600
    assert found["remaining"].native_value is None

    found["remaining"].on_update(
        {
            "state": "online",
            "capabilities": [
                {
                    "type": "devices.capabilities.cooking",
                    "state": {
                        "value": {
                            "current_program": {
                                "mode": "drying",
                                "temperature": 40,
                                "duration": 28800,
                            },
                            "remaining_time": 600,
                            "status": "running",
                        }
                    },
                    "parameters": {"instance": "cooking"},
                }
            ],
        }
    )
    assert found["remaining"].native_value == 10
    assert found["status"].native_value == "running"
    assert found["pause"].is_on is false

    run(found["temperature"], found["temperature"].async_set_native_value(190))
    assert quasar.operations == [
        (UPDATE_PROGRAM, {"temperature": 70, "duration": 28800})
    ]


def test_finished_program_keeps_setpoints():
    found, _ = entities()
    cooking_state = {
        "state": "online",
        "capabilities": [
            {
                "type": "devices.capabilities.cooking",
                "state": {
                    "value": {
                        "current_program": {
                            "mode": "fries",
                            "temperature": 200,
                            "duration": 1020,
                        },
                        "remaining_time": 1020,
                        "status": "running",
                    }
                },
                "parameters": {"instance": "cooking"},
            }
        ],
    }
    found["temperature"].on_update(cooking_state)
    found["duration"].on_update(cooking_state)
    found["program"].on_update(cooking_state)
    assert found["program"].current_option == "fries"
    assert found["temperature"].native_value == 200
    assert found["duration"].cooking.duration_min == 17

    idle_state = {
        "state": "online",
        "capabilities": [
            {
                "type": "devices.capabilities.cooking",
                "state": {
                    "value": {
                        "current_program": null,
                        "remaining_time": null,
                        "status": "idle",
                    }
                },
                "parameters": {"instance": "cooking"},
            }
        ],
    }
    found["temperature"].on_update(idle_state)
    found["duration"].on_update(idle_state)
    found["program"].on_update(idle_state)
    found["remaining"].on_update(idle_state)
    assert found["temperature"].native_value == 200
    assert found["duration"].native_value == 17
    assert found["program"].current_option == "fries"
    assert found["remaining"].native_value is None
    assert found["temperature"].native_max_value == 200


def test_mode_start_pause_stop_and_power():
    found, quasar = entities()
    run(found["program"], found["program"].async_select_option("fries"))
    assert quasar.operations == [(START_PROGRAM, {"mode": "fries"})]
    assert found["program"].current_option == "fries"
    assert found["temperature"].cooking.temperature == 200
    assert found["duration"].cooking.duration_min == 17

    run(found["pause"], found["pause"].async_turn_on())
    run(found["pause"], found["pause"].async_turn_off())
    run(found["stop"], found["stop"].async_press())
    run(found["on"], found["on"].async_turn_on())
    run(found["on"], found["on"].async_turn_off())
    run(found["backlight"], found["backlight"].async_turn_on())

    assert quasar.operations[1:] == [
        (SET_STATUS, {"status": "paused"}),
        (SET_STATUS, {"status": "running"}),
        (INTERRUPT, None),
    ]
    assert quasar.actions == [
        ("on", true, false),
        ("on", false, false),
        ("backlight", true, false),
    ]


START_PROGRAM_REPLY = {
    "operations": [
        {
            "operation_type": "capabilities.cooking.operations.start_program",
            "capability_type": "devices.capabilities.cooking",
            "capability_instance": "cooking",
            "payload": {},
            "result": {"status": "DONE"},
        }
    ]
}


def test_operation_ok_accepts_reply_without_status():
    assert operation_ok(START_PROGRAM_REPLY)
    assert operation_ok({"status": "ok", "request_id": "1"})
    assert not operation_ok({"status": "error", "message": "failed"})
    assert not operation_ok(
        {
            "operations": [
                {"result": {"status": "ERROR"}},
            ]
        }
    )
    assert not operation_ok({"operations": []})


class FakeResponse:
    def __init__(self, payload):
        self.payload = payload

    async def json(self):
        return self.payload


class FakeSession:
    def __init__(self, post_payload, get_payload):
        self.post_payload = post_payload
        self.get_payload = get_payload
        self.posts = []

    async def post(self, url, json=None):
        self.posts.append((url, json))
        return FakeResponse(self.post_payload)

    async def get(self, url, **kwargs):
        return FakeResponse(self.get_payload)


def test_device_operation_accepts_operations_reply_without_status():
    device = aerogrill()
    session = FakeSession(START_PROGRAM_REPLY, {**device, "status": "ok"})
    quasar = YandexQuasar(session)
    quasar.subscribe_update = lambda *args: None
    updates = []
    quasar.dispatch_update = lambda device_id, payload: updates.append(device_id)

    async def no_sleep(_delay):
        return None

    original_sleep = asyncio.sleep
    asyncio.sleep = no_sleep
    try:
        asyncio.get_running_loop = lambda: asyncio.new_event_loop()
        loop = asyncio.new_event_loop()
        loop.run_until_complete(
            quasar.device_operation(device, START_PROGRAM, {"mode": "fries"})
        )
    finally:
        asyncio.sleep = original_sleep
        loop.close()

    assert session.posts == [
        (
            "https://iot.quasar.yandex.ru/m/user/devices/"
            "63ecb55b-15e1-4b76-9f19-f364ed40fa0c/operations",
            {
                "operations": [
                    {
                        "capability_type": "devices.capabilities.cooking",
                        "capability_instance": "cooking",
                        "operation_type": START_PROGRAM,
                        "payload": {"mode": "fries"},
                    }
                ]
            },
        )
    ]
    assert updates == [device["id"]]
