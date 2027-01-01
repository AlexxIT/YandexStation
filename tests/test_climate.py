"""Entity layout and behavior tests for climate devices."""

import json
from unittest.mock import AsyncMock

from tests.common import DeviceTestCase, create_entities

RELEASE_DEVICES = json.loads(r"""
{
  "climate/thermostat_remote_rf": {
    "type": "devices.types.thermostat.ac",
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
        "state": {"instance": "temperature", "value": 17},
        "parameters": {
          "instance": "temperature",
          "name": "температура",
          "unit": "unit.temperature.celsius",
          "random_access": true,
          "looped": false,
          "range": {"min": 17, "max": 30, "precision": 1}
        }
      },
      {
        "retrievable": true,
        "type": "devices.capabilities.mode",
        "state": {"instance": "fan_speed", "value": "auto"},
        "parameters": {
          "instance": "fan_speed",
          "name": "скорость вентиляции",
          "modes": [
            {"value": "auto", "name": "Авто"},
            {"value": "low", "name": "Низкая"},
            {"value": "medium", "name": "Средняя"},
            {"value": "high", "name": "Высокая"}
          ]
        }
      },
      {
        "retrievable": true,
        "type": "devices.capabilities.mode",
        "state": {"instance": "thermostat", "value": "cool"},
        "parameters": {
          "instance": "thermostat",
          "name": "термостат",
          "modes": [
            {"value": "cool", "name": "Охлаждение"},
            {"value": "fan_only", "name": "Вентиляция"},
            {"value": "dry", "name": "Осушение"},
            {"value": "auto", "name": "Авто"}
          ]
        }
      }
    ],
    "properties": []
  },
  "climate/thermostat_haier": {
    "type": "devices.types.thermostat.ac",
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
        "state": {"instance": "temperature", "value": 24},
        "parameters": {
          "instance": "temperature",
          "name": "температура",
          "unit": "unit.temperature.celsius",
          "random_access": true,
          "looped": false,
          "range": {"min": 16, "max": 30, "precision": 1}
        }
      },
      {
        "retrievable": true,
        "type": "devices.capabilities.mode",
        "state": {"instance": "program", "value": "cool"},
        "parameters": {
          "instance": "program",
          "name": "программа",
          "modes": [
            {"value": "cool", "name": "Охлаждение"},
            {"value": "heat", "name": "Нагрев"},
            {"value": "fan_only", "name": "Вентиляция"},
            {"value": "dry", "name": "Осушение"},
            {"value": "auto", "name": "Авто"}
          ]
        }
      },
      {
        "retrievable": true,
        "type": "devices.capabilities.mode",
        "state": {"instance": "fan_speed", "value": "min"},
        "parameters": {
          "instance": "fan_speed",
          "name": "скорость вентиляции",
          "modes": [
            {"value": "auto", "name": "Авто"},
            {"value": "max", "name": "Максимальный"},
            {"value": "min", "name": "Минимальный"},
            {"value": "normal", "name": "Нормальный"}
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
      }
    ],
    "properties": [
      {
        "type": "devices.properties.float",
        "retrievable": true,
        "reportable": false,
        "parameters": {"instance": "temperature", "name": "температура", "unit": "unit.temperature.celsius"},
        "state": {"percent": null, "status": null, "value": 23},
        "state_changed_at": "2023-04-19T19:48:49Z",
        "last_updated": "2023-04-19T19:53:44Z"
      }
    ]
  },
  "climate/thermostat_tion": {
    "type": "devices.types.thermostat",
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
        "state": {"instance": "temperature", "value": 25},
        "parameters": {
          "instance": "temperature",
          "name": "температура",
          "unit": "unit.temperature.celsius",
          "random_access": true,
          "looped": false,
          "range": {"min": 0, "max": 25, "precision": 1}
        }
      },
      {
        "retrievable": true,
        "type": "devices.capabilities.mode",
        "state": {"instance": "fan_speed", "value": "low"},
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
    "properties": []
  },
  "climate/thermostat_ecto": {
    "type": "devices.types.thermostat",
    "state": "online",
    "capabilities": [
      {
        "retrievable": true,
        "type": "devices.capabilities.range",
        "state": {"instance": "temperature", "value": 17},
        "parameters": {
          "instance": "temperature",
          "name": "температура",
          "unit": "unit.temperature.celsius",
          "random_access": true,
          "looped": false,
          "range": {"min": 0, "max": 99, "precision": 1}
        }
      },
      {
        "retrievable": true,
        "type": "devices.capabilities.mode",
        "state": {"instance": "program", "value": "eco"},
        "parameters": {
          "instance": "program",
          "name": "программа",
          "modes": [
            {"value": "auto", "name": "Авто"},
            {"value": "max", "name": "Максимальный"},
            {"value": "normal", "name": "Нормальный"},
            {"value": "eco", "name": "Эко"}
          ]
        }
      }
    ],
    "properties": []
  },
  "climate/thermostat_aqara": {
    "type": "devices.types.thermostat",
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
        "state": {"instance": "temperature", "value": 25},
        "parameters": {
          "instance": "temperature",
          "name": "температура",
          "unit": "unit.temperature.celsius",
          "random_access": true,
          "looped": false,
          "range": {"min": 5, "max": 30, "precision": 0.5}
        }
      }
    ],
    "properties": [
      {
        "type": "devices.properties.float",
        "retrievable": false,
        "reportable": true,
        "parameters": {"instance": "temperature", "name": "температура", "unit": "unit.temperature.celsius"},
        "state": {"percent": null, "status": null, "value": 20.7},
        "state_changed_at": "2024-01-11T16:36:08Z",
        "last_updated": "2024-01-11T16:36:08Z"
      },
      {
        "type": "devices.properties.float",
        "retrievable": false,
        "reportable": true,
        "parameters": {"instance": "battery_level", "name": "уровень заряда", "unit": "unit.percent"},
        "state": {"percent": 100, "status": "normal", "value": 100},
        "state_changed_at": "2024-01-11T15:50:12Z",
        "last_updated": "2024-01-11T15:51:01Z"
      }
    ]
  },
  "climate/thermostat_viaomi": {
    "type": "devices.types.thermostat",
    "state": "online",
    "capabilities": [
      {
        "reportable": true,
        "retrievable": true,
        "type": "devices.capabilities.on_off",
        "state": {"instance": "on", "value": true},
        "parameters": {"split": false}
      },
      {
        "reportable": true,
        "retrievable": true,
        "type": "devices.capabilities.range",
        "state": {"instance": "temperature", "value": 35},
        "parameters": {
          "instance": "temperature",
          "name": "температура",
          "unit": "unit.temperature.celsius",
          "random_access": true,
          "looped": false,
          "range": {"min": 5, "max": 35, "precision": 1}
        }
      },
      {
        "reportable": true,
        "retrievable": true,
        "type": "devices.capabilities.mode",
        "state": {"instance": "heat", "value": "min"},
        "parameters": {
          "instance": "heat",
          "name": "нагрев",
          "modes": [{"value": "min", "name": "Минимальный"}, {"value": "turbo", "name": "Турбо"}]
        }
      }
    ],
    "properties": [
      {
        "type": "devices.properties.float",
        "retrievable": true,
        "reportable": true,
        "parameters": {"instance": "temperature", "name": "температура", "unit": "unit.temperature.celsius"},
        "state": {"percent": null, "status": null, "value": 20},
        "state_changed_at": "2024-01-12T16:11:37Z",
        "last_updated": "2024-01-12T16:29:28Z"
      }
    ]
  },
  "climate/rusclimate": {
    "type": "devices.types.thermostat.ac",
    "state": "online",
    "capabilities": [
      {
        "reportable": false,
        "retrievable": true,
        "type": "devices.capabilities.on_off",
        "state": {"instance": "on", "value": true},
        "parameters": {"split": false},
        "can_be_deferred": true
      },
      {
        "reportable": false,
        "retrievable": true,
        "type": "devices.capabilities.range",
        "state": {"instance": "temperature", "value": 25},
        "parameters": {
          "instance": "temperature",
          "name": "температура",
          "unit": "unit.temperature.celsius",
          "random_access": true,
          "looped": false,
          "range": {"min": 16, "max": 32, "precision": 1}
        }
      },
      {
        "reportable": false,
        "retrievable": true,
        "type": "devices.capabilities.mode",
        "state": {"instance": "swing", "value": "stationary"},
        "parameters": {
          "instance": "swing",
          "name": "направление воздуха",
          "modes": [
            {"value": "auto", "name": "Авто"},
            {"value": "vertical", "name": "Вертикальный"},
            {"value": "horizontal", "name": "Горизонтальный"},
            {"value": "stationary", "name": "Статичный"}
          ]
        }
      },
      {
        "reportable": false,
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
        "reportable": false,
        "retrievable": true,
        "type": "devices.capabilities.mode",
        "state": {"instance": "thermostat", "value": "quiet"},
        "parameters": {
          "instance": "thermostat",
          "name": "термостат",
          "modes": [
            {"value": "cool", "name": "Охлаждение"},
            {"value": "heat", "name": "Нагрев"},
            {"value": "fan_only", "name": "Вентиляция"},
            {"value": "dry", "name": "Осушение"},
            {"value": "auto", "name": "Авто"},
            {"value": "quiet", "name": "Тихий"},
            {"value": "eco", "name": "Эко"}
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
        "state": {"percent": null, "status": null, "value": 25},
        "state_changed_at": "2025-02-10T15:07:21Z",
        "last_updated": "2025-02-10T15:09:52Z"
      }
    ]
  },
  "climate/issue744": {
    "type": "devices.types.thermostat",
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
        "type": "devices.capabilities.range",
        "state": {"instance": "temperature", "value": 29.5},
        "parameters": {
          "instance": "temperature",
          "name": "температура",
          "unit": "unit.temperature.celsius",
          "random_access": true,
          "looped": false,
          "range": {"min": 5, "max": 30, "precision": 0.5}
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
        "reportable": false,
        "retrievable": false,
        "type": "devices.capabilities.identify",
        "state": null,
        "parameters": {"instance": "identify", "time_range_sec": {"min": 0, "max": 65535, "precision": 0}}
      },
      {
        "reportable": true,
        "retrievable": true,
        "type": "devices.capabilities.auto_calibration",
        "state": {"value": {"state": "calibrated", "recalibration_enabled": true}},
        "parameters": {"instance": "auto_calibration", "not_allowed_recalibration": false}
      },
      {
        "reportable": true,
        "retrievable": true,
        "type": "devices.capabilities.display_orientation",
        "state": {"value": {"orientation": "vertical_reverse"}},
        "parameters": {"instance": "display_orientation"}
      },
      {
        "reportable": true,
        "retrievable": true,
        "type": "devices.capabilities.open_window_detection",
        "state": {"value": {"enabled": true, "is_open": false}},
        "parameters": {"instance": "open_window_detection"}
      },
      {
        "reportable": true,
        "retrievable": true,
        "type": "devices.capabilities.antifreeze",
        "state": {"value": {"enabled": true}},
        "parameters": {"instance": "antifreeze"}
      },
      {
        "reportable": true,
        "retrievable": true,
        "type": "devices.capabilities.antiscale",
        "state": {"value": {"enabled": true}},
        "parameters": {"instance": "antiscale"}
      },
      {
        "reportable": true,
        "retrievable": false,
        "type": "devices.capabilities.zigbee_node",
        "state": {"value": {"signal_quality": {"status": "good", "lqi": 109, "rssi": -63}}},
        "parameters": {"type": "end_device"}
      }
    ],
    "properties": [
      {
        "type": "devices.properties.event",
        "retrievable": false,
        "reportable": true,
        "parameters": {
          "instance": "serviceability",
          "name": "работоспособность устройства",
          "events": [
            {"value": "short_or_open_circuit", "name": "короткое замыкание или обрыв цепи датчика"},
            {"value": "radiator_valve_blockage", "name": "медленное движение или заклинивание штока"},
            {"value": "radiator_valve_too_long", "name": "шток слишком длинный"},
            {"value": "radiator_valve_too_short", "name": "шток слишком короткий"},
            {"value": "radiator_valve_has_no_resistance", "name": "отсутствует сопротивление клапана"},
            {"value": "button_pressed_for_too_long", "name": "слишком долгое удержание кнопки"},
            {"value": "normal", "name": "нормальное состояние устройства"}
          ]
        },
        "state": {"instance": "serviceability", "status": "normal", "value": "normal"},
        "last_activated": "2026-02-12T04:55:33Z",
        "last_updated": "2026-02-12T04:55:33Z"
      },
      {
        "type": "devices.properties.float",
        "retrievable": false,
        "reportable": true,
        "parameters": {
          "instance": "temperature",
          "name": "температура",
          "unit": "unit.temperature.celsius",
          "range": {"min": -273.15, "max": 327.67, "precision": 0.01}
        },
        "state": {"percent": null, "status": null, "value": 26.3},
        "state_changed_at": "2026-02-12T09:11:14Z",
        "last_updated": "2026-02-12T09:11:14Z"
      },
      {
        "type": "devices.properties.float",
        "retrievable": false,
        "reportable": true,
        "parameters": {"instance": "battery_level", "name": "уровень заряда", "unit": "unit.percent"},
        "state": {"percent": 75, "status": "warning", "value": 75},
        "trend": {"target": 0, "status": "normal"},
        "state_changed_at": "2026-02-08T10:04:43Z",
        "last_updated": "2026-02-12T06:25:03Z"
      }
    ]
  },
  "climate/issue746": {
    "type": "devices.types.thermostat.ac",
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
        "type": "devices.capabilities.range",
        "state": {"instance": "temperature", "value": 16},
        "parameters": {
          "instance": "temperature",
          "name": "температура",
          "unit": "unit.temperature.celsius",
          "random_access": true,
          "looped": false,
          "range": {"min": 16, "max": 30, "precision": 1}
        }
      },
      {
        "reportable": true,
        "retrievable": true,
        "type": "devices.capabilities.mode",
        "state": {"instance": "swing", "value": "low"},
        "parameters": {
          "instance": "swing",
          "name": "направление воздуха",
          "modes": [{"value": "low", "name": "Низкая"}, {"value": "medium", "name": "Средняя"}]
        }
      },
      {
        "reportable": true,
        "retrievable": true,
        "type": "devices.capabilities.mode",
        "state": {"instance": "fan_speed", "value": "auto"},
        "parameters": {
          "instance": "fan_speed",
          "name": "скорость вентиляции",
          "modes": [
            {"value": "auto", "name": "Авто"},
            {"value": "low", "name": "Низкая"},
            {"value": "medium", "name": "Средняя"},
            {"value": "high", "name": "Высокая"}
          ]
        }
      },
      {
        "reportable": true,
        "retrievable": true,
        "type": "devices.capabilities.mode",
        "state": {"instance": "thermostat", "value": "auto"},
        "parameters": {
          "instance": "thermostat",
          "name": "термостат",
          "modes": [
            {"value": "cool", "name": "Охлаждение"},
            {"value": "heat", "name": "Нагрев"},
            {"value": "fan_only", "name": "Вентиляция"},
            {"value": "dry", "name": "Осушение"},
            {"value": "auto", "name": "Авто"}
          ]
        }
      },
      {
        "reportable": false,
        "retrievable": false,
        "type": "devices.capabilities.ir_remote",
        "state": null,
        "parameters": {}
      }
    ]
  },
  "climate/thermostat_program": {
    "type": "devices.types.thermostat", "state": "online",
    "capabilities": [
      {
        "type": "devices.capabilities.on_off", "retrievable": true, "reportable": true, "parameters": {"split": false},
        "state": {"instance": "on", "value": true}
      },
      {
        "type": "devices.capabilities.range", "retrievable": true, "reportable": true,
        "parameters": {
          "instance": "temperature", "random_access": true, "looped": false, "unit": "unit.temperature.celsius",
          "range": {"min": 16, "max": 32, "precision": 1}
        },
        "state": {"instance": "temperature", "value": 22}
      },
      {
        "type": "devices.capabilities.mode", "retrievable": true, "reportable": true,
        "parameters": {
          "instance": "swing",
          "modes": [{"value": "auto"}, {"value": "vertical"}, {"value": "horizontal"}, {"value": "stationary"}]
        },
        "state": {"instance": "swing", "value": "auto"}
      },
      {
        "type": "devices.capabilities.mode", "retrievable": true, "reportable": true,
        "parameters": {
          "instance": "program", "modes": [{"value": "auto"}, {"value": "three"}, {"value": "four"}, {"value": "quiet"}]
        },
        "state": {"instance": "program", "value": "auto"}
      },
      {
        "type": "devices.capabilities.mode", "retrievable": true, "reportable": true,
        "parameters": {
          "instance": "fan_speed",
          "modes": [
            {"value": "auto"}, {"value": "low"}, {"value": "medium"}, {"value": "high"}, {"value": "five"},
            {"value": "turbo"}
          ]
        },
        "state": {"instance": "fan_speed", "value": "auto"}
      },
      {
        "type": "devices.capabilities.mode", "retrievable": true, "reportable": true,
        "parameters": {"instance": "thermostat", "modes": [{"value": "cool"}, {"value": "fan_only"}, {"value": "dry"}]},
        "state": {"instance": "thermostat", "value": "cool"}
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
  "climate/thermostat_modes": {
    "type": "devices.types.thermostat", "state": "online",
    "capabilities": [
      {
        "type": "devices.capabilities.on_off", "retrievable": true, "reportable": false, "parameters": {"split": false},
        "state": {"instance": "on", "value": true}
      },
      {
        "type": "devices.capabilities.range", "retrievable": true, "reportable": false,
        "parameters": {
          "instance": "temperature", "random_access": true, "looped": false, "unit": "unit.temperature.celsius",
          "range": {"min": 5, "max": 30, "precision": 0.5}
        },
        "state": {"instance": "temperature", "value": 22}
      },
      {
        "type": "devices.capabilities.mode", "retrievable": true, "reportable": false,
        "parameters": {
          "instance": "thermostat",
          "modes": [{"value": "cool"}, {"value": "heat"}, {"value": "fan_only"}, {"value": "dry"}, {"value": "auto"}]
        },
        "state": {"instance": "thermostat", "value": "cool"}
      }
    ],
    "properties": [
      {
        "type": "devices.properties.float", "retrievable": true, "reportable": false,
        "parameters": {"instance": "temperature", "unit": "unit.temperature.celsius"},
        "state": {"instance": "temperature", "value": 22.5}
      }
    ]
  },
  "climate/ac_program": {
    "type": "devices.types.thermostat.ac", "state": "online",
    "capabilities": [
      {
        "type": "devices.capabilities.on_off", "retrievable": true, "reportable": true, "parameters": {"split": false},
        "state": {"instance": "on", "value": true}
      },
      {
        "type": "devices.capabilities.range", "retrievable": true, "reportable": true,
        "parameters": {
          "instance": "temperature", "random_access": true, "looped": false, "unit": "unit.temperature.celsius",
          "range": {"min": 16, "max": 32, "precision": 1}
        },
        "state": {"instance": "temperature", "value": 22}
      },
      {
        "type": "devices.capabilities.mode", "retrievable": true, "reportable": true,
        "parameters": {"instance": "swing", "modes": [{"value": "vertical"}, {"value": "stationary"}]},
        "state": {"instance": "swing", "value": "vertical"}
      },
      {
        "type": "devices.capabilities.mode", "retrievable": true, "reportable": true,
        "parameters": {
          "instance": "program",
          "modes": [{"value": "auto"}, {"value": "three"}, {"value": "four"}, {"value": "five"}, {"value": "quiet"}]
        },
        "state": {"instance": "program", "value": "auto"}
      },
      {
        "type": "devices.capabilities.mode", "retrievable": true, "reportable": true,
        "parameters": {
          "instance": "fan_speed", "modes": [{"value": "auto"}, {"value": "low"}, {"value": "high"}, {"value": "turbo"}]
        },
        "state": {"instance": "fan_speed", "value": "auto"}
      },
      {
        "type": "devices.capabilities.mode", "retrievable": true, "reportable": true,
        "parameters": {
          "instance": "thermostat",
          "modes": [{"value": "cool"}, {"value": "heat"}, {"value": "fan_only"}, {"value": "dry"}, {"value": "auto"}]
        },
        "state": {"instance": "thermostat", "value": "cool"}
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
  "climate/heater": {
    "type": "devices.types.thermostat.heater", "state": "online",
    "capabilities": [
      {
        "type": "devices.capabilities.on_off", "retrievable": true, "reportable": true, "parameters": {"split": false},
        "state": {"instance": "on", "value": true}
      },
      {
        "type": "devices.capabilities.range", "retrievable": true, "reportable": true,
        "parameters": {
          "instance": "temperature", "random_access": true, "looped": false, "unit": "unit.temperature.celsius",
          "range": {"min": 18, "max": 28, "precision": 1}
        },
        "state": {"instance": "temperature", "value": 22}
      },
      {
        "type": "devices.capabilities.mode", "retrievable": true, "reportable": true,
        "parameters": {"instance": "thermostat", "modes": [{"value": "auto"}]},
        "state": {"instance": "thermostat", "value": "auto"}
      }
    ],
    "properties": [
      {
        "type": "devices.properties.float", "retrievable": true, "reportable": true,
        "parameters": {"instance": "temperature", "unit": "unit.temperature.celsius"}, "state": null
      }
    ]
  }
}
""")

