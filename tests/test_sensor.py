"""Entity layout and behavior tests for sensor devices."""

import json

from tests.common import DeviceTestCase, create_entities

RELEASE_DEVICES = json.loads(r"""
{
  "sensor/sensor_qingping": {
    "type": "devices.types.sensor",
    "state": "online",
    "capabilities": [],
    "properties": [
      {
        "type": "devices.properties.float",
        "retrievable": true,
        "reportable": true,
        "parameters": {"instance": "humidity", "name": "влажность", "unit": "unit.percent"},
        "state": {"percent": 33, "status": "warning", "value": 33},
        "state_changed_at": "2024-10-30T08:38:25Z",
        "last_updated": "2024-10-30T08:38:25Z"
      },
      {
        "type": "devices.properties.float",
        "retrievable": true,
        "reportable": true,
        "parameters": {"instance": "pm2.5_density", "name": "уровень частиц PM2.5", "unit": "unit.density.mcg_m3"},
        "state": {"percent": null, "status": null, "value": 5},
        "state_changed_at": "2024-10-29T02:24:23Z",
        "last_updated": "2024-10-29T02:25:08Z"
      },
      {
        "type": "devices.properties.float",
        "retrievable": true,
        "reportable": true,
        "parameters": {"instance": "pm10_density", "name": "уровень частиц PM10", "unit": "unit.density.mcg_m3"},
        "state": {"percent": null, "status": null, "value": 5},
        "state_changed_at": "2024-10-29T02:24:23Z",
        "last_updated": "2024-10-29T02:25:08Z"
      },
      {
        "type": "devices.properties.float",
        "retrievable": true,
        "reportable": true,
        "parameters": {"instance": "temperature", "name": "температура", "unit": "unit.temperature.celsius"},
        "state": {"percent": null, "status": null, "value": 24.5},
        "state_changed_at": "2024-10-30T08:38:25Z",
        "last_updated": "2024-10-30T08:48:25Z"
      },
      {
        "type": "devices.properties.float",
        "retrievable": true,
        "reportable": true,
        "parameters": {"instance": "co2_level", "name": "уровень углекислого газа", "unit": "unit.ppm"},
        "state": {"percent": 56, "status": "normal", "value": 786},
        "state_changed_at": "2024-10-30T08:48:25Z",
        "last_updated": "2024-10-30T08:48:25Z"
      },
      {
        "type": "devices.properties.float",
        "retrievable": true,
        "reportable": true,
        "parameters": {"instance": "battery_level", "name": "уровень заряда", "unit": "unit.percent"},
        "state": {"percent": 38, "status": "warning", "value": 38},
        "state_changed_at": "2024-10-30T08:50:38Z",
        "last_updated": "2024-10-30T08:50:38Z"
      }
    ]
  },
  "sensor/sensor_yandex": {
    "type": "devices.types.sensor.climate",
    "state": "online",
    "capabilities": [],
    "properties": [
      {
        "type": "devices.properties.float",
        "retrievable": false,
        "reportable": true,
        "parameters": {"instance": "battery_level", "name": "уровень заряда", "unit": "unit.percent"},
        "state": {"percent": 100, "status": "normal", "value": 100},
        "state_changed_at": "2024-01-13T18:52:17Z",
        "last_updated": "2024-01-14T20:26:31Z"
      },
      {
        "type": "devices.properties.float",
        "retrievable": false,
        "reportable": true,
        "parameters": {"instance": "temperature", "name": "температура", "unit": "unit.temperature.celsius"},
        "state": {"percent": null, "status": null, "value": 23.1},
        "state_changed_at": "2024-01-14T20:52:07Z",
        "last_updated": "2024-01-14T20:52:07Z"
      },
      {
        "type": "devices.properties.float",
        "retrievable": false,
        "reportable": true,
        "parameters": {"instance": "humidity", "name": "влажность", "unit": "unit.percent"},
        "state": {"percent": 59, "status": "normal", "value": 59},
        "state_changed_at": "2024-01-14T20:26:31Z",
        "last_updated": "2024-01-14T20:26:31Z"
      },
      {
        "type": "devices.properties.float",
        "retrievable": false,
        "reportable": true,
        "parameters": {"instance": "pressure", "name": "давление", "unit": "unit.pressure.mmhg"},
        "state": {"percent": null, "status": null, "value": 751},
        "state_changed_at": "2024-01-14T20:37:52Z",
        "last_updated": "2024-01-14T20:48:17Z"
      }
    ]
  },
  "sensor/generic_motion": {
    "type": "devices.types.sensor", "state": "online", "capabilities": [],
    "properties": [
      {
        "type": "devices.properties.event", "retrievable": true, "reportable": true,
        "parameters": {
          "instance": "motion",
          "events": [
            {"value": "detected"}, {"value": "not_detected"}, {"value": "not_detected_within_1m"},
            {"value": "not_detected_within_2m"}, {"value": "not_detected_within_5m"}, {"value": "not_detected_within_10m"}
          ]
        },
        "state": {"instance": "motion", "value": "detected"}
      }
    ]
  },
  "sensor/generic_temperature_pressure": {
    "type": "devices.types.sensor", "state": "online", "capabilities": [],
    "properties": [
      {
        "type": "devices.properties.float", "retrievable": true, "reportable": true,
        "parameters": {"instance": "temperature", "unit": "unit.temperature.celsius"},
        "state": {"instance": "temperature", "value": 22.5}
      },
      {
        "type": "devices.properties.float", "retrievable": true, "reportable": true,
        "parameters": {"instance": "humidity", "unit": "unit.percent"}, "state": {"instance": "humidity", "value": 45}
      },
      {
        "type": "devices.properties.float", "retrievable": true, "reportable": true,
        "parameters": {"instance": "pressure", "unit": "unit.pressure.mmhg"},
        "state": {"instance": "pressure", "value": 760}
      }
    ]
  },
  "sensor/generic_battery_climate": {
    "type": "devices.types.sensor", "state": "online", "capabilities": [],
    "properties": [
      {
        "type": "devices.properties.float", "retrievable": true, "reportable": true,
        "parameters": {"instance": "temperature", "unit": "unit.temperature.celsius"},
        "state": {"instance": "temperature", "value": 22.5}
      },
      {
        "type": "devices.properties.float", "retrievable": true, "reportable": true,
        "parameters": {"instance": "humidity", "unit": "unit.percent"}, "state": {"instance": "humidity", "value": 45}
      },
      {
        "type": "devices.properties.float", "retrievable": true, "reportable": true,
        "parameters": {"instance": "battery_level", "unit": "unit.percent"},
        "state": {"instance": "battery_level", "value": 85}
      }
    ]
  },
  "sensor/button": {
    "type": "devices.types.sensor.button", "state": "online",
    "capabilities": [
      {
        "type": "devices.capabilities.zigbee_node", "retrievable": false, "reportable": true, "parameters": {},
        "state": null
      }
    ],
    "properties": [
      {
        "type": "devices.properties.event", "retrievable": false, "reportable": true,
        "parameters": {
          "instance": "button", "events": [{"value": "click"}, {"value": "double_click"}, {"value": "long_press"}]
        },
        "state": {"instance": "button", "value": "click"}
      },
      {
        "type": "devices.properties.float", "retrievable": false, "reportable": true,
        "parameters": {"instance": "signal_level", "unit": "unit.percent"},
        "state": {"instance": "signal_level", "value": 10}
      },
      {
        "type": "devices.properties.float", "retrievable": false, "reportable": true,
        "parameters": {"instance": "battery_level", "unit": "unit.percent"},
        "state": {"instance": "battery_level", "value": 85}
      }
    ]
  },
  "sensor/climate_air_quality": {
    "type": "devices.types.sensor.climate", "state": "online", "capabilities": [],
    "properties": [
      {
        "type": "devices.properties.float", "retrievable": true, "reportable": true,
        "parameters": {"instance": "temperature", "unit": "unit.temperature.celsius"},
        "state": {"instance": "temperature", "value": 22.5}
      },
      {
        "type": "devices.properties.float", "retrievable": true, "reportable": true,
        "parameters": {"instance": "co2_level", "unit": "unit.ppm"}, "state": {"instance": "co2_level", "value": 650}
      },
      {
        "type": "devices.properties.float", "retrievable": true, "reportable": true,
        "parameters": {"instance": "humidity", "unit": "unit.percent"}, "state": {"instance": "humidity", "value": 45}
      },
      {
        "type": "devices.properties.float", "retrievable": true, "reportable": true,
        "parameters": {"instance": "tvoc", "unit": "unit.density.mcg_m3"}, "state": {"instance": "tvoc", "value": 10}
      },
      {
        "type": "devices.properties.float", "retrievable": true, "reportable": true,
        "parameters": {"instance": "pm1_density", "unit": "unit.density.mcg_m3"},
        "state": {"instance": "pm1_density", "value": 10}
      },
      {
        "type": "devices.properties.float", "retrievable": true, "reportable": true,
        "parameters": {"instance": "pm10_density", "unit": "unit.density.mcg_m3"},
        "state": {"instance": "pm10_density", "value": 10}
      },
      {
        "type": "devices.properties.float", "retrievable": true, "reportable": true,
        "parameters": {"instance": "pm2.5_density", "unit": "unit.density.mcg_m3"},
        "state": {"instance": "pm2.5_density", "value": 10}
      },
      {
        "type": "devices.properties.float", "retrievable": true, "reportable": true,
        "parameters": {"instance": "pressure", "unit": "unit.pressure.mmhg"},
        "state": {"instance": "pressure", "value": 760}
      }
    ]
  },
  "sensor/climate_tvoc_ppb": {
    "type": "devices.types.sensor.climate", "state": "online",
    "capabilities": [
      {
        "type": "devices.capabilities.zigbee_node", "retrievable": false, "reportable": true, "parameters": {},
        "state": null
      }
    ],
    "properties": [
      {
        "type": "devices.properties.float", "retrievable": false, "reportable": true,
        "parameters": {
          "instance": "temperature", "unit": "unit.temperature.celsius",
          "range": {"min": -273.15, "max": 327.67, "precision": 0.01}
        },
        "state": null
      },
      {
        "type": "devices.properties.float", "retrievable": false, "reportable": true,
        "parameters": {"instance": "humidity", "unit": "unit.percent", "range": {"min": 0, "max": 100, "precision": 0.01}},
        "state": null
      },
      {
        "type": "devices.properties.float", "retrievable": false, "reportable": true,
        "parameters": {"instance": "tvoc", "unit": "unit.ppb", "range": {"min": 0, "max": 9999, "precision": 1}},
        "state": null
      },
      {
        "type": "devices.properties.float", "retrievable": false, "reportable": true,
        "parameters": {"instance": "signal_level", "unit": "unit.percent"}, "state": null
      },
      {
        "type": "devices.properties.float", "retrievable": false, "reportable": true,
        "parameters": {"instance": "battery_level", "unit": "unit.percent"}, "state": null
      }
    ]
  },
  "sensor/gas": {
    "type": "devices.types.sensor.gas", "state": "online", "capabilities": [],
    "properties": [
      {
        "type": "devices.properties.event", "retrievable": true, "reportable": true,
        "parameters": {"instance": "gas", "events": [{"value": "detected"}, {"value": "not_detected"}, {"value": "high"}]},
        "state": {"instance": "gas", "value": "detected"}
      }
    ]
  },
  "sensor/illumination": {
    "type": "devices.types.sensor.illumination", "state": "online", "capabilities": [],
    "properties": [
      {
        "type": "devices.properties.float", "retrievable": true, "reportable": true,
        "parameters": {"instance": "illumination", "unit": "unit.illumination.lux"},
        "state": {"instance": "illumination", "value": 120}
      },
      {
        "type": "devices.properties.float", "retrievable": true, "reportable": true,
        "parameters": {"instance": "battery_level", "unit": "unit.percent"},
        "state": {"instance": "battery_level", "value": 85}
      }
    ]
  },
  "sensor/motion": {
    "type": "devices.types.sensor.motion", "state": "online",
    "capabilities": [
      {
        "type": "devices.capabilities.zigbee_node", "retrievable": false, "reportable": true, "parameters": {},
        "state": null
      },
      {
        "type": "devices.capabilities.motion_setting", "retrievable": true, "reportable": true,
        "parameters": {"instance": "motion_setting"}, "state": {"instance": "motion_setting"}
      }
    ],
    "properties": [
      {
        "type": "devices.properties.event", "retrievable": true, "reportable": true,
        "parameters": {
          "instance": "motion",
          "events": [
            {"value": "detected"}, {"value": "not_detected"}, {"value": "not_detected_within_1m"},
            {"value": "not_detected_within_2m"}, {"value": "not_detected_within_5m"}, {"value": "not_detected_within_10m"}
          ]
        },
        "state": {"instance": "motion", "value": "detected"}
      },
      {
        "type": "devices.properties.float", "retrievable": false, "reportable": true,
        "parameters": {
          "instance": "illumination", "unit": "unit.illumination.lux", "range": {"min": 0, "max": 3576000, "precision": 1}
        },
        "state": {"instance": "illumination", "value": 120}
      },
      {
        "type": "devices.properties.float", "retrievable": false, "reportable": true,
        "parameters": {"instance": "signal_level", "unit": "unit.percent"},
        "state": {"instance": "signal_level", "value": 10}
      },
      {
        "type": "devices.properties.float", "retrievable": false, "reportable": true,
        "parameters": {"instance": "battery_level", "unit": "unit.percent"},
        "state": {"instance": "battery_level", "value": 85}
      }
    ]
  },
  "sensor/open": {
    "type": "devices.types.sensor.open", "state": "online", "capabilities": [],
    "properties": [
      {
        "type": "devices.properties.event", "retrievable": true, "reportable": true,
        "parameters": {
          "instance": "open",
          "events": [
            {"value": "opened"}, {"value": "closed"}, {"value": "opened_for_1m"}, {"value": "opened_for_2m"},
            {"value": "opened_for_5m"}, {"value": "opened_for_10m"}
          ]
        },
        "state": {"instance": "open", "value": "opened"}
      },
      {
        "type": "devices.properties.float", "retrievable": true, "reportable": true,
        "parameters": {"instance": "battery_level", "unit": "unit.percent"},
        "state": {"instance": "battery_level", "value": 85}
      }
    ]
  },
  "sensor/presence_illumination": {
    "type": "devices.types.sensor.presence", "state": "online",
    "capabilities": [
      {
        "type": "devices.capabilities.presence_zone", "retrievable": true, "reportable": true, "parameters": {},
        "state": null
      },
      {
        "type": "devices.capabilities.planar_view", "retrievable": true, "reportable": true, "parameters": {},
        "state": null
      },
      {
        "type": "devices.capabilities.position", "retrievable": true, "reportable": true,
        "parameters": {"instance": "position"}, "state": {"instance": "position"}
      }
    ],
    "properties": [
      {
        "type": "devices.properties.float", "retrievable": false, "reportable": true,
        "parameters": {
          "instance": "illumination", "unit": "unit.illumination.lux", "range": {"min": 0, "max": 3576000, "precision": 1}
        },
        "state": {"instance": "illumination", "value": 120}
      },
      {
        "type": "devices.properties.float", "retrievable": false, "reportable": true,
        "parameters": {
          "instance": "occupancy", "unit": "unit.object_quantity", "range": {"min": 0, "max": 3, "precision": 1}
        },
        "state": {"instance": "occupancy", "value": 10}
      },
      {
        "type": "devices.properties.float", "retrievable": false, "reportable": true,
        "parameters": {"instance": "signal_level", "unit": "unit.percent"},
        "state": {"instance": "signal_level", "value": 10}
      }
    ]
  },
  "sensor/presence_occupancy_only": {
    "type": "devices.types.sensor.presence", "state": "online",
    "capabilities": [
      {
        "type": "devices.capabilities.presence_zone", "retrievable": true, "reportable": true, "parameters": {},
        "state": null
      }
    ],
    "properties": [
      {
        "type": "devices.properties.float", "retrievable": false, "reportable": true,
        "parameters": {
          "instance": "occupancy", "unit": "unit.object_quantity", "range": {"min": 0, "max": 3, "precision": 1}
        },
        "state": {"instance": "occupancy", "value": 10}
      }
    ]
  },
  "sensor/smoke": {
    "type": "devices.types.sensor.smoke", "state": "online", "capabilities": [],
    "properties": [
      {
        "type": "devices.properties.event", "retrievable": true, "reportable": true,
        "parameters": {
          "instance": "smoke", "events": [{"value": "detected"}, {"value": "not_detected"}, {"value": "high"}]
        },
        "state": {"instance": "smoke", "value": "detected"}
      },
      {
        "type": "devices.properties.float", "retrievable": true, "reportable": true,
        "parameters": {"instance": "battery_level", "unit": "unit.percent"},
        "state": {"instance": "battery_level", "value": 85}
      }
    ]
  },
  "sensor/vibration": {
    "type": "devices.types.sensor.vibration", "state": "online", "capabilities": [],
    "properties": [
      {
        "type": "devices.properties.event", "retrievable": true, "reportable": true,
        "parameters": {"instance": "vibration", "events": [{"value": "vibration"}, {"value": "tilt"}, {"value": "fall"}]},
        "state": {"instance": "vibration", "value": "vibration"}
      },
      {
        "type": "devices.properties.event", "retrievable": true, "reportable": true,
        "parameters": {
          "instance": "open",
          "events": [
            {"value": "closed"}, {"value": "opened"}, {"value": "opened_for_1m"}, {"value": "opened_for_2m"},
            {"value": "opened_for_5m"}, {"value": "opened_for_10m"}
          ]
        },
        "state": {"instance": "open", "value": "closed"}
      },
      {
        "type": "devices.properties.event", "retrievable": true, "reportable": true,
        "parameters": {
          "instance": "motion",
          "events": [
            {"value": "detected"}, {"value": "not_detected"}, {"value": "not_detected_within_1m"},
            {"value": "not_detected_within_2m"}, {"value": "not_detected_within_5m"}, {"value": "not_detected_within_10m"}
          ]
        },
        "state": {"instance": "motion", "value": "detected"}
      },
      {
        "type": "devices.properties.float", "retrievable": true, "reportable": true,
        "parameters": {
          "instance": "battery_level", "unit": "unit.percent", "range": {"min": 0, "max": 100, "precision": 1}
        },
        "state": {"instance": "battery_level", "value": 85}
      }
    ]
  },
  "sensor/water_leak_combined": {
    "type": "devices.types.sensor.water_leak", "state": "online", "capabilities": [],
    "properties": [
      {
        "type": "devices.properties.event", "retrievable": true, "reportable": true,
        "parameters": {"instance": "water_leak", "events": [{"value": "dry"}, {"value": "leak"}]},
        "state": {"instance": "water_leak", "value": "dry"}
      },
      {
        "type": "devices.properties.event", "retrievable": true, "reportable": true,
        "parameters": {"instance": "battery_level", "events": [{"value": "low"}, {"value": "normal"}]},
        "state": {"instance": "battery_level", "value": "low"}
      },
      {
        "type": "devices.properties.float", "retrievable": true, "reportable": true,
        "parameters": {"instance": "temperature", "unit": "unit.temperature.celsius"},
        "state": {"instance": "temperature", "value": 22.5}
      },
      {
        "type": "devices.properties.float", "retrievable": true, "reportable": true,
        "parameters": {"instance": "battery_level", "unit": "unit.percent"},
        "state": {"instance": "battery_level", "value": 85}
      }
    ]
  },
  "sensor/water_leak": {
    "type": "devices.types.sensor.water_leak", "state": "online",
    "capabilities": [
      {
        "type": "devices.capabilities.zigbee_node", "retrievable": false, "reportable": true, "parameters": {},
        "state": null
      }
    ],
    "properties": [
      {
        "type": "devices.properties.event", "retrievable": false, "reportable": true,
        "parameters": {"instance": "water_leak", "events": [{"value": "leak"}, {"value": "dry"}]},
        "state": {"instance": "water_leak", "value": "leak"}
      },
      {
        "type": "devices.properties.float", "retrievable": false, "reportable": true,
        "parameters": {"instance": "signal_level", "unit": "unit.percent"},
        "state": {"instance": "signal_level", "value": 10}
      },
      {
        "type": "devices.properties.float", "retrievable": false, "reportable": true,
        "parameters": {"instance": "battery_level", "unit": "unit.percent"},
        "state": {"instance": "battery_level", "value": 85}
      }
    ]
  },
  "sensor/gas_meter": {
    "type": "devices.types.smart_meter.gas", "state": "online", "capabilities": [],
    "properties": [
      {
        "type": "devices.properties.float", "retrievable": true, "reportable": true,
        "parameters": {"instance": "gas_meter", "unit": "unit.cubic_meter"}, "state": null
      },
      {
        "type": "devices.properties.float", "retrievable": true, "reportable": true,
        "parameters": {"instance": "battery_level", "unit": "unit.percent"}, "state": null
      }
    ]
  }
}
""")

