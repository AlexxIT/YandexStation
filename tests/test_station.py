"""Entity layout and behavior tests for station devices."""

import json
from unittest.mock import AsyncMock

from homeassistant.components.light import ColorMode

from tests.common import DeviceTestCase, capability, create_entities, device

RELEASE_DEVICES = json.loads(r"""
{
  "station/yandexmodule": {
    "type": "devices.types.media_device.dongle.yandex.module", "state": "online", "capabilities": [], "properties": [],
    "quasar_info": {"device_id": "station", "platform": "yandexmodule"}
  },
  "station/yandexmodule_2": {
    "type": "devices.types.media_device.dongle.yandex.module_2", "state": "online", "capabilities": [], "properties": [],
    "quasar_info": {"device_id": "station", "platform": "yandexmodule_2"}
  },
  "station/yandex_tv_mt9256_cvte": {
    "type": "devices.types.media_device.tv", "state": "online", "capabilities": [], "properties": [],
    "quasar_info": {"device_id": "station", "platform": "yandex_tv_mt9256_cvte"}
  },
  "station/monet": {
    "type": "devices.types.media_device.tv.yandex.monet", "state": "online",
    "capabilities": [
      {
        "type": "devices.capabilities.on_off", "retrievable": true, "reportable": true, "parameters": {"split": false},
        "state": {"instance": "on", "value": true}
      },
      {
        "type": "devices.capabilities.quasar.server_action", "retrievable": false, "reportable": false,
        "parameters": {"instance": "phrase_action"}, "state": null
      },
      {
        "type": "devices.capabilities.quasar.server_action", "retrievable": false, "reportable": false,
        "parameters": {"instance": "text_action"}, "state": null
      },
      {
        "type": "devices.capabilities.quasar", "retrievable": false, "reportable": false,
        "parameters": {"instance": "news"}, "state": {"instance": "news"}
      },
      {
        "type": "devices.capabilities.quasar", "retrievable": false, "reportable": false,
        "parameters": {"instance": "alice_show"}, "state": {"instance": "alice_show"}
      },
      {
        "type": "devices.capabilities.quasar", "retrievable": false, "reportable": false,
        "parameters": {"instance": "collection"}, "state": {"instance": "collection"}
      },
      {
        "type": "devices.capabilities.quasar", "retrievable": false, "reportable": false,
        "parameters": {"instance": "music_play"}, "state": {"instance": "music_play"}
      },
      {
        "type": "devices.capabilities.quasar", "retrievable": false, "reportable": false,
        "parameters": {"instance": "sound_play"}, "state": {"instance": "sound_play"}
      },
      {
        "type": "devices.capabilities.quasar", "retrievable": false, "reportable": false,
        "parameters": {"instance": "stop_everything"}, "state": {"instance": "stop_everything"}
      },
      {
        "type": "devices.capabilities.quasar", "retrievable": false, "reportable": false,
        "parameters": {"instance": "tts"}, "state": {"instance": "tts"}
      },
      {
        "type": "devices.capabilities.quasar", "retrievable": false, "reportable": false,
        "parameters": {"instance": "weather"}, "state": {"instance": "weather"}
      },
      {
        "type": "devices.capabilities.voice_activity_detector", "retrievable": false, "reportable": true,
        "parameters": {"instance": "voice_activity_detector"}, "state": {"instance": "voice_activity_detector"}
      },
      {
        "type": "devices.capabilities.intonation_spotter", "retrievable": false, "reportable": true,
        "parameters": {"instance": "intonation_spotter"}, "state": {"instance": "intonation_spotter"}
      },
      {
        "type": "devices.capabilities.phone_calls", "retrievable": false, "reportable": true,
        "parameters": {"instance": "phone_calls"}, "state": {"instance": "phone_calls"}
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
    "properties": [
      {
        "type": "devices.properties.event", "retrievable": false, "reportable": true,
        "parameters": {
          "instance": "voice_activity",
          "events": [
            {"value": "speech_finished"}, {"value": "no_speech_within_5m"}, {"value": "no_speech_within_10m"},
            {"value": "no_speech_within_30m"}, {"value": "speech_finished_multiple"}
          ]
        },
        "state": null
      }
    ],
    "quasar_info": {"device_id": "station", "platform": "monet"}
  },
  "station/lightcomm": {
    "type": "devices.types.smart_speaker.dexp.smartbox", "state": "online",
    "capabilities": [
      {
        "type": "devices.capabilities.quasar.server_action", "retrievable": false, "reportable": false,
        "parameters": {"instance": "phrase_action"}, "state": {"instance": "phrase_action"}
      },
      {
        "type": "devices.capabilities.quasar.server_action", "retrievable": false, "reportable": false,
        "parameters": {"instance": "text_action"}, "state": {"instance": "text_action"}
      },
      {
        "type": "devices.capabilities.alarm", "retrievable": false, "reportable": false,
        "parameters": {"instance": "alarm"}, "state": null
      }
    ],
    "properties": [], "quasar_info": {"device_id": "station", "platform": "lightcomm"}
  },
  "station/elari_a98": {
    "type": "devices.types.smart_speaker.elari.smartbeat", "state": "online",
    "capabilities": [
      {
        "type": "devices.capabilities.quasar.server_action", "retrievable": false, "reportable": false,
        "parameters": {"instance": "phrase_action"}, "state": {"instance": "phrase_action"}
      },
      {
        "type": "devices.capabilities.quasar.server_action", "retrievable": false, "reportable": false,
        "parameters": {"instance": "text_action"}, "state": {"instance": "text_action"}
      },
      {
        "type": "devices.capabilities.alarm", "retrievable": false, "reportable": false,
        "parameters": {"instance": "alarm"}, "state": null
      }
    ],
    "properties": [], "quasar_info": {"device_id": "station", "platform": "elari_a98"}
  },
  "station/linkplay_a98": {
    "type": "devices.types.smart_speaker.irbis.a", "state": "online",
    "capabilities": [
      {
        "type": "devices.capabilities.quasar.server_action", "retrievable": false, "reportable": false,
        "parameters": {"instance": "phrase_action"}, "state": {"instance": "phrase_action"}
      },
      {
        "type": "devices.capabilities.quasar.server_action", "retrievable": false, "reportable": false,
        "parameters": {"instance": "text_action"}, "state": {"instance": "text_action"}
      },
      {
        "type": "devices.capabilities.alarm", "retrievable": false, "reportable": false,
        "parameters": {"instance": "alarm"}, "state": null
      }
    ],
    "properties": [], "quasar_info": {"device_id": "station", "platform": "linkplay_a98"}
  },
  "station/linkplay_a98_without_alarm": {
    "type": "devices.types.smart_speaker.irbis.a", "state": "online",
    "capabilities": [
      {
        "type": "devices.capabilities.quasar.server_action", "retrievable": false, "reportable": false,
        "parameters": {"instance": "phrase_action"}, "state": {"instance": "phrase_action"}
      },
      {
        "type": "devices.capabilities.quasar.server_action", "retrievable": false, "reportable": false,
        "parameters": {"instance": "text_action"}, "state": {"instance": "text_action"}
      }
    ],
    "properties": [], "quasar_info": {"device_id": "station", "platform": "linkplay_a98"}
  },
  "station/yandexstation": {
    "type": "devices.types.smart_speaker.yandex.station", "state": "online",
    "capabilities": [
      {
        "type": "devices.capabilities.quasar.server_action", "retrievable": false, "reportable": false,
        "parameters": {"instance": "phrase_action"}, "state": null
      },
      {
        "type": "devices.capabilities.quasar.server_action", "retrievable": false, "reportable": false,
        "parameters": {"instance": "text_action"}, "state": null
      },
      {
        "type": "devices.capabilities.quasar", "retrievable": false, "reportable": false,
        "parameters": {"instance": "weather"}, "state": {"instance": "weather"}
      },
      {
        "type": "devices.capabilities.quasar", "retrievable": false, "reportable": false,
        "parameters": {"instance": "news"}, "state": {"instance": "news"}
      },
      {
        "type": "devices.capabilities.quasar", "retrievable": false, "reportable": false,
        "parameters": {"instance": "music_play"}, "state": {"instance": "music_play"}
      },
      {
        "type": "devices.capabilities.quasar", "retrievable": false, "reportable": false,
        "parameters": {"instance": "volume"}, "state": {"instance": "volume", "value": 5}
      },
      {
        "type": "devices.capabilities.quasar", "retrievable": false, "reportable": false,
        "parameters": {"instance": "tts"}, "state": {"instance": "tts"}
      },
      {
        "type": "devices.capabilities.quasar", "retrievable": false, "reportable": false,
        "parameters": {"instance": "stop_everything"}, "state": {"instance": "stop_everything"}
      },
      {
        "type": "devices.capabilities.quasar", "retrievable": false, "reportable": false,
        "parameters": {"instance": "collection"}, "state": {"instance": "collection"}
      },
      {
        "type": "devices.capabilities.quasar", "retrievable": false, "reportable": false,
        "parameters": {"instance": "alice_show"}, "state": {"instance": "alice_show"}
      },
      {
        "type": "devices.capabilities.quasar", "retrievable": false, "reportable": false,
        "parameters": {"instance": "sound_play"}, "state": {"instance": "sound_play"}
      },
      {
        "type": "devices.capabilities.voice_activity_detector", "retrievable": false, "reportable": true,
        "parameters": {"instance": "voice_activity_detector"}, "state": {"instance": "voice_activity_detector"}
      },
      {
        "type": "devices.capabilities.alarm", "retrievable": false, "reportable": false,
        "parameters": {"instance": "alarm"}, "state": null
      },
      {
        "type": "devices.capabilities.speaker_do_not_disturb", "retrievable": false, "reportable": true,
        "parameters": {"instance": "do_not_disturb"}, "state": {"instance": "do_not_disturb"}
      },
      {
        "type": "devices.capabilities.localization", "retrievable": false, "reportable": true,
        "parameters": {"instance": "localization"}, "state": {"instance": "localization"}
      },
      {
        "type": "devices.capabilities.voice_enrollment", "retrievable": false, "reportable": true,
        "parameters": {"instance": "voice_enrollment", "supports_share_directive": false},
        "state": {"instance": "voice_enrollment"}
      },
      {
        "type": "devices.capabilities.stereo_pair", "retrievable": false, "reportable": true,
        "parameters": {"instance": "stereo_pair"}, "state": {"instance": "stereo_pair"}
      },
      {
        "type": "devices.capabilities.phone_calls", "retrievable": false, "reportable": true,
        "parameters": {"instance": "phone_calls"}, "state": {"instance": "phone_calls"}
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
      },
      {
        "type": "devices.capabilities.builtin_buttons", "retrievable": false, "reportable": true,
        "parameters": {"instance": "builtin_buttons", "supports_blocking_by_user": true},
        "state": {"instance": "builtin_buttons"}
      },
      {
        "type": "devices.capabilities.kids_pro", "retrievable": false, "reportable": true,
        "parameters": {"instance": "kids_pro"}, "state": {"instance": "kids_pro"}
      },
      {
        "type": "devices.capabilities.assistant_response_style", "retrievable": false, "reportable": true,
        "parameters": {"instance": "assistant_response_style"}, "state": {"instance": "assistant_response_style"}
      },
      {
        "type": "devices.capabilities.screen_saver", "retrievable": false, "reportable": true,
        "parameters": {"instance": "screen_saver"}, "state": {"instance": "screen_saver"}
      }
    ],
    "properties": [
      {
        "type": "devices.properties.event", "retrievable": false, "reportable": true,
        "parameters": {
          "instance": "voice_activity",
          "events": [
            {"value": "speech_finished"}, {"value": "no_speech_within_5m"}, {"value": "no_speech_within_10m"},
            {"value": "no_speech_within_30m"}, {"value": "speech_finished_multiple"}
          ]
        },
        "state": null
      }
    ],
    "quasar_info": {"device_id": "station", "platform": "yandexstation"}
  },
  "station/bergamot": {
    "type": "devices.types.smart_speaker.yandex.station.bergamot", "state": "online",
    "capabilities": [
      {
        "type": "devices.capabilities.quasar.server_action", "retrievable": false, "reportable": false,
        "parameters": {"instance": "phrase_action"}, "state": null
      },
      {
        "type": "devices.capabilities.quasar.server_action", "retrievable": false, "reportable": false,
        "parameters": {"instance": "text_action"}, "state": null
      },
      {
        "type": "devices.capabilities.quasar", "retrievable": false, "reportable": false,
        "parameters": {"instance": "tts"}, "state": {"instance": "tts"}
      },
      {
        "type": "devices.capabilities.quasar", "retrievable": false, "reportable": false,
        "parameters": {"instance": "alice_show"}, "state": {"instance": "alice_show"}
      },
      {
        "type": "devices.capabilities.quasar", "retrievable": false, "reportable": false,
        "parameters": {"instance": "stop_everything"}, "state": {"instance": "stop_everything"}
      },
      {
        "type": "devices.capabilities.quasar", "retrievable": false, "reportable": false,
        "parameters": {"instance": "music_play"}, "state": {"instance": "music_play"}
      },
      {
        "type": "devices.capabilities.quasar", "retrievable": false, "reportable": false,
        "parameters": {"instance": "volume"}, "state": {"instance": "volume", "value": 5}
      },
      {
        "type": "devices.capabilities.quasar", "retrievable": false, "reportable": false,
        "parameters": {"instance": "news"}, "state": {"instance": "news"}
      },
      {
        "type": "devices.capabilities.quasar", "retrievable": false, "reportable": false,
        "parameters": {"instance": "collection"}, "state": {"instance": "collection"}
      },
      {
        "type": "devices.capabilities.quasar", "retrievable": false, "reportable": false,
        "parameters": {"instance": "sound_play"}, "state": {"instance": "sound_play"}
      },
      {
        "type": "devices.capabilities.quasar", "retrievable": false, "reportable": false,
        "parameters": {"instance": "weather"}, "state": {"instance": "weather"}
      },
      {
        "type": "devices.capabilities.voice_activity_detector", "retrievable": false, "reportable": true,
        "parameters": {"instance": "voice_activity_detector"}, "state": {"instance": "voice_activity_detector"}
      },
      {
        "type": "devices.capabilities.alarm", "retrievable": false, "reportable": false,
        "parameters": {"instance": "alarm"}, "state": null
      },
      {
        "type": "devices.capabilities.intonation_spotter", "retrievable": false, "reportable": true,
        "parameters": {"instance": "intonation_spotter"}, "state": {"instance": "intonation_spotter"}
      },
      {
        "type": "devices.capabilities.speaker_do_not_disturb", "retrievable": false, "reportable": true,
        "parameters": {"instance": "do_not_disturb"}, "state": {"instance": "do_not_disturb"}
      },
      {
        "type": "devices.capabilities.localization", "retrievable": false, "reportable": true,
        "parameters": {"instance": "localization"}, "state": {"instance": "localization"}
      },
      {
        "type": "devices.capabilities.voice_enrollment", "retrievable": false, "reportable": true,
        "parameters": {"instance": "voice_enrollment", "supports_share_directive": false},
        "state": {"instance": "voice_enrollment"}
      },
      {
        "type": "devices.capabilities.stereo_pair", "retrievable": false, "reportable": true,
        "parameters": {"instance": "stereo_pair"}, "state": {"instance": "stereo_pair"}
      },
      {
        "type": "devices.capabilities.phone_calls", "retrievable": false, "reportable": true,
        "parameters": {"instance": "phone_calls"}, "state": {"instance": "phone_calls"}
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
      },
      {
        "type": "devices.capabilities.wifi", "retrievable": false, "reportable": true, "parameters": {"instance": "wifi"},
        "state": {"instance": "wifi"}
      },
      {
        "type": "devices.capabilities.builtin_buttons", "retrievable": false, "reportable": true,
        "parameters": {"instance": "builtin_buttons", "supports_blocking_by_user": true},
        "state": {"instance": "builtin_buttons"}
      },
      {
        "type": "devices.capabilities.kids_pro", "retrievable": false, "reportable": true,
        "parameters": {"instance": "kids_pro"}, "state": {"instance": "kids_pro"}
      },
      {
        "type": "devices.capabilities.assistant_response_style", "retrievable": false, "reportable": true,
        "parameters": {"instance": "assistant_response_style"}, "state": {"instance": "assistant_response_style"}
      },
      {
        "type": "devices.capabilities.led_time_visualization", "retrievable": false, "reportable": true,
        "parameters": {"instance": "led_time_visualization"}, "state": {"instance": "led_time_visualization"}
      },
      {
        "type": "devices.capabilities.screen_brightness", "retrievable": false, "reportable": true,
        "parameters": {"instance": "screen_brightness"}, "state": {"instance": "screen_brightness"}
      }
    ],
    "properties": [
      {
        "type": "devices.properties.event", "retrievable": false, "reportable": true,
        "parameters": {
          "instance": "voice_activity",
          "events": [
            {"value": "speech_finished"}, {"value": "no_speech_within_5m"}, {"value": "no_speech_within_10m"},
            {"value": "no_speech_within_30m"}, {"value": "speech_finished_multiple"}
          ]
        },
        "state": null
      }
    ],
    "quasar_info": {"device_id": "station", "platform": "bergamot"}
  },
  "station/chiron": {
    "type": "devices.types.smart_speaker.yandex.station.chiron", "state": "online",
    "capabilities": [
      {
        "type": "devices.capabilities.quasar.server_action", "retrievable": false, "reportable": false,
        "parameters": {"instance": "phrase_action"}, "state": null
      },
      {
        "type": "devices.capabilities.quasar.server_action", "retrievable": false, "reportable": false,
        "parameters": {"instance": "text_action"}, "state": null
      },
      {
        "type": "devices.capabilities.quasar", "retrievable": false, "reportable": false,
        "parameters": {"instance": "alice_show"}, "state": {"instance": "alice_show"}
      },
      {
        "type": "devices.capabilities.quasar", "retrievable": false, "reportable": false,
        "parameters": {"instance": "weather"}, "state": {"instance": "weather"}
      },
      {
        "type": "devices.capabilities.quasar", "retrievable": false, "reportable": false,
        "parameters": {"instance": "volume"}, "state": {"instance": "volume", "value": 5}
      },
      {
        "type": "devices.capabilities.quasar", "retrievable": false, "reportable": false,
        "parameters": {"instance": "tts"}, "state": {"instance": "tts"}
      },
      {
        "type": "devices.capabilities.quasar", "retrievable": false, "reportable": false,
        "parameters": {"instance": "collection"}, "state": {"instance": "collection"}
      },
      {
        "type": "devices.capabilities.quasar", "retrievable": false, "reportable": false,
        "parameters": {"instance": "music_play"}, "state": {"instance": "music_play"}
      },
      {
        "type": "devices.capabilities.quasar", "retrievable": false, "reportable": false,
        "parameters": {"instance": "news"}, "state": {"instance": "news"}
      },
      {
        "type": "devices.capabilities.quasar", "retrievable": false, "reportable": false,
        "parameters": {"instance": "sound_play"}, "state": {"instance": "sound_play"}
      },
      {
        "type": "devices.capabilities.quasar", "retrievable": false, "reportable": false,
        "parameters": {"instance": "stop_everything"}, "state": {"instance": "stop_everything"}
      },
      {
        "type": "devices.capabilities.video_stream", "retrievable": false, "reportable": false,
        "parameters": {"protocols": ["whip"]}, "state": null
      },
      {
        "type": "devices.capabilities.zigbee_coordinator", "retrievable": true, "reportable": true,
        "parameters": {"instance": "zigbee_coordinator"}, "state": {"instance": "zigbee_coordinator"}
      },
      {
        "type": "devices.capabilities.voice_activity_detector", "retrievable": false, "reportable": true,
        "parameters": {"instance": "voice_activity_detector"}, "state": {"instance": "voice_activity_detector"}
      },
      {
        "type": "devices.capabilities.alarm", "retrievable": false, "reportable": false,
        "parameters": {"instance": "alarm"}, "state": null
      },
      {
        "type": "devices.capabilities.screen_sunrise", "retrievable": false, "reportable": true,
        "parameters": {"instance": "screen_sunrise"}, "state": null
      },
      {
        "type": "devices.capabilities.speaker_do_not_disturb", "retrievable": false, "reportable": true,
        "parameters": {"instance": "do_not_disturb"}, "state": {"instance": "do_not_disturb"}
      },
      {
        "type": "devices.capabilities.gesture_recognition", "retrievable": false, "reportable": true,
        "parameters": {"instance": "gesture_recognition"}, "state": {"instance": "gesture_recognition"}
      },
      {
        "type": "devices.capabilities.phone_calls", "retrievable": false, "reportable": true,
        "parameters": {"instance": "phone_calls"}, "state": {"instance": "phone_calls"}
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
      },
      {
        "type": "devices.capabilities.ip_cam_streaming", "retrievable": true, "reportable": true,
        "parameters": {"instance": "ip_cam_streaming"}, "state": {"instance": "ip_cam_streaming"}
      },
      {
        "type": "devices.capabilities.custom_spotter", "retrievable": false, "reportable": true,
        "parameters": {"instance": "custom_spotter"}, "state": {"instance": "custom_spotter"}
      },
      {
        "type": "devices.capabilities.screen_sunset", "retrievable": false, "reportable": true,
        "parameters": {"instance": "screen_sunset"}, "state": null
      }
    ],
    "properties": [
      {
        "type": "devices.properties.event", "retrievable": false, "reportable": true,
        "parameters": {
          "instance": "voice_activity",
          "events": [
            {"value": "speech_finished"}, {"value": "no_speech_within_5m"}, {"value": "no_speech_within_10m"},
            {"value": "no_speech_within_30m"}, {"value": "speech_finished_multiple"}
          ]
        },
        "state": null
      }
    ],
    "quasar_info": {"device_id": "station", "platform": "chiron"}
  },
  "station/cucumber_motion": {
    "type": "devices.types.smart_speaker.yandex.station.cucumber", "state": "online",
    "capabilities": [
      {
        "type": "devices.capabilities.color_setting", "retrievable": false, "reportable": false,
        "parameters": {
          "instance": "color", "custom_scenes_available": false,
          "scenes": [{"id": "lava_lamp"}, {"id": "inactive"}, {"id": "night"}, {"id": "candle"}], "custom_palette": null,
          "custom_scenes": null
        },
        "state": {"instance": "scene", "value": {"id": "lava_lamp"}}
      },
      {
        "type": "devices.capabilities.quasar.server_action", "retrievable": false, "reportable": false,
        "parameters": {"instance": "text_action"}, "state": null
      },
      {
        "type": "devices.capabilities.quasar.server_action", "retrievable": false, "reportable": false,
        "parameters": {"instance": "phrase_action"}, "state": null
      },
      {
        "type": "devices.capabilities.quasar", "retrievable": false, "reportable": false,
        "parameters": {"instance": "tts"}, "state": {"instance": "tts"}
      },
      {
        "type": "devices.capabilities.quasar", "retrievable": false, "reportable": false,
        "parameters": {"instance": "volume"}, "state": {"instance": "volume", "value": 5}
      },
      {
        "type": "devices.capabilities.quasar", "retrievable": false, "reportable": false,
        "parameters": {"instance": "weather"}, "state": {"instance": "weather"}
      },
      {
        "type": "devices.capabilities.quasar", "retrievable": false, "reportable": false,
        "parameters": {"instance": "stop_everything"}, "state": {"instance": "stop_everything"}
      },
      {
        "type": "devices.capabilities.quasar", "retrievable": false, "reportable": false,
        "parameters": {"instance": "sound_play"}, "state": {"instance": "sound_play"}
      },
      {
        "type": "devices.capabilities.quasar", "retrievable": false, "reportable": false,
        "parameters": {"instance": "news"}, "state": {"instance": "news"}
      },
      {
        "type": "devices.capabilities.quasar", "retrievable": false, "reportable": false,
        "parameters": {"instance": "music_play"}, "state": {"instance": "music_play"}
      },
      {
        "type": "devices.capabilities.quasar", "retrievable": false, "reportable": false,
        "parameters": {"instance": "collection"}, "state": {"instance": "collection"}
      },
      {
        "type": "devices.capabilities.quasar", "retrievable": false, "reportable": false,
        "parameters": {"instance": "alice_show"}, "state": {"instance": "alice_show"}
      },
      {
        "type": "devices.capabilities.voice_activity_detector", "retrievable": false, "reportable": true,
        "parameters": {"instance": "voice_activity_detector"}, "state": {"instance": "voice_activity_detector"}
      },
      {
        "type": "devices.capabilities.alarm", "retrievable": false, "reportable": false,
        "parameters": {"instance": "alarm"}, "state": null
      },
      {
        "type": "devices.capabilities.intonation_spotter", "retrievable": false, "reportable": true,
        "parameters": {"instance": "intonation_spotter"}, "state": {"instance": "intonation_spotter"}
      },
      {
        "type": "devices.capabilities.speaker_do_not_disturb", "retrievable": false, "reportable": true,
        "parameters": {"instance": "do_not_disturb"}, "state": {"instance": "do_not_disturb"}
      },
      {
        "type": "devices.capabilities.localization", "retrievable": false, "reportable": true,
        "parameters": {"instance": "localization"}, "state": {"instance": "localization"}
      },
      {
        "type": "devices.capabilities.voice_enrollment", "retrievable": false, "reportable": true,
        "parameters": {"instance": "voice_enrollment", "supports_share_directive": false},
        "state": {"instance": "voice_enrollment"}
      },
      {
        "type": "devices.capabilities.stereo_pair", "retrievable": false, "reportable": true,
        "parameters": {"instance": "stereo_pair"}, "state": {"instance": "stereo_pair"}
      },
      {
        "type": "devices.capabilities.phone_calls", "retrievable": false, "reportable": true,
        "parameters": {"instance": "phone_calls"}, "state": {"instance": "phone_calls"}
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
      },
      {
        "type": "devices.capabilities.wifi", "retrievable": false, "reportable": true, "parameters": {"instance": "wifi"},
        "state": {"instance": "wifi"}
      },
      {
        "type": "devices.capabilities.builtin_buttons", "retrievable": false, "reportable": true,
        "parameters": {"instance": "builtin_buttons", "supports_blocking_by_user": true},
        "state": {"instance": "builtin_buttons"}
      },
      {
        "type": "devices.capabilities.kids_pro", "retrievable": false, "reportable": true,
        "parameters": {"instance": "kids_pro"}, "state": {"instance": "kids_pro"}
      },
      {
        "type": "devices.capabilities.assistant_response_style", "retrievable": false, "reportable": true,
        "parameters": {"instance": "assistant_response_style"}, "state": {"instance": "assistant_response_style"}
      },
      {
        "type": "devices.capabilities.custom_spotter", "retrievable": false, "reportable": true,
        "parameters": {"instance": "custom_spotter"}, "state": {"instance": "custom_spotter"}
      },
      {
        "type": "devices.capabilities.led_animation", "retrievable": false, "reportable": true,
        "parameters": {"instance": "led_animation"}, "state": {"instance": "led_animation"}
      },
      {
        "type": "devices.capabilities.led_time_visualization", "retrievable": false, "reportable": true,
        "parameters": {"instance": "led_time_visualization"}, "state": {"instance": "led_time_visualization"}
      },
      {
        "type": "devices.capabilities.slu", "retrievable": false, "reportable": true, "parameters": {"instance": "slu"},
        "state": {"instance": "slu"}
      },
      {
        "type": "devices.capabilities.screen_brightness", "retrievable": false, "reportable": true,
        "parameters": {"instance": "screen_brightness"}, "state": {"instance": "screen_brightness"}
      }
    ],
    "properties": [
      {
        "type": "devices.properties.event", "retrievable": false, "reportable": true,
        "parameters": {
          "instance": "voice_activity",
          "events": [
            {"value": "speech_finished"}, {"value": "no_speech_within_5m"}, {"value": "no_speech_within_10m"},
            {"value": "no_speech_within_30m"}, {"value": "speech_finished_multiple"}
          ]
        },
        "state": null
      },
      {
        "type": "devices.properties.event", "retrievable": false, "reportable": true,
        "parameters": {
          "instance": "noise",
          "events": [
            {"value": "clap"}, {"value": "double_clap"}, {"value": "snap"}, {"value": "fall"}, {"value": "stomp"},
            {"value": "child_cry"}, {"value": "water_sound"}, {"value": "alarm"}, {"value": "break_glass"},
            {"value": "dog_bark"}, {"value": "meow"}, {"value": "sneezing"}, {"value": "custom_noise"}
          ]
        },
        "state": null
      },
      {
        "type": "devices.properties.event", "retrievable": false, "reportable": true,
        "parameters": {
          "instance": "motion",
          "events": [
            {"value": "detected"}, {"value": "not_detected_within_5m"}, {"value": "not_detected_within_10m"},
            {"value": "not_detected_within_30m"}, {"value": "detected_multiple"}
          ]
        },
        "state": null
      }
    ],
    "quasar_info": {"device_id": "station", "platform": "cucumber"}
  },
  "station/cucumber": {
    "type": "devices.types.smart_speaker.yandex.station.cucumber", "state": "online",
    "capabilities": [
      {
        "type": "devices.capabilities.color_setting", "retrievable": false, "reportable": false,
        "parameters": {
          "instance": "color", "custom_scenes_available": false,
          "scenes": [{"id": "lava_lamp"}, {"id": "inactive"}, {"id": "night"}, {"id": "candle"}], "custom_palette": null,
          "custom_scenes": null
        },
        "state": {"instance": "scene", "value": {"id": "lava_lamp"}}
      },
      {
        "type": "devices.capabilities.quasar.server_action", "retrievable": false, "reportable": false,
        "parameters": {"instance": "text_action"}, "state": null
      },
      {
        "type": "devices.capabilities.quasar.server_action", "retrievable": false, "reportable": false,
        "parameters": {"instance": "phrase_action"}, "state": null
      },
      {
        "type": "devices.capabilities.quasar", "retrievable": false, "reportable": false,
        "parameters": {"instance": "tts"}, "state": {"instance": "tts"}
      },
      {
        "type": "devices.capabilities.quasar", "retrievable": false, "reportable": false,
        "parameters": {"instance": "volume"}, "state": {"instance": "volume", "value": 5}
      },
      {
        "type": "devices.capabilities.quasar", "retrievable": false, "reportable": false,
        "parameters": {"instance": "weather"}, "state": {"instance": "weather"}
      },
      {
        "type": "devices.capabilities.quasar", "retrievable": false, "reportable": false,
        "parameters": {"instance": "stop_everything"}, "state": {"instance": "stop_everything"}
      },
      {
        "type": "devices.capabilities.quasar", "retrievable": false, "reportable": false,
        "parameters": {"instance": "sound_play"}, "state": {"instance": "sound_play"}
      },
      {
        "type": "devices.capabilities.quasar", "retrievable": false, "reportable": false,
        "parameters": {"instance": "news"}, "state": {"instance": "news"}
      },
      {
        "type": "devices.capabilities.quasar", "retrievable": false, "reportable": false,
        "parameters": {"instance": "music_play"}, "state": {"instance": "music_play"}
      },
      {
        "type": "devices.capabilities.quasar", "retrievable": false, "reportable": false,
        "parameters": {"instance": "collection"}, "state": {"instance": "collection"}
      },
      {
        "type": "devices.capabilities.quasar", "retrievable": false, "reportable": false,
        "parameters": {"instance": "alice_show"}, "state": {"instance": "alice_show"}
      },
      {
        "type": "devices.capabilities.voice_activity_detector", "retrievable": false, "reportable": true,
        "parameters": {"instance": "voice_activity_detector"}, "state": {"instance": "voice_activity_detector"}
      },
      {
        "type": "devices.capabilities.alarm", "retrievable": false, "reportable": false,
        "parameters": {"instance": "alarm"}, "state": null
      },
      {
        "type": "devices.capabilities.intonation_spotter", "retrievable": false, "reportable": true,
        "parameters": {"instance": "intonation_spotter"}, "state": {"instance": "intonation_spotter"}
      },
      {
        "type": "devices.capabilities.speaker_do_not_disturb", "retrievable": false, "reportable": true,
        "parameters": {"instance": "do_not_disturb"}, "state": {"instance": "do_not_disturb"}
      },
      {
        "type": "devices.capabilities.localization", "retrievable": false, "reportable": true,
        "parameters": {"instance": "localization"}, "state": {"instance": "localization"}
      },
      {
        "type": "devices.capabilities.voice_enrollment", "retrievable": false, "reportable": true,
        "parameters": {"instance": "voice_enrollment", "supports_share_directive": false},
        "state": {"instance": "voice_enrollment"}
      },
      {
        "type": "devices.capabilities.stereo_pair", "retrievable": false, "reportable": true,
        "parameters": {"instance": "stereo_pair"}, "state": {"instance": "stereo_pair"}
      },
      {
        "type": "devices.capabilities.phone_calls", "retrievable": false, "reportable": true,
        "parameters": {"instance": "phone_calls"}, "state": {"instance": "phone_calls"}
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
      },
      {
        "type": "devices.capabilities.wifi", "retrievable": false, "reportable": true, "parameters": {"instance": "wifi"},
        "state": {"instance": "wifi"}
      },
      {
        "type": "devices.capabilities.builtin_buttons", "retrievable": false, "reportable": true,
        "parameters": {"instance": "builtin_buttons", "supports_blocking_by_user": true},
        "state": {"instance": "builtin_buttons"}
      },
      {
        "type": "devices.capabilities.kids_pro", "retrievable": false, "reportable": true,
        "parameters": {"instance": "kids_pro"}, "state": {"instance": "kids_pro"}
      },
      {
        "type": "devices.capabilities.assistant_response_style", "retrievable": false, "reportable": true,
        "parameters": {"instance": "assistant_response_style"}, "state": {"instance": "assistant_response_style"}
      },
      {
        "type": "devices.capabilities.custom_spotter", "retrievable": false, "reportable": true,
        "parameters": {"instance": "custom_spotter"}, "state": {"instance": "custom_spotter"}
      },
      {
        "type": "devices.capabilities.led_animation", "retrievable": false, "reportable": true,
        "parameters": {"instance": "led_animation"}, "state": {"instance": "led_animation"}
      },
      {
        "type": "devices.capabilities.led_time_visualization", "retrievable": false, "reportable": true,
        "parameters": {"instance": "led_time_visualization"}, "state": {"instance": "led_time_visualization"}
      },
      {
        "type": "devices.capabilities.slu", "retrievable": false, "reportable": true, "parameters": {"instance": "slu"},
        "state": {"instance": "slu"}
      },
      {
        "type": "devices.capabilities.screen_brightness", "retrievable": false, "reportable": true,
        "parameters": {"instance": "screen_brightness"}, "state": {"instance": "screen_brightness"}
      }
    ],
    "properties": [
      {
        "type": "devices.properties.event", "retrievable": false, "reportable": true,
        "parameters": {
          "instance": "voice_activity",
          "events": [
            {"value": "speech_finished"}, {"value": "no_speech_within_5m"}, {"value": "no_speech_within_10m"},
            {"value": "no_speech_within_30m"}, {"value": "speech_finished_multiple"}
          ]
        },
        "state": null
      },
      {
        "type": "devices.properties.event", "retrievable": false, "reportable": true,
        "parameters": {
          "instance": "noise",
          "events": [
            {"value": "clap"}, {"value": "double_clap"}, {"value": "snap"}, {"value": "fall"}, {"value": "stomp"},
            {"value": "child_cry"}, {"value": "water_sound"}, {"value": "alarm"}, {"value": "break_glass"},
            {"value": "dog_bark"}, {"value": "meow"}, {"value": "sneezing"}, {"value": "custom_noise"}
          ]
        },
        "state": null
      }
    ],
    "quasar_info": {"device_id": "station", "platform": "cucumber"}
  },
  "station/mango": {
    "type": "devices.types.smart_speaker.yandex.station.mango", "state": "online",
    "capabilities": [
      {
        "type": "devices.capabilities.quasar.server_action", "retrievable": false, "reportable": false,
        "parameters": {"instance": "phrase_action"}, "state": null
      },
      {
        "type": "devices.capabilities.quasar.server_action", "retrievable": false, "reportable": false,
        "parameters": {"instance": "text_action"}, "state": null
      },
      {
        "type": "devices.capabilities.quasar", "retrievable": false, "reportable": false,
        "parameters": {"instance": "weather"}, "state": {"instance": "weather"}
      },
      {
        "type": "devices.capabilities.quasar", "retrievable": false, "reportable": false,
        "parameters": {"instance": "news"}, "state": {"instance": "news"}
      },
      {
        "type": "devices.capabilities.quasar", "retrievable": false, "reportable": false,
        "parameters": {"instance": "volume"}, "state": {"instance": "volume", "value": 5}
      },
      {
        "type": "devices.capabilities.quasar", "retrievable": false, "reportable": false,
        "parameters": {"instance": "tts"}, "state": {"instance": "tts"}
      },
      {
        "type": "devices.capabilities.quasar", "retrievable": false, "reportable": false,
        "parameters": {"instance": "stop_everything"}, "state": {"instance": "stop_everything"}
      },
      {
        "type": "devices.capabilities.quasar", "retrievable": false, "reportable": false,
        "parameters": {"instance": "sound_play"}, "state": {"instance": "sound_play"}
      },
      {
        "type": "devices.capabilities.quasar", "retrievable": false, "reportable": false,
        "parameters": {"instance": "music_play"}, "state": {"instance": "music_play"}
      },
      {
        "type": "devices.capabilities.quasar", "retrievable": false, "reportable": false,
        "parameters": {"instance": "alice_show"}, "state": {"instance": "alice_show"}
      },
      {
        "type": "devices.capabilities.quasar", "retrievable": false, "reportable": false,
        "parameters": {"instance": "collection"}, "state": {"instance": "collection"}
      },
      {
        "type": "devices.capabilities.alarm", "retrievable": false, "reportable": false,
        "parameters": {"instance": "alarm"}, "state": null
      },
      {
        "type": "devices.capabilities.speaker_do_not_disturb", "retrievable": false, "reportable": true,
        "parameters": {"instance": "do_not_disturb"}, "state": {"instance": "do_not_disturb"}
      },
      {
        "type": "devices.capabilities.localization", "retrievable": false, "reportable": true,
        "parameters": {"instance": "localization"}, "state": {"instance": "localization"}
      },
      {
        "type": "devices.capabilities.voice_enrollment", "retrievable": false, "reportable": true,
        "parameters": {"instance": "voice_enrollment", "supports_share_directive": false},
        "state": {"instance": "voice_enrollment"}
      },
      {
        "type": "devices.capabilities.stereo_pair", "retrievable": false, "reportable": true,
        "parameters": {"instance": "stereo_pair"}, "state": {"instance": "stereo_pair"}
      },
      {
        "type": "devices.capabilities.phone_calls", "retrievable": false, "reportable": true,
        "parameters": {"instance": "phone_calls"}, "state": {"instance": "phone_calls"}
      },
      {
        "type": "devices.capabilities.standby", "retrievable": false, "reportable": false,
        "parameters": {"instance": "standby"}, "state": {"instance": "standby"}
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
      },
      {
        "type": "devices.capabilities.setup", "retrievable": false, "reportable": false,
        "parameters": {"instance": "setup"}, "state": null
      },
      {
        "type": "devices.capabilities.wifi", "retrievable": false, "reportable": true, "parameters": {"instance": "wifi"},
        "state": {"instance": "wifi"}
      },
      {
        "type": "devices.capabilities.kids_pro", "retrievable": false, "reportable": true,
        "parameters": {"instance": "kids_pro"}, "state": {"instance": "kids_pro"}
      },
      {
        "type": "devices.capabilities.assistant_response_style", "retrievable": false, "reportable": true,
        "parameters": {"instance": "assistant_response_style"}, "state": {"instance": "assistant_response_style"}
      }
    ],
    "properties": [
      {
        "type": "devices.properties.event", "retrievable": false, "reportable": true,
        "parameters": {
          "instance": "charging_status",
          "events": [
            {"value": "discharging"}, {"value": "charging"}, {"value": "charging_fast"}, {"value": "charging_slow"}
          ]
        },
        "state": null
      },
      {
        "type": "devices.properties.float", "retrievable": false, "reportable": true,
        "parameters": {"instance": "battery_level", "unit": "unit.percent"}, "state": null
      }
    ],
    "quasar_info": {"device_id": "station", "platform": "mango"}
  },
  "station/yandexmicro": {
    "type": "devices.types.smart_speaker.yandex.station.micro", "state": "online",
    "capabilities": [
      {
        "type": "devices.capabilities.quasar.server_action", "retrievable": false, "reportable": false,
        "parameters": {"instance": "phrase_action"}, "state": null
      },
      {
        "type": "devices.capabilities.quasar.server_action", "retrievable": false, "reportable": false,
        "parameters": {"instance": "text_action"}, "state": null
      },
      {
        "type": "devices.capabilities.quasar", "retrievable": false, "reportable": false,
        "parameters": {"instance": "weather"}, "state": {"instance": "weather"}
      },
      {
        "type": "devices.capabilities.quasar", "retrievable": false, "reportable": false,
        "parameters": {"instance": "news"}, "state": {"instance": "news"}
      },
      {
        "type": "devices.capabilities.quasar", "retrievable": false, "reportable": false,
        "parameters": {"instance": "music_play"}, "state": {"instance": "music_play"}
      },
      {
        "type": "devices.capabilities.quasar", "retrievable": false, "reportable": false,
        "parameters": {"instance": "volume"}, "state": {"instance": "volume", "value": 5}
      },
      {
        "type": "devices.capabilities.quasar", "retrievable": false, "reportable": false,
        "parameters": {"instance": "tts"}, "state": {"instance": "tts"}
      },
      {
        "type": "devices.capabilities.quasar", "retrievable": false, "reportable": false,
        "parameters": {"instance": "stop_everything"}, "state": {"instance": "stop_everything"}
      },
      {
        "type": "devices.capabilities.quasar", "retrievable": false, "reportable": false,
        "parameters": {"instance": "collection"}, "state": {"instance": "collection"}
      },
      {
        "type": "devices.capabilities.quasar", "retrievable": false, "reportable": false,
        "parameters": {"instance": "alice_show"}, "state": {"instance": "alice_show"}
      },
      {
        "type": "devices.capabilities.quasar", "retrievable": false, "reportable": false,
        "parameters": {"instance": "sound_play"}, "state": {"instance": "sound_play"}
      },
      {
        "type": "devices.capabilities.voice_activity_detector", "retrievable": false, "reportable": true,
        "parameters": {"instance": "voice_activity_detector"}, "state": {"instance": "voice_activity_detector"}
      },
      {
        "type": "devices.capabilities.alarm", "retrievable": false, "reportable": false,
        "parameters": {"instance": "alarm"}, "state": null
      },
      {
        "type": "devices.capabilities.intonation_spotter", "retrievable": false, "reportable": true,
        "parameters": {"instance": "intonation_spotter"}, "state": {"instance": "intonation_spotter"}
      },
      {
        "type": "devices.capabilities.speaker_do_not_disturb", "retrievable": false, "reportable": true,
        "parameters": {"instance": "do_not_disturb"}, "state": {"instance": "do_not_disturb"}
      },
      {
        "type": "devices.capabilities.localization", "retrievable": false, "reportable": true,
        "parameters": {"instance": "localization"}, "state": {"instance": "localization"}
      },
      {
        "type": "devices.capabilities.voice_enrollment", "retrievable": false, "reportable": true,
        "parameters": {"instance": "voice_enrollment", "supports_share_directive": false},
        "state": {"instance": "voice_enrollment"}
      },
      {
        "type": "devices.capabilities.stereo_pair", "retrievable": false, "reportable": true,
        "parameters": {"instance": "stereo_pair"}, "state": {"instance": "stereo_pair"}
      },
      {
        "type": "devices.capabilities.phone_calls", "retrievable": false, "reportable": true,
        "parameters": {"instance": "phone_calls"}, "state": {"instance": "phone_calls"}
      },
      {
        "type": "devices.capabilities.audio_player", "retrievable": false, "reportable": true,
        "parameters": {
          "instance": "audio_player", "generic_hls_playback_support": false, "auto_quality_enabled": false,
          "karaoke_support": false, "music_set_support": false
        },
        "state": {"instance": "audio_player", "state_type": "", "title": "", "subtitle": ""}
      },
      {
        "type": "devices.capabilities.wifi", "retrievable": false, "reportable": true, "parameters": {"instance": "wifi"},
        "state": {"instance": "wifi"}
      },
      {
        "type": "devices.capabilities.builtin_buttons", "retrievable": false, "reportable": true,
        "parameters": {"instance": "builtin_buttons", "supports_blocking_by_user": true},
        "state": {"instance": "builtin_buttons"}
      },
      {
        "type": "devices.capabilities.kids_pro", "retrievable": false, "reportable": true,
        "parameters": {"instance": "kids_pro"}, "state": {"instance": "kids_pro"}
      },
      {
        "type": "devices.capabilities.assistant_response_style", "retrievable": false, "reportable": true,
        "parameters": {"instance": "assistant_response_style"}, "state": {"instance": "assistant_response_style"}
      }
    ],
    "properties": [
      {
        "type": "devices.properties.event", "retrievable": false, "reportable": true,
        "parameters": {
          "instance": "voice_activity",
          "events": [
            {"value": "speech_finished"}, {"value": "no_speech_within_5m"}, {"value": "no_speech_within_10m"},
            {"value": "no_speech_within_30m"}, {"value": "speech_finished_multiple"}
          ]
        },
        "state": null
      }
    ],
    "quasar_info": {"device_id": "station", "platform": "yandexmicro"}
  },
  "station/yandexmidi": {
    "type": "devices.types.smart_speaker.yandex.station.midi", "state": "online",
    "capabilities": [
      {
        "type": "devices.capabilities.color_setting", "retrievable": false, "reportable": false,
        "parameters": {
          "instance": "color", "custom_scenes_available": false,
          "scenes": [{"id": "lava_lamp"}, {"id": "inactive"}, {"id": "night"}, {"id": "candle"}], "custom_palette": null,
          "custom_scenes": null
        },
        "state": {"instance": "scene", "value": {"id": "lava_lamp"}}
      },
      {
        "type": "devices.capabilities.quasar.server_action", "retrievable": false, "reportable": false,
        "parameters": {"instance": "text_action"}, "state": null
      },
      {
        "type": "devices.capabilities.quasar.server_action", "retrievable": false, "reportable": false,
        "parameters": {"instance": "phrase_action"}, "state": null
      },
      {
        "type": "devices.capabilities.quasar", "retrievable": false, "reportable": false,
        "parameters": {"instance": "tts"}, "state": {"instance": "tts"}
      },
      {
        "type": "devices.capabilities.quasar", "retrievable": false, "reportable": false,
        "parameters": {"instance": "volume"}, "state": {"instance": "volume", "value": 5}
      },
      {
        "type": "devices.capabilities.quasar", "retrievable": false, "reportable": false,
        "parameters": {"instance": "weather"}, "state": {"instance": "weather"}
      },
      {
        "type": "devices.capabilities.quasar", "retrievable": false, "reportable": false,
        "parameters": {"instance": "stop_everything"}, "state": {"instance": "stop_everything"}
      },
      {
        "type": "devices.capabilities.quasar", "retrievable": false, "reportable": false,
        "parameters": {"instance": "sound_play"}, "state": {"instance": "sound_play"}
      },
      {
        "type": "devices.capabilities.quasar", "retrievable": false, "reportable": false,
        "parameters": {"instance": "news"}, "state": {"instance": "news"}
      },
      {
        "type": "devices.capabilities.quasar", "retrievable": false, "reportable": false,
        "parameters": {"instance": "music_play"}, "state": {"instance": "music_play"}
      },
      {
        "type": "devices.capabilities.quasar", "retrievable": false, "reportable": false,
        "parameters": {"instance": "collection"}, "state": {"instance": "collection"}
      },
      {
        "type": "devices.capabilities.quasar", "retrievable": false, "reportable": false,
        "parameters": {"instance": "alice_show"}, "state": {"instance": "alice_show"}
      },
      {
        "type": "devices.capabilities.zigbee_coordinator", "retrievable": true, "reportable": true,
        "parameters": {"instance": "zigbee_coordinator"}, "state": {"instance": "zigbee_coordinator"}
      },
      {
        "type": "devices.capabilities.voice_activity_detector", "retrievable": false, "reportable": true,
        "parameters": {"instance": "voice_activity_detector"}, "state": {"instance": "voice_activity_detector"}
      },
      {
        "type": "devices.capabilities.alarm", "retrievable": false, "reportable": false,
        "parameters": {"instance": "alarm"}, "state": null
      },
      {
        "type": "devices.capabilities.intonation_spotter", "retrievable": false, "reportable": true,
        "parameters": {"instance": "intonation_spotter"}, "state": {"instance": "intonation_spotter"}
      },
      {
        "type": "devices.capabilities.speaker_do_not_disturb", "retrievable": false, "reportable": true,
        "parameters": {"instance": "do_not_disturb"}, "state": {"instance": "do_not_disturb"}
      },
      {
        "type": "devices.capabilities.localization", "retrievable": false, "reportable": true,
        "parameters": {"instance": "localization"}, "state": {"instance": "localization"}
      },
      {
        "type": "devices.capabilities.voice_enrollment", "retrievable": false, "reportable": true,
        "parameters": {"instance": "voice_enrollment", "supports_share_directive": false},
        "state": {"instance": "voice_enrollment"}
      },
      {
        "type": "devices.capabilities.stereo_pair", "retrievable": false, "reportable": true,
        "parameters": {"instance": "stereo_pair"}, "state": {"instance": "stereo_pair"}
      },
      {
        "type": "devices.capabilities.phone_calls", "retrievable": false, "reportable": true,
        "parameters": {"instance": "phone_calls"}, "state": {"instance": "phone_calls"}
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
      },
      {
        "type": "devices.capabilities.wifi", "retrievable": false, "reportable": true, "parameters": {"instance": "wifi"},
        "state": {"instance": "wifi"}
      },
      {
        "type": "devices.capabilities.builtin_buttons", "retrievable": false, "reportable": true,
        "parameters": {"instance": "builtin_buttons", "supports_blocking_by_user": true},
        "state": {"instance": "builtin_buttons"}
      },
      {
        "type": "devices.capabilities.kids_pro", "retrievable": false, "reportable": true,
        "parameters": {"instance": "kids_pro"}, "state": {"instance": "kids_pro"}
      },
      {
        "type": "devices.capabilities.assistant_response_style", "retrievable": false, "reportable": true,
        "parameters": {"instance": "assistant_response_style"}, "state": {"instance": "assistant_response_style"}
      },
      {
        "type": "devices.capabilities.custom_spotter", "retrievable": false, "reportable": true,
        "parameters": {"instance": "custom_spotter"}, "state": {"instance": "custom_spotter"}
      },
      {
        "type": "devices.capabilities.led_animation", "retrievable": false, "reportable": true,
        "parameters": {"instance": "led_animation"}, "state": {"instance": "led_animation"}
      },
      {
        "type": "devices.capabilities.led_idle_animation", "retrievable": false, "reportable": true,
        "parameters": {"instance": "led_idle_animation"}, "state": {"instance": "led_idle_animation"}
      },
      {
        "type": "devices.capabilities.screen_brightness", "retrievable": false, "reportable": true,
        "parameters": {"instance": "screen_brightness"}, "state": {"instance": "screen_brightness"}
      }
    ],
    "properties": [
      {
        "type": "devices.properties.event", "retrievable": false, "reportable": true,
        "parameters": {
          "instance": "voice_activity",
          "events": [
            {"value": "speech_finished"}, {"value": "no_speech_within_5m"}, {"value": "no_speech_within_10m"},
            {"value": "no_speech_within_30m"}, {"value": "speech_finished_multiple"}
          ]
        },
        "state": null
      }
    ],
    "quasar_info": {"device_id": "station", "platform": "yandexmidi"}
  },
  "station/yandexmini": {
    "type": "devices.types.smart_speaker.yandex.station.mini", "state": "online",
    "capabilities": [
      {
        "type": "devices.capabilities.quasar.server_action", "retrievable": false, "reportable": false,
        "parameters": {"instance": "phrase_action"}, "state": null
      },
      {
        "type": "devices.capabilities.quasar.server_action", "retrievable": false, "reportable": false,
        "parameters": {"instance": "text_action"}, "state": null
      },
      {
        "type": "devices.capabilities.quasar", "retrievable": false, "reportable": false,
        "parameters": {"instance": "volume"}, "state": {"instance": "volume", "value": 5}
      },
      {
        "type": "devices.capabilities.quasar", "retrievable": false, "reportable": false,
        "parameters": {"instance": "sound_play"}, "state": {"instance": "sound_play"}
      },
      {
        "type": "devices.capabilities.quasar", "retrievable": false, "reportable": false,
        "parameters": {"instance": "tts"}, "state": {"instance": "tts"}
      },
      {
        "type": "devices.capabilities.quasar", "retrievable": false, "reportable": false,
        "parameters": {"instance": "stop_everything"}, "state": {"instance": "stop_everything"}
      },
      {
        "type": "devices.capabilities.quasar", "retrievable": false, "reportable": false,
        "parameters": {"instance": "weather"}, "state": {"instance": "weather"}
      },
      {
        "type": "devices.capabilities.quasar", "retrievable": false, "reportable": false,
        "parameters": {"instance": "alice_show"}, "state": {"instance": "alice_show"}
      },
      {
        "type": "devices.capabilities.quasar", "retrievable": false, "reportable": false,
        "parameters": {"instance": "collection"}, "state": {"instance": "collection"}
      },
      {
        "type": "devices.capabilities.quasar", "retrievable": false, "reportable": false,
        "parameters": {"instance": "news"}, "state": {"instance": "news"}
      },
      {
        "type": "devices.capabilities.quasar", "retrievable": false, "reportable": false,
        "parameters": {"instance": "music_play"}, "state": {"instance": "music_play"}
      },
      {
        "type": "devices.capabilities.voice_activity_detector", "retrievable": false, "reportable": true,
        "parameters": {"instance": "voice_activity_detector"}, "state": {"instance": "voice_activity_detector"}
      },
      {
        "type": "devices.capabilities.alarm", "retrievable": false, "reportable": false,
        "parameters": {"instance": "alarm"}, "state": null
      },
      {
        "type": "devices.capabilities.intonation_spotter", "retrievable": false, "reportable": true,
        "parameters": {"instance": "intonation_spotter"}, "state": {"instance": "intonation_spotter"}
      },
      {
        "type": "devices.capabilities.speaker_do_not_disturb", "retrievable": false, "reportable": true,
        "parameters": {"instance": "do_not_disturb"}, "state": {"instance": "do_not_disturb"}
      },
      {
        "type": "devices.capabilities.localization", "retrievable": false, "reportable": true,
        "parameters": {"instance": "localization"}, "state": {"instance": "localization"}
      },
      {
        "type": "devices.capabilities.voice_enrollment", "retrievable": false, "reportable": true,
        "parameters": {"instance": "voice_enrollment", "supports_share_directive": false},
        "state": {"instance": "voice_enrollment"}
      },
      {
        "type": "devices.capabilities.stereo_pair", "retrievable": false, "reportable": true,
        "parameters": {"instance": "stereo_pair"}, "state": {"instance": "stereo_pair"}
      },
      {
        "type": "devices.capabilities.gesture_recognition", "retrievable": false, "reportable": true,
        "parameters": {"instance": "gesture_recognition"}, "state": {"instance": "gesture_recognition"}
      },
      {
        "type": "devices.capabilities.phone_calls", "retrievable": false, "reportable": true,
        "parameters": {"instance": "phone_calls"}, "state": {"instance": "phone_calls"}
      },
      {
        "type": "devices.capabilities.audio_player", "retrievable": false, "reportable": true,
        "parameters": {
          "instance": "audio_player", "generic_hls_playback_support": false, "auto_quality_enabled": false,
          "karaoke_support": false, "music_set_support": false
        },
        "state": {"instance": "audio_player", "state_type": "", "title": "", "subtitle": ""}
      },
      {
        "type": "devices.capabilities.wifi", "retrievable": false, "reportable": true, "parameters": {"instance": "wifi"},
        "state": {"instance": "wifi"}
      },
      {
        "type": "devices.capabilities.builtin_buttons", "retrievable": false, "reportable": true,
        "parameters": {"instance": "builtin_buttons", "supports_blocking_by_user": true},
        "state": {"instance": "builtin_buttons"}
      },
      {
        "type": "devices.capabilities.kids_pro", "retrievable": false, "reportable": true,
        "parameters": {"instance": "kids_pro"}, "state": {"instance": "kids_pro"}
      },
      {
        "type": "devices.capabilities.assistant_response_style", "retrievable": false, "reportable": true,
        "parameters": {"instance": "assistant_response_style"}, "state": {"instance": "assistant_response_style"}
      }
    ],
    "properties": [
      {
        "type": "devices.properties.event", "retrievable": false, "reportable": true,
        "parameters": {
          "instance": "voice_activity",
          "events": [
            {"value": "speech_finished"}, {"value": "no_speech_within_5m"}, {"value": "no_speech_within_10m"},
            {"value": "no_speech_within_30m"}, {"value": "speech_finished_multiple"}
          ]
        },
        "state": null
      }
    ],
    "quasar_info": {"device_id": "station", "platform": "yandexmini"}
  },
  "station/yandexmini_2_clock": {
    "type": "devices.types.smart_speaker.yandex.station.mini_2", "state": "online",
    "capabilities": [
      {
        "type": "devices.capabilities.quasar.server_action", "retrievable": false, "reportable": false,
        "parameters": {"instance": "phrase_action"}, "state": null
      },
      {
        "type": "devices.capabilities.quasar.server_action", "retrievable": false, "reportable": false,
        "parameters": {"instance": "text_action"}, "state": null
      },
      {
        "type": "devices.capabilities.quasar", "retrievable": false, "reportable": false,
        "parameters": {"instance": "volume"}, "state": {"instance": "volume", "value": 5}
      },
      {
        "type": "devices.capabilities.quasar", "retrievable": false, "reportable": false,
        "parameters": {"instance": "news"}, "state": {"instance": "news"}
      },
      {
        "type": "devices.capabilities.quasar", "retrievable": false, "reportable": false,
        "parameters": {"instance": "weather"}, "state": {"instance": "weather"}
      },
      {
        "type": "devices.capabilities.quasar", "retrievable": false, "reportable": false,
        "parameters": {"instance": "collection"}, "state": {"instance": "collection"}
      },
      {
        "type": "devices.capabilities.quasar", "retrievable": false, "reportable": false,
        "parameters": {"instance": "tts"}, "state": {"instance": "tts"}
      },
      {
        "type": "devices.capabilities.quasar", "retrievable": false, "reportable": false,
        "parameters": {"instance": "stop_everything"}, "state": {"instance": "stop_everything"}
      },
      {
        "type": "devices.capabilities.quasar", "retrievable": false, "reportable": false,
        "parameters": {"instance": "music_play"}, "state": {"instance": "music_play"}
      },
      {
        "type": "devices.capabilities.quasar", "retrievable": false, "reportable": false,
        "parameters": {"instance": "sound_play"}, "state": {"instance": "sound_play"}
      },
      {
        "type": "devices.capabilities.quasar", "retrievable": false, "reportable": false,
        "parameters": {"instance": "alice_show"}, "state": {"instance": "alice_show"}
      },
      {
        "type": "devices.capabilities.voice_activity_detector", "retrievable": false, "reportable": true,
        "parameters": {"instance": "voice_activity_detector"}, "state": {"instance": "voice_activity_detector"}
      },
      {
        "type": "devices.capabilities.alarm", "retrievable": false, "reportable": false,
        "parameters": {"instance": "alarm"}, "state": null
      },
      {
        "type": "devices.capabilities.intonation_spotter", "retrievable": false, "reportable": true,
        "parameters": {"instance": "intonation_spotter"}, "state": {"instance": "intonation_spotter"}
      },
      {
        "type": "devices.capabilities.speaker_do_not_disturb", "retrievable": false, "reportable": true,
        "parameters": {"instance": "do_not_disturb"}, "state": {"instance": "do_not_disturb"}
      },
      {
        "type": "devices.capabilities.localization", "retrievable": false, "reportable": true,
        "parameters": {"instance": "localization"}, "state": {"instance": "localization"}
      },
      {
        "type": "devices.capabilities.voice_enrollment", "retrievable": false, "reportable": true,
        "parameters": {"instance": "voice_enrollment", "supports_share_directive": false},
        "state": {"instance": "voice_enrollment"}
      },
      {
        "type": "devices.capabilities.stereo_pair", "retrievable": false, "reportable": true,
        "parameters": {"instance": "stereo_pair"}, "state": {"instance": "stereo_pair"}
      },
      {
        "type": "devices.capabilities.phone_calls", "retrievable": false, "reportable": true,
        "parameters": {"instance": "phone_calls"}, "state": {"instance": "phone_calls"}
      },
      {
        "type": "devices.capabilities.audio_player", "retrievable": false, "reportable": true,
        "parameters": {
          "instance": "audio_player", "generic_hls_playback_support": false, "auto_quality_enabled": false,
          "karaoke_support": false, "music_set_support": false
        },
        "state": {"instance": "audio_player", "state_type": "", "title": "", "subtitle": ""}
      },
      {
        "type": "devices.capabilities.wifi", "retrievable": false, "reportable": true, "parameters": {"instance": "wifi"},
        "state": {"instance": "wifi"}
      },
      {
        "type": "devices.capabilities.builtin_buttons", "retrievable": false, "reportable": true,
        "parameters": {"instance": "builtin_buttons", "supports_blocking_by_user": true},
        "state": {"instance": "builtin_buttons"}
      },
      {
        "type": "devices.capabilities.kids_pro", "retrievable": false, "reportable": true,
        "parameters": {"instance": "kids_pro"}, "state": {"instance": "kids_pro"}
      },
      {
        "type": "devices.capabilities.assistant_response_style", "retrievable": false, "reportable": true,
        "parameters": {"instance": "assistant_response_style"}, "state": {"instance": "assistant_response_style"}
      },
      {
        "type": "devices.capabilities.led_time_visualization", "retrievable": false, "reportable": true,
        "parameters": {"instance": "led_time_visualization"}, "state": {"instance": "led_time_visualization"}
      },
      {
        "type": "devices.capabilities.screen_brightness", "retrievable": false, "reportable": true,
        "parameters": {"instance": "screen_brightness"}, "state": {"instance": "screen_brightness"}
      }
    ],
    "properties": [
      {
        "type": "devices.properties.event", "retrievable": false, "reportable": true,
        "parameters": {
          "instance": "voice_activity",
          "events": [
            {"value": "speech_finished"}, {"value": "no_speech_within_5m"}, {"value": "no_speech_within_10m"},
            {"value": "no_speech_within_30m"}, {"value": "speech_finished_multiple"}
          ]
        },
        "state": null
      }
    ],
    "quasar_info": {"device_id": "station", "platform": "yandexmini_2"}
  },
  "station/yandexmini_2_no_clock": {
    "type": "devices.types.smart_speaker.yandex.station.mini_2_no_clock", "state": "online",
    "capabilities": [
      {
        "type": "devices.capabilities.quasar.server_action", "retrievable": false, "reportable": false,
        "parameters": {"instance": "phrase_action"}, "state": null
      },
      {
        "type": "devices.capabilities.quasar.server_action", "retrievable": false, "reportable": false,
        "parameters": {"instance": "text_action"}, "state": null
      },
      {
        "type": "devices.capabilities.quasar", "retrievable": false, "reportable": false,
        "parameters": {"instance": "tts"}, "state": {"instance": "tts"}
      },
      {
        "type": "devices.capabilities.quasar", "retrievable": false, "reportable": false,
        "parameters": {"instance": "stop_everything"}, "state": {"instance": "stop_everything"}
      },
      {
        "type": "devices.capabilities.quasar", "retrievable": false, "reportable": false,
        "parameters": {"instance": "weather"}, "state": {"instance": "weather"}
      },
      {
        "type": "devices.capabilities.quasar", "retrievable": false, "reportable": false,
        "parameters": {"instance": "volume"}, "state": {"instance": "volume", "value": 5}
      },
      {
        "type": "devices.capabilities.quasar", "retrievable": false, "reportable": false,
        "parameters": {"instance": "alice_show"}, "state": {"instance": "alice_show"}
      },
      {
        "type": "devices.capabilities.quasar", "retrievable": false, "reportable": false,
        "parameters": {"instance": "collection"}, "state": {"instance": "collection"}
      },
      {
        "type": "devices.capabilities.quasar", "retrievable": false, "reportable": false,
        "parameters": {"instance": "music_play"}, "state": {"instance": "music_play"}
      },
      {
        "type": "devices.capabilities.quasar", "retrievable": false, "reportable": false,
        "parameters": {"instance": "news"}, "state": {"instance": "news"}
      },
      {
        "type": "devices.capabilities.quasar", "retrievable": false, "reportable": false,
        "parameters": {"instance": "sound_play"}, "state": {"instance": "sound_play"}
      },
      {
        "type": "devices.capabilities.voice_activity_detector", "retrievable": false, "reportable": true,
        "parameters": {"instance": "voice_activity_detector"}, "state": {"instance": "voice_activity_detector"}
      },
      {
        "type": "devices.capabilities.alarm", "retrievable": false, "reportable": false,
        "parameters": {"instance": "alarm"}, "state": null
      },
      {
        "type": "devices.capabilities.intonation_spotter", "retrievable": false, "reportable": true,
        "parameters": {"instance": "intonation_spotter"}, "state": {"instance": "intonation_spotter"}
      },
      {
        "type": "devices.capabilities.speaker_do_not_disturb", "retrievable": false, "reportable": true,
        "parameters": {"instance": "do_not_disturb"}, "state": {"instance": "do_not_disturb"}
      },
      {
        "type": "devices.capabilities.localization", "retrievable": false, "reportable": true,
        "parameters": {"instance": "localization"}, "state": {"instance": "localization"}
      },
      {
        "type": "devices.capabilities.voice_enrollment", "retrievable": false, "reportable": true,
        "parameters": {"instance": "voice_enrollment", "supports_share_directive": false},
        "state": {"instance": "voice_enrollment"}
      },
      {
        "type": "devices.capabilities.stereo_pair", "retrievable": false, "reportable": true,
        "parameters": {"instance": "stereo_pair"}, "state": {"instance": "stereo_pair"}
      },
      {
        "type": "devices.capabilities.phone_calls", "retrievable": false, "reportable": true,
        "parameters": {"instance": "phone_calls"}, "state": {"instance": "phone_calls"}
      },
      {
        "type": "devices.capabilities.audio_player", "retrievable": false, "reportable": true,
        "parameters": {
          "instance": "audio_player", "generic_hls_playback_support": false, "auto_quality_enabled": false,
          "karaoke_support": false, "music_set_support": false
        },
        "state": {"instance": "audio_player", "state_type": "", "title": "", "subtitle": ""}
      },
      {
        "type": "devices.capabilities.wifi", "retrievable": false, "reportable": true, "parameters": {"instance": "wifi"},
        "state": {"instance": "wifi"}
      },
      {
        "type": "devices.capabilities.kids_pro", "retrievable": false, "reportable": true,
        "parameters": {"instance": "kids_pro"}, "state": {"instance": "kids_pro"}
      },
      {
        "type": "devices.capabilities.assistant_response_style", "retrievable": false, "reportable": true,
        "parameters": {"instance": "assistant_response_style"}, "state": {"instance": "assistant_response_style"}
      }
    ],
    "properties": [
      {
        "type": "devices.properties.event", "retrievable": false, "reportable": true,
        "parameters": {
          "instance": "voice_activity",
          "events": [
            {"value": "speech_finished"}, {"value": "no_speech_within_5m"}, {"value": "no_speech_within_10m"},
            {"value": "no_speech_within_30m"}, {"value": "speech_finished_multiple"}
          ]
        },
        "state": null
      }
    ],
    "quasar_info": {"device_id": "station", "platform": "yandexmini_2"}
  },
  "station/yandexmini_2_no_alarm": {
    "type": "devices.types.smart_speaker.yandex.station.mini_2_no_clock", "state": "online",
    "capabilities": [
      {
        "type": "devices.capabilities.quasar.server_action", "retrievable": false, "reportable": false,
        "parameters": {"instance": "phrase_action"}, "state": null
      },
      {
        "type": "devices.capabilities.quasar.server_action", "retrievable": false, "reportable": false,
        "parameters": {"instance": "text_action"}, "state": null
      },
      {
        "type": "devices.capabilities.quasar", "retrievable": false, "reportable": false,
        "parameters": {"instance": "news"}, "state": {"instance": "news"}
      },
      {
        "type": "devices.capabilities.quasar", "retrievable": false, "reportable": false,
        "parameters": {"instance": "sound_play"}, "state": {"instance": "sound_play"}
      },
      {
        "type": "devices.capabilities.quasar", "retrievable": false, "reportable": false,
        "parameters": {"instance": "weather"}, "state": {"instance": "weather"}
      },
      {
        "type": "devices.capabilities.quasar", "retrievable": false, "reportable": false,
        "parameters": {"instance": "volume"}, "state": {"instance": "volume", "value": 5}
      },
      {
        "type": "devices.capabilities.quasar", "retrievable": false, "reportable": false,
        "parameters": {"instance": "tts"}, "state": {"instance": "tts"}
      },
      {
        "type": "devices.capabilities.quasar", "retrievable": false, "reportable": false,
        "parameters": {"instance": "alice_show"}, "state": {"instance": "alice_show"}
      },
      {
        "type": "devices.capabilities.quasar", "retrievable": false, "reportable": false,
        "parameters": {"instance": "collection"}, "state": {"instance": "collection"}
      },
      {
        "type": "devices.capabilities.quasar", "retrievable": false, "reportable": false,
        "parameters": {"instance": "music_play"}, "state": {"instance": "music_play"}
      },
      {
        "type": "devices.capabilities.quasar", "retrievable": false, "reportable": false,
        "parameters": {"instance": "stop_everything"}, "state": {"instance": "stop_everything"}
      },
      {
        "type": "devices.capabilities.voice_activity_detector", "retrievable": false, "reportable": true,
        "parameters": {"instance": "voice_activity_detector"}, "state": {"instance": "voice_activity_detector"}
      },
      {
        "type": "devices.capabilities.speaker_do_not_disturb", "retrievable": false, "reportable": true,
        "parameters": {"instance": "do_not_disturb"}, "state": {"instance": "do_not_disturb"}
      },
      {
        "type": "devices.capabilities.localization", "retrievable": false, "reportable": true,
        "parameters": {"instance": "localization"}, "state": {"instance": "localization"}
      },
      {
        "type": "devices.capabilities.voice_enrollment", "retrievable": false, "reportable": true,
        "parameters": {"instance": "voice_enrollment", "supports_share_directive": false},
        "state": {"instance": "voice_enrollment"}
      },
      {
        "type": "devices.capabilities.stereo_pair", "retrievable": false, "reportable": true,
        "parameters": {"instance": "stereo_pair"}, "state": {"instance": "stereo_pair"}
      },
      {
        "type": "devices.capabilities.phone_calls", "retrievable": false, "reportable": true,
        "parameters": {"instance": "phone_calls"}, "state": {"instance": "phone_calls"}
      },
      {
        "type": "devices.capabilities.audio_player", "retrievable": false, "reportable": true,
        "parameters": {
          "instance": "audio_player", "generic_hls_playback_support": false, "auto_quality_enabled": false,
          "karaoke_support": false, "music_set_support": false
        },
        "state": {"instance": "audio_player", "state_type": "", "title": "", "subtitle": ""}
      },
      {
        "type": "devices.capabilities.wifi", "retrievable": false, "reportable": true, "parameters": {"instance": "wifi"},
        "state": {"instance": "wifi"}
      },
      {
        "type": "devices.capabilities.kids_pro", "retrievable": false, "reportable": true,
        "parameters": {"instance": "kids_pro"}, "state": {"instance": "kids_pro"}
      },
      {
        "type": "devices.capabilities.assistant_response_style", "retrievable": false, "reportable": true,
        "parameters": {"instance": "assistant_response_style"}, "state": {"instance": "assistant_response_style"}
      }
    ],
    "properties": [
      {
        "type": "devices.properties.event", "retrievable": false, "reportable": true,
        "parameters": {
          "instance": "voice_activity",
          "events": [
            {"value": "speech_finished"}, {"value": "no_speech_within_5m"}, {"value": "no_speech_within_10m"},
            {"value": "no_speech_within_30m"}, {"value": "speech_finished_multiple"}
          ]
        },
        "state": null
      }
    ],
    "quasar_info": {"device_id": "station", "platform": "yandexmini_2"}
  },
  "station/nebula": {
    "type": "devices.types.smart_speaker.yandex.station.nebula", "state": "online",
    "capabilities": [
      {
        "type": "devices.capabilities.color_setting", "retrievable": false, "reportable": false,
        "parameters": {
          "instance": "color", "custom_scenes_available": false,
          "scenes": [{"id": "lava_lamp"}, {"id": "inactive"}, {"id": "night"}, {"id": "candle"}], "custom_palette": null,
          "custom_scenes": null
        },
        "state": {"instance": "scene", "value": {"id": "lava_lamp"}}
      },
      {
        "type": "devices.capabilities.quasar.server_action", "retrievable": false, "reportable": false,
        "parameters": {"instance": "text_action"}, "state": null
      },
      {
        "type": "devices.capabilities.quasar.server_action", "retrievable": false, "reportable": false,
        "parameters": {"instance": "phrase_action"}, "state": null
      },
      {
        "type": "devices.capabilities.quasar", "retrievable": false, "reportable": false,
        "parameters": {"instance": "volume"}, "state": {"instance": "volume", "value": 5}
      },
      {
        "type": "devices.capabilities.quasar", "retrievable": false, "reportable": false,
        "parameters": {"instance": "weather"}, "state": {"instance": "weather"}
      },
      {
        "type": "devices.capabilities.quasar", "retrievable": false, "reportable": false,
        "parameters": {"instance": "tts"}, "state": {"instance": "tts"}
      },
      {
        "type": "devices.capabilities.quasar", "retrievable": false, "reportable": false,
        "parameters": {"instance": "stop_everything"}, "state": {"instance": "stop_everything"}
      },
      {
        "type": "devices.capabilities.quasar", "retrievable": false, "reportable": false,
        "parameters": {"instance": "sound_play"}, "state": {"instance": "sound_play"}
      },
      {
        "type": "devices.capabilities.quasar", "retrievable": false, "reportable": false,
        "parameters": {"instance": "news"}, "state": {"instance": "news"}
      },
      {
        "type": "devices.capabilities.quasar", "retrievable": false, "reportable": false,
        "parameters": {"instance": "music_play"}, "state": {"instance": "music_play"}
      },
      {
        "type": "devices.capabilities.quasar", "retrievable": false, "reportable": false,
        "parameters": {"instance": "collection"}, "state": {"instance": "collection"}
      },
      {
        "type": "devices.capabilities.quasar", "retrievable": false, "reportable": false,
        "parameters": {"instance": "alice_show"}, "state": {"instance": "alice_show"}
      },
      {
        "type": "devices.capabilities.buzzer", "retrievable": false, "reportable": false,
        "parameters": {"instance": "buzzer_sound_play"}, "state": {"instance": "buzzer_sound_play"}
      },
      {
        "type": "devices.capabilities.companion_screen_ui_skin", "retrievable": false, "reportable": true,
        "parameters": {"instance": "companion_screen_ui_skin"}, "state": {"instance": "companion_screen_ui_skin"}
      },
      {
        "type": "devices.capabilities.voice_activity_detector", "retrievable": false, "reportable": true,
        "parameters": {"instance": "voice_activity_detector"}, "state": {"instance": "voice_activity_detector"}
      },
      {
        "type": "devices.capabilities.alarm", "retrievable": false, "reportable": false,
        "parameters": {"instance": "alarm"}, "state": null
      },
      {
        "type": "devices.capabilities.stereo_pair", "retrievable": false, "reportable": true,
        "parameters": {"instance": "stereo_pair"}, "state": {"instance": "stereo_pair"}
      },
      {
        "type": "devices.capabilities.phone_calls", "retrievable": false, "reportable": true,
        "parameters": {"instance": "phone_calls"}, "state": {"instance": "phone_calls"}
      },
      {
        "type": "devices.capabilities.equalizer", "retrievable": false, "reportable": true,
        "parameters": {"instance": "equalizer"}, "state": {"instance": "equalizer"}
      },
      {
        "type": "devices.capabilities.builtin_buttons", "retrievable": false, "reportable": true,
        "parameters": {"instance": "builtin_buttons", "supports_blocking_by_user": true},
        "state": {"instance": "builtin_buttons"}
      },
      {
        "type": "devices.capabilities.widget_stack", "retrievable": false, "reportable": true,
        "parameters": {"instance": "widget_stack"}, "state": {"instance": "widget_stack"}
      },
      {
        "type": "devices.capabilities.kids_pro", "retrievable": false, "reportable": true,
        "parameters": {"instance": "kids_pro"}, "state": {"instance": "kids_pro"}
      },
      {
        "type": "devices.capabilities.assistant_response_style", "retrievable": false, "reportable": true,
        "parameters": {"instance": "assistant_response_style"}, "state": {"instance": "assistant_response_style"}
      },
      {
        "type": "devices.capabilities.custom_spotter", "retrievable": false, "reportable": true,
        "parameters": {"instance": "custom_spotter"}, "state": {"instance": "custom_spotter"}
      },
      {
        "type": "devices.capabilities.sound_routing", "retrievable": false, "reportable": true,
        "parameters": {"instance": "sound_routing"}, "state": {"instance": "sound_routing"}
      },
      {
        "type": "devices.capabilities.virtual_surround", "retrievable": false, "reportable": true,
        "parameters": {"instance": "virtual_surround"}, "state": {"instance": "virtual_surround"}
      },
      {
        "type": "devices.capabilities.intonation_interruption", "retrievable": false, "reportable": true,
        "parameters": {"instance": "intonation_interruption"}, "state": {"instance": "intonation_interruption"}
      },
      {
        "type": "devices.capabilities.slu", "retrievable": false, "reportable": true, "parameters": {"instance": "slu"},
        "state": {"instance": "slu"}
      },
      {
        "type": "devices.capabilities.screen_on_off", "retrievable": false, "reportable": true,
        "parameters": {"instance": "screen_on_off"}, "state": {"instance": "screen_on_off"}
      },
      {
        "type": "devices.capabilities.noise_detector", "retrievable": false, "reportable": false,
        "parameters": {"instance": "noise_detector"}, "state": {"instance": "noise_detector"}
      },
      {
        "type": "devices.capabilities.screen_brightness", "retrievable": false, "reportable": true,
        "parameters": {"instance": "screen_brightness"}, "state": {"instance": "screen_brightness"}
      }
    ],
    "properties": [
      {
        "type": "devices.properties.event", "retrievable": false, "reportable": true,
        "parameters": {
          "instance": "voice_activity",
          "events": [
            {"value": "speech_finished"}, {"value": "no_speech_within_5m"}, {"value": "no_speech_within_10m"},
            {"value": "no_speech_within_30m"}, {"value": "speech_finished_multiple"}
          ]
        },
        "state": null
      },
      {
        "type": "devices.properties.event", "retrievable": false, "reportable": true,
        "parameters": {
          "instance": "noise",
          "events": [
            {"value": "clap"}, {"value": "double_clap"}, {"value": "snap"}, {"value": "fall"}, {"value": "stomp"},
            {"value": "child_cry"}, {"value": "water_sound"}, {"value": "alarm"}, {"value": "break_glass"},
            {"value": "dog_bark"}, {"value": "meow"}, {"value": "sneezing"}, {"value": "custom_noise"}
          ]
        },
        "state": null
      },
      {
        "type": "devices.properties.float", "retrievable": false, "reportable": true,
        "parameters": {"instance": "temperature", "unit": "unit.temperature.celsius"},
        "state": {"instance": "temperature", "value": 22.5}
      },
      {
        "type": "devices.properties.float", "retrievable": false, "reportable": true,
        "parameters": {"instance": "humidity", "unit": "unit.percent"}, "state": {"instance": "humidity", "value": 45}
      }
    ],
    "quasar_info": {"device_id": "station", "platform": "nebula"}
  },
  "station/orion_motion": {
    "type": "devices.types.smart_speaker.yandex.station.orion", "state": "online",
    "capabilities": [
      {
        "type": "devices.capabilities.color_setting", "retrievable": true, "reportable": true,
        "parameters": {
          "instance": "color", "custom_scenes_available": false, "color_model": "hsv",
          "temperature_k": {"min": 1000, "max": 9000},
          "palette": [{"id": "red", "type": "multicolor", "value": {"h": 0, "s": 100, "v": 100}}],
          "scenes": [
            {"id": "sunrise"}, {"id": "sunset"}, {"id": "circadian"}, {"id": "party"}, {"id": "seasons"}, {"id": "gaming"},
            {"id": "lava_lamp"}, {"id": "summer"}, {"id": "inactive"}, {"id": "night"}, {"id": "romance"},
            {"id": "color_music"}, {"id": "candle"}, {"id": "northern"}, {"id": "stroboscope"}, {"id": "color_shine"},
            {"id": "miracle"}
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
        "parameters": {"instance": "backlight"}, "state": {"instance": "backlight", "value": false}
      },
      {
        "type": "devices.capabilities.quasar.server_action", "retrievable": false, "reportable": false,
        "parameters": {"instance": "phrase_action"}, "state": null
      },
      {
        "type": "devices.capabilities.quasar.server_action", "retrievable": false, "reportable": false,
        "parameters": {"instance": "text_action"}, "state": null
      },
      {
        "type": "devices.capabilities.quasar", "retrievable": false, "reportable": false,
        "parameters": {"instance": "collection"}, "state": {"instance": "collection"}
      },
      {
        "type": "devices.capabilities.quasar", "retrievable": false, "reportable": false,
        "parameters": {"instance": "volume"}, "state": {"instance": "volume", "value": 5}
      },
      {
        "type": "devices.capabilities.quasar", "retrievable": false, "reportable": false,
        "parameters": {"instance": "weather"}, "state": {"instance": "weather"}
      },
      {
        "type": "devices.capabilities.quasar", "retrievable": false, "reportable": false,
        "parameters": {"instance": "tts"}, "state": {"instance": "tts"}
      },
      {
        "type": "devices.capabilities.quasar", "retrievable": false, "reportable": false,
        "parameters": {"instance": "stop_everything"}, "state": {"instance": "stop_everything"}
      },
      {
        "type": "devices.capabilities.quasar", "retrievable": false, "reportable": false,
        "parameters": {"instance": "sound_play"}, "state": {"instance": "sound_play"}
      },
      {
        "type": "devices.capabilities.quasar", "retrievable": false, "reportable": false,
        "parameters": {"instance": "news"}, "state": {"instance": "news"}
      },
      {
        "type": "devices.capabilities.quasar", "retrievable": false, "reportable": false,
        "parameters": {"instance": "music_play"}, "state": {"instance": "music_play"}
      },
      {
        "type": "devices.capabilities.quasar", "retrievable": false, "reportable": false,
        "parameters": {"instance": "alice_show"}, "state": {"instance": "alice_show"}
      },
      {
        "type": "devices.capabilities.led_mask", "retrievable": true, "reportable": true,
        "parameters": {"instance": "led_array"}, "state": {"instance": "led_array"}
      },
      {
        "type": "devices.capabilities.zigbee_coordinator", "retrievable": true, "reportable": true,
        "parameters": {"instance": "zigbee_coordinator"}, "state": {"instance": "zigbee_coordinator"}
      },
      {
        "type": "devices.capabilities.voice_activity_detector", "retrievable": false, "reportable": true,
        "parameters": {"instance": "voice_activity_detector"}, "state": {"instance": "voice_activity_detector"}
      },
      {
        "type": "devices.capabilities.alarm", "retrievable": false, "reportable": false,
        "parameters": {"instance": "alarm"}, "state": null
      },
      {
        "type": "devices.capabilities.intonation_spotter", "retrievable": false, "reportable": true,
        "parameters": {"instance": "intonation_spotter"}, "state": {"instance": "intonation_spotter"}
      },
      {
        "type": "devices.capabilities.voice_enrollment", "retrievable": false, "reportable": true,
        "parameters": {"instance": "voice_enrollment", "supports_share_directive": false},
        "state": {"instance": "voice_enrollment"}
      },
      {
        "type": "devices.capabilities.stereo_pair", "retrievable": false, "reportable": true,
        "parameters": {"instance": "stereo_pair"}, "state": {"instance": "stereo_pair"}
      },
      {
        "type": "devices.capabilities.phone_calls", "retrievable": false, "reportable": true,
        "parameters": {"instance": "phone_calls"}, "state": {"instance": "phone_calls"}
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
      },
      {
        "type": "devices.capabilities.wifi", "retrievable": false, "reportable": true, "parameters": {"instance": "wifi"},
        "state": {"instance": "wifi"}
      },
      {
        "type": "devices.capabilities.builtin_buttons", "retrievable": false, "reportable": true,
        "parameters": {"instance": "builtin_buttons", "supports_blocking_by_user": true},
        "state": {"instance": "builtin_buttons"}
      },
      {
        "type": "devices.capabilities.kids_pro", "retrievable": false, "reportable": true,
        "parameters": {"instance": "kids_pro"}, "state": {"instance": "kids_pro"}
      },
      {
        "type": "devices.capabilities.assistant_response_style", "retrievable": false, "reportable": true,
        "parameters": {"instance": "assistant_response_style"}, "state": {"instance": "assistant_response_style"}
      },
      {
        "type": "devices.capabilities.custom_spotter", "retrievable": false, "reportable": true,
        "parameters": {"instance": "custom_spotter"}, "state": {"instance": "custom_spotter"}
      },
      {
        "type": "devices.capabilities.led_animation", "retrievable": false, "reportable": true,
        "parameters": {"instance": "led_animation"}, "state": {"instance": "led_animation"}
      },
      {
        "type": "devices.capabilities.slu", "retrievable": false, "reportable": true, "parameters": {"instance": "slu"},
        "state": {"instance": "slu"}
      },
      {
        "type": "devices.capabilities.screen_brightness", "retrievable": false, "reportable": true,
        "parameters": {"instance": "screen_brightness"}, "state": {"instance": "screen_brightness"}
      }
    ],
    "properties": [
      {
        "type": "devices.properties.event", "retrievable": false, "reportable": true,
        "parameters": {
          "instance": "voice_activity",
          "events": [
            {"value": "speech_finished"}, {"value": "no_speech_within_5m"}, {"value": "no_speech_within_10m"},
            {"value": "no_speech_within_30m"}, {"value": "speech_finished_multiple"}
          ]
        },
        "state": null
      },
      {
        "type": "devices.properties.event", "retrievable": false, "reportable": true,
        "parameters": {
          "instance": "noise",
          "events": [
            {"value": "clap"}, {"value": "double_clap"}, {"value": "snap"}, {"value": "fall"}, {"value": "stomp"},
            {"value": "child_cry"}, {"value": "water_sound"}, {"value": "alarm"}, {"value": "break_glass"},
            {"value": "dog_bark"}, {"value": "meow"}, {"value": "sneezing"}, {"value": "custom_noise"}
          ]
        },
        "state": null
      },
      {
        "type": "devices.properties.event", "retrievable": false, "reportable": true,
        "parameters": {
          "instance": "motion",
          "events": [
            {"value": "detected"}, {"value": "not_detected_within_1m"}, {"value": "not_detected_within_2m"},
            {"value": "not_detected_within_5m"}, {"value": "not_detected_within_10m"}, {"value": "detected_multiple"}
          ]
        },
        "state": null
      }
    ],
    "quasar_info": {"device_id": "station", "platform": "orion"}
  },
  "station/orion": {
    "type": "devices.types.smart_speaker.yandex.station.orion", "state": "online",
    "capabilities": [
      {
        "type": "devices.capabilities.color_setting", "retrievable": true, "reportable": true,
        "parameters": {
          "instance": "color", "custom_scenes_available": false, "color_model": "hsv",
          "temperature_k": {"min": 1000, "max": 9000},
          "palette": [{"id": "red", "type": "multicolor", "value": {"h": 0, "s": 100, "v": 100}}],
          "scenes": [
            {"id": "sunrise"}, {"id": "sunset"}, {"id": "circadian"}, {"id": "party"}, {"id": "seasons"}, {"id": "gaming"},
            {"id": "lava_lamp"}, {"id": "summer"}, {"id": "inactive"}, {"id": "night"}, {"id": "romance"},
            {"id": "color_music"}, {"id": "candle"}, {"id": "northern"}, {"id": "stroboscope"}, {"id": "color_shine"},
            {"id": "miracle"}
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
        "parameters": {"instance": "backlight"}, "state": {"instance": "backlight", "value": true}
      },
      {
        "type": "devices.capabilities.quasar.server_action", "retrievable": false, "reportable": false,
        "parameters": {"instance": "phrase_action"}, "state": null
      },
      {
        "type": "devices.capabilities.quasar.server_action", "retrievable": false, "reportable": false,
        "parameters": {"instance": "text_action"}, "state": null
      },
      {
        "type": "devices.capabilities.quasar", "retrievable": false, "reportable": false,
        "parameters": {"instance": "collection"}, "state": {"instance": "collection"}
      },
      {
        "type": "devices.capabilities.quasar", "retrievable": false, "reportable": false,
        "parameters": {"instance": "volume"}, "state": {"instance": "volume", "value": 5}
      },
      {
        "type": "devices.capabilities.quasar", "retrievable": false, "reportable": false,
        "parameters": {"instance": "weather"}, "state": {"instance": "weather"}
      },
      {
        "type": "devices.capabilities.quasar", "retrievable": false, "reportable": false,
        "parameters": {"instance": "tts"}, "state": {"instance": "tts"}
      },
      {
        "type": "devices.capabilities.quasar", "retrievable": false, "reportable": false,
        "parameters": {"instance": "stop_everything"}, "state": {"instance": "stop_everything"}
      },
      {
        "type": "devices.capabilities.quasar", "retrievable": false, "reportable": false,
        "parameters": {"instance": "sound_play"}, "state": {"instance": "sound_play"}
      },
      {
        "type": "devices.capabilities.quasar", "retrievable": false, "reportable": false,
        "parameters": {"instance": "news"}, "state": {"instance": "news"}
      },
      {
        "type": "devices.capabilities.quasar", "retrievable": false, "reportable": false,
        "parameters": {"instance": "music_play"}, "state": {"instance": "music_play"}
      },
      {
        "type": "devices.capabilities.quasar", "retrievable": false, "reportable": false,
        "parameters": {"instance": "alice_show"}, "state": {"instance": "alice_show"}
      },
      {
        "type": "devices.capabilities.led_mask", "retrievable": true, "reportable": true,
        "parameters": {"instance": "led_array"}, "state": {"instance": "led_array"}
      },
      {
        "type": "devices.capabilities.voice_activity_detector", "retrievable": false, "reportable": true,
        "parameters": {"instance": "voice_activity_detector"}, "state": {"instance": "voice_activity_detector"}
      },
      {
        "type": "devices.capabilities.alarm", "retrievable": false, "reportable": false,
        "parameters": {"instance": "alarm"}, "state": null
      },
      {
        "type": "devices.capabilities.intonation_spotter", "retrievable": false, "reportable": true,
        "parameters": {"instance": "intonation_spotter"}, "state": {"instance": "intonation_spotter"}
      },
      {
        "type": "devices.capabilities.voice_enrollment", "retrievable": false, "reportable": true,
        "parameters": {"instance": "voice_enrollment", "supports_share_directive": false},
        "state": {"instance": "voice_enrollment"}
      },
      {
        "type": "devices.capabilities.stereo_pair", "retrievable": false, "reportable": true,
        "parameters": {"instance": "stereo_pair"}, "state": {"instance": "stereo_pair"}
      },
      {
        "type": "devices.capabilities.phone_calls", "retrievable": false, "reportable": true,
        "parameters": {"instance": "phone_calls"}, "state": {"instance": "phone_calls"}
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
      },
      {
        "type": "devices.capabilities.wifi", "retrievable": false, "reportable": true, "parameters": {"instance": "wifi"},
        "state": {"instance": "wifi"}
      },
      {
        "type": "devices.capabilities.builtin_buttons", "retrievable": false, "reportable": true,
        "parameters": {"instance": "builtin_buttons", "supports_blocking_by_user": true},
        "state": {"instance": "builtin_buttons"}
      },
      {
        "type": "devices.capabilities.kids_pro", "retrievable": false, "reportable": true,
        "parameters": {"instance": "kids_pro"}, "state": {"instance": "kids_pro"}
      },
      {
        "type": "devices.capabilities.assistant_response_style", "retrievable": false, "reportable": true,
        "parameters": {"instance": "assistant_response_style"}, "state": {"instance": "assistant_response_style"}
      },
      {
        "type": "devices.capabilities.custom_spotter", "retrievable": false, "reportable": true,
        "parameters": {"instance": "custom_spotter"}, "state": {"instance": "custom_spotter"}
      },
      {
        "type": "devices.capabilities.led_animation", "retrievable": false, "reportable": true,
        "parameters": {"instance": "led_animation"}, "state": {"instance": "led_animation"}
      },
      {
        "type": "devices.capabilities.slu", "retrievable": false, "reportable": true, "parameters": {"instance": "slu"},
        "state": {"instance": "slu"}
      },
      {
        "type": "devices.capabilities.screen_brightness", "retrievable": false, "reportable": true,
        "parameters": {"instance": "screen_brightness"}, "state": {"instance": "screen_brightness"}
      }
    ],
    "properties": [
      {
        "type": "devices.properties.event", "retrievable": false, "reportable": true,
        "parameters": {
          "instance": "voice_activity",
          "events": [
            {"value": "speech_finished"}, {"value": "no_speech_within_5m"}, {"value": "no_speech_within_10m"},
            {"value": "no_speech_within_30m"}, {"value": "speech_finished_multiple"}
          ]
        },
        "state": null
      },
      {
        "type": "devices.properties.event", "retrievable": false, "reportable": true,
        "parameters": {
          "instance": "noise",
          "events": [
            {"value": "clap"}, {"value": "double_clap"}, {"value": "snap"}, {"value": "fall"}, {"value": "stomp"},
            {"value": "child_cry"}, {"value": "water_sound"}, {"value": "alarm"}, {"value": "break_glass"},
            {"value": "dog_bark"}, {"value": "meow"}, {"value": "sneezing"}, {"value": "custom_noise"}
          ]
        },
        "state": null
      }
    ],
    "quasar_info": {"device_id": "station", "platform": "orion"}
  },
  "station/plum": {
    "type": "devices.types.smart_speaker.yandex.station.plum", "state": "online",
    "capabilities": [
      {
        "type": "devices.capabilities.quasar.server_action", "retrievable": false, "reportable": false,
        "parameters": {"instance": "phrase_action"}, "state": null
      },
      {
        "type": "devices.capabilities.quasar.server_action", "retrievable": false, "reportable": false,
        "parameters": {"instance": "text_action"}, "state": null
      },
      {
        "type": "devices.capabilities.quasar", "retrievable": false, "reportable": false,
        "parameters": {"instance": "weather"}, "state": {"instance": "weather"}
      },
      {
        "type": "devices.capabilities.quasar", "retrievable": false, "reportable": false,
        "parameters": {"instance": "volume"}, "state": {"instance": "volume", "value": 5}
      },
      {
        "type": "devices.capabilities.quasar", "retrievable": false, "reportable": false,
        "parameters": {"instance": "music_play"}, "state": {"instance": "music_play"}
      },
      {
        "type": "devices.capabilities.quasar", "retrievable": false, "reportable": false,
        "parameters": {"instance": "collection"}, "state": {"instance": "collection"}
      },
      {
        "type": "devices.capabilities.quasar", "retrievable": false, "reportable": false,
        "parameters": {"instance": "news"}, "state": {"instance": "news"}
      },
      {
        "type": "devices.capabilities.quasar", "retrievable": false, "reportable": false,
        "parameters": {"instance": "tts"}, "state": {"instance": "tts"}
      },
      {
        "type": "devices.capabilities.quasar", "retrievable": false, "reportable": false,
        "parameters": {"instance": "stop_everything"}, "state": {"instance": "stop_everything"}
      },
      {
        "type": "devices.capabilities.quasar", "retrievable": false, "reportable": false,
        "parameters": {"instance": "alice_show"}, "state": {"instance": "alice_show"}
      },
      {
        "type": "devices.capabilities.quasar", "retrievable": false, "reportable": false,
        "parameters": {"instance": "sound_play"}, "state": {"instance": "sound_play"}
      },
      {
        "type": "devices.capabilities.voice_activity_detector", "retrievable": false, "reportable": true,
        "parameters": {"instance": "voice_activity_detector"}, "state": {"instance": "voice_activity_detector"}
      },
      {
        "type": "devices.capabilities.alarm", "retrievable": false, "reportable": false,
        "parameters": {"instance": "alarm"}, "state": null
      },
      {
        "type": "devices.capabilities.intonation_spotter", "retrievable": false, "reportable": true,
        "parameters": {"instance": "intonation_spotter"}, "state": {"instance": "intonation_spotter"}
      },
      {
        "type": "devices.capabilities.speaker_do_not_disturb", "retrievable": false, "reportable": true,
        "parameters": {"instance": "do_not_disturb"}, "state": {"instance": "do_not_disturb"}
      },
      {
        "type": "devices.capabilities.localization", "retrievable": false, "reportable": true,
        "parameters": {"instance": "localization"}, "state": {"instance": "localization"}
      },
      {
        "type": "devices.capabilities.voice_enrollment", "retrievable": false, "reportable": true,
        "parameters": {"instance": "voice_enrollment", "supports_share_directive": false},
        "state": {"instance": "voice_enrollment"}
      },
      {
        "type": "devices.capabilities.stereo_pair", "retrievable": false, "reportable": true,
        "parameters": {"instance": "stereo_pair"}, "state": {"instance": "stereo_pair"}
      },
      {
        "type": "devices.capabilities.phone_calls", "retrievable": false, "reportable": true,
        "parameters": {"instance": "phone_calls"}, "state": {"instance": "phone_calls"}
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
      },
      {
        "type": "devices.capabilities.wifi", "retrievable": false, "reportable": true, "parameters": {"instance": "wifi"},
        "state": {"instance": "wifi"}
      },
      {
        "type": "devices.capabilities.cradle", "retrievable": true, "reportable": true,
        "parameters": {"instance": "cradle"}, "state": {"instance": "cradle"}
      },
      {
        "type": "devices.capabilities.builtin_buttons", "retrievable": false, "reportable": true,
        "parameters": {"instance": "builtin_buttons", "supports_blocking_by_user": true},
        "state": {"instance": "builtin_buttons"}
      },
      {
        "type": "devices.capabilities.kids_pro", "retrievable": false, "reportable": true,
        "parameters": {"instance": "kids_pro"}, "state": {"instance": "kids_pro"}
      },
      {
        "type": "devices.capabilities.assistant_response_style", "retrievable": false, "reportable": true,
        "parameters": {"instance": "assistant_response_style"}, "state": {"instance": "assistant_response_style"}
      },
      {
        "type": "devices.capabilities.led_time_visualization", "retrievable": false, "reportable": true,
        "parameters": {"instance": "led_time_visualization"}, "state": {"instance": "led_time_visualization"}
      },
      {
        "type": "devices.capabilities.screen_brightness", "retrievable": false, "reportable": true,
        "parameters": {"instance": "screen_brightness"}, "state": {"instance": "screen_brightness"}
      }
    ],
    "properties": [
      {
        "type": "devices.properties.event", "retrievable": false, "reportable": true,
        "parameters": {
          "instance": "voice_activity",
          "events": [
            {"value": "speech_finished"}, {"value": "no_speech_within_5m"}, {"value": "no_speech_within_10m"},
            {"value": "no_speech_within_30m"}, {"value": "speech_finished_multiple"}
          ]
        },
        "state": null
      },
      {
        "type": "devices.properties.float", "retrievable": false, "reportable": true,
        "parameters": {"instance": "battery_level", "unit": "unit.percent"},
        "state": {"instance": "battery_level", "value": 85}
      }
    ],
    "quasar_info": {"device_id": "station", "platform": "plum"}
  },
  "station/yandexstation_2": {
    "type": "devices.types.smart_speaker.yandex.station_2", "state": "online",
    "capabilities": [
      {
        "type": "devices.capabilities.quasar.server_action", "retrievable": false, "reportable": false,
        "parameters": {"instance": "phrase_action"}, "state": null
      },
      {
        "type": "devices.capabilities.quasar.server_action", "retrievable": false, "reportable": false,
        "parameters": {"instance": "text_action"}, "state": null
      },
      {
        "type": "devices.capabilities.quasar", "retrievable": false, "reportable": false,
        "parameters": {"instance": "volume"}, "state": {"instance": "volume", "value": 5}
      },
      {
        "type": "devices.capabilities.quasar", "retrievable": false, "reportable": false,
        "parameters": {"instance": "alice_show"}, "state": {"instance": "alice_show"}
      },
      {
        "type": "devices.capabilities.quasar", "retrievable": false, "reportable": false,
        "parameters": {"instance": "collection"}, "state": {"instance": "collection"}
      },
      {
        "type": "devices.capabilities.quasar", "retrievable": false, "reportable": false,
        "parameters": {"instance": "weather"}, "state": {"instance": "weather"}
      },
      {
        "type": "devices.capabilities.quasar", "retrievable": false, "reportable": false,
        "parameters": {"instance": "music_play"}, "state": {"instance": "music_play"}
      },
      {
        "type": "devices.capabilities.quasar", "retrievable": false, "reportable": false,
        "parameters": {"instance": "stop_everything"}, "state": {"instance": "stop_everything"}
      },
      {
        "type": "devices.capabilities.quasar", "retrievable": false, "reportable": false,
        "parameters": {"instance": "sound_play"}, "state": {"instance": "sound_play"}
      },
      {
        "type": "devices.capabilities.quasar", "retrievable": false, "reportable": false,
        "parameters": {"instance": "news"}, "state": {"instance": "news"}
      },
      {
        "type": "devices.capabilities.quasar", "retrievable": false, "reportable": false,
        "parameters": {"instance": "tts"}, "state": {"instance": "tts"}
      },
      {
        "type": "devices.capabilities.voice_activity_detector", "retrievable": false, "reportable": true,
        "parameters": {"instance": "voice_activity_detector"}, "state": {"instance": "voice_activity_detector"}
      },
      {
        "type": "devices.capabilities.alarm", "retrievable": false, "reportable": false,
        "parameters": {"instance": "alarm"}, "state": null
      },
      {
        "type": "devices.capabilities.intonation_spotter", "retrievable": false, "reportable": true,
        "parameters": {"instance": "intonation_spotter"}, "state": {"instance": "intonation_spotter"}
      },
      {
        "type": "devices.capabilities.speaker_do_not_disturb", "retrievable": false, "reportable": true,
        "parameters": {"instance": "do_not_disturb"}, "state": {"instance": "do_not_disturb"}
      },
      {
        "type": "devices.capabilities.localization", "retrievable": false, "reportable": true,
        "parameters": {"instance": "localization"}, "state": {"instance": "localization"}
      },
      {
        "type": "devices.capabilities.voice_enrollment", "retrievable": false, "reportable": true,
        "parameters": {"instance": "voice_enrollment", "supports_share_directive": false},
        "state": {"instance": "voice_enrollment"}
      },
      {
        "type": "devices.capabilities.stereo_pair", "retrievable": false, "reportable": true,
        "parameters": {"instance": "stereo_pair"}, "state": {"instance": "stereo_pair"}
      },
      {
        "type": "devices.capabilities.phone_calls", "retrievable": false, "reportable": true,
        "parameters": {"instance": "phone_calls"}, "state": {"instance": "phone_calls"}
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
      },
      {
        "type": "devices.capabilities.builtin_buttons", "retrievable": false, "reportable": true,
        "parameters": {"instance": "builtin_buttons", "supports_blocking_by_user": true},
        "state": {"instance": "builtin_buttons"}
      },
      {
        "type": "devices.capabilities.kids_pro", "retrievable": false, "reportable": true,
        "parameters": {"instance": "kids_pro"}, "state": {"instance": "kids_pro"}
      },
      {
        "type": "devices.capabilities.assistant_response_style", "retrievable": false, "reportable": true,
        "parameters": {"instance": "assistant_response_style"}, "state": {"instance": "assistant_response_style"}
      },
      {
        "type": "devices.capabilities.led_animation", "retrievable": false, "reportable": true,
        "parameters": {"instance": "led_animation"}, "state": {"instance": "led_animation"}
      },
      {
        "type": "devices.capabilities.led_time_visualization", "retrievable": false, "reportable": true,
        "parameters": {"instance": "led_time_visualization"}, "state": {"instance": "led_time_visualization"}
      },
      {
        "type": "devices.capabilities.hdmi_audio", "retrievable": false, "reportable": true,
        "parameters": {"instance": "hdmi_audio"}, "state": {"instance": "hdmi_audio"}
      },
      {
        "type": "devices.capabilities.screen_brightness", "retrievable": false, "reportable": true,
        "parameters": {"instance": "screen_brightness"}, "state": {"instance": "screen_brightness"}
      }
    ],
    "properties": [
      {
        "type": "devices.properties.event", "retrievable": false, "reportable": true,
        "parameters": {
          "instance": "voice_activity",
          "events": [
            {"value": "speech_finished"}, {"value": "no_speech_within_5m"}, {"value": "no_speech_within_10m"},
            {"value": "no_speech_within_30m"}, {"value": "speech_finished_multiple"}
          ]
        },
        "state": null
      }
    ],
    "quasar_info": {"device_id": "station", "platform": "yandexstation_2"}
  }
}
""")