EXPECTED_RELEASE = {
    "climate/thermostat_remote_rf": [
        "climate:device_climate",
    ],
    "climate/thermostat_haier": [
        "climate:device_climate",
        "switch:device_toggle_controls_locked",
        "switch:device_toggle_mute",
    ],
    "climate/thermostat_tion": [
        "climate:device_climate",
    ],
    "climate/thermostat_ecto": [
        "number:device_range_temperature",
        "select:device_mode_program",
    ],
    "climate/thermostat_aqara": [
        "climate:device_climate",
        "sensor:device_float_battery_level",
    ],
    "climate/thermostat_viaomi": [
        "climate:device_climate",
        "select:device_mode_heat",
    ],
    "climate/rusclimate": [
        "climate:device_climate",
        "select:device_mode_work_speed",
    ],
    "climate/issue744": [
        "button:device_identify",
        "binary_sensor:device_event_serviceability",
        "climate:device_climate",
        "sensor:device_float_battery_level",
        "switch:device_toggle_controls_locked",
    ],
    "climate/issue746": [
        "climate:device_climate",
    ],
    "climate/thermostat_program": [
        "climate:device_climate",
        "select:device_mode_program",
    ],
    "climate/thermostat_modes": [
        "climate:device_climate",
    ],
    "climate/ac_program": [
        "climate:device_climate",
        "select:device_mode_program",
    ],
    # The heater subtype is not a native climate device yet.
    "climate/heater": ["climate:device_climate"],
}