EXPECTED_RELEASE = {
    "sensor/sensor_qingping": [
        "sensor:device_float_battery_level",
        "sensor:device_float_co2_level",
        "sensor:device_float_humidity",
        "sensor:device_float_pm10_density",
        "sensor:device_float_pm2.5_density",
        "sensor:device_float_temperature",
    ],
    "sensor/sensor_yandex": [
        "sensor:device_float_battery_level",
        "sensor:device_float_humidity",
        "sensor:device_float_pressure",
        "sensor:device_float_temperature",
    ],
    "sensor/generic_motion": [
        "binary_sensor:device_event_motion",
    ],
    "sensor/generic_temperature_pressure": [
        "sensor:device_float_humidity",
        "sensor:device_float_pressure",
        "sensor:device_float_temperature",
    ],
    "sensor/generic_battery_climate": [
        "sensor:device_float_battery_level",
        "sensor:device_float_humidity",
        "sensor:device_float_temperature",
    ],
    "sensor/button": [
        "event:device_event_button",
        "sensor:device_float_battery_level",
        "sensor:device_float_signal_level",
    ],
    "sensor/climate_air_quality": [
        "sensor:device_float_co2_level",
        "sensor:device_float_humidity",
        "sensor:device_float_pm10_density",
        "sensor:device_float_pm1_density",
        "sensor:device_float_pm2.5_density",
        "sensor:device_float_pressure",
        "sensor:device_float_temperature",
        "sensor:device_float_tvoc",
    ],
    "sensor/climate_tvoc_ppb": [
        "sensor:device_float_battery_level",
        "sensor:device_float_humidity",
        "sensor:device_float_signal_level",
        "sensor:device_float_temperature",
        "sensor:device_float_tvoc",
    ],
    "sensor/gas": [
        "binary_sensor:device_event_gas",
    ],
    "sensor/illumination": [
        "sensor:device_float_battery_level",
        "sensor:device_float_illumination",
    ],
    "sensor/motion": [
        "binary_sensor:device_event_motion",
        "sensor:device_float_battery_level",
        "sensor:device_float_illumination",
        "sensor:device_float_signal_level",
    ],
    "sensor/open": [
        "binary_sensor:device_event_open",
        "sensor:device_float_battery_level",
    ],
    "sensor/presence_illumination": [
        "sensor:device_float_illumination",
        "sensor:device_float_occupancy",
        "sensor:device_float_signal_level",
    ],
    "sensor/presence_occupancy_only": ["sensor:device_float_occupancy"],
    "sensor/smoke": [
        "binary_sensor:device_event_smoke",
        "sensor:device_float_battery_level",
    ],
    "sensor/vibration": [
        "binary_sensor:device_event_motion",
        "binary_sensor:device_event_open",
        "event:device_event_vibration",
        "sensor:device_float_battery_level",
    ],
    "sensor/water_leak_combined": [
        "binary_sensor:device_event_battery_level",
        "binary_sensor:device_event_water_leak",
        "sensor:device_float_battery_level",
        "sensor:device_float_temperature",
    ],
    "sensor/water_leak": [
        "binary_sensor:device_event_water_leak",
        "sensor:device_float_battery_level",
        "sensor:device_float_signal_level",
    ],
    "sensor/gas_meter": [
        "sensor:device_float_battery_level",
        "sensor:device_float_gas_meter",
    ],
}

