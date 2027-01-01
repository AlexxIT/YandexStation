"""Entity layout and behavior tests for media_player devices."""

import json
from unittest.mock import AsyncMock, Mock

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
  "media_player/tv_stateless": {
    "type": "devices.types.media_device.tv",
    "original_type": "devices.types.media_device.tv",
    "state": "online",
    "capabilities": [
      {"reportable": false, "retrievable": false, "type": "devices.capabilities.on_off", "state": null, "parameters": {"split": false}, "can_be_deferred": true},
      {"reportable": false, "retrievable": false, "type": "devices.capabilities.range", "state": null, "parameters": {"instance": "volume", "name": "громкость", "unit": "", "random_access": false, "looped": false}},
      {"reportable": false, "retrievable": false, "type": "devices.capabilities.range", "state": null, "parameters": {"instance": "channel", "name": "канал", "unit": "", "random_access": true, "looped": true}},
      {"reportable": false, "retrievable": false, "type": "devices.capabilities.mode", "state": null, "parameters": {"instance": "input_source", "name": "источник сигнала", "modes": [{"value": "one", "name": "Один"}]}},
      {"reportable": false, "retrievable": false, "type": "devices.capabilities.toggle", "state": null, "parameters": {"instance": "mute", "name": "без звука"}}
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
  },
  "media_player/media_device": {
    "type": "devices.types.media_device", "state": "online",
    "capabilities": [
      {
        "type": "devices.capabilities.on_off", "retrievable": true, "reportable": false, "parameters": {"split": false},
        "state": {"instance": "on", "value": true}
      },
      {
        "type": "devices.capabilities.range", "retrievable": true, "reportable": false,
        "parameters": {
          "instance": "volume", "random_access": true, "looped": false, "unit": "",
          "range": {"min": 0, "max": 100, "precision": 1}
        },
        "state": {"instance": "volume", "value": 40}
      },
      {
        "type": "devices.capabilities.range", "retrievable": false, "reportable": false,
        "parameters": {"instance": "channel", "random_access": false, "looped": false, "unit": ""}, "state": null
      },
      {
        "type": "devices.capabilities.mode", "retrievable": true, "reportable": false,
        "parameters": {
          "instance": "input_source",
          "modes": [
            {"value": "one"}, {"value": "two"}, {"value": "three"}, {"value": "four"}, {"value": "five"}, {"value": "six"},
            {"value": "seven"}, {"value": "eight"}
          ]
        },
        "state": {"instance": "input_source", "value": "one"}
      },
      {
        "type": "devices.capabilities.toggle", "retrievable": false, "reportable": false,
        "parameters": {"instance": "mute"}, "state": {"instance": "mute", "value": false}
      }
    ],
    "properties": []
  },
  "media_player/receiver_absolute_volume": {
    "type": "devices.types.media_device.receiver", "state": "online",
    "capabilities": [
      {
        "type": "devices.capabilities.range", "retrievable": true, "reportable": false,
        "parameters": {
          "instance": "volume", "random_access": true, "looped": false, "unit": "",
          "range": {"min": 0, "max": 100, "precision": 1}
        },
        "state": {"instance": "volume", "value": 40}
      },
      {
        "type": "devices.capabilities.range", "retrievable": false, "reportable": false,
        "parameters": {"instance": "channel", "random_access": false, "looped": false, "unit": ""}, "state": null
      },
      {
        "type": "devices.capabilities.mode", "retrievable": true, "reportable": false,
        "parameters": {
          "instance": "input_source",
          "modes": [
            {"value": "one"}, {"value": "two"}, {"value": "three"}, {"value": "four"}, {"value": "five"}, {"value": "six"},
            {"value": "seven"}
          ]
        },
        "state": {"instance": "input_source", "value": "one"}
      },
      {
        "type": "devices.capabilities.toggle", "retrievable": true, "reportable": false,
        "parameters": {"instance": "mute"}, "state": {"instance": "mute", "value": false}
      },
      {
        "type": "devices.capabilities.toggle", "retrievable": true, "reportable": false,
        "parameters": {"instance": "pause"}, "state": {"instance": "pause", "value": false}
      }
    ],
    "properties": []
  },
  "media_player/receiver_relative_volume": {
    "type": "devices.types.media_device.receiver", "state": "online",
    "capabilities": [
      {
        "type": "devices.capabilities.on_off", "retrievable": true, "reportable": true, "parameters": {"split": false},
        "state": {"instance": "on", "value": true}
      },
      {
        "type": "devices.capabilities.range", "retrievable": false, "reportable": true,
        "parameters": {"instance": "volume", "random_access": false, "looped": false, "unit": ""}, "state": null
      },
      {
        "type": "devices.capabilities.range", "retrievable": false, "reportable": true,
        "parameters": {"instance": "channel", "random_access": false, "looped": false, "unit": ""}, "state": null
      },
      {
        "type": "devices.capabilities.mode", "retrievable": true, "reportable": true,
        "parameters": {
          "instance": "input_source", "modes": [{"value": "one"}, {"value": "two"}, {"value": "three"}, {"value": "four"}]
        },
        "state": {"instance": "input_source", "value": "one"}
      },
      {
        "type": "devices.capabilities.toggle", "retrievable": false, "reportable": true,
        "parameters": {"instance": "mute"}, "state": {"instance": "mute", "value": false}
      }
    ],
    "properties": []
  },
  "media_player/tv_absolute_channel": {
    "type": "devices.types.media_device.tv", "state": "online",
    "capabilities": [
      {
        "type": "devices.capabilities.on_off", "retrievable": true, "reportable": false, "parameters": {"split": false},
        "state": {"instance": "on", "value": true}
      },
      {
        "type": "devices.capabilities.range", "retrievable": true, "reportable": false,
        "parameters": {
          "instance": "volume", "random_access": true, "looped": false, "unit": "",
          "range": {"min": 0, "max": 100, "precision": 1}
        },
        "state": {"instance": "volume", "value": 40}
      },
      {
        "type": "devices.capabilities.range", "retrievable": true, "reportable": false,
        "parameters": {
          "instance": "channel", "random_access": true, "looped": false, "unit": "",
          "range": {"min": 0, "max": 999, "precision": 1}
        },
        "state": {"instance": "channel", "value": 1}
      },
      {
        "type": "devices.capabilities.mode", "retrievable": true, "reportable": false,
        "parameters": {
          "instance": "input_source",
          "modes": [{"value": "one"}, {"value": "two"}, {"value": "three"}, {"value": "four"}, {"value": "five"}]
        },
        "state": {"instance": "input_source", "value": "one"}
      },
      {
        "type": "devices.capabilities.toggle", "retrievable": false, "reportable": false,
        "parameters": {"instance": "mute"}, "state": {"instance": "mute", "value": false}
      },
      {
        "type": "devices.capabilities.toggle", "retrievable": true, "reportable": false,
        "parameters": {"instance": "pause"}, "state": {"instance": "pause", "value": false}
      }
    ],
    "properties": []
  },
  "media_player/tv_ir_split": {
    "type": "devices.types.media_device.tv", "state": "online",
    "capabilities": [
      {
        "type": "devices.capabilities.on_off", "retrievable": false, "reportable": false, "parameters": {"split": true},
        "state": null
      },
      {
        "type": "devices.capabilities.range", "retrievable": false, "reportable": false,
        "parameters": {"instance": "volume", "random_access": false, "looped": true, "unit": ""}, "state": null
      },
      {
        "type": "devices.capabilities.mode", "retrievable": false, "reportable": false,
        "parameters": {"instance": "input_source", "modes": [{"value": "one"}, {"value": "two"}]}, "state": null
      },
      {
        "type": "devices.capabilities.toggle", "retrievable": false, "reportable": false,
        "parameters": {"instance": "mute"}, "state": null
      },
      {
        "type": "devices.capabilities.toggle", "retrievable": false, "reportable": false,
        "parameters": {"instance": "pause"}, "state": null
      },
      {
        "type": "devices.capabilities.ir_remote", "retrievable": false, "reportable": false, "parameters": {},
        "state": null
      }
    ],
    "properties": []
  },
  "media_player/tv_box": {
    "type": "devices.types.media_device.tv_box", "state": "online",
    "capabilities": [
      {
        "type": "devices.capabilities.on_off", "retrievable": true, "reportable": true, "parameters": {"split": false},
        "state": {"instance": "on", "value": true}
      },
      {
        "type": "devices.capabilities.range", "retrievable": false, "reportable": true,
        "parameters": {"instance": "channel", "random_access": false, "looped": false, "unit": ""}, "state": null
      },
      {
        "type": "devices.capabilities.toggle", "retrievable": true, "reportable": true,
        "parameters": {"instance": "pause"}, "state": {"instance": "pause", "value": false}
      }
    ],
    "properties": []
  }
}
""")

EXPECTED_RELEASE = {
    "media_player/tv_stateless": [
        "media_player:device_media_player",
    ],
    "media_player/tv_rf": [
        "media_player:device_media_player",
    ],
    "media_player/tv_lg": [
        "media_player:device_media_player",
    ],
    "media_player/media_device": [
        "media_player:device_media_player",
    ],
    "media_player/receiver_absolute_volume": [
        "media_player:device_media_player",
    ],
    "media_player/receiver_relative_volume": [
        "media_player:device_media_player",
    ],
    "media_player/tv_absolute_channel": [
        "media_player:device_media_player",
        "number:device_range_channel",
    ],
    "media_player/tv_ir_split": [
        "media_player:device_media_player",
    ],
    "media_player/tv_box": [
        "media_player:device_media_player",
    ],
}

SYNTHETIC_DEVICES = json.loads(r"""
{
  "tv_relative_channel": [
    {
      "type": "devices.types.media_device.tv",
      "capabilities": [
        {
          "type": "devices.capabilities.range",
          "retrievable": true,
          "parameters": {
            "instance": "channel",
            "random_access": false,
            "unit": "unit.percent",
            "range": {"min": 0, "max": 100, "precision": 1}
          },
          "state": {"instance": "channel", "value": 50}
        },
        {
          "type": "devices.capabilities.range",
          "retrievable": true,
          "parameters": {
            "instance": "volume",
            "random_access": false,
            "unit": "unit.percent",
            "range": {"min": 0, "max": 100, "precision": 1}
          },
          "state": {"instance": "volume", "value": 50}
        },
        {
          "type": "devices.capabilities.mode",
          "retrievable": true,
          "parameters": {"instance": "input_source", "modes": [{"value": "hdmi1"}, {"value": "hdmi2"}]},
          "state": {"instance": "input_source", "value": "hdmi1"}
        },
        {
          "type": "devices.capabilities.toggle",
          "retrievable": true,
          "parameters": {"instance": "mute"},
          "state": {"instance": "mute", "value": false}
        }
      ],
      "properties": []
    },
    [
      "media_player:device_media_player"
    ]
  ],
  "media_without_native_controls": [
    {
      "type": "devices.types.media_device.tv",
      "capabilities": [],
      "properties": []
    },
    []
  ]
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

    async def test_stateless_tv_controls(self) -> None:
        for quasar in (False, True):
            entities = await create_entities(
                RELEASE_DEVICES["media_player/tv_stateless"], quasar
            )
            self.assertEqual(set(entities), {"media_player"})
            player = entities["media_player"][0]
            self.assertIsNone(player.state)
            self.assertTrue(player.assumed_state)
            self.assertIsNone(player.volume_level)
            self.assertIsNone(player.is_volume_muted)
            self.assertIsNone(player.source)
            self.assertEqual(player.source_list, ["one"])
            self.assertEqual(
                player.supported_features,
                MediaPlayerEntityFeature.TURN_ON
                | MediaPlayerEntityFeature.TURN_OFF
                | MediaPlayerEntityFeature.VOLUME_STEP
                | MediaPlayerEntityFeature.VOLUME_MUTE
                | MediaPlayerEntityFeature.NEXT_TRACK
                | MediaPlayerEntityFeature.PREVIOUS_TRACK
                | MediaPlayerEntityFeature.SELECT_SOURCE
                | MediaPlayerEntityFeature.PLAY_MEDIA,
            )
            player.async_send = AsyncMock()
            player.async_write_ha_state = Mock()

            for method, args, type_, instance, value, relative in (
                (player.async_turn_on, (), "on_off", "on", True, False),
                (player.async_turn_off, (), "on_off", "on", False, False),
                (player.async_volume_up, (), "range", "volume", 1, True),
                (player.async_volume_down, (), "range", "volume", -1, True),
                (player.async_media_next_track, (), "range", "channel", 1, True),
                (player.async_media_previous_track, (), "range", "channel", -1, True),
                (
                    player.async_select_source,
                    ("one",),
                    "mode",
                    "input_source",
                    "one",
                    False,
                ),
                (
                    player.async_play_media,
                    ("channel", "42"),
                    "range",
                    "channel",
                    42,
                    False,
                ),
                (player.async_mute_volume, (True,), "toggle", "mute", True, False),
                (player.async_mute_volume, (False,), "toggle", "mute", False, False),
            ):
                player.async_send.reset_mock()
                await method(*args)
                state = {"instance": instance, "value": value}
                if relative:
                    state["relative"] = True
                player.async_send.assert_awaited_once_with(
                    [{"type": f"devices.capabilities.{type_}", "state": state}]
                )
                if instance == "mute":
                    self.assertIs(player.is_volume_muted, value)

            self.assertIsNone(player.state)

    async def test_reported_player_state(self) -> None:
        entities = await create_entities(RELEASE_DEVICES["media_player/tv_lg"], True)
        player = entities["media_player"][0]
        self.assertEqual(player.state, "on")
        self.assertFalse(player.assumed_state)
