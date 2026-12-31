"""Entity layout tests for lock devices."""

import json

from tests.common import DeviceTestCase

# Export-derived fixtures: device metadata only, with synthetic states.
RELEASE_DEVICES = json.loads(r"""
{
  "lock/door_lock": {
    "type": "devices.types.openable.door_lock", "state": "online",
    "capabilities": [
      {
        "type": "devices.capabilities.range", "retrievable": true, "reportable": true,
        "parameters": {
          "instance": "door_lock_auto_relock", "random_access": true, "looped": false, "unit": "",
          "range": {"min": 0, "max": 10, "precision": 1}
        },
        "state": {"instance": "door_lock_auto_relock", "value": 1}
      },
      {
        "type": "devices.capabilities.range", "retrievable": true, "reportable": true,
        "parameters": {
          "instance": "door_lock_doorbell_ringtone", "random_access": true, "looped": false, "unit": "",
          "range": {"min": 0, "max": 2, "precision": 1}
        },
        "state": {"instance": "door_lock_doorbell_ringtone", "value": 1}
      },
      {
        "type": "devices.capabilities.mode", "retrievable": true, "reportable": true,
        "parameters": {
          "instance": "doorbell_volume",
          "modes": [{"value": "low"}, {"value": "medium"}, {"value": "high"}, {"value": "silent"}]
        },
        "state": {"instance": "doorbell_volume", "value": "low"}
      },
      {
        "type": "devices.capabilities.mode", "retrievable": true, "reportable": true,
        "parameters": {
          "instance": "error_volume",
          "modes": [{"value": "low"}, {"value": "medium"}, {"value": "high"}, {"value": "silent"}]
        },
        "state": {"instance": "error_volume", "value": "low"}
      },
      {
        "type": "devices.capabilities.mode", "retrievable": true, "reportable": true,
        "parameters": {
          "instance": "unlock_volume",
          "modes": [{"value": "low"}, {"value": "medium"}, {"value": "high"}, {"value": "silent"}]
        },
        "state": {"instance": "unlock_volume", "value": "low"}
      },
      {
        "type": "devices.capabilities.mode", "retrievable": true, "reportable": true,
        "parameters": {"instance": "close_direction", "modes": [{"value": "clockwise"}, {"value": "counterclockwise"}]},
        "state": {"instance": "close_direction", "value": "clockwise"}
      },
      {
        "type": "devices.capabilities.toggle", "retrievable": true, "reportable": true,
        "parameters": {"instance": "controls_locked"}, "state": {"instance": "controls_locked", "value": false}
      },
      {
        "type": "devices.capabilities.toggle", "retrievable": true, "reportable": true,
        "parameters": {"instance": "partial_lock_enabled"}, "state": {"instance": "partial_lock_enabled", "value": false}
      },
      {
        "type": "devices.capabilities.lock", "retrievable": true, "reportable": true, "parameters": {"instance": "lock"},
        "state": {"instance": "lock", "value": "open"}
      },
      {
        "type": "devices.capabilities.event_history", "retrievable": false, "reportable": false,
        "parameters": {"instance": "event_history"}, "state": null
      },
      {
        "type": "devices.capabilities.manual_calibration", "retrievable": false, "reportable": true,
        "parameters": {"instance": "manual_calibration"}, "state": {"instance": "manual_calibration"}
      },
      {
        "type": "devices.capabilities.door_lock_do_not_disturb", "retrievable": true, "reportable": true,
        "parameters": {"instance": "do_not_disturb"}, "state": {"instance": "do_not_disturb"}
      },
      {
        "type": "devices.capabilities.user_management", "retrievable": true, "reportable": true,
        "parameters": {"instance": "user_management"}, "state": {"instance": "user_management"}
      },
      {
        "type": "devices.capabilities.master_password", "retrievable": true, "reportable": true, "parameters": {},
        "state": {"instance": "master_password"}
      },
      {"type": "devices.capabilities.ota", "retrievable": false, "reportable": true, "parameters": {}, "state": null},
      {
        "type": "devices.capabilities.error_list", "retrievable": false, "reportable": true,
        "parameters": {"instance": "error_list"}, "state": {"instance": "error_list"}
      },
      {
        "type": "devices.capabilities.matter_locality", "retrievable": false, "reportable": false, "parameters": {},
        "state": null
      }
    ],
    "properties": [
      {
        "type": "devices.properties.event", "retrievable": false, "reportable": true,
        "parameters": {"instance": "door", "events": [{"value": "door_rang"}]}, "state": null
      },
      {
        "type": "devices.properties.float", "retrievable": false, "reportable": true,
        "parameters": {"instance": "battery_level", "unit": "unit.percent"},
        "state": {"instance": "battery_level", "value": 85}
      }
    ]
  }
}
""")

EXPECTED_RELEASE = {
    "lock/door_lock": [
        "event:device_event_door",
        "lock:device_lock",
        "number:device_range_door_lock_auto_relock",
        "number:device_range_door_lock_doorbell_ringtone",
        "select:device_mode_close_direction",
        "select:device_mode_doorbell_volume",
        "select:device_mode_error_volume",
        "select:device_mode_unlock_volume",
        "sensor:device_float_battery_level",
        "switch:device_toggle_controls_locked",
        "switch:device_toggle_partial_lock_enabled",
    ],
}


class TestLock(DeviceTestCase):
    async def test_release_devices(self) -> None:
        await self.check_release_devices(RELEASE_DEVICES, EXPECTED_RELEASE)

    async def test_missing_states(self) -> None:
        await self.check_missing_states(RELEASE_DEVICES, EXPECTED_RELEASE)