SYNTHETIC_DEVICES = json.loads(r"""
{
  "all_binary_properties": [
    {
      "type": "devices.types.sensor",
      "capabilities": [],
      "properties": [
        {
          "type": "devices.properties.event",
          "parameters": {"instance": "open", "events": [{"value": "opened"}, {"value": "closed"}]},
          "state": {"instance": "open", "value": "opened"}
        },
        {
          "type": "devices.properties.event",
          "parameters": {"instance": "motion", "events": [{"value": "detected"}, {"value": "not_detected"}]},
          "state": {"instance": "motion", "value": "detected"}
        },
        {
          "type": "devices.properties.event",
          "parameters": {"instance": "smoke", "events": [{"value": "detected"}, {"value": "not_detected"}]},
          "state": {"instance": "smoke", "value": "detected"}
        },
        {
          "type": "devices.properties.event",
          "parameters": {"instance": "gas", "events": [{"value": "detected"}, {"value": "not_detected"}]},
          "state": {"instance": "gas", "value": "detected"}
        },
        {
          "type": "devices.properties.event",
          "parameters": {"instance": "battery_level", "events": [{"value": "low"}, {"value": "normal"}]},
          "state": {"instance": "battery_level", "value": "low"}
        },
        {
          "type": "devices.properties.event",
          "parameters": {"instance": "food_level", "events": [{"value": "empty"}, {"value": "normal"}]},
          "state": {"instance": "food_level", "value": "empty"}
        },
        {
          "type": "devices.properties.event",
          "parameters": {"instance": "water_level", "events": [{"value": "empty"}, {"value": "normal"}]},
          "state": {"instance": "water_level", "value": "empty"}
        },
        {
          "type": "devices.properties.event",
          "parameters": {"instance": "water_leak", "events": [{"value": "leak"}, {"value": "dry"}]},
          "state": {"instance": "water_leak", "value": "leak"}
        },
        {
          "type": "devices.properties.event",
          "parameters": {
            "instance": "button",
            "events": [{"value": "click"}, {"value": "double_click"}, {"value": "long_press"}]
          },
          "state": {"instance": "button", "value": "click"}
        },
        {
          "type": "devices.properties.event",
          "parameters": {"instance": "vibration", "events": [{"value": "vibration"}, {"value": "tilt"}]},
          "state": {"instance": "vibration", "value": "vibration"}
        }
      ]
    },
    [
      "binary_sensor:device_event_open",
      "binary_sensor:device_event_motion",
      "binary_sensor:device_event_smoke",
      "binary_sensor:device_event_gas",
      "binary_sensor:device_event_battery_level",
      "binary_sensor:device_event_food_level",
      "binary_sensor:device_event_water_level",
      "binary_sensor:device_event_water_leak",
      "event:device_event_button",
      "event:device_event_vibration"
    ]
  ],
  "all_float_properties": [
    {
      "type": "devices.types.sensor",
      "capabilities": [],
      "properties": [
        {
          "type": "devices.properties.float",
          "parameters": {"instance": "amperage", "unit": "unit.ampere"},
          "state": {"instance": "amperage", "value": 42}
        },
        {
          "type": "devices.properties.float",
          "parameters": {"instance": "battery_level", "unit": "unit.percent"},
          "state": {"instance": "battery_level", "value": 42}
        },
        {
          "type": "devices.properties.float",
          "parameters": {"instance": "co2_level", "unit": "unit.ppm"},
          "state": {"instance": "co2_level", "value": 42}
        },
        {
          "type": "devices.properties.float",
          "parameters": {"instance": "electricity_meter", "unit": "unit.kilowatt_hour"},
          "state": {"instance": "electricity_meter", "value": 42}
        },
        {
          "type": "devices.properties.float",
          "parameters": {"instance": "food_level", "unit": "unit.percent"},
          "state": {"instance": "food_level", "value": 42}
        },
        {
          "type": "devices.properties.float",
          "parameters": {"instance": "gas_meter", "unit": "unit.cubic_meter"},
          "state": {"instance": "gas_meter", "value": 42}
        },
        {
          "type": "devices.properties.float",
          "parameters": {"instance": "heat_meter", "unit": "unit.gigacalorie"},
          "state": {"instance": "heat_meter", "value": 42}
        },
        {
          "type": "devices.properties.float",
          "parameters": {"instance": "humidity", "unit": "unit.percent"},
          "state": {"instance": "humidity", "value": 42}
        },
        {
          "type": "devices.properties.float",
          "parameters": {"instance": "illumination", "unit": "unit.illumination.lux"},
          "state": {"instance": "illumination", "value": 42}
        },
        {
          "type": "devices.properties.float",
          "parameters": {"instance": "meter", "unit": null},
          "state": {"instance": "meter", "value": 42}
        },
        {
          "type": "devices.properties.float",
          "parameters": {"instance": "pm1_density", "unit": "unit.density.mcg_m3"},
          "state": {"instance": "pm1_density", "value": 42}
        },
        {
          "type": "devices.properties.float",
          "parameters": {"instance": "pm2.5_density", "unit": "unit.density.mcg_m3"},
          "state": {"instance": "pm2.5_density", "value": 42}
        },
        {
          "type": "devices.properties.float",
          "parameters": {"instance": "pm10_density", "unit": "unit.density.mcg_m3"},
          "state": {"instance": "pm10_density", "value": 42}
        },
        {
          "type": "devices.properties.float",
          "parameters": {"instance": "power", "unit": "unit.watt"},
          "state": {"instance": "power", "value": 42}
        },
        {
          "type": "devices.properties.float",
          "parameters": {"instance": "pressure", "unit": "unit.pressure.atm"},
          "state": {"instance": "pressure", "value": 42}
        },
        {
          "type": "devices.properties.float",
          "parameters": {"instance": "temperature", "unit": "unit.temperature.celsius"},
          "state": {"instance": "temperature", "value": 42}
        },
        {
          "type": "devices.properties.float",
          "parameters": {"instance": "tvoc", "unit": "unit.density.mcg_m3"},
          "state": {"instance": "tvoc", "value": 42}
        },
        {
          "type": "devices.properties.float",
          "parameters": {"instance": "voltage", "unit": "unit.volt"},
          "state": {"instance": "voltage", "value": 42}
        },
        {
          "type": "devices.properties.float",
          "parameters": {"instance": "water_level", "unit": "unit.percent"},
          "state": {"instance": "water_level", "value": 42}
        },
        {
          "type": "devices.properties.float",
          "parameters": {"instance": "water_meter", "unit": "unit.cubic_meter"},
          "state": {"instance": "water_meter", "value": 42}
        }
      ]
    },
    [
      "sensor:device_float_amperage",
      "sensor:device_float_battery_level",
      "sensor:device_float_co2_level",
      "sensor:device_float_electricity_meter",
      "sensor:device_float_food_level",
      "sensor:device_float_gas_meter",
      "sensor:device_float_heat_meter",
      "sensor:device_float_humidity",
      "sensor:device_float_illumination",
      "sensor:device_float_meter",
      "sensor:device_float_pm1_density",
      "sensor:device_float_pm2.5_density",
      "sensor:device_float_pm10_density",
      "sensor:device_float_power",
      "sensor:device_float_pressure",
      "sensor:device_float_temperature",
      "sensor:device_float_tvoc",
      "sensor:device_float_voltage",
      "sensor:device_float_water_level",
      "sensor:device_float_water_meter"
    ]
  ],
  "float_and_event_same_instance": [
    {
      "type": "devices.types.sensor",
      "capabilities": [],
      "properties": [
        {
          "type": "devices.properties.float",
          "parameters": {"instance": "battery_level", "unit": "unit.percent"},
          "state": {"instance": "battery_level", "value": 42}
        },
        {
          "type": "devices.properties.event",
          "parameters": {"instance": "battery_level", "events": [{"value": "low"}, {"value": "normal"}]},
          "state": {"instance": "battery_level", "value": "low"}
        }
      ]
    },
    [
      "sensor:device_float_battery_level",
      "binary_sensor:device_event_battery_level"
    ]
  ],
  "event_without_values": [
    {
      "type": "devices.types.sensor",
      "capabilities": [],
      "properties": [
        {
          "type": "devices.properties.event",
          "parameters": {"instance": "button", "events": []},
          "state": {"instance": "button", "value": null}
        }
      ]
    },
    []
  ],
  "unknown_unit": [
    {
      "type": "devices.types.sensor",
      "capabilities": [],
      "properties": [
        {
          "type": "devices.properties.float",
          "parameters": {"instance": "temperature", "unit": "unknown"},
          "state": {"instance": "temperature", "value": 42}
        }
      ]
    },
    []
  ],
  "pressure_pascal": [
    {
      "type": "devices.types.sensor",
      "capabilities": [],
      "properties": [
        {
          "type": "devices.properties.float",
          "parameters": {"instance": "pressure", "unit": "unit.pressure.pascal"},
          "state": {"instance": "pressure", "value": 42}
        }
      ]
    },
    [
      "sensor:device_float_pressure"
    ]
  ],
  "pressure_bar": [
    {
      "type": "devices.types.sensor",
      "capabilities": [],
      "properties": [
        {
          "type": "devices.properties.float",
          "parameters": {"instance": "pressure", "unit": "unit.pressure.bar"},
          "state": {"instance": "pressure", "value": 42}
        }
      ]
    },
    [
      "sensor:device_float_pressure"
    ]
  ],
  "pressure_mmhg": [
    {
      "type": "devices.types.sensor",
      "capabilities": [],
      "properties": [
        {
          "type": "devices.properties.float",
          "parameters": {"instance": "pressure", "unit": "unit.pressure.mmhg"},
          "state": {"instance": "pressure", "value": 42}
        }
      ]
    },
    [
      "sensor:device_float_pressure"
    ]
  ]
}
""")

