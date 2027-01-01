"""Entity layout and behavior tests for fan devices."""

import json
from copy import deepcopy

from tests.common import DeviceTestCase, create_entities

RELEASE_DEVICES = json.loads(r"""
{
  "fan/purifier_ballu": {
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
  "fan/purifier_xiaomi": {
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
  "fan/purifier_programs": {
    "type": "devices.types.purifier", "state": "online",
    "capabilities": [
      {
        "type": "devices.capabilities.on_off", "retrievable": true, "reportable": true, "parameters": {"split": false},
        "state": {"instance": "on", "value": true}
      },
      {
        "type": "devices.capabilities.mode", "retrievable": true, "reportable": true,
        "parameters": {"instance": "fan_speed", "modes": [{"value": "low"}, {"value": "medium"}, {"value": "high"}]},
        "state": {"instance": "fan_speed", "value": "low"}
      },
      {
        "type": "devices.capabilities.mode", "retrievable": true, "reportable": true,
        "parameters": {"instance": "work_speed", "modes": [{"value": "auto"}, {"value": "intensive"}]},
        "state": {"instance": "work_speed", "value": "auto"}
      },
      {
        "type": "devices.capabilities.toggle", "retrievable": true, "reportable": true,
        "parameters": {"instance": "ionization"}, "state": {"instance": "ionization", "value": false}
      },
      {
        "type": "devices.capabilities.toggle", "retrievable": true, "reportable": true,
        "parameters": {"instance": "backlight"}, "state": {"instance": "backlight", "value": false}
      }
    ],
    "properties": [
      {
        "type": "devices.properties.float", "retrievable": true, "reportable": true,
        "parameters": {"instance": "pm2.5_density", "unit": "unit.density.mcg_m3"},
        "state": {"instance": "pm2.5_density", "value": 10}
      }
    ]
  },
  "fan/purifier_locked": {
    "type": "devices.types.purifier", "state": "online",
    "capabilities": [
      {
        "type": "devices.capabilities.on_off", "retrievable": true, "reportable": true, "parameters": {"split": false},
        "state": {"instance": "on", "value": true}
      },
      {
        "type": "devices.capabilities.mode", "retrievable": true, "reportable": true,
        "parameters": {
          "instance": "fan_speed",
          "modes": [{"value": "auto"}, {"value": "medium"}, {"value": "high"}, {"value": "quiet"}]
        },
        "state": {"instance": "fan_speed", "value": "auto"}
      },
      {
        "type": "devices.capabilities.toggle", "retrievable": true, "reportable": true,
        "parameters": {"instance": "controls_locked"}, "state": {"instance": "controls_locked", "value": false}
      },
      {
        "type": "devices.capabilities.toggle", "retrievable": true, "reportable": true,
        "parameters": {"instance": "ionization"}, "state": {"instance": "ionization", "value": false}
      },
      {
        "type": "devices.capabilities.toggle", "retrievable": true, "reportable": true,
        "parameters": {"instance": "backlight"}, "state": {"instance": "backlight", "value": false}
      }
    ],
    "properties": [
      {
        "type": "devices.properties.float", "retrievable": true, "reportable": true,
        "parameters": {"instance": "pm2.5_density", "unit": "unit.density.mcg_m3"},
        "state": {"instance": "pm2.5_density", "value": 10}
      }
    ]
  },
  "fan/ventilation_power": {
    "type": "devices.types.ventilation", "state": "online",
    "capabilities": [
      {
        "type": "devices.capabilities.on_off", "retrievable": true, "reportable": true, "parameters": {"split": false},
        "state": {"instance": "on", "value": true}
      }
    ],
    "properties": [
      {
        "type": "devices.properties.float", "retrievable": true, "reportable": true,
        "parameters": {"instance": "power", "unit": "unit.watt"}, "state": {"instance": "power", "value": 12.5}
      }
    ]
  },
  "fan/fan_program": {
    "type": "devices.types.ventilation.fan", "state": "online",
    "capabilities": [
      {
        "type": "devices.capabilities.on_off", "retrievable": true, "reportable": true, "parameters": {"split": false},
        "state": {"instance": "on", "value": true}
      },
      {
        "type": "devices.capabilities.mode", "retrievable": true, "reportable": true,
        "parameters": {
          "instance": "program", "modes": [{"value": "one"}, {"value": "two"}, {"value": "three"}, {"value": "four"}]
        },
        "state": {"instance": "program", "value": "one"}
      },
      {
        "type": "devices.capabilities.mode", "retrievable": true, "reportable": true,
        "parameters": {
          "instance": "fan_speed",
          "modes": [
            {"value": "low"}, {"value": "medium"}, {"value": "high"}, {"value": "normal"}, {"value": "quiet"},
            {"value": "turbo"}, {"value": "eco"}
          ]
        },
        "state": {"instance": "fan_speed", "value": "low"}
      }
    ],
    "properties": []
  },
  "fan/fan_basic": {
    "type": "devices.types.ventilation.fan", "state": "online",
    "capabilities": [
      {
        "type": "devices.capabilities.on_off", "retrievable": true, "reportable": true, "parameters": {"split": false},
        "state": {"instance": "on", "value": true}
      }
    ],
    "properties": []
  }
}
""")

