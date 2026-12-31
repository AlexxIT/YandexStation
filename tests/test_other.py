"""Entity layout and behavior tests for other devices."""

import json

from tests.common import DeviceTestCase

RELEASE_DEVICES = json.loads(r"""
{
  "cooking/cooking": {
    "type": "devices.types.cooking.multicooker",
    "state": "online",
    "capabilities": [
      {
        "reportable": false,
        "retrievable": true,
        "type": "devices.capabilities.on_off",
        "state": {"instance": "on", "value": false},
        "parameters": {"split": false}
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
          "range": {"min": 35, "max": 160, "precision": 5}
        }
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
            {"value": "aspic", "name": "Холодец"}
          ]
        }
      },
      {
        "reportable": false,
        "retrievable": true,
        "type": "devices.capabilities.toggle",
        "state": {"instance": "controls_locked", "value": false},
        "parameters": {"instance": "controls_locked", "name": "блокировка управления"}
      },
      {
        "reportable": false,
        "retrievable": true,
        "type": "devices.capabilities.toggle",
        "state": {"instance": "keep_warm", "value": true},
        "parameters": {"instance": "keep_warm", "name": "поддержание тепла"}
      }
    ],
    "properties": []
  },
  "unknown/washing_machine": {
    "type": "devices.types.washing_machine",
    "state": "offline",
    "capabilities": [
      {
        "retrievable": true,
        "type": "devices.capabilities.on_off",
        "state": {"instance": "on", "value": true},
        "parameters": {"split": false}
      },
      {
        "retrievable": true,
        "type": "devices.capabilities.toggle",
        "state": {"instance": "pause", "value": true},
        "parameters": {"instance": "pause", "name": "пауза"}
      }
    ],
    "properties": []
  }
}
""")

EXPECTED_RELEASE = {
    "cooking/cooking": [
        "number:device_range_temperature",
        "select:device_mode_program",
        "switch:device_on",
        "switch:device_toggle_controls_locked",
        "switch:device_toggle_keep_warm",
    ],
    "unknown/washing_machine": [
        "switch:device_on",
        "switch:device_toggle_pause",
    ],
}

