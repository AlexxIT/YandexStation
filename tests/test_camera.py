"""Entity layout tests for camera devices."""

import json
from unittest.mock import AsyncMock

from tests.common import DeviceTestCase, create_entities

# Export-derived fixtures: device metadata only, with synthetic states.
RELEASE_DEVICES = json.loads(r"""
{
  "camera/hls_motion": {
    "type": "devices.types.camera", "state": "online",
    "capabilities": [
      {
        "type": "devices.capabilities.video_stream", "retrievable": false, "reportable": false,
        "parameters": {"protocols": ["hls"]}, "state": null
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
        "state": null
      }
    ]
  },
  "camera/hls": {
    "type": "devices.types.camera", "state": "online",
    "capabilities": [
      {
        "type": "devices.capabilities.video_stream", "retrievable": false, "reportable": false,
        "parameters": {"protocols": ["hls"]}, "state": null
      }
    ],
    "properties": []
  },
  "camera/yandex_mike": {
    "type": "devices.types.camera.yandex.mike", "state": "online",
    "capabilities": [
      {
        "type": "devices.capabilities.range", "retrievable": false, "reportable": true,
        "parameters": {"instance": "camera_tilt", "random_access": false, "looped": false, "unit": ""}, "state": null
      },
      {
        "type": "devices.capabilities.range", "retrievable": false, "reportable": true,
        "parameters": {"instance": "camera_pan", "random_access": false, "looped": false, "unit": ""}, "state": null
      },
      {
        "type": "devices.capabilities.mode", "retrievable": true, "reportable": false,
        "parameters": {
          "instance": "video_resolution",
          "modes": [
            {"value": "video_resolution_auto"}, {"value": "video_resolution_1440"}, {"value": "video_resolution_1080"},
            {"value": "video_resolution_480"}
          ]
        },
        "state": {"instance": "video_resolution", "value": "video_resolution_auto"}
      },
      {
        "type": "devices.capabilities.toggle", "retrievable": true, "reportable": true,
        "parameters": {"instance": "camera_sw_mute"}, "state": {"instance": "camera_sw_mute", "value": false}
      },
      {
        "type": "devices.capabilities.video_stream", "retrievable": false, "reportable": false,
        "parameters": {"protocols": ["whip"]}, "state": null
      },
      {
        "type": "devices.capabilities.ptz_memory", "retrievable": false, "reportable": false,
        "parameters": {"instance": "ptz_memory"}, "state": {"instance": "ptz_memory"}
      },
      {
        "type": "devices.capabilities.ptz_calibration", "retrievable": false, "reportable": true,
        "parameters": {"instance": "ptz_calibration"}, "state": {"instance": "ptz_calibration"}
      }
    ],
    "properties": [
      {
        "type": "devices.properties.event", "retrievable": false, "reportable": true,
        "parameters": {
          "instance": "camera_hw_mute", "events": [{"value": "hw_mute_enabled"}, {"value": "hw_mute_disabled"}]
        },
        "state": null
      },
      {
        "type": "devices.properties.event", "retrievable": false, "reportable": true,
        "parameters": {"instance": "noise", "events": [{"value": "unidentified"}]}, "state": null
      },
      {
        "type": "devices.properties.event", "retrievable": false, "reportable": true,
        "parameters": {
          "instance": "motion",
          "events": [
            {"value": "detected"}, {"value": "not_detected_within_1m"}, {"value": "not_detected_within_2m"},
            {"value": "not_detected_within_5m"}, {"value": "not_detected_within_10m"}
          ]
        },
        "state": null
      },
      {
        "type": "devices.properties.event", "retrievable": false, "reportable": true,
        "parameters": {
          "instance": "video_detection",
          "events": [
            {"value": "human_present"}, {"value": "human_not_present"}, {"value": "not_present_within_1m"},
            {"value": "not_present_within_2m"}, {"value": "not_present_within_5m"}, {"value": "not_present_within_10m"},
            {"value": "not_present_within_30m"}
          ]
        },
        "state": null
      }
    ],
    "quasar_info": {"device_id": "station", "platform": "mike"}
  },
  "camera/intercom": {
    "type": "devices.types.openable.intercom", "state": "online",
    "capabilities": [
      {
        "type": "devices.capabilities.on_off", "retrievable": true, "reportable": true, "parameters": {"split": false},
        "state": {"instance": "on", "value": true}
      },
      {
        "type": "devices.capabilities.video_stream", "retrievable": false, "reportable": false,
        "parameters": {"protocols": ["hls"]}, "state": null
      },
      {"type": "devices.capabilities.voip", "retrievable": false, "reportable": false, "parameters": {}, "state": null}
    ],
    "properties": []
  }
}
""")

EXPECTED_RELEASE = {
    "camera/hls_motion": [
        "binary_sensor:device_event_motion",
        "camera:device_camera",
    ],
    "camera/hls": [
        "camera:device_camera",
    ],
    "camera/yandex_mike": [
        "binary_sensor:device_event_camera_hw_mute",
        "binary_sensor:device_event_motion",
        "binary_sensor:device_event_video_detection",
        "button:device_range_camera_pan_decrease",
        "button:device_range_camera_pan_increase",
        "button:device_range_camera_tilt_decrease",
        "button:device_range_camera_tilt_increase",
        "event:device_event_noise",
        "select:device_mode_video_resolution",
        "switch:device_toggle_camera_sw_mute",
    ],
    "camera/intercom": [
        "camera:device_camera",
    ],
}


class TestCamera(DeviceTestCase):
    async def test_release_devices(self) -> None:
        await self.check_release_devices(RELEASE_DEVICES, EXPECTED_RELEASE)

    async def test_missing_states(self) -> None:
        await self.check_missing_states(RELEASE_DEVICES, EXPECTED_RELEASE)

    async def test_camera_controls(self) -> None:
        entities = await create_entities(RELEASE_DEVICES["camera/yandex_mike"], True)
        controls = {
            entity.unique_id: entity for group in entities.values() for entity in group
        }

        for instance, direction, value in (
            ("camera_pan", "increase", 1),
            ("camera_pan", "decrease", -1),
            ("camera_tilt", "increase", 1),
            ("camera_tilt", "decrease", -1),
        ):
            with self.subTest(instance=instance, direction=direction):
                button = controls[f"device_range_{instance}_{direction}"]
                button.async_send = AsyncMock()
                await button.async_press()
                button.async_send.assert_awaited_once_with(
                    [
                        {
                            "type": "devices.capabilities.range",
                            "state": {
                                "instance": instance,
                                "value": value,
                                "relative": True,
                            },
                        }
                    ]
                )

        mute = controls["device_toggle_camera_sw_mute"]
        mute.async_send = AsyncMock()
        await mute.async_turn_on()
        mute.async_send.assert_awaited_once_with(
            [
                {
                    "type": "devices.capabilities.toggle",
                    "state": {"instance": "camera_sw_mute", "value": True},
                }
            ]
        )
