"""Entity layout and behavior tests for cover devices."""

import json

from tests.common import DeviceTestCase

RELEASE_DEVICES = json.loads(r"""
{
  "cover/curtain": {
    "type": "devices.types.openable.curtain",
    "state": "online",
    "capabilities": [
      {"retrievable": false, "type": "devices.capabilities.on_off", "state": null, "parameters": {"split": true}},
      {
        "retrievable": true,
        "type": "devices.capabilities.range",
        "state": {"instance": "open", "value": 100},
        "parameters": {
          "instance": "open",
          "name": "открытие",
          "unit": "unit.percent",
          "random_access": true,
          "looped": false,
          "range": {"min": 0, "max": 100, "precision": 1}
        }
      }
    ],
    "properties": [
      {
        "type": "devices.properties.float",
        "retrievable": true,
        "reportable": true,
        "parameters": {"instance": "battery_level", "name": "уровень заряда", "unit": "unit.percent"},
        "state": {"percent": 50, "status": "warning", "value": 50},
        "state_changed_at": "2024-01-05T14:19:29Z",
        "last_updated": "2024-01-07T09:53:08Z"
      }
    ]
  },
  "cover/curtain2": {
    "type": "devices.types.openable.curtain",
    "state": "online",
    "capabilities": [
      {
        "reportable": false,
        "retrievable": true,
        "type": "devices.capabilities.on_off",
        "state": {"instance": "on", "value": true},
        "parameters": {"split": false}
      },
      {
        "reportable": false,
        "retrievable": true,
        "type": "devices.capabilities.range",
        "state": {"instance": "open", "value": 100},
        "parameters": {
          "instance": "open",
          "name": "открытие",
          "unit": "unit.percent",
          "random_access": true,
          "looped": false,
          "range": {"min": 0, "max": 100, "precision": 1}
        }
      },
      {
        "reportable": false,
        "retrievable": false,
        "type": "devices.capabilities.toggle",
        "state": null,
        "parameters": {"instance": "pause", "name": "пауза"}
      }
    ],
    "properties": []
  },
  "cover/openable": {
    "type": "devices.types.openable", "state": "online",
    "capabilities": [
      {
        "type": "devices.capabilities.on_off", "retrievable": true, "reportable": false, "parameters": {"split": true},
        "state": {"instance": "on", "value": true}
      },
      {
        "type": "devices.capabilities.range", "retrievable": true, "reportable": false,
        "parameters": {
          "instance": "open", "random_access": true, "looped": false, "unit": "unit.percent",
          "range": {"min": 0, "max": 100, "precision": 1}
        },
        "state": {"instance": "open", "value": 50}
      },
      {
        "type": "devices.capabilities.toggle", "retrievable": false, "reportable": false,
        "parameters": {"instance": "pause"}, "state": null
      }
    ],
    "properties": []
  },
  "cover/curtain_speed": {
    "type": "devices.types.openable.curtain", "state": "online",
    "capabilities": [
      {
        "type": "devices.capabilities.on_off", "retrievable": true, "reportable": true, "parameters": {"split": true},
        "state": {"instance": "on", "value": true}
      },
      {
        "type": "devices.capabilities.range", "retrievable": true, "reportable": true,
        "parameters": {
          "instance": "open", "random_access": true, "looped": false, "unit": "unit.percent",
          "range": {"min": 0, "max": 100, "precision": 1}
        },
        "state": {"instance": "open", "value": 50}
      },
      {
        "type": "devices.capabilities.mode", "retrievable": true, "reportable": true,
        "parameters": {"instance": "work_speed", "modes": [{"value": "low"}, {"value": "medium"}, {"value": "high"}]},
        "state": {"instance": "work_speed", "value": "low"}
      },
      {
        "type": "devices.capabilities.toggle", "retrievable": true, "reportable": true,
        "parameters": {"instance": "reverse"}, "state": {"instance": "reverse", "value": false}
      },
      {
        "type": "devices.capabilities.toggle", "retrievable": false, "reportable": false,
        "parameters": {"instance": "pause"}, "state": null
      },
      {
        "type": "devices.capabilities.identify", "retrievable": false, "reportable": false,
        "parameters": {"instance": "identify", "time_range_sec": {"min": 0, "max": 65535, "precision": 0}}, "state": null
      },
      {
        "type": "devices.capabilities.auto_calibration", "retrievable": false, "reportable": true,
        "parameters": {"instance": "auto_calibration", "not_allowed_recalibration": true},
        "state": {"instance": "auto_calibration"}
      },
      {
        "type": "devices.capabilities.zigbee_node", "retrievable": false, "reportable": true, "parameters": {},
        "state": null
      },
      {
        "type": "devices.capabilities.borders", "retrievable": true, "reportable": true,
        "parameters": {"instance": "borders_limit"}, "state": {"instance": "borders_limit"}
      }
    ],
    "properties": [
      {
        "type": "devices.properties.float", "retrievable": false, "reportable": true,
        "parameters": {"instance": "signal_level", "unit": "unit.percent"},
        "state": {"instance": "signal_level", "value": 10}
      }
    ]
  }
}
""")

EXPECTED_RELEASE = {
    "cover/curtain": [
        "cover:device_cover",
        "sensor:device_float_battery_level",
    ],
    "cover/curtain2": [
        "cover:device_cover",
    ],
    "cover/openable": [
        "cover:device_cover",
    ],
    "cover/curtain_speed": [
        "button:device_identify",
        "cover:device_cover",
        "select:device_mode_work_speed",
        "sensor:device_float_signal_level",
        "switch:device_toggle_reverse",
    ],
}
STATE_CHECKS = {
    "cover/curtain": {
        "device_cover": {"current_cover_position": 100, "is_closed": False},
        "device_float_battery_level": {"native_value": 50},
    },
}


class TestCover(DeviceTestCase):
    async def test_release_devices(self) -> None:
        await self.check_release_devices(RELEASE_DEVICES, EXPECTED_RELEASE)

    async def test_missing_states(self) -> None:
        await self.check_missing_states(RELEASE_DEVICES, EXPECTED_RELEASE)

    async def test_release_states(self) -> None:
        await self.check_release_states(RELEASE_DEVICES, STATE_CHECKS)
