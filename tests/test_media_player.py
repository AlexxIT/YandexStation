"""Entity layout and behavior tests for media_player devices."""

import json
from unittest.mock import AsyncMock

from homeassistant.components.media_player import MediaPlayerEntityFeature

from tests.common import DeviceTestCase, create_entities

RELEASE_DEVICES = json.loads(r"""
{
  "media_player/tv_rf": {
    "type": "devices.types.media_device.tv",
    "state": "online",
    "capabilities": [
      {"retrievable": false, "type": "devices.capabilities.on_off", "state": null, "parameters": {"split": false}},
      {
        "retrievable": false,
        "type": "devices.capabilities.range",
        "state": null,
        "parameters": {"instance": "volume", "name": "громкость", "unit": "", "random_access": false, "looped": false}
      },
      {
        "retrievable": false,
        "type": "devices.capabilities.range",
        "state": null,
        "parameters": {"instance": "channel", "name": "канал", "unit": "", "random_access": true, "looped": true}
      },
      {
        "retrievable": false,
        "type": "devices.capabilities.mode",
        "state": null,
        "parameters": {
          "instance": "input_source",
          "name": "источник сигнала",
          "modes": [{"value": "one", "name": "Один"}, {"value": "two", "name": "Два"}]
        }
      },
      {
        "retrievable": false,
        "type": "devices.capabilities.toggle",
        "state": null,
        "parameters": {"instance": "mute", "name": "без звука"}
      },
      {
        "retrievable": false,
        "type": "devices.capabilities.toggle",
        "state": null,
        "parameters": {"instance": "pause", "name": "пауза"}
      }
    ],
    "properties": []
  },
  "media_player/tv_lg": {
    "type": "devices.types.media_device.tv",
    "state": "online",
    "capabilities": [
      {
        "retrievable": true,
        "type": "devices.capabilities.on_off",
        "state": {"instance": "on", "value": true},
        "parameters": {"split": false}
      },
      {
        "retrievable": false,
        "type": "devices.capabilities.range",
        "state": null,
        "parameters": {
          "instance": "volume",
          "name": "громкость",
          "unit": "",
          "random_access": true,
          "looped": false,
          "range": {"min": -100, "max": 100, "precision": 1}
        }
      },
      {
        "retrievable": false,
        "type": "devices.capabilities.range",
        "state": null,
        "parameters": {"instance": "channel", "name": "канал", "unit": "", "random_access": true, "looped": false}
      },
      {
        "retrievable": false,
        "type": "devices.capabilities.toggle",
        "state": null,
        "parameters": {"instance": "mute", "name": "без звука"}
      },
      {
        "retrievable": false,
        "type": "devices.capabilities.toggle",
        "state": null,
        "parameters": {"instance": "pause", "name": "пауза"}
      }
    ],
    "properties": []
  }
}
""")

EXPECTED_RELEASE = {
    "media_player/tv_rf": [
        "media_player:device_media_player",
    ],
    "media_player/tv_lg": [
        "media_player:device_media_player",
    ],
}

SYNTHETIC_DEVICES = json.loads(r"""
{
  "tv_relative_channel": [{"type": "devices.types.media_device.tv", "capabilities": [{"type": "devices.capabilities.range", "retrievable": true, "parameters": {"instance": "channel", "random_access": false, "unit": "unit.percent", "range": {"min": 0, "max": 100, "precision": 1}}, "state": {"instance": "channel", "value": 50}}, {"type": "devices.capabilities.range", "retrievable": true, "parameters": {"instance": "volume", "random_access": false, "unit": "unit.percent", "range": {"min": 0, "max": 100, "precision": 1}}, "state": {"instance": "volume", "value": 50}}, {"type": "devices.capabilities.mode", "retrievable": true, "parameters": {"instance": "input_source", "modes": [{"value": "hdmi1"}, {"value": "hdmi2"}]}, "state": {"instance": "input_source", "value": "hdmi1"}}, {"type": "devices.capabilities.toggle", "retrievable": true, "parameters": {"instance": "mute"}, "state": {"instance": "mute", "value": false}}], "properties": []}, ["media_player:device_media_player"]],
  "media_without_native_controls": [{"type": "devices.types.media_device.tv", "capabilities": [], "properties": []}, []]
}
""")

STATE_CHECKS = {
    "media_player/tv_lg": {
        "device_media_player": {"state": "on", "volume_level": None},
    },
}


class TestMediaPlayer(DeviceTestCase):
    async def test_release_devices(self) -> None:
        await self.check_release_devices(RELEASE_DEVICES, EXPECTED_RELEASE)

    async def test_missing_states(self) -> None:
        await self.check_missing_states(RELEASE_DEVICES, EXPECTED_RELEASE)

    async def test_synthetic_devices(self) -> None:
        await self.check_synthetic_devices(SYNTHETIC_DEVICES)

    async def test_release_states(self) -> None:
        await self.check_release_states(RELEASE_DEVICES, STATE_CHECKS)

    async def test_tv_channel_actions(self) -> None:
        entities = await create_entities(RELEASE_DEVICES["media_player/tv_rf"], True)
        player = entities["media_player"][0]
        self.assertIn(MediaPlayerEntityFeature.NEXT_TRACK, player.supported_features)
        self.assertIn(
            MediaPlayerEntityFeature.PREVIOUS_TRACK, player.supported_features
        )
        player.async_cloud_action = AsyncMock()

        await player.async_media_next_track()
        player.async_cloud_action.assert_awaited_once_with(
            MediaPlayerEntityFeature.NEXT_TRACK,
            {
                "type": "devices.capabilities.range",
                "state": {"instance": "channel", "value": 1, "relative": True},
            },
        )
