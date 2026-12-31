"""Entity layout and behavior tests for water_heater devices."""

import json

from tests.common import DeviceTestCase

RELEASE_DEVICES = json.loads(r"""
{
  "water_heater/polaris": {
    "type": "devices.types.cooking.kettle",
    "state": "online",
    "capabilities": [
      {
        "retrievable": true,
        "type": "devices.capabilities.on_off",
        "state": {"instance": "on", "value": true},
        "parameters": {"split": false}
      },
      {
        "retrievable": true,
        "type": "devices.capabilities.range",
        "state": {"instance": "temperature", "value": 65},
        "parameters": {
          "instance": "temperature",
          "name": "температура",
          "unit": "unit.temperature.celsius",
          "random_access": true,
          "looped": false,
          "range": {"min": 30, "max": 100, "precision": 5}
        }
      },
      {
        "retrievable": false,
        "type": "devices.capabilities.mode",
        "state": {"instance": "tea_mode", "value": "black_tea"},
        "parameters": {
          "instance": "tea_mode",
          "name": "чай",
          "modes": [
            {"value": "white_tea", "name": "Белый чай"},
            {"value": "green_tea", "name": "Зеленый чай"},
            {"value": "red_tea", "name": "Красный чай"},
            {"value": "herbal_tea", "name": "Травяной чай"},
            {"value": "flower_tea", "name": "Цветочный чай"},
            {"value": "puerh_tea", "name": "Чай пуэр"},
            {"value": "oolong_tea", "name": "Чай улун"},
            {"value": "black_tea", "name": "Черный чай"}
          ]
        }
      },
      {
        "retrievable": true,
        "type": "devices.capabilities.toggle",
        "state": {"instance": "mute", "value": false},
        "parameters": {"instance": "mute", "name": "без звука"}
      },
      {
        "retrievable": true,
        "type": "devices.capabilities.toggle",
        "state": {"instance": "keep_warm", "value": false},
        "parameters": {"instance": "keep_warm", "name": "поддержание тепла"}
      },
      {
        "retrievable": true,
        "type": "devices.capabilities.toggle",
        "state": {"instance": "backlight", "value": true},
        "parameters": {"instance": "backlight", "name": "подсветка"}
      }
    ],
    "properties": [
      {
        "type": "devices.properties.float",
        "retrievable": true,
        "reportable": true,
        "parameters": {"instance": "temperature", "name": "температура", "unit": "unit.temperature.celsius"},
        "state": {"percent": null, "status": null, "value": 87},
        "state_changed_at": "2024-01-07T06:26:16Z",
        "last_updated": "2024-01-07T06:26:16Z"
      }
    ]
  },
  "water_heater/tuya": {
    "type": "devices.types.cooking.kettle",
    "state": "online",
    "capabilities": [
      {
        "reportable": true,
        "retrievable": true,
        "type": "devices.capabilities.on_off",
        "state": {"instance": "on", "value": false},
        "parameters": {"split": false}
      }
    ],
    "properties": []
  }
}
""")

EXPECTED_RELEASE = {
    "water_heater/polaris": [
        "switch:device_toggle_backlight",
        "switch:device_toggle_keep_warm",
        "switch:device_toggle_mute",
        "water_heater:device_water_heater",
    ],
    "water_heater/tuya": [
        "water_heater:device_water_heater",
    ],
}

SYNTHETIC_DEVICES = json.loads(r"""
{
  "cooking_kettle_sensor_only": [{"type": "devices.types.cooking.kettle", "capabilities": [], "properties": [{"type": "devices.properties.float", "parameters": {"instance": "temperature", "unit": "unit.temperature.celsius"}, "state": {"instance": "temperature", "value": 42}}]}, ["sensor:device_float_temperature"]],
  "kettle_mode_only": [{"type": "devices.types.cooking.kettle", "capabilities": [{"type": "devices.capabilities.mode", "retrievable": true, "parameters": {"instance": "tea_mode", "modes": [{"value": "black_tea"}, {"value": "green_tea"}]}, "state": {"instance": "tea_mode", "value": "black_tea"}}], "properties": []}, ["water_heater:device_water_heater"]]
}
""")

STATE_CHECKS = {
    "water_heater/polaris": {
        "device_water_heater": {
            "current_operation": "black_tea",
            "native_current_temperature": 87,
            "native_target_temperature": 65,
        },
    },
}


class TestWaterHeater(DeviceTestCase):
    async def test_release_devices(self) -> None:
        await self.check_release_devices(RELEASE_DEVICES, EXPECTED_RELEASE)

    async def test_missing_states(self) -> None:
        await self.check_missing_states(RELEASE_DEVICES, EXPECTED_RELEASE)

    async def test_synthetic_devices(self) -> None:
        await self.check_synthetic_devices(SYNTHETIC_DEVICES)

    async def test_release_states(self) -> None:
        await self.check_release_states(RELEASE_DEVICES, STATE_CHECKS)