STATE_CHECKS = {
    "sensor/sensor_qingping": {
        "device_float_temperature": {"native_value": 24.5},
        "device_float_co2_level": {"native_value": 786},
    },
}


class TestSensor(DeviceTestCase):
    async def test_release_devices(self) -> None:
        await self.check_release_devices(RELEASE_DEVICES, EXPECTED_RELEASE)

    async def test_missing_states(self) -> None:
        await self.check_missing_states(RELEASE_DEVICES, EXPECTED_RELEASE)

    async def test_synthetic_devices(self) -> None:
        await self.check_synthetic_devices(SYNTHETIC_DEVICES)

    async def test_release_states(self) -> None:
        await self.check_release_states(RELEASE_DEVICES, STATE_CHECKS)

    async def test_extended_binary_states(self) -> None:
        for name, instance, values in (
            (
                "sensor/motion",
                "motion",
                {"detected_multiple": True, "not_detected_within_10m": False},
            ),
            (
                "sensor/open",
                "open",
                {"opened_for_1m": True, "opened_for_10m": True, "closed": False},
            ),
        ):
            entities = await create_entities(RELEASE_DEVICES[name], True)
            sensor = next(
                entity
                for entity in entities["binary_sensor"]
                if entity.instance == instance
            )
            prop = next(
                prop
                for prop in sensor.device["properties"]
                if prop.get("parameters", {}).get("instance") == instance
            )
            for value, expected in values.items():
                with self.subTest(instance=instance, value=value):
                    prop["state"] = {"instance": instance, "value": value}
                    self.assertIs(sensor.is_on, expected)

    async def test_new_numeric_properties(self) -> None:
        for name, instance, unit in (
            ("sensor/presence_occupancy_only", "occupancy", None),
            ("sensor/climate_tvoc_ppb", "tvoc", "ppb"),
            ("sensor/button", "signal_level", "%"),
        ):
            entities = await create_entities(RELEASE_DEVICES[name], True)
            sensor = next(
                entity for entity in entities["sensor"] if entity.instance == instance
            )
            self.assertEqual(sensor.native_unit_of_measurement, unit)
            prop = next(
                prop
                for prop in sensor.device["properties"]
                if prop.get("parameters", {}).get("instance") == instance
            )
            prop["state"] = {"instance": instance, "value": 2}
            self.assertEqual(sensor.native_value, 2)
