"""Entity layout and behavior tests for station devices."""

import json
from unittest.mock import AsyncMock

from homeassistant.components.light import ColorMode

from tests.common import DeviceTestCase, capability, create_entities, device

RELEASE_DEVICES = json.loads(r"""
{
  "station/station3_device": {
    "type": "devices.types.smart_speaker.yandex.station.orion",
    "state": "online",
    "capabilities": [
      {
        "reportable": true,
        "retrievable": true,
        "type": "devices.capabilities.color_setting",
        "state": {"instance": "scene", "value": {"id": "inactive", "name": "Неактивный"}},
        "parameters": {
          "instance": "color",
          "name": "цвет",
          "palette": [
            {"id": "red", "name": "Красный", "type": "multicolor", "value": {"h": 0, "s": 65, "v": 100}},
            {"id": "blue", "name": "Синий", "type": "multicolor", "value": {"h": 225, "s": 55, "v": 90}}
          ],
          "custom_palette": null,
          "scenes": [
            {"id": "night", "name": "Ночь"},
            {"id": "candle", "name": "Свеча"},
            {"id": "polar_lights", "name": "Северное Сияние"},
            {"id": "sunset", "name": "Закат"}
          ],
          "custom_scenes": null,
          "available_custom_settings": false,
          "temperature_k": {"min": 1000, "max": 9000}
        }
      },
      {
        "reportable": true,
        "retrievable": true,
        "type": "devices.capabilities.color_animation",
        "state": {
          "instance": "color_animation",
          "value": {
            "current_animation_type": "scene",
            "animations": {
              "color": {
                "variant": "orchid",
                "internal_state": {"instance": "hsv", "value": {"h": 325, "s": 96, "v": 100}}
              },
              "scene": {
                "variant": "candle",
                "variants": [
                  {"id": "night", "options": []},
                  {"id": "candle", "options": [{"instance": "sound", "enabled": false}]},
                  {"id": "polar_lights", "options": []}
                ]
              }
            }
          }
        },
        "parameters": {"instance": "color_animation", "animations": {}}
      },
      {
        "reportable": true,
        "retrievable": true,
        "type": "devices.capabilities.range",
        "state": {"instance": "brightness", "value": 33},
        "parameters": {
          "instance": "brightness",
          "name": "яркость",
          "unit": "unit.percent",
          "random_access": true,
          "looped": false,
          "range": {"min": 1, "max": 100, "precision": 1}
        }
      },
      {
        "reportable": true,
        "retrievable": true,
        "type": "devices.capabilities.toggle",
        "state": {"instance": "backlight", "value": true},
        "parameters": {"instance": "backlight", "name": "подсветка"}
      }
    ],
    "properties": [],
    "quasar_info": {"device_id": "station", "platform": "orion"}
  }
}
""")

EXPECTED_RELEASE = {
    "station/station3_device": [
        "binary_sensor:station_local_connection",
        "light:device_light",
        "media_player:station",
        "sensor:station_alice_state",
    ],
}

SYNTHETIC_DEVICES = json.loads(r"""
{
  "station_backlight_toggle_only": [{"type": "devices.types.smart_speaker.yandex.station.mini", "capabilities": [{"type": "devices.capabilities.toggle", "retrievable": true, "parameters": {"instance": "backlight"}, "state": {"instance": "backlight", "value": false}}], "properties": [], "quasar_info": {"device_id": "station", "platform": "yandexmini"}}, ["media_player:station", "sensor:station_alice_state", "binary_sensor:station_local_connection", "switch:device_toggle_backlight"]]
}
""")


class TestStation(DeviceTestCase):
    async def test_release_devices(self) -> None:
        await self.check_release_devices(RELEASE_DEVICES, EXPECTED_RELEASE)

    async def test_missing_states(self) -> None:
        await self.check_missing_states(RELEASE_DEVICES, EXPECTED_RELEASE)

    async def test_synthetic_devices(self) -> None:
        await self.check_synthetic_devices(SYNTHETIC_DEVICES)

    async def test_station_backlight_actions(self) -> None:
        entities = await create_entities(
            RELEASE_DEVICES["station/station3_device"], True
        )
        light = entities["light"][0]
        self.assertTrue(light.is_on)
        self.assertEqual(light.brightness, 84)
        self.assertEqual(light.supported_color_modes, {ColorMode.BRIGHTNESS})
        light.async_send = AsyncMock()

        await light.async_turn_on(brightness=128)
        light.async_send.assert_awaited_once_with(
            [
                {
                    "type": "devices.capabilities.toggle",
                    "state": {"instance": "backlight", "value": True},
                },
                {
                    "type": "devices.capabilities.range",
                    "state": {"instance": "brightness", "value": 50},
                },
            ]
        )

        light.async_send.reset_mock()
        await light.async_turn_off()
        light.async_send.assert_awaited_once_with(
            [
                {
                    "type": "devices.capabilities.toggle",
                    "state": {"instance": "backlight", "value": False},
                }
            ]
        )

    async def test_auth_modes(self) -> None:
        for quasar in (False, True):
            with self.subTest(quasar=quasar):
                await self.assert_layout(
                    device(
                        "smart_speaker.yandex.station.mini",
                        [
                            capability("alarm", "alarm", None),
                            capability("audio_player", "audio_player", None),
                        ],
                        quasar_info={"device_id": "station", "platform": "yandexmini"},
                    ),
                    (
                        "media_player:station binary_sensor:station_local_connection "
                        "sensor:station_alice_state"
                        + (" calendar:station_calendar" if quasar else "")
                    ),
                    quasar,
                )
                await self.assert_layout(
                    device(
                        "camera",
                        [
                            capability(
                                "video_stream", "get_stream", None, protocols=["hls"]
                            )
                        ],
                    ),
                    "camera:device_camera" if quasar else "",
                    quasar,
                )
