"""Entity layout and behavior tests for humidifier devices."""

import json

from tests.common import DeviceTestCase

RELEASE_DEVICES = json.loads(r"""
{
  "humidifier/humidifier_deerma": {
    "type": "devices.types.humidifier",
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
        "state": {"instance": "fan_speed", "value": "high"},
        "parameters": {
          "instance": "fan_speed",
          "name": "скорость вентиляции",
          "modes": [
            {"value": "low", "name": "Низкая"},
            {"value": "medium", "name": "Средняя"},
            {"value": "high", "name": "Высокая"}
          ]
        }
      }
    ],
    "properties": [
      {
        "type": "devices.properties.float",
        "retrievable": true,
        "reportable": true,
        "parameters": {"instance": "humidity", "name": "влажность", "unit": "unit.percent"},
        "state": {"percent": 52, "status": "normal", "value": 52},
        "state_changed_at": "2024-01-07T08:04:20Z",
        "last_updated": "2024-01-07T08:05:35Z"
      },
      {
        "type": "devices.properties.float",
        "retrievable": true,
        "reportable": true,
        "parameters": {"instance": "temperature", "name": "температура", "unit": "unit.temperature.celsius"},
        "state": {"percent": null, "status": null, "value": 21},
        "state_changed_at": "2024-01-07T07:56:38Z",
        "last_updated": "2024-01-07T08:05:35Z"
      }
    ]
  },
  "humidifier/humidifier_polaris": {
    "type": "devices.types.humidifier",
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
        "state": {"instance": "humidity", "value": 40},
        "parameters": {
          "instance": "humidity",
          "name": "влажность",
          "unit": "unit.percent",
          "random_access": true,
          "looped": false,
          "range": {"min": 30, "max": 75, "precision": 5}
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
            {"value": "low", "name": "Низкая"},
            {"value": "medium", "name": "Средняя"},
            {"value": "high", "name": "Высокая"},
            {"value": "turbo", "name": "Турбо"}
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
        "state": {"instance": "controls_locked", "value": false},
        "parameters": {"instance": "controls_locked", "name": "блокировка управления"}
      },
      {
        "retrievable": true,
        "type": "devices.capabilities.toggle",
        "state": {"instance": "ionization", "value": false},
        "parameters": {"instance": "ionization", "name": "ионизация"}
      },
      {
        "retrievable": true,
        "type": "devices.capabilities.toggle",
        "state": {"instance": "backlight", "value": false},
        "parameters": {"instance": "backlight", "name": "подсветка"}
      }
    ],
    "properties": [
      {
        "type": "devices.properties.float",
        "retrievable": true,
        "reportable": true,
        "parameters": {"instance": "temperature", "name": "температура", "unit": "unit.temperature.celsius"},
        "state": {"percent": null, "status": null, "value": 0},
        "last_updated": "2024-01-11T13:58:58Z"
      },
      {
        "type": "devices.properties.float",
        "retrievable": true,
        "reportable": true,
        "parameters": {"instance": "humidity", "name": "влажность", "unit": "unit.percent"},
        "state": {"percent": 0, "status": "danger", "value": 0},
        "last_updated": "2024-01-11T13:58:58Z"
      }
    ]
  },
  "humidifier/humidifier_water_event": {
    "type": "devices.types.humidifier", "state": "online",
    "capabilities": [
      {
        "type": "devices.capabilities.on_off", "retrievable": true, "reportable": true, "parameters": {"split": false},
        "state": {"instance": "on", "value": true}
      },
      {
        "type": "devices.capabilities.range", "retrievable": true, "reportable": true,
        "parameters": {
          "instance": "humidity", "random_access": true, "looped": false, "unit": "unit.percent",
          "range": {"min": 40, "max": 90, "precision": 5}
        },
        "state": {"instance": "humidity", "value": 45}
      },
      {
        "type": "devices.capabilities.mode", "retrievable": true, "reportable": true,
        "parameters": {"instance": "program", "modes": [{"value": "auto"}, {"value": "intensive"}]},
        "state": {"instance": "program", "value": "auto"}
      },
      {
        "type": "devices.capabilities.mode", "retrievable": true, "reportable": true,
        "parameters": {
          "instance": "fan_speed", "modes": [{"value": "low"}, {"value": "medium"}, {"value": "high"}, {"value": "min"}]
        },
        "state": {"instance": "fan_speed", "value": "low"}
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
        "type": "devices.properties.event", "retrievable": true, "reportable": true,
        "parameters": {"instance": "water_level", "events": [{"value": "empty"}, {"value": "low"}, {"value": "normal"}]},
        "state": null
      },
      {
        "type": "devices.properties.float", "retrievable": true, "reportable": true,
        "parameters": {"instance": "temperature", "unit": "unit.temperature.celsius"}, "state": null
      },
      {
        "type": "devices.properties.float", "retrievable": true, "reportable": true,
        "parameters": {"instance": "humidity", "unit": "unit.percent"}, "state": null
      }
    ]
  },
  "humidifier/humidifier_water_level": {
    "type": "devices.types.humidifier", "state": "online",
    "capabilities": [
      {
        "type": "devices.capabilities.on_off", "retrievable": true, "reportable": true, "parameters": {"split": false},
        "state": {"instance": "on", "value": true}
      },
      {
        "type": "devices.capabilities.range", "retrievable": true, "reportable": true,
        "parameters": {
          "instance": "humidity", "random_access": true, "looped": false, "unit": "unit.percent",
          "range": {"min": 30, "max": 80, "precision": 1}
        },
        "state": {"instance": "humidity", "value": 45}
      },
      {
        "type": "devices.capabilities.mode", "retrievable": true, "reportable": true,
        "parameters": {
          "instance": "fan_speed", "modes": [{"value": "auto"}, {"value": "low"}, {"value": "medium"}, {"value": "high"}]
        },
        "state": {"instance": "fan_speed", "value": "auto"}
      },
      {
        "type": "devices.capabilities.toggle", "retrievable": true, "reportable": true,
        "parameters": {"instance": "controls_locked"}, "state": {"instance": "controls_locked", "value": false}
      },
      {
        "type": "devices.capabilities.toggle", "retrievable": true, "reportable": true,
        "parameters": {"instance": "backlight"}, "state": {"instance": "backlight", "value": false}
      }
    ],
    "properties": [
      {
        "type": "devices.properties.float", "retrievable": true, "reportable": true,
        "parameters": {"instance": "temperature", "unit": "unit.temperature.celsius"}, "state": null
      },
      {
        "type": "devices.properties.float", "retrievable": true, "reportable": true,
        "parameters": {"instance": "humidity", "unit": "unit.percent"}, "state": null
      },
      {
        "type": "devices.properties.float", "retrievable": true, "reportable": true,
        "parameters": {"instance": "water_level", "unit": "unit.percent"}, "state": null
      }
    ]
  }
}
""")

