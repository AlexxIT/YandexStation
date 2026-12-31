"""Entity layout and behavior tests for cover devices."""

import json

from tests.common import DeviceTestCase

RELEASE_DEVICES = json.loads(r"""
{
  "curtain/curtain": {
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
  "curtain/curtain2": {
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
  }
}
""")

EXPECTED_RELEASE = {
    "curtain/curtain": [
        "cover:device_cover",
        "sensor:device_float_battery_level",
    ],
    "curtain/curtain2": [
        "cover:device_cover",
    ],
}
STATE_CHECKS = {
    "curtain/curtain": {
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