EXPECTED_RELEASE = {
    "fan/purifier_ballu": [
        "fan:device_fan",
        "number:device_range_temperature",
        "select:device_mode_work_speed",
        "sensor:device_float_temperature",
    ],
    "fan/purifier_xiaomi": [
        "fan:device_fan",
        "sensor:device_float_humidity",
        "sensor:device_float_pm2.5_density",
        "sensor:device_float_temperature",
    ],
    "fan/fan_device": [
        "fan:device_fan",
        "switch:device_toggle_controls_locked",
    ],
    "fan/purifier_programs": [
        "fan:device_fan",
        "select:device_mode_work_speed",
        "sensor:device_float_pm2.5_density",
        "switch:device_toggle_backlight",
        "switch:device_toggle_ionization",
    ],
    "fan/purifier_locked": [
        "fan:device_fan",
        "sensor:device_float_pm2.5_density",
        "switch:device_toggle_backlight",
        "switch:device_toggle_controls_locked",
        "switch:device_toggle_ionization",
    ],
    "fan/ventilation_power": [
        "fan:device_fan",
        "sensor:device_float_power",
    ],
    "fan/fan_program": [
        "fan:device_fan",
        "select:device_mode_program",
    ],
    "fan/fan_basic": [
        "fan:device_fan",
    ],
}

SYNTHETIC_DEVICES = json.loads(r"""
{
  "fan_without_power": [
    {
      "type": "devices.types.ventilation.fan",
      "capabilities": [
        {
          "type": "devices.capabilities.mode",
          "retrievable": true,
          "parameters": {"instance": "fan_speed", "modes": [{"value": "low"}, {"value": "high"}]},
          "state": {"instance": "fan_speed", "value": "low"}
        },
        {
          "type": "devices.capabilities.toggle",
          "retrievable": true,
          "parameters": {"instance": "oscillation"},
          "state": {"instance": "oscillation", "value": true}
        }
      ],
      "properties": []
    },
    [
      "select:device_mode_fan_speed",
      "switch:device_toggle_oscillation"
    ]
  ],
  "fan_two_modes": [
    {
      "type": "devices.types.ventilation.fan",
      "capabilities": [
        {
          "type": "devices.capabilities.on_off",
          "retrievable": true,
          "parameters": {"instance": "on", "split": false},
          "state": {"instance": "on", "value": true}
        },
        {
          "type": "devices.capabilities.mode",
          "retrievable": true,
          "parameters": {"instance": "fan_speed", "modes": [{"value": "low"}, {"value": "high"}]},
          "state": {"instance": "fan_speed", "value": "low"}
        },
        {
          "type": "devices.capabilities.mode",
          "retrievable": true,
          "parameters": {"instance": "work_speed", "modes": [{"value": "auto"}, {"value": "quiet"}]},
          "state": {"instance": "work_speed", "value": "auto"}
        },
        {
          "type": "devices.capabilities.toggle",
          "retrievable": true,
          "parameters": {"instance": "oscillation"},
          "state": {"instance": "oscillation", "value": true}
        }
      ],
      "properties": []
    },
    [
      "fan:device_fan",
      "select:device_mode_work_speed"
    ]
  ]
}
""")

STATE_CHECKS = {
    "fan/fan_device": {"device_fan": {"is_on": True, "oscillating": True}},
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

    async def test_fan_off(self) -> None:
        data = deepcopy(RELEASE_DEVICES["fan/fan_device"])
        for capability in data["capabilities"]:
            state = capability["state"]
            if state["instance"] in ("on", "oscillation"):
                state["value"] = False
            elif state["instance"] == "fan_speed":
                state["value"] = "high"

        entities = await create_entities(data, True)
        fan = entities["fan"][0]
        self.assertFalse(fan.is_on)
        self.assertEqual(fan.percentage, 0)
        self.assertFalse(fan.oscillating)