EXPECTED_RELEASE = {
    "station/yandexmodule": [
        "assist_satellite:station_assist_satellite",
        "media_player:station",
        "select:station_equalizer",
    ],
    "station/yandexmodule_2": [
        "assist_satellite:station_assist_satellite",
        "media_player:station",
        "select:station_equalizer",
    ],
    "station/yandex_tv_mt9256_cvte": [
        "assist_satellite:station_assist_satellite",
        "media_player:station",
        "select:station_equalizer",
    ],
    "station/monet": [
        "assist_satellite:station_assist_satellite",
        "media_player:station",
        "select:station_equalizer",
    ],
    "station/lightcomm": [
        "assist_satellite:station_assist_satellite",
        "calendar:station_calendar",
        "media_player:station",
        "select:station_equalizer",
    ],
    "station/elari_a98": [
        "assist_satellite:station_assist_satellite",
        "calendar:station_calendar",
        "media_player:station",
        "select:station_equalizer",
    ],
    "station/linkplay_a98": [
        "assist_satellite:station_assist_satellite",
        "calendar:station_calendar",
        "media_player:station",
        "select:station_equalizer",
    ],
    "station/linkplay_a98_without_alarm": [
        "assist_satellite:station_assist_satellite",
        "media_player:station",
        "select:station_equalizer",
    ],
    "station/yandexstation": [
        "assist_satellite:station_assist_satellite",
        "calendar:station_calendar",
        "media_player:station",
        "select:station_equalizer",
    ],
    "station/bergamot": [
        "assist_satellite:station_assist_satellite",
        "calendar:station_calendar",
        "media_player:station",
        "select:station_equalizer",
    ],
    "station/chiron": [
        "assist_satellite:station_assist_satellite",
        "calendar:station_calendar",
        "media_player:station",
        "select:station_equalizer",
    ],
    "station/cucumber_motion": [
        "assist_satellite:station_assist_satellite",
        "binary_sensor:device_event_motion",
        "calendar:station_calendar",
        "media_player:station",
        "select:station_equalizer",
    ],
    "station/cucumber": [
        "assist_satellite:station_assist_satellite",
        "calendar:station_calendar",
        "media_player:station",
        "select:station_equalizer",
    ],
    "station/mango": [
        "assist_satellite:station_assist_satellite",
        "calendar:station_calendar",
        "media_player:station",
        "select:station_equalizer",
        "sensor:device_event_charging_status",
        "sensor:device_float_battery_level",
    ],
    "station/yandexmicro": [
        "assist_satellite:station_assist_satellite",
        "calendar:station_calendar",
        "media_player:station",
        "select:station_equalizer",
    ],
    "station/yandexmidi": [
        "assist_satellite:station_assist_satellite",
        "calendar:station_calendar",
        "media_player:station",
        "select:station_equalizer",
    ],
    "station/yandexmini": [
        "assist_satellite:station_assist_satellite",
        "calendar:station_calendar",
        "media_player:station",
        "select:station_equalizer",
    ],
    "station/yandexmini_2_clock": [
        "assist_satellite:station_assist_satellite",
        "calendar:station_calendar",
        "media_player:station",
        "select:station_equalizer",
    ],
    "station/yandexmini_2_no_clock": [
        "assist_satellite:station_assist_satellite",
        "calendar:station_calendar",
        "media_player:station",
        "select:station_equalizer",
    ],
    "station/yandexmini_2_no_alarm": [
        "assist_satellite:station_assist_satellite",
        "media_player:station",
        "select:station_equalizer",
    ],
    "station/nebula": [
        "assist_satellite:station_assist_satellite",
        "calendar:station_calendar",
        "media_player:station",
        "select:station_equalizer",
        "sensor:device_float_humidity",
        "sensor:device_float_temperature",
    ],
    "station/orion_motion": [
        "assist_satellite:station_assist_satellite",
        "binary_sensor:device_event_motion",
        "calendar:station_calendar",
        "light:device_light",
        "media_player:station",
        "select:station_equalizer",
    ],
    "station/orion": [
        "assist_satellite:station_assist_satellite",
        "calendar:station_calendar",
        "light:device_light",
        "media_player:station",
        "select:station_equalizer",
    ],
    "station/plum": [
        "assist_satellite:station_assist_satellite",
        "calendar:station_calendar",
        "media_player:station",
        "select:station_equalizer",
        "sensor:device_float_battery_level",
    ],
    "station/yandexstation_2": [
        "assist_satellite:station_assist_satellite",
        "calendar:station_calendar",
        "media_player:station",
        "select:station_equalizer",
    ],
}

