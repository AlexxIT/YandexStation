"""Entity layout and behavior tests for fan devices."""

import json

from tests.common import DeviceTestCase

RELEASE_DEVICES = json.loads(r"""
{
  "climate/purifier_ballu": {
    "type": "devices.types.purifier",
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
        "state": {"instance": "temperature", "value": 10},
        "parameters": {
          "instance": "temperature",
          "name": "температура",
          "unit": "unit.temperature.celsius",
          "random_access": true,
          "looped": false,
          "range": {"min": 5, "max": 25, "precision": 1}
        }
      },
      {
        "retrievable": true,
        "type": "devices.capabilities.mode",
        "state": {"instance": "fan_speed", "value": "high"},
        "parameters": {
          "instance": "fan_speed",
          "name": "скорость вентиляции",
          "modes": [
            {"value": "auto", "name": "Авто"},
            {"value": "low", "name": "Низкая"},
            {"value": "medium", "name": "Средняя"},
            {"value": "high", "name": "Высокая"},
            {"value": "quiet", "name": "Тихий"},
            {"value": "turbo", "name": "Турбо"}
          ]
        }
      },
      {
        "retrievable": true,
        "type": "devices.capabilities.mode",
        "state": {"instance": "work_speed", "value": "auto"},
        "parameters": {
          "instance": "work_speed",
          "name": "скорость работы",
          "modes": [
            {"value": "auto", "name": "Авто"},
            {"value": "quiet", "name": "Тихий"},
            {"value": "turbo", "name": "Турбо"}
          ]
        }
      }
    ],
    "properties": [
      {
        "type": "devices.properties.float",
        "retrievable": true,
        "reportable": true,
        "parameters": {"instance": "temperature", "name": "температура", "unit": "unit.temperature.celsius"},
        "state": {"percent": null, "status": null, "value": 11},
        "state_changed_at": "2024-01-10T14:02:23Z",
        "last_updated": "2024-01-10T14:03:06Z"
      }
    ]
  },
  "climate/purifier_xiaomi": {
    "type": "devices.types.purifier",
    "state": "online",
    "capabilities": [
      {
        "retrievable": true,
        "type": "devices.capabilities.on_off",
        "state": {"instance": "on", "value": true},
        "parameters": {"split": false}
      }
    ],
    "properties": [
      {
        "type": "devices.properties.float",
        "retrievable": true,
        "reportable": true,
        "parameters": {"instance": "humidity", "name": "влажность", "unit": "unit.percent"},
        "state": {"percent": 28, "status": "warning", "value": 28},
        "state_changed_at": "2024-01-07T10:26:15Z",
        "last_updated": "2024-01-07T10:26:15Z"
      },
      {
        "type": "devices.properties.float",
        "retrievable": true,
        "reportable": true,
        "parameters": {"instance": "pm2.5_density", "name": "уровень частиц PM2.5", "unit": "unit.density.mcg_m3"},
        "state": {"percent": null, "status": null, "value": 2},
        "state_changed_at": "2024-01-07T06:08:34Z",
        "last_updated": "2024-01-07T09:53:08Z"
      },
      {
        "type": "devices.properties.float",
        "retrievable": true,
        "reportable": true,
        "parameters": {"instance": "temperature", "name": "температура", "unit": "unit.temperature.celsius"},
        "state": {"percent": null, "status": null, "value": 23.9},
        "state_changed_at": "2024-01-07T10:25:26Z",
        "last_updated": "2024-01-07T10:25:26Z"
      }
    ]
  },
  "fan/fan_device": {
    "type": "devices.types.ventilation.fan",
    "state": "online",
    "capabilities": [
      {
        "reportable": true,
        "retrievable": true,
        "type": "devices.capabilities.on_off",
        "state": {"instance": "on", "value": true},
        "parameters": {"split": false},
        "can_be_deferred": true
      },
      {
        "reportable": true,
        "retrievable": true,
        "type": "devices.capabilities.mode",
        "state": {"instance": "fan_speed", "value": "low"},
        "parameters": {
          "instance": "fan_speed",
          "name": "скорость вентиляции",
          "modes": [
            {"value": "low", "name": "Низкая"},
            {"value": "medium", "name": "Средняя"},
            {"value": "high", "name": "Высокая"},
            {"value": "turbo", "name": "Турбо"}
          ]
        }
      },
      {
        "reportable": true,
        "retrievable": true,
        "type": "devices.capabilities.toggle",
        "state": {"instance": "controls_locked", "value": false},
        "parameters": {"instance": "controls_locked", "name": "блокировка управления"}
      },
      {
        "reportable": true,
        "retrievable": true,
        "type": "devices.capabilities.toggle",
        "state": {"instance": "oscillation", "value": true},
        "parameters": {"instance": "oscillation", "name": "вращение"}
      }
    ],
    "properties": []
  },
  "fan/fan_off": {
    "type": "devices.types.ventilation.fan",
    "state": "online",
    "capabilities": [
      {
        "reportable": true,
        "retrievable": true,
        "type": "devices.capabilities.on_off",
        "state": {"instance": "on", "value": false},
        "parameters": {"split": false},
        "can_be_deferred": true
      },
      {
        "reportable": true,
        "retrievable": true,
        "type": "devices.capabilities.mode",
        "state": {"instance": "fan_speed", "value": "high"},
        "parameters": {
          "instance": "fan_speed",
          "name": "скорость вентиляции",
          "modes": [
            {"value": "low", "name": "Низкая"},
            {"value": "medium", "name": "Средняя"},
            {"value": "high", "name": "Высокая"},
            {"value": "turbo", "name": "Турбо"}
          ]
        }
      },
      {
        "reportable": true,
        "retrievable": true,
        "type": "devices.capabilities.toggle",
        "state": {"instance": "controls_locked", "value": false},
        "parameters": {"instance": "controls_locked", "name": "блокировка управления"}
      },
      {
        "reportable": true,
        "retrievable": true,
        "type": "devices.capabilities.toggle",
        "state": {"instance": "oscillation", "value": false},
        "parameters": {"instance": "oscillation", "name": "вращение"}
      }
    ],
    "properties": []
  }
}
""")

