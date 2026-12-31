"""Entity layout tests for camera devices."""

import json

from tests.common import DeviceTestCase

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
        "binary_sensor:device_event_motion",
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
