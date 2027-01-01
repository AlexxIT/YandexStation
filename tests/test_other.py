"""Entity layout and behavior tests for other devices."""

import json
from copy import deepcopy
from unittest.mock import AsyncMock

from homeassistant.components.valve import ValveEntityFeature

from tests.common import DeviceTestCase, create_entities

RELEASE_DEVICES = json.loads(r"""
{
  "other/multicooker": {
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
  "other/washing_machine": {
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
  },
  "other/multicooker_basic": {
    "type": "devices.types.cooking.multicooker", "state": "online",
    "capabilities": [
      {
        "type": "devices.capabilities.on_off", "retrievable": true, "reportable": true, "parameters": {"split": false},
        "state": {"instance": "on", "value": true}
      }
    ],
    "properties": [
      {
        "type": "devices.properties.float", "retrievable": true, "reportable": true,
        "parameters": {"instance": "temperature", "unit": "unit.temperature.celsius"},
        "state": {"instance": "temperature", "value": 22.5}
      }
    ]
  },
  "other/headphones_cherry": {
    "type": "devices.types.headphones.yandex.portable.cherry", "state": "online",
    "capabilities": [
      {
        "type": "devices.capabilities.on_off", "retrievable": true, "reportable": true, "parameters": {"split": false},
        "state": {"instance": "on", "value": true}
      },
      {
        "type": "devices.capabilities.range", "retrievable": true, "reportable": true,
        "parameters": {
          "instance": "volume", "random_access": true, "looped": false, "unit": "unit.percent",
          "range": {"min": 0, "max": 100, "precision": 1}
        },
        "state": {"instance": "volume", "value": 40}
      },
      {
        "type": "devices.capabilities.mode", "retrievable": true, "reportable": true,
        "parameters": {
          "instance": "noise_canceling",
          "modes": [
            {"value": "noise_cancelling_adaptive"}, {"value": "noise_cancelling_active"},
            {"value": "noise_cancelling_off"}, {"value": "noise_cancelling_transparent"}
          ]
        },
        "state": {"instance": "noise_canceling", "value": "noise_cancelling_adaptive"}
      },
      {
        "type": "devices.capabilities.equalizer", "retrievable": false, "reportable": true,
        "parameters": {"instance": "equalizer"}, "state": {"instance": "equalizer"}
      },
      {
        "type": "devices.capabilities.audio_player", "retrievable": false, "reportable": true,
        "parameters": {
          "instance": "audio_player", "generic_hls_playback_support": false, "auto_quality_enabled": false,
          "karaoke_support": false, "music_set_support": false
        },
        "state": {"instance": "audio_player", "state_type": "", "title": "", "subtitle": ""}
      }
    ],
    "properties": [], "quasar_info": {"device_id": "station", "platform": "cherry"}
  },
  "other/headphones_cherry_case": {
    "type": "devices.types.headphones.yandex.portable.cherry.case", "state": "online", "capabilities": [],
    "properties": [
      {
        "type": "devices.properties.float", "retrievable": false, "reportable": true,
        "parameters": {"instance": "battery_level", "unit": "unit.percent"},
        "state": {"instance": "battery_level", "value": 85}
      }
    ],
    "quasar_info": {"device_id": "station", "platform": "cherry"}
  },
  "other/headphones_cherry_left": {
    "type": "devices.types.headphones.yandex.portable.cherry.left", "state": "online", "capabilities": [],
    "properties": [
      {
        "type": "devices.properties.float", "retrievable": false, "reportable": true,
        "parameters": {"instance": "battery_level", "unit": "unit.percent"},
        "state": {"instance": "battery_level", "value": 85}
      }
    ],
    "quasar_info": {"device_id": "station", "platform": "cherry"}
  },
  "other/headphones_cherry_right": {
    "type": "devices.types.headphones.yandex.portable.cherry.right", "state": "online", "capabilities": [],
    "properties": [
      {
        "type": "devices.properties.float", "retrievable": false, "reportable": true,
        "parameters": {"instance": "battery_level", "unit": "unit.percent"},
        "state": {"instance": "battery_level", "value": 85}
      }
    ],
    "quasar_info": {"device_id": "station", "platform": "cherry"}
  },
  "other/hub": {"type": "devices.types.hub", "state": "online", "capabilities": [], "properties": []},
  "other/hub_saturn": {
    "type": "devices.types.hub.yandex.saturn", "state": "online",
    "capabilities": [
      {
        "type": "devices.capabilities.buzzer", "retrievable": false, "reportable": false,
        "parameters": {"instance": "buzzer_sound_play"}, "state": {"instance": "buzzer_sound_play"}
      },
      {
        "type": "devices.capabilities.zigbee_coordinator", "retrievable": true, "reportable": true,
        "parameters": {"instance": "zigbee_coordinator"}, "state": {"instance": "zigbee_coordinator"}
      }
    ],
    "properties": [], "quasar_info": {"device_id": "station", "platform": "saturn"}
  },
  "other/battery_only": {
    "type": "devices.types.other", "state": "online", "capabilities": [],
    "properties": [
      {
        "type": "devices.properties.float", "retrievable": false, "reportable": true,
        "parameters": {"instance": "battery_level", "unit": "unit.percent"},
        "state": {"instance": "battery_level", "value": 85}
      }
    ]
  },
  "other/stateless_action": {
    "type": "devices.types.other", "state": "online",
    "capabilities": [
      {
        "type": "devices.capabilities.on_off", "retrievable": false, "reportable": false, "parameters": {"split": false},
        "state": null
      }
    ],
    "properties": []
  },
  "other/discovery_only": {
    "type": "devices.types.other", "state": "online",
    "capabilities": [
      {"type": "devices.capabilities.ota", "retrievable": false, "reportable": true, "parameters": {}, "state": null},
      {
        "type": "devices.capabilities.door_lock_discovery", "retrievable": true, "reportable": true,
        "parameters": {"instance": "door_lock_discovery"}, "state": {"instance": "door_lock_discovery"}
      }
    ],
    "properties": []
  },
  "other/power": {
    "type": "devices.types.other", "state": "online",
    "capabilities": [
      {
        "type": "devices.capabilities.on_off", "retrievable": true, "reportable": true, "parameters": {"split": false},
        "state": {"instance": "on", "value": true}
      }
    ],
    "properties": []
  },
  "other/custom_button": {
    "type": "devices.types.other", "state": "online",
    "capabilities": [
      {
        "type": "devices.capabilities.custom.button", "retrievable": false, "reportable": false,
        "parameters": {"instance": "custom_1"}, "state": null
      }
    ],
    "properties": []
  },
  "other/pet_drinking_fountain": {
    "type": "devices.types.pet_drinking_fountain", "state": "online",
    "capabilities": [
      {
        "type": "devices.capabilities.on_off", "retrievable": true, "reportable": true, "parameters": {"split": false},
        "state": {"instance": "on", "value": true}
      }
    ],
    "properties": []
  },
  "other/ir_remote": {
    "type": "devices.types.remote.ir", "state": "online",
    "capabilities": [
      {"type": "devices.capabilities.ir", "retrievable": false, "reportable": false, "parameters": {}, "state": null},
      {"type": "devices.capabilities.ota", "retrievable": false, "reportable": true, "parameters": {}, "state": null},
      {
        "type": "devices.capabilities.zenoh_locality", "retrievable": false, "reportable": false, "parameters": {},
        "state": null
      }
    ],
    "properties": [
      {
        "type": "devices.properties.float", "retrievable": false, "reportable": true,
        "parameters": {
          "instance": "temperature", "unit": "unit.temperature.celsius",
          "range": {"min": -40, "max": 125, "precision": 0.01}
        },
        "state": null
      },
      {
        "type": "devices.properties.float", "retrievable": false, "reportable": true,
        "parameters": {"instance": "humidity", "unit": "unit.percent", "range": {"min": 0, "max": 100, "precision": 0.01}},
        "state": null
      }
    ]
  }
}
""")