EXPECTED_RELEASE = {
    "humidifier/humidifier_deerma": [
        "humidifier:device_humidifier",
        "sensor:device_float_temperature",
    ],
    "humidifier/humidifier_polaris": [
        "humidifier:device_humidifier",
        "sensor:device_float_temperature",
        "switch:device_toggle_backlight",
        "switch:device_toggle_controls_locked",
        "switch:device_toggle_ionization",
        "switch:device_toggle_mute",
    ],
    "humidifier/humidifier_water_event": [
        "binary_sensor:device_event_water_level",
        "humidifier:device_humidifier",
        "select:device_mode_program",
        "sensor:device_float_temperature",
        "switch:device_toggle_backlight",
        "switch:device_toggle_ionization",
    ],
    "humidifier/humidifier_water_level": [
        "humidifier:device_humidifier",
        "sensor:device_float_temperature",
        "sensor:device_float_water_level",
        "switch:device_toggle_backlight",
        "switch:device_toggle_controls_locked",
    ],
}

SYNTHETIC_DEVICES = json.loads(r"""
{
  "humidifier_sensor_only": [
    {
      "type": "devices.types.humidifier",
      "capabilities": [],
      "properties": [
        {
          "type": "devices.properties.float",
          "parameters": {"instance": "humidity", "unit": "unit.percent"},
          "state": {"instance": "humidity", "value": 42}
        }
      ]
    },
    [
      "sensor:device_float_humidity"
    ]
  ],
  "humidifier_target_and_current": [
    {
      "type": "devices.types.humidifier",
      "capabilities": [
        {
          "type": "devices.capabilities.on_off",
          "retrievable": true,
          "parameters": {"instance": "on", "split": false},
          "state": {"instance": "on", "value": true}
        },
        {
          "type": "devices.capabilities.range",
          "retrievable": true,
          "parameters": {
            "instance": "humidity",
            "random_access": true,
            "unit": "unit.percent",
            "range": {"min": 0, "max": 100, "precision": 1}
          },
          "state": {"instance": "humidity", "value": 50}
        },
        {
          "type": "devices.capabilities.mode",
          "retrievable": true,
          "parameters": {"instance": "fan_speed", "modes": [{"value": "low"}, {"value": "high"}]},
          "state": {"instance": "fan_speed", "value": "low"}
        }
      ],
      "properties": [
        {
          "type": "devices.properties.float",
          "parameters": {"instance": "humidity", "unit": "unit.percent"},
          "state": {"instance": "humidity", "value": 42}
        }
      ]
    },
    [
      "humidifier:device_humidifier"
    ]
  ]
}
""")

STATE_CHECKS = {
    "humidifier/humidifier_polaris": {
        "device_humidifier": {
            "is_on": True,
            "current_humidity": 0,
            "target_humidity": 40,
            "mode": "auto",
        },
    },
}


class TestHumidifier(DeviceTestCase):
    async def test_release_devices(self) -> None:
        await self.check_release_devices(RELEASE_DEVICES, EXPECTED_RELEASE)

    async def test_missing_states(self) -> None:
        await self.check_missing_states(RELEASE_DEVICES, EXPECTED_RELEASE)

    async def test_synthetic_devices(self) -> None:
        await self.check_synthetic_devices(SYNTHETIC_DEVICES)

    async def test_release_states(self) -> None:
        await self.check_release_states(RELEASE_DEVICES, STATE_CHECKS)