SYNTHETIC_DEVICES = json.loads(r"""
{
  "station_backlight_toggle_only": [
    {
      "type": "devices.types.smart_speaker.yandex.station.mini",
      "capabilities": [
        {
          "type": "devices.capabilities.toggle",
          "retrievable": true,
          "parameters": {"instance": "backlight"},
          "state": {"instance": "backlight", "value": false}
        }
      ],
      "properties": [],
      "quasar_info": {"device_id": "station", "platform": "yandexmini"}
    },
    [
      "assist_satellite:station_assist_satellite",
      "media_player:station",
      "select:station_equalizer",
      "switch:device_toggle_backlight"
    ]
  ]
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
        entities = await create_entities(RELEASE_DEVICES["station/orion"], True)
        light = entities["light"][0]
        self.assertTrue(light.is_on)
        self.assertEqual(light.brightness, 153)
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
                    [
                        "assist_satellite:station_assist_satellite",
                        "media_player:station",
                        *(
                            ["calendar:station_calendar", "select:station_equalizer"]
                            if quasar
                            else []
                        ),
                    ],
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
                    ["camera:device_camera"] if quasar else [],
                    quasar,
                )

    async def test_known_platforms_without_export(self) -> None:
        for platform, type_, model in (
            (
                "pickle",
                "smart_speaker.yandex.station.pickle",
                "Станция Мини 3 Про (2025)",
            ),
            ("goya", "media_device.tv", "ТВ (2022)"),
            ("magritte", "media_device.tv", "ТВ Станция LED (2023)"),
            ("magritte_2", "media_device.tv", "ТВ Станция QLED (2025)"),
            ("monet_2", "media_device.tv", "ТВ Станция Бейсик QLED (2025)"),
            ("levitan", "media_device.tv", "ТВ Станция MiniLED (2026)"),
            ("malevich", "media_device.tv", "ТВ Станция Про MiniLED (2025)"),
            ("yandex_tv", "media_device.tv", "ТВ с Алисой"),
            ("wk7y", "smart_speaker", "XBoom AI ThinQ WK7Y (2019)"),
            ("prestigio_smart_mate", "smart_speaker", "Smartmate (2020)"),
            ("jbl_link_music", "smart_speaker", "Link Music (2020)"),
            ("jbl_link_portable", "smart_speaker", "Link Portable (2020)"),
            ("quinglong", "smart_speaker", "Smart Display 10R X10G (2023)"),
        ):
            with self.subTest(platform=platform):
                entities = await self.assert_layout(
                    device(
                        type_,
                        quasar_info={"device_id": "station", "platform": platform},
                    ),
                    [
                        "assist_satellite:station_assist_satellite",
                        "media_player:station",
                        "select:station_equalizer",
                    ],
                    quasar=True,
                )
                self.assertEqual(entities["media_player"][0].device_info.model, model)