EXPECTED_RELEASE = {
    "other/multicooker": [
        "number:device_range_temperature",
        "select:device_mode_program",
        "switch:device_on",
        "switch:device_toggle_controls_locked",
        "switch:device_toggle_keep_warm",
    ],
    "other/washing_machine": [
        "switch:device_on",
        "switch:device_toggle_pause",
    ],
    "other/multicooker_basic": [
        "sensor:device_float_temperature",
        "switch:device_on",
    ],
    "other/headphones_cherry": [
        "number:device_range_volume",
        "select:device_mode_noise_canceling",
    ],
    "other/headphones_cherry_case": [
        "sensor:device_float_battery_level",
    ],
    "other/headphones_cherry_left": [
        "sensor:device_float_battery_level",
    ],
    "other/headphones_cherry_right": [
        "sensor:device_float_battery_level",
    ],
    "other/hub": [],
    "other/hub_saturn": [],
    "other/battery_only": [
        "sensor:device_float_battery_level",
    ],
    "other/stateless_action": [
        "button:device_button",
    ],
    "other/discovery_only": [],
    "other/power": [
        "switch:device_on",
    ],
    "other/custom_button": [],
    "other/pet_drinking_fountain": ["switch:device_on"],
    "other/ir_remote": [
        "sensor:device_float_humidity",
        "sensor:device_float_temperature",
    ],
}

