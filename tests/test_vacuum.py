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
  }
}
""")

EXPECTED_RELEASE = {
    "vacuum/roborock": [
        "sensor:device_float_battery_level",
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