SYNTHETIC_DEVICES = json.loads(r"""
{
  "climate_mixed_program": [
    {
      "type": "devices.types.thermostat.ac",
      "capabilities": [
        {
          "type": "devices.capabilities.on_off",
          "parameters": {"split": false},
          "state": {"instance": "on", "value": true}
        },
        {
          "type": "devices.capabilities.mode",
          "parameters": {"instance": "program", "modes": [{"value": "cool"}, {"value": "eco"}]},
          "state": {"instance": "program", "value": "cool"}
        }
      ]
    },
    [
      "climate:device_climate",
      "select:device_mode_program"
    ]
  ],
  "climate_thermostat_and_program": [
    {
      "type": "devices.types.thermostat.ac",
      "capabilities": [
        {
          "type": "devices.capabilities.on_off",
          "parameters": {"split": false},
          "state": {"instance": "on", "value": true}
        },
        {
          "type": "devices.capabilities.mode",
          "parameters": {"instance": "thermostat", "modes": [{"value": "cool"}, {"value": "heat"}]},
          "state": {"instance": "thermostat", "value": "cool"}
        },
        {
          "type": "devices.capabilities.mode",
          "parameters": {"instance": "program", "modes": [{"value": "auto"}, {"value": "cool"}]},
          "state": {"instance": "program", "value": "auto"}
        }
      ]
    },
    [
      "climate:device_climate",
      "select:device_mode_program"
    ]
  ],
  "thermostat_sensor_only": [
    {
      "type": "devices.types.thermostat",
      "capabilities": [],
      "properties": [
        {
          "type": "devices.properties.float",
          "parameters": {"instance": "temperature", "unit": "unit.temperature.celsius"},
          "state": {"instance": "temperature", "value": 42}
        }
      ]
    },
    [
      "sensor:device_float_temperature"
    ]
  ],
  "thermostat_kelvin": [
    {
      "type": "devices.types.thermostat",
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
            "instance": "temperature",
            "random_access": true,
            "unit": "unit.temperature.kelvin",
            "range": {"min": 280, "max": 320, "precision": 1}
          },
          "state": {"instance": "temperature", "value": 300}
        }
      ],
      "properties": [
        {
          "type": "devices.properties.float",
          "parameters": {"instance": "temperature", "unit": "unit.temperature.kelvin"},
          "state": {"instance": "temperature", "value": 300}
        }
      ]
    },
    [
      "climate:device_climate"
    ]
  ],
  "thermostat_relative": [
    {
      "type": "devices.types.thermostat",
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
            "instance": "temperature",
            "random_access": false,
            "unit": "unit.temperature.celsius",
            "range": {"min": 0, "max": 100, "precision": 1}
          },
          "state": {"instance": "temperature", "value": 50}
        }
      ],
      "properties": []
    },
    [
      "climate:device_climate",
      "button:device_range_temperature_increase",
      "button:device_range_temperature_decrease"
    ]
  ]
}
""")