SYNTHETIC_DEVICES = json.loads(r"""
{
  "empty": [
    {
      "type": "devices.types.other",
      "capabilities": [],
      "properties": []
    },
    []
  ],
  "unknown_capabilities": [
    {
      "type": "devices.types.other",
      "capabilities": [
        {
          "type": "devices.capabilities.unknown",
          "retrievable": true,
          "parameters": {"instance": "unknown"},
          "state": {"instance": "unknown", "value": true}
        }
      ],
      "properties": [
        {
          "type": "devices.properties.float",
          "parameters": {"instance": "unknown", "unit": "unknown"},
          "state": {"instance": "unknown", "value": 42}
        }
      ]
    },
    []
  ],
  "valve_position": [
    {
      "type": "devices.types.openable.valve",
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
            "instance": "open",
            "random_access": true,
            "unit": "unit.percent",
            "range": {"min": 0, "max": 100, "precision": 1}
          },
          "state": {"instance": "open", "value": 50}
        },
        {
          "type": "devices.capabilities.toggle",
          "retrievable": true,
          "parameters": {"instance": "pause"},
          "state": {"instance": "pause", "value": false}
        }
      ],
      "properties": []
    },
    [
      "valve:device_valve"
    ]
  ],
  "valve_binary": [
    {
      "type": "devices.types.openable.valve",
      "capabilities": [
        {
          "type": "devices.capabilities.on_off",
          "retrievable": true,
          "parameters": {"instance": "on", "split": false},
          "state": {"instance": "on", "value": true}
        }
      ],
      "properties": []
    },
    [
      "valve:device_valve"
    ]
  ],
  "valve_relative": [
    {
      "type": "devices.types.openable.valve",
      "capabilities": [
        {
          "type": "devices.capabilities.range",
          "retrievable": true,
          "parameters": {
            "instance": "open",
            "random_access": false,
            "unit": "unit.percent",
            "range": {"min": 0, "max": 100, "precision": 1}
          },
          "state": {"instance": "open", "value": 50}
        }
      ],
      "properties": []
    },
    [
      "valve:device_valve"
    ]
  ],
  "lock": [
    {
      "type": "devices.types.openable",
      "capabilities": [
        {
          "type": "devices.capabilities.lock",
          "retrievable": true,
          "parameters": {"instance": "lock"},
          "state": {"instance": "lock", "value": true}
        }
      ],
      "properties": []
    },
    [
      "lock:device_lock"
    ]
  ],
  "invalid_range": [
    {
      "type": "devices.types.other",
      "capabilities": [
        {
          "type": "devices.capabilities.range",
          "retrievable": true,
          "parameters": {
            "instance": "volume",
            "random_access": true,
            "unit": "unit.percent",
            "range": {"min": 100, "max": 0, "precision": 1}
          },
          "state": {"instance": "volume", "value": 50}
        }
      ],
      "properties": []
    },
    []
  ],
  "generic_ranges": [
    {
      "type": "devices.types.other",
      "capabilities": [
        {
          "type": "devices.capabilities.range",
          "retrievable": true,
          "parameters": {
            "instance": "brightness",
            "random_access": true,
            "unit": "unit.percent",
            "range": {"min": 0, "max": 100, "precision": 1}
          },
          "state": {"instance": "brightness", "value": 50}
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
          "type": "devices.capabilities.range",
          "retrievable": true,
          "parameters": {
            "instance": "open",
            "random_access": true,
            "unit": "unit.percent",
            "range": {"min": 0, "max": 100, "precision": 1}
          },
          "state": {"instance": "open", "value": 50}
        },
        {
          "type": "devices.capabilities.range",
          "retrievable": true,
          "parameters": {
            "instance": "volume",
            "random_access": true,
            "unit": "unit.percent",
            "range": {"min": 0, "max": 100, "precision": 1}
          },
          "state": {"instance": "volume", "value": 50}
        },
        {
          "type": "devices.capabilities.range",
          "retrievable": true,
          "parameters": {
            "instance": "channel",
            "random_access": true,
            "unit": "unit.percent",
            "range": {"min": 0, "max": 100, "precision": 1}
          },
          "state": {"instance": "channel", "value": 50}
        },
        {
          "type": "devices.capabilities.range",
          "retrievable": true,
          "parameters": {
            "instance": "temperature",
            "random_access": true,
            "unit": "unit.percent",
            "range": {"min": 0, "max": 100, "precision": 1}
          },
          "state": {"instance": "temperature", "value": 50}
        }
      ],
      "properties": []
    },
    [
      "number:device_range_brightness",
      "number:device_range_humidity",
      "number:device_range_open",
      "number:device_range_volume",
      "number:device_range_channel",
      "number:device_range_temperature"
    ]
  ],
  "generic_modes": [
    {
      "type": "devices.types.other",
      "capabilities": [
        {
          "type": "devices.capabilities.mode",
          "retrievable": true,
          "parameters": {"instance": "cleanup_mode", "modes": [{"value": "auto"}, {"value": "wet"}]},
          "state": {"instance": "cleanup_mode", "value": "auto"}
        },
        {
          "type": "devices.capabilities.mode",
          "retrievable": true,
          "parameters": {"instance": "coffee_mode", "modes": [{"value": "espresso"}, {"value": "latte"}]},
          "state": {"instance": "coffee_mode", "value": "espresso"}
        },
        {
          "type": "devices.capabilities.mode",
          "retrievable": true,
          "parameters": {"instance": "dishwashing", "modes": [{"value": "auto"}, {"value": "eco"}]},
          "state": {"instance": "dishwashing", "value": "auto"}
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
          "parameters": {"instance": "heat", "modes": [{"value": "low"}, {"value": "high"}]},
          "state": {"instance": "heat", "value": "low"}
        },
        {
          "type": "devices.capabilities.mode",
          "retrievable": true,
          "parameters": {"instance": "input_source", "modes": [{"value": "hdmi1"}, {"value": "hdmi2"}]},
          "state": {"instance": "input_source", "value": "hdmi1"}
        },
        {
          "type": "devices.capabilities.mode",
          "retrievable": true,
          "parameters": {"instance": "program", "modes": [{"value": "auto"}, {"value": "eco"}]},
          "state": {"instance": "program", "value": "auto"}
        },
        {
          "type": "devices.capabilities.mode",
          "retrievable": true,
          "parameters": {"instance": "swing", "modes": [{"value": "auto"}, {"value": "vertical"}]},
          "state": {"instance": "swing", "value": "auto"}
        },
        {
          "type": "devices.capabilities.mode",
          "retrievable": true,
          "parameters": {"instance": "tea_mode", "modes": [{"value": "black_tea"}, {"value": "green_tea"}]},
          "state": {"instance": "tea_mode", "value": "black_tea"}
        },
        {
          "type": "devices.capabilities.mode",
          "retrievable": true,
          "parameters": {"instance": "thermostat", "modes": [{"value": "heat"}, {"value": "cool"}]},
          "state": {"instance": "thermostat", "value": "heat"}
        },
        {
          "type": "devices.capabilities.mode",
          "retrievable": true,
          "parameters": {"instance": "ventilation_mode", "modes": [{"value": "auto"}, {"value": "fresh"}]},
          "state": {"instance": "ventilation_mode", "value": "auto"}
        },
        {
          "type": "devices.capabilities.mode",
          "retrievable": true,
          "parameters": {"instance": "work_speed", "modes": [{"value": "low"}, {"value": "high"}]},
          "state": {"instance": "work_speed", "value": "low"}
        }
      ],
      "properties": []
    },
    [
      "select:device_mode_cleanup_mode",
      "select:device_mode_coffee_mode",
      "select:device_mode_dishwashing",
      "select:device_mode_fan_speed",
      "select:device_mode_heat",
      "select:device_mode_input_source",
      "select:device_mode_program",
      "select:device_mode_swing",
      "select:device_mode_tea_mode",
      "select:device_mode_thermostat",
      "select:device_mode_ventilation_mode",
      "select:device_mode_work_speed"
    ]
  ],
  "generic_toggles": [
    {
      "type": "devices.types.other",
      "capabilities": [
        {
          "type": "devices.capabilities.toggle",
          "retrievable": true,
          "parameters": {"instance": "backlight"},
          "state": {"instance": "backlight", "value": true}
        },
        {
          "type": "devices.capabilities.toggle",
          "retrievable": true,
          "parameters": {"instance": "controls_locked"},
          "state": {"instance": "controls_locked", "value": true}
        },
        {
          "type": "devices.capabilities.toggle",
          "retrievable": true,
          "parameters": {"instance": "ionization"},
          "state": {"instance": "ionization", "value": true}
        },
        {
          "type": "devices.capabilities.toggle",
          "retrievable": true,
          "parameters": {"instance": "keep_warm"},
          "state": {"instance": "keep_warm", "value": true}
        },
        {
          "type": "devices.capabilities.toggle",
          "retrievable": true,
          "parameters": {"instance": "mute"},
          "state": {"instance": "mute", "value": true}
        },
        {
          "type": "devices.capabilities.toggle",
          "retrievable": true,
          "parameters": {"instance": "oscillation"},
          "state": {"instance": "oscillation", "value": true}
        },
        {
          "type": "devices.capabilities.toggle",
          "retrievable": true,
          "parameters": {"instance": "pause"},
          "state": {"instance": "pause", "value": true}
        }
      ],
      "properties": []
    },
    [
      "switch:device_toggle_backlight",
      "switch:device_toggle_controls_locked",
      "switch:device_toggle_ionization",
      "switch:device_toggle_keep_warm",
      "switch:device_toggle_mute",
      "switch:device_toggle_oscillation",
      "switch:device_toggle_pause"
    ]
  ]
}
""")