SYNTHETIC_DEVICES = json.loads(r"""
{
  "empty": [{"type": "devices.types.other", "capabilities": [], "properties": []}, []],
  "unknown_capabilities": [{"type": "devices.types.other", "capabilities": [{"type": "devices.capabilities.unknown", "retrievable": true, "parameters": {"instance": "unknown"}, "state": {"instance": "unknown", "value": true}}], "properties": [{"type": "devices.properties.float", "parameters": {"instance": "unknown", "unit": "unknown"}, "state": {"instance": "unknown", "value": 42}}]}, []],
  "valve_position": [{"type": "devices.types.openable.valve", "capabilities": [{"type": "devices.capabilities.on_off", "retrievable": true, "parameters": {"instance": "on", "split": false}, "state": {"instance": "on", "value": true}}, {"type": "devices.capabilities.range", "retrievable": true, "parameters": {"instance": "open", "random_access": true, "unit": "unit.percent", "range": {"min": 0, "max": 100, "precision": 1}}, "state": {"instance": "open", "value": 50}}, {"type": "devices.capabilities.toggle", "retrievable": true, "parameters": {"instance": "pause"}, "state": {"instance": "pause", "value": false}}], "properties": []}, ["valve:device_valve"]],
  "valve_binary": [{"type": "devices.types.openable.valve", "capabilities": [{"type": "devices.capabilities.on_off", "retrievable": true, "parameters": {"instance": "on", "split": false}, "state": {"instance": "on", "value": true}}], "properties": []}, ["valve:device_valve"]],
  "valve_relative": [{"type": "devices.types.openable.valve", "capabilities": [{"type": "devices.capabilities.range", "retrievable": true, "parameters": {"instance": "open", "random_access": false, "unit": "unit.percent", "range": {"min": 0, "max": 100, "precision": 1}}, "state": {"instance": "open", "value": 50}}], "properties": []}, ["button:device_range_open_increase", "button:device_range_open_decrease"]],
  "lock": [{"type": "devices.types.openable", "capabilities": [{"type": "devices.capabilities.lock", "retrievable": true, "parameters": {"instance": "lock"}, "state": {"instance": "lock", "value": true}}], "properties": []}, ["lock:device_lock"]],
  "invalid_range": [{"type": "devices.types.other", "capabilities": [{"type": "devices.capabilities.range", "retrievable": true, "parameters": {"instance": "volume", "random_access": true, "unit": "unit.percent", "range": {"min": 100, "max": 0, "precision": 1}}, "state": {"instance": "volume", "value": 50}}], "properties": []}, []],
  "generic_ranges": [{"type": "devices.types.other", "capabilities": [{"type": "devices.capabilities.range", "retrievable": true, "parameters": {"instance": "brightness", "random_access": true, "unit": "unit.percent", "range": {"min": 0, "max": 100, "precision": 1}}, "state": {"instance": "brightness", "value": 50}}, {"type": "devices.capabilities.range", "retrievable": true, "parameters": {"instance": "humidity", "random_access": true, "unit": "unit.percent", "range": {"min": 0, "max": 100, "precision": 1}}, "state": {"instance": "humidity", "value": 50}}, {"type": "devices.capabilities.range", "retrievable": true, "parameters": {"instance": "open", "random_access": true, "unit": "unit.percent", "range": {"min": 0, "max": 100, "precision": 1}}, "state": {"instance": "open", "value": 50}}, {"type": "devices.capabilities.range", "retrievable": true, "parameters": {"instance": "volume", "random_access": true, "unit": "unit.percent", "range": {"min": 0, "max": 100, "precision": 1}}, "state": {"instance": "volume", "value": 50}}, {"type": "devices.capabilities.range", "retrievable": true, "parameters": {"instance": "channel", "random_access": true, "unit": "unit.percent", "range": {"min": 0, "max": 100, "precision": 1}}, "state": {"instance": "channel", "value": 50}}, {"type": "devices.capabilities.range", "retrievable": true, "parameters": {"instance": "temperature", "random_access": true, "unit": "unit.percent", "range": {"min": 0, "max": 100, "precision": 1}}, "state": {"instance": "temperature", "value": 50}}], "properties": []}, ["number:device_range_brightness", "number:device_range_humidity", "number:device_range_open", "number:device_range_volume", "number:device_range_channel", "number:device_range_temperature"]],
  "generic_modes": [{"type": "devices.types.other", "capabilities": [{"type": "devices.capabilities.mode", "retrievable": true, "parameters": {"instance": "cleanup_mode", "modes": [{"value": "auto"}, {"value": "wet"}]}, "state": {"instance": "cleanup_mode", "value": "auto"}}, {"type": "devices.capabilities.mode", "retrievable": true, "parameters": {"instance": "coffee_mode", "modes": [{"value": "espresso"}, {"value": "latte"}]}, "state": {"instance": "coffee_mode", "value": "espresso"}}, {"type": "devices.capabilities.mode", "retrievable": true, "parameters": {"instance": "dishwashing", "modes": [{"value": "auto"}, {"value": "eco"}]}, "state": {"instance": "dishwashing", "value": "auto"}}, {"type": "devices.capabilities.mode", "retrievable": true, "parameters": {"instance": "fan_speed", "modes": [{"value": "low"}, {"value": "high"}]}, "state": {"instance": "fan_speed", "value": "low"}}, {"type": "devices.capabilities.mode", "retrievable": true, "parameters": {"instance": "heat", "modes": [{"value": "low"}, {"value": "high"}]}, "state": {"instance": "heat", "value": "low"}}, {"type": "devices.capabilities.mode", "retrievable": true, "parameters": {"instance": "input_source", "modes": [{"value": "hdmi1"}, {"value": "hdmi2"}]}, "state": {"instance": "input_source", "value": "hdmi1"}}, {"type": "devices.capabilities.mode", "retrievable": true, "parameters": {"instance": "program", "modes": [{"value": "auto"}, {"value": "eco"}]}, "state": {"instance": "program", "value": "auto"}}, {"type": "devices.capabilities.mode", "retrievable": true, "parameters": {"instance": "swing", "modes": [{"value": "auto"}, {"value": "vertical"}]}, "state": {"instance": "swing", "value": "auto"}}, {"type": "devices.capabilities.mode", "retrievable": true, "parameters": {"instance": "tea_mode", "modes": [{"value": "black_tea"}, {"value": "green_tea"}]}, "state": {"instance": "tea_mode", "value": "black_tea"}}, {"type": "devices.capabilities.mode", "retrievable": true, "parameters": {"instance": "thermostat", "modes": [{"value": "heat"}, {"value": "cool"}]}, "state": {"instance": "thermostat", "value": "heat"}}, {"type": "devices.capabilities.mode", "retrievable": true, "parameters": {"instance": "ventilation_mode", "modes": [{"value": "auto"}, {"value": "fresh"}]}, "state": {"instance": "ventilation_mode", "value": "auto"}}, {"type": "devices.capabilities.mode", "retrievable": true, "parameters": {"instance": "work_speed", "modes": [{"value": "low"}, {"value": "high"}]}, "state": {"instance": "work_speed", "value": "low"}}], "properties": []}, ["select:device_mode_cleanup_mode", "select:device_mode_coffee_mode", "select:device_mode_dishwashing", "select:device_mode_fan_speed", "select:device_mode_heat", "select:device_mode_input_source", "select:device_mode_program", "select:device_mode_swing", "select:device_mode_tea_mode", "select:device_mode_thermostat", "select:device_mode_ventilation_mode", "select:device_mode_work_speed"]],
  "generic_toggles": [{"type": "devices.types.other", "capabilities": [{"type": "devices.capabilities.toggle", "retrievable": true, "parameters": {"instance": "backlight"}, "state": {"instance": "backlight", "value": true}}, {"type": "devices.capabilities.toggle", "retrievable": true, "parameters": {"instance": "controls_locked"}, "state": {"instance": "controls_locked", "value": true}}, {"type": "devices.capabilities.toggle", "retrievable": true, "parameters": {"instance": "ionization"}, "state": {"instance": "ionization", "value": true}}, {"type": "devices.capabilities.toggle", "retrievable": true, "parameters": {"instance": "keep_warm"}, "state": {"instance": "keep_warm", "value": true}}, {"type": "devices.capabilities.toggle", "retrievable": true, "parameters": {"instance": "mute"}, "state": {"instance": "mute", "value": true}}, {"type": "devices.capabilities.toggle", "retrievable": true, "parameters": {"instance": "oscillation"}, "state": {"instance": "oscillation", "value": true}}, {"type": "devices.capabilities.toggle", "retrievable": true, "parameters": {"instance": "pause"}, "state": {"instance": "pause", "value": true}}], "properties": []}, ["switch:device_toggle_backlight", "switch:device_toggle_controls_locked", "switch:device_toggle_ionization", "switch:device_toggle_keep_warm", "switch:device_toggle_mute", "switch:device_toggle_oscillation", "switch:device_toggle_pause"]]
}
""")


class TestOther(DeviceTestCase):
    async def test_release_devices(self) -> None:
        await self.check_release_devices(RELEASE_DEVICES, EXPECTED_RELEASE)

    async def test_missing_states(self) -> None:
        await self.check_missing_states(RELEASE_DEVICES, EXPECTED_RELEASE)

    async def test_synthetic_devices(self) -> None:
        await self.check_synthetic_devices(SYNTHETIC_DEVICES)