EXPECTED_RELEASE = {
    "climate/purifier_ballu": [
        "fan:device_fan",
        "number:device_range_temperature",
        "select:device_mode_work_speed",
        "sensor:device_float_temperature",
    ],
    "climate/purifier_xiaomi": [
        "fan:device_fan",
        "sensor:device_float_humidity",
        "sensor:device_float_pm2.5_density",
        "sensor:device_float_temperature",
    ],
    "fan/fan_device": [
        "fan:device_fan",
        "switch:device_toggle_controls_locked",
    ],
    "fan/fan_off": [
        "fan:device_fan",
        "switch:device_toggle_controls_locked",
    ],
}

SYNTHETIC_DEVICES = json.loads(r"""
{
  "fan_without_power": [{"type": "devices.types.ventilation.fan", "capabilities": [{"type": "devices.capabilities.mode", "retrievable": true, "parameters": {"instance": "fan_speed", "modes": [{"value": "low"}, {"value": "high"}]}, "state": {"instance": "fan_speed", "value": "low"}}, {"type": "devices.capabilities.toggle", "retrievable": true, "parameters": {"instance": "oscillation"}, "state": {"instance": "oscillation", "value": true}}], "properties": []}, ["select:device_mode_fan_speed", "switch:device_toggle_oscillation"]],
  "fan_two_modes": [{"type": "devices.types.ventilation.fan", "capabilities": [{"type": "devices.capabilities.on_off", "retrievable": true, "parameters": {"instance": "on", "split": false}, "state": {"instance": "on", "value": true}}, {"type": "devices.capabilities.mode", "retrievable": true, "parameters": {"instance": "fan_speed", "modes": [{"value": "low"}, {"value": "high"}]}, "state": {"instance": "fan_speed", "value": "low"}}, {"type": "devices.capabilities.mode", "retrievable": true, "parameters": {"instance": "work_speed", "modes": [{"value": "auto"}, {"value": "quiet"}]}, "state": {"instance": "work_speed", "value": "auto"}}, {"type": "devices.capabilities.toggle", "retrievable": true, "parameters": {"instance": "oscillation"}, "state": {"instance": "oscillation", "value": true}}], "properties": []}, ["fan:device_fan", "select:device_mode_work_speed"]]
}
""")

STATE_CHECKS = {
    "fan/fan_device": {"device_fan": {"is_on": True, "oscillating": True}},
    "fan/fan_off": {
        "device_fan": {"is_on": False, "percentage": 0, "oscillating": False}
    },
}


class TestFan(DeviceTestCase):
    async def test_release_devices(self) -> None:
        await self.check_release_devices(RELEASE_DEVICES, EXPECTED_RELEASE)

    async def test_missing_states(self) -> None:
        await self.check_missing_states(RELEASE_DEVICES, EXPECTED_RELEASE)

    async def test_synthetic_devices(self) -> None:
        await self.check_synthetic_devices(SYNTHETIC_DEVICES)

    async def test_release_states(self) -> None:
        await self.check_release_states(RELEASE_DEVICES, STATE_CHECKS)
