"""Entity layout and behavior tests for light devices."""

import json
from unittest.mock import AsyncMock

from homeassistant.components.light import LightEntityFeature

from tests.common import DeviceTestCase, create_entities

RELEASE_DEVICES = json.loads(r"""
{
  "light/light_white": {
    "type": "devices.types.light",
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
        "type": "devices.capabilities.color_setting",
        "state": {
          "instance": "color",
          "value": {"id": "white", "name": "Белый", "type": "white", "value": {"h": 33, "s": 28, "v": 100}}
        },
        "parameters": {
          "instance": "color",
          "name": "цвет",
          "palette": [
            {"id": "soft_white", "name": "Мягкий белый", "type": "white", "value": {"h": 32, "s": 67, "v": 100}},
            {"id": "warm_white", "name": "Теплый белый", "type": "white", "value": {"h": 33, "s": 49, "v": 100}},
            {"id": "white", "name": "Белый", "type": "white", "value": {"h": 33, "s": 28, "v": 100}},
            {"id": "daylight", "name": "Дневной белый", "type": "white", "value": {"h": 36, "s": 35, "v": 97}},
            {"id": "cold_white", "name": "Холодный белый", "type": "white", "value": {"h": 222, "s": 4, "v": 98}}
          ],
          "custom_palette": null,
          "scenes": [],
          "custom_scenes": null,
          "available_custom_settings": false
        }
      },
      {
        "retrievable": true,
        "type": "devices.capabilities.range",
        "state": {"instance": "brightness", "value": 100},
        "parameters": {
          "instance": "brightness",
          "name": "яркость",
          "unit": "unit.percent",
          "random_access": true,
          "looped": false,
          "range": {"min": 1, "max": 100, "precision": 1}
        }
      }
    ],
    "properties": []
  },
  "light/light_multicolor": {
    "type": "devices.types.light",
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
        "type": "devices.capabilities.color_setting",
        "state": {
          "instance": "color",
          "value": {
            "id": "warm_white",
            "name": "Теплый белый",
            "type": "white",
            "value": {"h": 33, "s": 49, "v": 100}
          }
        },
        "parameters": {
          "instance": "color",
          "name": "цвет",
          "palette": [
            {"id": "soft_white", "name": "Мягкий белый", "type": "white", "value": {"h": 32, "s": 67, "v": 100}},
            {"id": "warm_white", "name": "Теплый белый", "type": "white", "value": {"h": 33, "s": 49, "v": 100}},
            {"id": "white", "name": "Белый", "type": "white", "value": {"h": 33, "s": 28, "v": 100}},
            {"id": "daylight", "name": "Дневной белый", "type": "white", "value": {"h": 36, "s": 35, "v": 97}},
            {"id": "cold_white", "name": "Холодный белый", "type": "white", "value": {"h": 222, "s": 4, "v": 98}},
            {"id": "red", "name": "Красный", "type": "multicolor", "value": {"h": 0, "s": 65, "v": 100}},
            {"id": "coral", "name": "Коралловый", "type": "multicolor", "value": {"h": 8, "s": 55, "v": 98}},
            {"id": "orange", "name": "Оранжевый", "type": "multicolor", "value": {"h": 25, "s": 70, "v": 100}},
            {"id": "yellow", "name": "Желтый", "type": "multicolor", "value": {"h": 40, "s": 70, "v": 100}},
            {"id": "lime", "name": "Салатовый", "type": "multicolor", "value": {"h": 73, "s": 96, "v": 100}},
            {"id": "green", "name": "Зеленый", "type": "multicolor", "value": {"h": 120, "s": 55, "v": 90}},
            {"id": "emerald", "name": "Изумрудный", "type": "multicolor", "value": {"h": 160, "s": 80, "v": 90}},
            {"id": "turquoise", "name": "Бирюзовый", "type": "multicolor", "value": {"h": 180, "s": 80, "v": 90}},
            {"id": "cyan", "name": "Голубой", "type": "multicolor", "value": {"h": 190, "s": 60, "v": 100}},
            {"id": "blue", "name": "Синий", "type": "multicolor", "value": {"h": 225, "s": 55, "v": 90}},
            {"id": "moonlight", "name": "Лунный", "type": "multicolor", "value": {"h": 231, "s": 10, "v": 100}},
            {"id": "lavender", "name": "Сиреневый", "type": "multicolor", "value": {"h": 255, "s": 55, "v": 90}},
            {"id": "violet", "name": "Фиолетовый", "type": "multicolor", "value": {"h": 270, "s": 55, "v": 90}},
            {"id": "purple", "name": "Пурпурный", "type": "multicolor", "value": {"h": 300, "s": 70, "v": 90}},
            {"id": "orchid", "name": "Розовый", "type": "multicolor", "value": {"h": 305, "s": 50, "v": 90}},
            {"id": "raspberry", "name": "Малиновый", "type": "multicolor", "value": {"h": 345, "s": 70, "v": 90}},
            {"id": "mauve", "name": "Лиловый", "type": "multicolor", "value": {"h": 340, "s": 45, "v": 90}}
          ],
          "custom_palette": null,
          "scenes": [],
          "custom_scenes": null,
          "available_custom_settings": false
        }
      },
      {
        "retrievable": true,
        "type": "devices.capabilities.range",
        "state": {"instance": "brightness", "value": 1},
        "parameters": {
          "instance": "brightness",
          "name": "яркость",
          "unit": "unit.percent",
          "random_access": true,
          "looped": false,
          "range": {"min": 1, "max": 100, "precision": 1}
        }
      }
    ],
    "properties": []
  },
  "light/scenes": {
    "type": "devices.types.switch",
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
        "type": "devices.capabilities.color_setting",
        "state": {"instance": "scene", "value": {"id": "movie", "name": "Кино"}},
        "parameters": {
          "instance": "color",
          "name": "цвет",
          "palette": null,
          "custom_palette": null,
          "scenes": [
            {"id": "movie", "name": "Кино"},
            {"id": "night", "name": "Ночь"},
            {"id": "rest", "name": "Отдых"},
            {"id": "reading", "name": "Чтение"}
          ],
          "custom_scenes": null,
          "available_custom_settings": false
        }
      }
    ],
    "properties": []
  },
  "light/issue465": {
    "type": "devices.types.light",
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
        "type": "devices.capabilities.color_setting",
        "state": {"instance": "color", "value": {"id": "", "name": "", "type": "white", "value": 3012}},
        "parameters": {
          "instance": "color",
          "name": "цвет",
          "palette": [
            {"id": "soft_white", "name": "Мягкий белый", "type": "white", "value": {"h": 32, "s": 67, "v": 100}},
            {"id": "warm_white", "name": "Теплый белый", "type": "white", "value": {"h": 33, "s": 49, "v": 100}},
            {"id": "white", "name": "Белый", "type": "white", "value": {"h": 33, "s": 28, "v": 100}},
            {"id": "daylight", "name": "Дневной белый", "type": "white", "value": {"h": 36, "s": 35, "v": 97}},
            {"id": "cold_white", "name": "Холодный белый", "type": "white", "value": {"h": 222, "s": 4, "v": 98}}
          ],
          "custom_palette": null,
          "scenes": [],
          "custom_scenes": null,
          "available_custom_settings": false,
          "temperature_k": {"min": 2000, "max": 6500}
        }
      },
      {
        "reportable": true,
        "retrievable": true,
        "type": "devices.capabilities.range",
        "state": {"instance": "brightness", "value": 3},
        "parameters": {
          "instance": "brightness",
          "name": "яркость",
          "unit": "unit.percent",
          "random_access": true,
          "looped": false,
          "range": {"min": 1, "max": 100, "precision": 1}
        }
      }
    ],
    "properties": []
  },
  "light/issue711": {
    "type": "devices.types.light",
    "capabilities": [
      {
        "reportable": true,
        "retrievable": true,
        "type": "devices.capabilities.on_off",
        "state_changed_at": 1761939645.3040287,
        "last_updated": 1761977954.1980345,
        "parameters": {"split": false},
        "state": {"instance": "on", "value": false}
      },
      {
        "reportable": true,
        "retrievable": false,
        "type": "devices.capabilities.zigbee_node",
        "state_changed_at": 1761978012.2432792,
        "last_updated": 1761978012.2432792,
        "parameters": {"type": "router"},
        "state": {"value": {"signal_quality": {"status": "ok", "lqi": 75, "rssi": -74}}}
      }
    ],
    "properties": [
      {
        "type": "devices.properties.float",
        "retrievable": false,
        "reportable": true,
        "parameters": {
          "instance": "power",
          "name": "потребляемая мощность",
          "unit": "unit.watt",
          "range": {"min": 0, "max": 3500, "precision": 0.1}
        },
        "state": {"percent": null, "status": null, "value": 0},
        "state_changed_at": "2025-10-31T19:40:46Z",
        "last_updated": "2025-11-01T05:38:23Z"
      }
    ]
  },
  "light/strip": {
    "type": "devices.types.light.strip",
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
        "type": "devices.capabilities.color_setting",
        "state": {"instance": "scene", "value": {"id": "romance", "steps": null}},
        "parameters": {
          "instance": "color",
          "name": "цвет",
          "palette": [
            {"id": "soft_white", "name": "Мягкий белый", "type": "white", "value": {"h": 32, "s": 67, "v": 100}},
            {"id": "warm_white", "name": "Теплый белый", "type": "white", "value": {"h": 33, "s": 49, "v": 100}},
            {"id": "white", "name": "Белый", "type": "white", "value": {"h": 33, "s": 28, "v": 100}},
            {"id": "daylight", "name": "Дневной белый", "type": "white", "value": {"h": 36, "s": 35, "v": 97}},
            {"id": "cold_white", "name": "Холодный белый", "type": "white", "value": {"h": 222, "s": 4, "v": 98}},
            {"id": "red", "name": "Красный", "type": "multicolor", "value": {"h": 0, "s": 65, "v": 100}},
            {"id": "coral", "name": "Коралловый", "type": "multicolor", "value": {"h": 8, "s": 55, "v": 98}},
            {"id": "orange", "name": "Оранжевый", "type": "multicolor", "value": {"h": 25, "s": 70, "v": 100}},
            {"id": "yellow", "name": "Желтый", "type": "multicolor", "value": {"h": 40, "s": 70, "v": 100}},
            {"id": "lime", "name": "Салатовый", "type": "multicolor", "value": {"h": 73, "s": 96, "v": 100}},
            {"id": "green", "name": "Зеленый", "type": "multicolor", "value": {"h": 120, "s": 55, "v": 90}},
            {"id": "emerald", "name": "Изумрудный", "type": "multicolor", "value": {"h": 160, "s": 80, "v": 90}},
            {"id": "turquoise", "name": "Бирюзовый", "type": "multicolor", "value": {"h": 180, "s": 80, "v": 90}},
            {"id": "cyan", "name": "Голубой", "type": "multicolor", "value": {"h": 190, "s": 60, "v": 100}},
            {"id": "blue", "name": "Синий", "type": "multicolor", "value": {"h": 225, "s": 55, "v": 90}},
            {"id": "moonlight", "name": "Лунный", "type": "multicolor", "value": {"h": 231, "s": 10, "v": 100}},
            {"id": "lavender", "name": "Сиреневый", "type": "multicolor", "value": {"h": 255, "s": 55, "v": 90}},
            {"id": "violet", "name": "Фиолетовый", "type": "multicolor", "value": {"h": 270, "s": 55, "v": 90}},
            {"id": "purple", "name": "Пурпурный", "type": "multicolor", "value": {"h": 300, "s": 70, "v": 90}},
            {"id": "orchid", "name": "Розовый", "type": "multicolor", "value": {"h": 305, "s": 50, "v": 90}},
            {"id": "raspberry", "name": "Малиновый", "type": "multicolor", "value": {"h": 345, "s": 70, "v": 90}},
            {"id": "mauve", "name": "Лиловый", "type": "multicolor", "value": {"h": 340, "s": 45, "v": 90}}
          ],
          "custom_palette": null,
          "scenes": [
            {"id": "sunrise", "name": "Рассвет"},
            {"id": "sunset", "name": "Закат"},
            {"id": "circadian", "name": "Циркадный"},
            {"id": "party", "name": "Вечеринка"},
            {"id": "gaming", "name": "Игра"},
            {"id": "night", "name": "Вечерний"},
            {"id": "romance", "name": "Романтика"},
            {"id": "candle", "name": "Свеча"},
            {"id": "northern", "name": "Северное сияние"},
            {"id": "reading", "name": "Чтение"}
          ],
          "custom_scenes": null,
          "custom_scenes_available": true,
          "color_model": "hsv",
          "temperature_k": {"min": 2700, "max": 6500}
        }
      },
      {
        "reportable": true,
        "retrievable": true,
        "type": "devices.capabilities.range",
        "state": {"instance": "brightness", "value": 99},
        "parameters": {
          "instance": "brightness",
          "name": "яркость",
          "unit": "unit.percent",
          "random_access": true,
          "looped": false,
          "range": {"min": 1, "max": 100, "precision": 1}
        }
      }
    ],
    "properties": []
  },
  "light/energy": {
    "type": "devices.types.light.ceiling",
    "state": "online",
    "capabilities": [
      {
        "reportable": true,
        "retrievable": true,
        "type": "devices.capabilities.on_off",
        "state": {"instance": "on", "value": false},
        "parameters": {"split": false},
        "can_be_deferred": true
      }
    ],
    "properties": [
      {
        "type": "devices.properties.float",
        "retrievable": true,
        "reportable": true,
        "parameters": {"instance": "power", "name": "потребляемая мощность", "unit": "unit.watt"},
        "state": {"percent": null, "status": null, "value": 0},
        "state_changed_at": "2026-06-27T01:43:01Z",
        "last_updated": "2026-06-27T07:09:08Z"
      },
      {
        "type": "devices.properties.float",
        "retrievable": true,
        "reportable": true,
        "parameters": {"instance": "electricity_meter", "name": "расход электричества", "unit": "unit.kilowatt_hour"},
        "state": {"percent": null, "status": null, "value": 0.001},
        "state_changed_at": "2026-06-26T20:28:03Z",
        "last_updated": "2026-06-27T07:09:08Z"
      }
    ]
  },
  "light/light_motion": {
    "type": "devices.types.light", "state": "online",
    "capabilities": [
      {
        "type": "devices.capabilities.on_off", "retrievable": true, "reportable": true, "parameters": {"split": false},
        "state": {"instance": "on", "value": true}
      },
      {
        "type": "devices.capabilities.range", "retrievable": true, "reportable": true,
        "parameters": {
          "instance": "brightness", "random_access": true, "looped": false, "unit": "unit.percent",
          "range": {"min": 1, "max": 100, "precision": 1}
        },
        "state": {"instance": "brightness", "value": 60}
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
      }
    ]
  },
  "light/brightness_remote": {
    "type": "devices.types.light", "state": "online",
    "capabilities": [
      {
        "type": "devices.capabilities.range", "retrievable": true, "reportable": true,
        "parameters": {
          "instance": "brightness", "random_access": true, "looped": false, "unit": "unit.percent",
          "range": {"min": 1, "max": 100, "precision": 1}
        },
        "state": {"instance": "brightness", "value": 60}
      }
    ],
    "properties": [
      {
        "type": "devices.properties.event", "retrievable": false, "reportable": true,
        "parameters": {
          "instance": "button", "events": [{"value": "click"}, {"value": "double_click"}, {"value": "long_press"}]
        },
        "state": null
      },
      {
        "type": "devices.properties.float", "retrievable": true, "reportable": true,
        "parameters": {"instance": "battery_level", "unit": "unit.percent"},
        "state": {"instance": "battery_level", "value": 85}
      }
    ]
  },
  "light/light_animation": {
    "type": "devices.types.light", "state": "online",
    "capabilities": [
      {
        "type": "devices.capabilities.on_off", "retrievable": true, "reportable": true, "parameters": {"split": false},
        "state": {"instance": "on", "value": true}
      },
      {
        "type": "devices.capabilities.color_setting", "retrievable": true, "reportable": true,
        "parameters": {
          "instance": "color", "custom_scenes_available": false, "color_model": "hsv",
          "temperature_k": {"min": 2700, "max": 6500},
          "palette": [{"id": "red", "type": "multicolor", "value": {"h": 0, "s": 100, "v": 100}}],
          "scenes": [
            {"id": "sunrise"}, {"id": "sunset"}, {"id": "circadian"}, {"id": "breath"}, {"id": "lava_lamp"},
            {"id": "summer"}, {"id": "pendulum"}, {"id": "night"}, {"id": "fire"}, {"id": "pulse"}, {"id": "rainbow"},
            {"id": "christmas"}, {"id": "romance"}, {"id": "northern"}, {"id": "reading"}, {"id": "miracle"},
            {"id": "christmas_tree"}
          ],
          "custom_palette": null, "custom_scenes": null
        },
        "state": {"instance": "color", "value": {"id": "red", "value": {"h": 0, "s": 100, "v": 100}}}
      },
      {
        "type": "devices.capabilities.color_animation", "retrievable": true, "reportable": true,
        "parameters": {"instance": "color_animation"}, "state": {"instance": "color_animation"}
      },
      {
        "type": "devices.capabilities.range", "retrievable": true, "reportable": true,
        "parameters": {
          "instance": "brightness", "random_access": true, "looped": false, "unit": "unit.percent",
          "range": {"min": 1, "max": 100, "precision": 1}
        },
        "state": {"instance": "brightness", "value": 60}
      },
      {
        "type": "devices.capabilities.toggle", "retrievable": true, "reportable": true,
        "parameters": {"instance": "controls_locked"}, "state": {"instance": "controls_locked", "value": false}
      },
      {"type": "devices.capabilities.ota", "retrievable": false, "reportable": true, "parameters": {}, "state": null},
      {
        "type": "devices.capabilities.matter_locality", "retrievable": false, "reportable": false, "parameters": {},
        "state": null
      }
    ],
    "properties": []
  },
  "light/light_illumination": {
    "type": "devices.types.light", "state": "online",
    "capabilities": [
      {
        "type": "devices.capabilities.on_off", "retrievable": true, "reportable": true, "parameters": {"split": false},
        "state": {"instance": "on", "value": true}
      },
      {
        "type": "devices.capabilities.color_setting", "retrievable": true, "reportable": true,
        "parameters": {
          "instance": "color", "custom_scenes_available": false, "color_model": "rgb",
          "temperature_k": {"min": 4500, "max": 4500},
          "palette": [{"id": "red", "type": "multicolor", "value": {"h": 0, "s": 100, "v": 100}}], "custom_palette": null,
          "custom_scenes": null
        },
        "state": {"instance": "color", "value": {"id": "red", "value": {"h": 0, "s": 100, "v": 100}}}
      },
      {
        "type": "devices.capabilities.range", "retrievable": true, "reportable": true,
        "parameters": {
          "instance": "brightness", "random_access": true, "looped": false, "unit": "unit.percent",
          "range": {"min": 1, "max": 100, "precision": 1}
        },
        "state": {"instance": "brightness", "value": 60}
      }
    ],
    "properties": [
      {
        "type": "devices.properties.float", "retrievable": true, "reportable": true,
        "parameters": {"instance": "illumination", "unit": "unit.illumination.lux"},
        "state": {"instance": "illumination", "value": 120}
      }
    ]
  },
  "light/light_button": {
    "type": "devices.types.light", "state": "online", "capabilities": [],
    "properties": [
      {
        "type": "devices.properties.event", "retrievable": false, "reportable": true,
        "parameters": {
          "instance": "button", "events": [{"value": "click"}, {"value": "double_click"}, {"value": "long_press"}]
        },
        "state": null
      }
    ]
  },
  "light/ceiling_temperature": {
    "type": "devices.types.light.ceiling", "state": "online",
    "capabilities": [
      {
        "type": "devices.capabilities.on_off", "retrievable": true, "reportable": true, "parameters": {"split": false},
        "state": {"instance": "on", "value": true}
      },
      {
        "type": "devices.capabilities.color_setting", "retrievable": true, "reportable": true,
        "parameters": {
          "instance": "color", "custom_scenes_available": false, "temperature_k": {"min": 2700, "max": 5600},
          "palette": [{"id": "red", "type": "multicolor", "value": {"h": 0, "s": 100, "v": 100}}],
          "scenes": [{"id": "sunrise"}, {"id": "sunset"}, {"id": "circadian"}], "custom_palette": null,
          "custom_scenes": null
        },
        "state": {"instance": "color", "value": {"id": "red", "value": {"h": 0, "s": 100, "v": 100}}}
      },
      {
        "type": "devices.capabilities.range", "retrievable": true, "reportable": true,
        "parameters": {
          "instance": "brightness", "random_access": true, "looped": false, "unit": "unit.percent",
          "range": {"min": 1, "max": 100, "precision": 1}
        },
        "state": {"instance": "brightness", "value": 60}
      }
    ],
    "properties": []
  },
  "light/garland": {
    "type": "devices.types.light.garland", "state": "online",
    "capabilities": [
      {
        "type": "devices.capabilities.on_off", "retrievable": true, "reportable": false, "parameters": {"split": false},
        "state": {"instance": "on", "value": true}
      }
    ],
    "properties": []
  },
  "light/lamp_animation": {
    "type": "devices.types.light.lamp", "state": "online",
    "capabilities": [
      {
        "type": "devices.capabilities.on_off", "retrievable": true, "reportable": true, "parameters": {"split": false},
        "state": {"instance": "on", "value": true}
      },
      {
        "type": "devices.capabilities.color_setting", "retrievable": true, "reportable": true,
        "parameters": {
          "instance": "color", "custom_scenes_available": false, "color_model": "hsv",
          "temperature_k": {"min": 2700, "max": 6500},
          "palette": [{"id": "red", "type": "multicolor", "value": {"h": 0, "s": 100, "v": 100}}],
          "scenes": [
            {"id": "sunrise"}, {"id": "sunset"}, {"id": "circadian"}, {"id": "breath"}, {"id": "lava_lamp"},
            {"id": "summer"}, {"id": "pendulum"}, {"id": "night"}, {"id": "fire"}, {"id": "pulse"}, {"id": "rainbow"},
            {"id": "christmas"}, {"id": "romance"}, {"id": "northern"}, {"id": "reading"}, {"id": "miracle"},
            {"id": "christmas_tree"}
          ],
          "custom_palette": null, "custom_scenes": null
        },
        "state": {"instance": "color", "value": {"id": "red", "value": {"h": 0, "s": 100, "v": 100}}}
      },
      {
        "type": "devices.capabilities.color_animation", "retrievable": true, "reportable": true,
        "parameters": {"instance": "color_animation"}, "state": {"instance": "color_animation"}
      },
      {
        "type": "devices.capabilities.range", "retrievable": true, "reportable": true,
        "parameters": {
          "instance": "brightness", "random_access": true, "looped": false, "unit": "unit.percent",
          "range": {"min": 1, "max": 100, "precision": 1}
        },
        "state": {"instance": "brightness", "value": 60}
      },
      {
        "type": "devices.capabilities.toggle", "retrievable": true, "reportable": true,
        "parameters": {"instance": "controls_locked"}, "state": {"instance": "controls_locked", "value": false}
      },
      {"type": "devices.capabilities.ota", "retrievable": false, "reportable": true, "parameters": {}, "state": null},
      {
        "type": "devices.capabilities.matter_locality", "retrievable": false, "reportable": false, "parameters": {},
        "state": null
      }
    ],
    "properties": []
  },
  "light/lamp_color": {
    "type": "devices.types.light.lamp", "state": "online",
    "capabilities": [
      {
        "type": "devices.capabilities.on_off", "retrievable": true, "reportable": true, "parameters": {"split": false},
        "state": {"instance": "on", "value": true}
      },
      {
        "type": "devices.capabilities.color_setting", "retrievable": true, "reportable": true,
        "parameters": {
          "instance": "color", "custom_scenes_available": true, "color_model": "hsv",
          "temperature_k": {"min": 2700, "max": 6500},
          "palette": [{"id": "red", "type": "multicolor", "value": {"h": 0, "s": 100, "v": 100}}],
          "scenes": [
            {"id": "sunrise"}, {"id": "sunset"}, {"id": "circadian"}, {"id": "party"}, {"id": "snake"}, {"id": "gaming"},
            {"id": "night"}, {"id": "christmas"}, {"id": "romance"}, {"id": "candle"}, {"id": "northern"}, {"id": "fairy"},
            {"id": "reading"}, {"id": "miracle"}
          ],
          "custom_palette": null, "custom_scenes": null
        },
        "state": {"instance": "scene", "value": {"id": "sunrise"}}
      },
      {
        "type": "devices.capabilities.range", "retrievable": true, "reportable": true,
        "parameters": {
          "instance": "brightness", "random_access": true, "looped": false, "unit": "unit.percent",
          "range": {"min": 1, "max": 100, "precision": 1}
        },
        "state": {"instance": "brightness", "value": 60}
      }
    ],
    "properties": [
      {
        "type": "devices.properties.float", "retrievable": false, "reportable": true,
        "parameters": {"instance": "signal_level", "unit": "unit.percent"}, "state": null
      }
    ]
  },
  "light/sconce": {
    "type": "devices.types.light.sconce", "state": "online",
    "capabilities": [
      {
        "type": "devices.capabilities.on_off", "retrievable": true, "reportable": true, "parameters": {"split": false},
        "state": {"instance": "on", "value": true}
      },
      {
        "type": "devices.capabilities.color_setting", "retrievable": true, "reportable": true,
        "parameters": {
          "instance": "color", "custom_scenes_available": false, "temperature_k": {"min": 2700, "max": 6500},
          "palette": [{"id": "red", "type": "multicolor", "value": {"h": 0, "s": 100, "v": 100}}],
          "scenes": [{"id": "sunrise"}, {"id": "sunset"}, {"id": "circadian"}], "custom_palette": null,
          "custom_scenes": null
        },
        "state": {"instance": "color", "value": {"id": "red", "value": {"h": 0, "s": 100, "v": 100}}}
      },
      {
        "type": "devices.capabilities.range", "retrievable": true, "reportable": true,
        "parameters": {
          "instance": "brightness", "random_access": true, "looped": false, "unit": "unit.percent",
          "range": {"min": 1, "max": 100, "precision": 1}
        },
        "state": {"instance": "brightness", "value": 60}
      }
    ],
    "properties": []
  },
  "light/strip_pause": {
    "type": "devices.types.light.strip", "state": "online",
    "capabilities": [
      {
        "type": "devices.capabilities.on_off", "retrievable": true, "reportable": true, "parameters": {"split": false},
        "state": {"instance": "on", "value": true}
      },
      {
        "type": "devices.capabilities.color_setting", "retrievable": true, "reportable": true,
        "parameters": {
          "instance": "color", "custom_scenes_available": false, "color_model": "rgb",
          "temperature_k": {"min": 4500, "max": 4500},
          "palette": [{"id": "red", "type": "multicolor", "value": {"h": 0, "s": 100, "v": 100}}],
          "scenes": [
            {"id": "party"}, {"id": "garland"}, {"id": "night"}, {"id": "ocean"}, {"id": "romance"}, {"id": "candle"},
            {"id": "siren"}, {"id": "alarm"}, {"id": "fantasy"}
          ],
          "custom_palette": null, "custom_scenes": null
        },
        "state": {"instance": "color", "value": {"id": "red", "value": {"h": 0, "s": 100, "v": 100}}}
      },
      {
        "type": "devices.capabilities.range", "retrievable": true, "reportable": true,
        "parameters": {
          "instance": "brightness", "random_access": true, "looped": false, "unit": "unit.percent",
          "range": {"min": 1, "max": 100, "precision": 1}
        },
        "state": {"instance": "brightness", "value": 60}
      },
      {
        "type": "devices.capabilities.toggle", "retrievable": false, "reportable": false,
        "parameters": {"instance": "pause"}, "state": null
      }
    ],
    "properties": []
  },
  "light/strip_on_off": {
    "type": "devices.types.light.strip", "state": "online",
    "capabilities": [
      {
        "type": "devices.capabilities.on_off", "retrievable": true, "reportable": true, "parameters": {"split": false},
        "state": {"instance": "on", "value": true}
      },
      {
        "type": "devices.capabilities.identify", "retrievable": false, "reportable": false,
        "parameters": {"instance": "identify", "time_range_sec": {"min": 0, "max": 65535, "precision": 0}}, "state": null
      },
      {
        "type": "devices.capabilities.zigbee_node", "retrievable": false, "reportable": true, "parameters": {},
        "state": null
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
    "light/light_white": [
        "light:device_light",
    ],
    "light/light_multicolor": [
        "light:device_light",
    ],
    "light/scenes": [
        "light:device_light",
    ],
    "light/issue465": [
        "light:device_light",
    ],
    "light/issue711": [
        "light:device_light",
        "sensor:device_float_power",
    ],
    "light/strip": [
        "light:device_light",
    ],
    "light/energy": [
        "light:device_light",
        "sensor:device_float_electricity_meter",
        "sensor:device_float_power",
    ],
    "light/light_motion": [
        "binary_sensor:device_event_motion",
        "light:device_light",
    ],
    "light/brightness_remote": [
        "event:device_event_button",
        "number:device_range_brightness",
        "sensor:device_float_battery_level",
    ],
    "light/light_animation": [
        "light:device_light",
        "switch:device_toggle_controls_locked",
    ],
    "light/light_illumination": [
        "light:device_light",
        "sensor:device_float_illumination",
    ],
    "light/light_button": [
        "event:device_event_button",
    ],
    "light/ceiling_temperature": [
        "light:device_light",
    ],
    "light/garland": [
        "light:device_light",
    ],
    "light/lamp_animation": [
        "light:device_light",
        "switch:device_toggle_controls_locked",
    ],
    "light/lamp_color": ["light:device_light", "sensor:device_float_signal_level"],
    "light/sconce": [
        "light:device_light",
    ],
    "light/strip_pause": [
        "light:device_light",
        "switch:device_toggle_pause",
    ],
    "light/strip_on_off": [
        "button:device_identify",
        "light:device_light",
        "sensor:device_float_signal_level",
    ],
}

SYNTHETIC_DEVICES = json.loads(r"""
{
  "relative_brightness": [
    {
      "type": "devices.types.light",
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
            "instance": "brightness",
            "random_access": false,
            "unit": "unit.percent",
            "range": {"min": 0, "max": 100, "precision": 1}
          },
          "state": {"instance": "brightness", "value": 50}
        }
      ],
      "properties": []
    },
    [
      "light:device_light",
      "button:device_range_brightness_increase",
      "button:device_range_brightness_decrease"
    ]
  ],
  "rgb_light": [
    {
      "type": "devices.types.light",
      "capabilities": [
        {
          "type": "devices.capabilities.on_off",
          "retrievable": true,
          "parameters": {"instance": "on", "split": false},
          "state": {"instance": "on", "value": true}
        },
        {
          "type": "devices.capabilities.color_setting",
          "retrievable": true,
          "parameters": {"instance": "rgb", "color_model": "rgb"},
          "state": {"instance": "rgb", "value": 16711680}
        }
      ],
      "properties": []
    },
    [
      "light:device_light"
    ]
  ],
  "temperature_light": [
    {
      "type": "devices.types.light",
      "capabilities": [
        {
          "type": "devices.capabilities.on_off",
          "retrievable": true,
          "parameters": {"instance": "on", "split": false},
          "state": {"instance": "on", "value": true}
        },
        {
          "type": "devices.capabilities.color_setting",
          "retrievable": true,
          "parameters": {"instance": "temperature_k", "temperature_k": {"min": 2700, "max": 6500}},
          "state": {"instance": "temperature_k", "value": 3000}
        }
      ],
      "properties": []
    },
    [
      "light:device_light"
    ]
  ],
  "light_without_power": [
    {
      "type": "devices.types.light",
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
        }
      ],
      "properties": []
    },
    [
      "number:device_range_brightness"
    ]
  ],
  "light_with_scene": [
    {
      "type": "devices.types.light",
      "capabilities": [
        {
          "type": "devices.capabilities.on_off",
          "retrievable": true,
          "parameters": {"instance": "on", "split": false},
          "state": {"instance": "on", "value": true}
        },
        {
          "type": "devices.capabilities.color_setting",
          "retrievable": true,
          "parameters": {"instance": "scene", "color_scene": {"scenes": [{"id": "reading"}]}},
          "state": {"instance": "scene", "value": "reading"}
        }
      ],
      "properties": []
    },
    [
      "light:device_light"
    ]
  ]
}
""")

STATE_CHECKS = {
    "light/light_white": {
        "device_light": {
            "is_on": True,
            "brightness": 255,
            "hs_color": (33, 28),
        },
    },
    "light/light_multicolor": {
        "device_light": {"is_on": True, "brightness": 3, "hs_color": (33, 49)},
    },
    "light/issue465": {
        "device_light": {"color_temp_kelvin": 3012},
    },
}


class TestLight(DeviceTestCase):
    async def test_release_devices(self) -> None:
        await self.check_release_devices(RELEASE_DEVICES, EXPECTED_RELEASE)

    async def test_missing_states(self) -> None:
        await self.check_missing_states(RELEASE_DEVICES, EXPECTED_RELEASE)

    async def test_synthetic_devices(self) -> None:
        await self.check_synthetic_devices(SYNTHETIC_DEVICES)

    async def test_release_states(self) -> None:
        await self.check_release_states(RELEASE_DEVICES, STATE_CHECKS)

    async def test_scene_light_actions(self) -> None:
        entities = await create_entities(RELEASE_DEVICES["light/scenes"], True)
        light = entities["light"][0]
        self.assertEqual(light.effect, "Кино")
        self.assertIn(LightEntityFeature.EFFECT, light.supported_features)
        light.async_send = AsyncMock()

        await light.async_turn_on(effect="Ночь")
        light.async_send.assert_awaited_once_with(
            [
                {
                    "type": "devices.capabilities.on_off",
                    "state": {"instance": "on", "value": True},
                },
                {
                    "type": "devices.capabilities.color_setting",
                    "state": {"instance": "scene", "value": "night"},
                },
            ]
        )
