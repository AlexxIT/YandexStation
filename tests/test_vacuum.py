"""Entity layout and behavior tests for vacuum devices."""

import json

from tests.common import DeviceTestCase

RELEASE_DEVICES = json.loads(r"""
{
  "vacuum/roborock": {
    "type": "devices.types.vacuum_cleaner",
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
        "type": "devices.capabilities.mode",
        "state": {"instance": "work_speed", "value": "fast"},
        "parameters": {
          "instance": "work_speed",
          "name": "скорость работы",
          "modes": [
            {"value": "fast", "name": "Быстрый"},
            {"value": "normal", "name": "Нормальный"},
            {"value": "quiet", "name": "Тихий"},
            {"value": "turbo", "name": "Турбо"}
          ]
        }
      },
      {
        "retrievable": true,
        "type": "devices.capabilities.toggle",
        "state": {"instance": "pause", "value": false},
        "parameters": {"instance": "pause", "name": "пауза"}
      }
    ],
    "properties": [
      {
        "type": "devices.properties.float",
        "retrievable": true,
        "reportable": true,
        "parameters": {"instance": "battery_level", "name": "уровень заряда", "unit": "unit.percent"},
        "state": {"percent": 78, "status": "normal", "value": 78},
        "state_changed_at": "2023-12-12T00:43:08Z",
        "last_updated": "2023-12-12T00:52:55Z"
      }
    ]
  },
  "vacuum/cleanup_and_speed": {
    "type": "devices.types.vacuum_cleaner", "state": "online",
    "capabilities": [
      {
        "type": "devices.capabilities.on_off", "retrievable": true, "reportable": true, "parameters": {"split": false},
        "state": {"instance": "on", "value": true}
      },
      {
        "type": "devices.capabilities.mode", "retrievable": true, "reportable": true,
        "parameters": {"instance": "work_speed", "modes": [{"value": "medium"}, {"value": "max"}, {"value": "min"}]},
        "state": {"instance": "work_speed", "value": "medium"}
      },
      {
        "type": "devices.capabilities.mode", "retrievable": true, "reportable": true,
        "parameters": {
          "instance": "cleanup_mode",
          "modes": [{"value": "wet_cleaning"}, {"value": "mixed_cleaning"}, {"value": "dry_cleaning"}]
        },
        "state": {"instance": "cleanup_mode", "value": "wet_cleaning"}
      },
      {
        "type": "devices.capabilities.toggle", "retrievable": true, "reportable": true, "parameters": {"instance": "mute"},
        "state": {"instance": "mute", "value": false}
      },
      {
        "type": "devices.capabilities.toggle", "retrievable": true, "reportable": true,
        "parameters": {"instance": "pause"}, "state": {"instance": "pause", "value": false}
      }
    ],
    "properties": [
      {
        "type": "devices.properties.float", "retrievable": true, "reportable": true,
        "parameters": {"instance": "battery_level", "unit": "unit.percent"},
        "state": {"instance": "battery_level", "value": 85}
      }
    ]
  },
  "vacuum/cleanup_only": {
    "type": "devices.types.vacuum_cleaner", "state": "online",
    "capabilities": [
      {
        "type": "devices.capabilities.on_off", "retrievable": true, "reportable": false, "parameters": {"split": false},
        "state": {"instance": "on", "value": true}
      },
      {
        "type": "devices.capabilities.mode", "retrievable": true, "reportable": false,
        "parameters": {
          "instance": "cleanup_mode",
          "modes": [{"value": "medium"}, {"value": "max"}, {"value": "normal"}, {"value": "quiet"}, {"value": "turbo"}]
        },
        "state": {"instance": "cleanup_mode", "value": "medium"}
      },
      {
        "type": "devices.capabilities.toggle", "retrievable": true, "reportable": false,
        "parameters": {"instance": "pause"}, "state": {"instance": "pause", "value": false}
      }
    ],
    "properties": [
      {
        "type": "devices.properties.float", "retrievable": true, "reportable": false,
        "parameters": {"instance": "battery_level", "unit": "unit.percent"}, "state": null
      }
    ]
  },
  "vacuum/fan_speed": {
    "type": "devices.types.vacuum_cleaner", "state": "online",
    "capabilities": [
      {
        "type": "devices.capabilities.on_off", "retrievable": true, "reportable": false, "parameters": {"split": false},
        "state": {"instance": "on", "value": true}
      },
      {
        "type": "devices.capabilities.mode", "retrievable": true, "reportable": false,
        "parameters": {
          "instance": "fan_speed", "modes": [{"value": "low"}, {"value": "medium"}, {"value": "high"}, {"value": "turbo"}]
        },
        "state": {"instance": "fan_speed", "value": "low"}
      },
      {
        "type": "devices.capabilities.toggle", "retrievable": true, "reportable": false,
        "parameters": {"instance": "pause"}, "state": {"instance": "pause", "value": false}
      }
    ],
    "properties": [
      {
        "type": "devices.properties.float", "retrievable": true, "reportable": false,
        "parameters": {"instance": "battery_level", "unit": "unit.percent"},
        "state": {"instance": "battery_level", "value": 85}
      }
    ]
  },
  "vacuum/without_battery": {
    "type": "devices.types.vacuum_cleaner", "state": "online",
    "capabilities": [
      {
        "type": "devices.capabilities.on_off", "retrievable": true, "reportable": true, "parameters": {"split": false},
        "state": {"instance": "on", "value": true}
      },
      {
        "type": "devices.capabilities.mode", "retrievable": true, "reportable": true,
        "parameters": {
          "instance": "cleanup_mode",
          "modes": [
            {"value": "auto"}, {"value": "low"}, {"value": "medium"}, {"value": "normal"}, {"value": "quiet"},
            {"value": "turbo"}
          ]
        },
        "state": {"instance": "cleanup_mode", "value": "auto"}
      },
      {
        "type": "devices.capabilities.toggle", "retrievable": true, "reportable": true,
        "parameters": {"instance": "pause"}, "state": {"instance": "pause", "value": false}
      }
    ],
    "properties": []
  }
}
""")

EXPECTED_RELEASE = {
    "vacuum/roborock": [
        "sensor:device_float_battery_level",
        "vacuum:device_vacuum",
    ],
    "vacuum/cleanup_and_speed": [
        "select:device_mode_cleanup_mode",
        "sensor:device_float_battery_level",
        "switch:device_toggle_mute",
        "vacuum:device_vacuum",
    ],
    "vacuum/cleanup_only": [
        "select:device_mode_cleanup_mode",
        "sensor:device_float_battery_level",
        "vacuum:device_vacuum",
    ],
    "vacuum/fan_speed": [
        "select:device_mode_fan_speed",
        "sensor:device_float_battery_level",
        "vacuum:device_vacuum",
    ],
    "vacuum/without_battery": [
        "select:device_mode_cleanup_mode",
        "vacuum:device_vacuum",
    ],
}
STATE_CHECKS = {
    "vacuum/roborock": {
        "device_vacuum": {"activity": "cleaning", "fan_speed": "fast"},
        "device_float_battery_level": {"native_value": 78},
    },
}


class TestVacuum(DeviceTestCase):
    async def test_release_devices(self) -> None:
        await self.check_release_devices(RELEASE_DEVICES, EXPECTED_RELEASE)

    async def test_missing_states(self) -> None:
        await self.check_missing_states(RELEASE_DEVICES, EXPECTED_RELEASE)

    async def test_release_states(self) -> None:
        await self.check_release_states(RELEASE_DEVICES, STATE_CHECKS)