class TestOther(DeviceTestCase):
    async def test_release_devices(self) -> None:
        await self.check_release_devices(RELEASE_DEVICES, EXPECTED_RELEASE)

    async def test_missing_states(self) -> None:
        await self.check_missing_states(RELEASE_DEVICES, EXPECTED_RELEASE)

    async def test_synthetic_devices(self) -> None:
        await self.check_synthetic_devices(SYNTHETIC_DEVICES)

    async def test_relative_valve(self) -> None:
        for quasar in (False, True):
            data = deepcopy(SYNTHETIC_DEVICES["valve_relative"][0])
            entities = await create_entities(data, quasar)
            self.assertEqual(set(entities), {"valve"})
            valve = entities["valve"][0]
            self.assertTrue(valve.assumed_state)
            self.assertEqual(valve.current_valve_position, 50)
            self.assertEqual(
                valve.supported_features,
                ValveEntityFeature.OPEN | ValveEntityFeature.CLOSE,
            )
            valve.async_send = AsyncMock()

            for method, value in (
                (valve.async_open_valve, 100),
                (valve.async_close_valve, -100),
            ):
                valve.async_send.reset_mock()
                await method()
                valve.async_send.assert_awaited_once_with(
                    [
                        {
                            "type": "devices.capabilities.range",
                            "state": {
                                "instance": "open",
                                "value": value,
                                "relative": True,
                            },
                        }
                    ]
                )

            data["capabilities"][0]["state"] = None
            entities = await create_entities(data, quasar)
            valve = entities["valve"][0]
            self.assertTrue(valve.assumed_state)
            self.assertIsNone(valve.state)
            self.assertIsNone(valve.current_valve_position)

    async def test_absolute_valve(self) -> None:
        entities = await create_entities(SYNTHETIC_DEVICES["valve_position"][0], True)
        valve = entities["valve"][0]
        self.assertFalse(valve.assumed_state)
        self.assertIn(ValveEntityFeature.SET_POSITION, valve.supported_features)
        valve.async_send = AsyncMock()
        await valve.async_set_valve_position(25)
        valve.async_send.assert_awaited_once_with(
            [
                {
                    "type": "devices.capabilities.range",
                    "state": {"instance": "open", "value": 25},
                }
            ]
        )