STATE_CHECKS = {
    "climate/thermostat_haier": {
        "device_climate": {
            "hvac_modes": ["off", "cool", "heat", "fan_only", "dry", "auto"],
            "hvac_mode": "cool",
            "native_current_temperature": 23,
            "native_target_temperature": 24,
            "fan_mode": "min",
        },
    },
    "climate/issue744": {
        "device_climate": {
            "native_current_temperature": 26.3,
            "native_target_temperature": 29.5,
        },
        "device_float_battery_level": {"native_value": 75},
    },
    "climate/issue746": {
        "device_climate": {
            "swing_modes": ["low", "medium"],
            "swing_mode": "low",
        },
    },
    "climate/rusclimate": {
        "device_climate": {
            "swing_modes": ["on", "vertical", "horizontal", "off"],
            "swing_mode": "off",
        },
    },
    "climate/thermostat_remote_rf": {
        "device_climate": {
            "hvac_mode": "cool",
            "native_target_temperature": 17,
            "fan_mode": "auto",
        },
    },
    "climate/thermostat_aqara": {
        "device_climate": {
            "native_current_temperature": 20.7,
            "native_target_temperature": 25,
        },
    },
}


class TestClimate(DeviceTestCase):
    async def test_release_devices(self) -> None:
        await self.check_release_devices(RELEASE_DEVICES, EXPECTED_RELEASE)

    async def test_missing_states(self) -> None:
        await self.check_missing_states(RELEASE_DEVICES, EXPECTED_RELEASE)

    async def test_synthetic_devices(self) -> None:
        await self.check_synthetic_devices(SYNTHETIC_DEVICES)

    async def test_release_states(self) -> None:
        await self.check_release_states(RELEASE_DEVICES, STATE_CHECKS)

    async def test_identify(self) -> None:
        for quasar in (False, True):
            entities = await create_entities(
                RELEASE_DEVICES["climate/issue744"], quasar
            )
            identify = next(
                entity
                for entity in entities["button"]
                if entity.unique_id == "device_identify"
            )
            identify.async_send = AsyncMock()
            await identify.async_press()
            identify.async_send.assert_awaited_once_with(
                [
                    {
                        "type": "devices.capabilities.identify",
                        "state": {"instance": "identify", "value": 45},
                    }
                ]
            )

    async def test_swing_commands(self) -> None:
        for name, mode, value in (
            ("climate/issue746", "medium", "medium"),
            ("climate/rusclimate", "on", "auto"),
            ("climate/rusclimate", "off", "stationary"),
        ):
            with self.subTest(device=name, mode=mode):
                entities = await create_entities(RELEASE_DEVICES[name], True)
                climate = entities["climate"][0]
                climate.async_send = AsyncMock()

                await climate.async_set_swing_mode(mode)

                climate.async_send.assert_awaited_once_with(
                    [
                        {
                            "type": "devices.capabilities.mode",
                            "state": {"instance": "swing", "value": value},
                        }
                    ]
                )

    async def test_hvac_program_commands(self) -> None:
        for name, instance in (
            ("climate/thermostat_haier", "program"),
            ("climate/issue746", "thermostat"),
        ):
            with self.subTest(device=name):
                entities = await create_entities(RELEASE_DEVICES[name], True)
                climate = entities["climate"][0]
                climate.async_send = AsyncMock()

                await climate.async_set_hvac_mode("heat")

                actions = []
                if name == "climate/issue746":
                    actions.append(
                        {
                            "type": "devices.capabilities.on_off",
                            "state": {"instance": "on", "value": True},
                        }
                    )

                actions.append(
                    {
                        "type": "devices.capabilities.mode",
                        "state": {"instance": instance, "value": "heat"},
                    }
                )
                climate.async_send.assert_awaited_once_with(actions)

    async def test_thermostat_presets(self) -> None:
        entities = await create_entities(RELEASE_DEVICES["climate/rusclimate"], True)
        climate = entities["climate"][0]
        self.assertEqual(climate.preset_modes, ["none", "quiet", "eco"])
        self.assertEqual(climate.preset_mode, "quiet")
        self.assertEqual(climate.hvac_mode, "auto")

        climate.async_send = AsyncMock()
        await climate.async_set_preset_mode("eco")
        climate.async_send.assert_awaited_once_with(
            [
                {
                    "type": "devices.capabilities.mode",
                    "state": {"instance": "thermostat", "value": "eco"},
                }
            ]
        )

        climate.async_send.reset_mock()
        await climate.async_set_preset_mode("none")
        climate.async_send.assert_awaited_once_with(
            [
                {
                    "type": "devices.capabilities.mode",
                    "state": {"instance": "thermostat", "value": "auto"},
                }
            ]
        )
