import asyncio
from types import SimpleNamespace

from homeassistant.components import media_source
from homeassistant.components.media_player import (
    MediaPlayerEntityFeature,
    MediaPlayerState,
    MediaType,
    RepeatMode,
)

from custom_components.yandex_station.hass import media as hass_media
from custom_components.yandex_station.media import commands, resolver
from custom_components.yandex_station.station import state as station_state
from custom_components.yandex_station.station.module import YandexModule

from . import FakeQuasar, FakeYandexStation


def test_idle():
    state = {
        "aliceState": "IDLE",
        "canStop": False,
        "hdmi": {"capable": False, "present": False},
        "playing": False,
        "timeSinceLastVoiceActivity": 509,
        "volume": 0.2,
    }

    entity = FakeYandexStation()
    entity.async_set_state({"state": state})

    assert entity.assumed_state is False
    assert entity.extra_state_attributes == {"alice_state": "IDLE"}
    assert entity.media_content_id is None
    assert entity.state == MediaPlayerState.IDLE
    assert entity.volume_level == 0.2


def test_track():
    state = {
        "aliceState": "IDLE",
        "canStop": True,
        "hdmi": {"capable": False, "present": False},
        "playerState": {
            "duration": 288.0,
            "entityInfo": {
                "description": "",
                "id": "37232253",
                "next": {"id": "", "type": "Track"},
                "prev": {"id": "114930031", "type": "Track"},
                "repeatMode": "None",
                "type": "Track",
            },
            "extra": {
                "coverURI": "avatars.yandex.net/get-music-content/49876/a4be9993.a.4712278-1/%%",
                "stateType": "music",
            },
            "hasNext": True,
            "hasPause": True,
            "hasPlay": False,
            "hasPrev": True,
            "hasProgressBar": True,
            "id": "37232253",
            "liveStreamText": "",
            "playerType": "music_thin",
            "playlistDescription": "",
            "playlistId": "xxx",
            "playlistPuid": "xxx",
            "playlistType": "Track",
            "progress": 244.86800000000002,
            "showPlayer": False,
            "subtitle": "Би-2",
            "title": "Пора возвращаться домой",
            "type": "Track",
        },
        "playing": True,
        "timeSinceLastVoiceActivity": 255,
        "volume": 0.4,
    }

    entity = FakeYandexStation()
    entity.async_set_state({"state": state})

    assert entity.assumed_state is False
    assert entity.extra_state_attributes == {"alice_state": "IDLE"}
    assert entity.media_artist == "Би-2"
    assert entity.media_content_id == "37232253"
    assert entity.media_content_type == MediaType.MUSIC
    assert entity.media_duration == 288.0
    assert entity.media_playlist == MediaType.TRACK
    assert entity.media_position == 244.86800000000002
    assert entity.media_title == "Пора возвращаться домой"
    assert entity.repeat == RepeatMode.OFF
    assert entity.shuffle is None
    assert entity.state == MediaPlayerState.PLAYING
    assert entity.volume_level == 0.4

    assert (
        entity.supported_features
        == MediaPlayerEntityFeature.PAUSE
        | MediaPlayerEntityFeature.SEEK
        | MediaPlayerEntityFeature.VOLUME_SET
        | MediaPlayerEntityFeature.VOLUME_MUTE
        | MediaPlayerEntityFeature.PREVIOUS_TRACK
        | MediaPlayerEntityFeature.NEXT_TRACK
        | MediaPlayerEntityFeature.TURN_ON
        | MediaPlayerEntityFeature.TURN_OFF
        | MediaPlayerEntityFeature.PLAY_MEDIA
        | MediaPlayerEntityFeature.VOLUME_STEP
        | MediaPlayerEntityFeature.SELECT_SOURCE
        | MediaPlayerEntityFeature.STOP
        | MediaPlayerEntityFeature.PLAY
        | MediaPlayerEntityFeature.SELECT_SOUND_MODE
        | MediaPlayerEntityFeature.BROWSE_MEDIA
        | MediaPlayerEntityFeature.SHUFFLE_SET
        | MediaPlayerEntityFeature.REPEAT_SET
    )


def test_reapeat():
    state = {
        "aliceState": "IDLE",
        "canStop": True,
        "hdmi": {"capable": False, "present": False},
        "playerState": {
            "duration": 237.0,
            "entityInfo": {
                "description": "",
                "id": "2192815",
                "next": {"id": "", "type": "Track"},
                "prev": {"id": "2192815", "type": "Track"},
                "repeatMode": "One",
                "type": "Track",
            },
            "extra": {
                "coverURI": "avatars.yandex.net/get-music-content/32236/8bd0edef.a.217021-1/%%",
                "stateType": "music",
            },
            "hasNext": True,
            "hasPause": True,
            "hasPlay": False,
            "hasPrev": True,
            "hasProgressBar": True,
            "id": "2192815",
            "liveStreamText": "",
            "playerType": "music_thin",
            "playlistDescription": "",
            "playlistId": "2192815",
            "playlistPuid": "xxx",
            "playlistType": "Track",
            "progress": 3.545,
            "showPlayer": False,
            "subtitle": "Мумий Тролль",
            "title": "Доля риска",
            "type": "Track",
        },
        "playing": True,
        "volume": 0.0,
    }

    entity = FakeYandexStation()
    entity.async_set_state({"state": state})

    assert entity.repeat == RepeatMode.ONE


def test_play_media_shuffle(monkeypatch):
    entity = FakeYandexStation()
    entity.local_state = {"playing": True}

    sent = []

    class FakeGlagol:
        async def send(self, payload):
            sent.append(payload)

    entity.glagol = FakeGlagol()

    async def get_media_payload(session, media_id):
        return {"command": "playMusic", "type": "playlist", "id": "1:2"}

    monkeypatch.setattr(resolver, "get_media_payload", get_media_payload)

    asyncio.run(
        entity.async_play_media(
            "music",
            "https://music.yandex.ru/users/user/playlists/2",
            {"shuffle": True},
        )
    )

    assert sent == [
        {"command": "playMusic", "type": "playlist", "id": "1:2", "shuffle": True}
    ]


def test_artist():
    state = {
        "aliceState": "IDLE",
        "canStop": True,
        "hdmi": {"capable": False, "present": False},
        "playerState": {
            "duration": 173.0,
            "entityInfo": {
                "description": "",
                "id": "160970",
                "next": {"id": "113351163", "type": "Track"},
                "prev": {"id": "123541455", "type": "Track"},
                "repeatMode": "None",
                "shuffled": False,
                "type": "Artist",
            },
            "extra": {
                "coverURI": "avatars.yandex.net/get-music-content/8871869/b35dc4aa.a.25433372-1/%%",
                "stateType": "music",
            },
            "hasNext": True,
            "hasPause": True,
            "hasPlay": False,
            "hasPrev": True,
            "hasProgressBar": True,
            "id": "40053606",
            "liveStreamText": "",
            "playerType": "music_thin",
            "playlistDescription": "",
            "playlistId": "160970",
            "playlistPuid": "xxx",
            "playlistType": "Artist",
            "progress": 120.209,
            "showPlayer": False,
            "subtitle": "Noize MC",
            "title": "Песня для радио",
            "type": "Track",
        },
        "playing": True,
        "volume": 0.0,
    }

    entity = FakeYandexStation()
    entity.async_set_state({"state": state})

    assert entity.media_content_id == "40053606"
    assert entity.media_content_type == MediaType.MUSIC
    assert entity.media_playlist == MediaType.ARTIST
    assert entity.repeat == RepeatMode.OFF
    assert entity.shuffle is False


def test_album():
    state = {
        "aliceState": "IDLE",
        "canStop": True,
        "hdmi": {"capable": False, "present": False},
        "playerState": {
            "duration": 303.0,
            "entityInfo": {
                "description": "",
                "id": "10030",
                "next": {"id": "38634573", "type": "Track"},
                "prev": {"id": "93916267", "type": "Track"},
                "repeatMode": "All",
                "shuffled": False,
                "type": "Album",
            },
            "extra": {
                "coverURI": "avatars.yandex.net/get-music-content/5853241/bc8002a7.a.10030-10/%%",
                "stateType": "music",
            },
            "hasNext": True,
            "hasPause": True,
            "hasPlay": False,
            "hasPrev": True,
            "hasProgressBar": True,
            "id": "38634572",
            "liveStreamText": "",
            "playerType": "music_thin",
            "playlistDescription": "",
            "playlistId": "10030",
            "playlistPuid": "xxx",
            "playlistType": "Album",
            "progress": 5.573,
            "showPlayer": False,
            "subtitle": "КИНО",
            "title": "Песня без слов",
            "type": "Track",
        },
        "playing": True,
        "volume": 0.0,
    }

    entity = FakeYandexStation()
    entity.async_set_state({"state": state})

    assert entity.media_content_id == "38634572"
    assert entity.media_content_type == MediaType.MUSIC
    assert entity.media_playlist == MediaType.ALBUM
    assert entity.repeat == RepeatMode.ALL
    assert entity.shuffle is False


def test_radio():
    state = {
        "aliceState": "IDLE",
        "canStop": True,
        "hdmi": {"capable": False, "present": False},
        "playerState": {
            "duration": 0.0,
            "entityInfo": {
                "description": "",
                "id": "nashe",
                "next": {"id": "", "type": "Track"},
                "prev": {"id": "nashe", "type": "Track"},
                "repeatMode": "None",
                "shuffled": False,
                "type": "FmRadio",
            },
            "extra": {
                "coverURI": "avatars.mds.yandex.net/get-music-misc/49997/nashe-225-full/%%",
                "stateType": "music",
            },
            "hasNext": True,
            "hasPause": True,
            "hasPlay": False,
            "hasPrev": True,
            "hasProgressBar": True,
            "id": "nashe",
            "liveStreamText": "",
            "playerType": "music_thin",
            "playlistDescription": "",
            "playlistId": "nashe",
            "playlistPuid": "xxx",
            "playlistType": "FmRadio",
            "progress": 38.224999999999994,
            "showPlayer": False,
            "subtitle": "",
            "title": "Наше радио",
            "type": "FmRadio",
        },
        "playing": True,
        "timeSinceLastVoiceActivity": 43,
        "volume": 0.4,
    }

    entity = FakeYandexStation()
    entity.async_set_state({"state": state})

    assert entity.media_artist is None
    assert entity.media_content_id == "nashe"
    assert entity.media_content_type == "radio"
    assert entity.media_duration is None
    assert entity.media_playlist == "radio"
    assert entity.media_title == "Наше радио"
    assert entity.shuffle is False


def test_podcast():
    state = {
        "aliceState": "IDLE",
        "canStop": True,
        "hdmi": {"capable": False, "present": False},
        "playerState": {
            "duration": 3280.0,
            "entityInfo": {
                "description": "",
                "id": "414787002:1104",
                "next": {"id": "124568952", "type": "Track"},
                "prev": {"id": "nashe", "type": "Track"},
                "repeatMode": "None",
                "shuffled": False,
                "type": "Playlist",
            },
            "extra": {
                "coverURI": "avatars.yandex.net/get-music-content/6386858/4c45b886.t.124374440-1/%%",
                "stateType": "music",
            },
            "hasNext": True,
            "hasPause": True,
            "hasPlay": False,
            "hasPrev": True,
            "hasProgressBar": True,
            "id": "124374440",
            "liveStreamText": "",
            "playerType": "music_thin",
            "playlistDescription": "",
            "playlistId": "414787002:1104",
            "playlistPuid": "xxx",
            "playlistType": "Playlist",
            "progress": 36.259,
            "showPlayer": False,
            "subtitle": "MINAEV LIVE",
            "title": "Гагарин / Как один полет изменил весь мир / Личности / МИНАЕВ",
            "type": "Track",
        },
        "playing": True,
        "timeSinceLastVoiceActivity": 42,
        "volume": 0.4,
    }

    entity = FakeYandexStation()
    entity.async_set_state({"state": state})

    assert entity.media_content_id == "124374440"
    assert entity.media_content_type == MediaType.MUSIC
    assert entity.media_playlist == MediaType.PLAYLIST
    assert entity.shuffle is False


def test_tv():
    state = {
        "aliceState": "LISTENING",
        "canStop": True,
        "hdmi": {"capable": True, "present": False},
        "playerState": {
            "duration": 0.0,
            "entityInfo": {"description": "", "id": "", "type": ""},
            "extra": {},
            "hasNext": False,
            "hasPause": True,
            "hasPlay": False,
            "hasPrev": False,
            "hasProgressBar": False,
            "id": "49128833ca298c65b565d5d93761e759",
            "liveStreamText": "Прямой эфир",
            "playerType": "ru.yandex.quasar.app",
            "playlistDescription": "",
            "playlistId": "",
            "playlistPuid": "",
            "playlistType": "",
            "progress": 0.0,
            "showPlayer": True,
            "subtitle": "360 Новости — Новости 360",
            "title": "Новости 360",
            "type": "",
        },
        "playing": True,
        "volume": 0.2,
    }

    entity = FakeYandexStation()
    entity.async_set_state({"state": state})

    assert entity.media_artist is None
    assert entity.media_content_id == "49128833ca298c65b565d5d93761e759"
    assert entity.media_content_type == MediaType.CHANNEL
    assert entity.media_channel == "360 Новости — Новости 360"
    assert entity.shuffle is None


def test_video():
    state = {
        "aliceState": "IDLE",
        "canStop": True,
        "hdmi": {"capable": True, "present": False},
        "playerState": {
            "duration": 351.0,
            "entityInfo": {"description": "", "id": "", "type": ""},
            "extra": {},
            "hasNext": True,
            "hasPause": True,
            "hasPlay": False,
            "hasPrev": False,
            "hasProgressBar": True,
            "id": "4e0a11ba3b549da0b7291235f8a50c2e",
            "liveStreamText": "",
            "playerType": "ru.yandex.quasar.app",
            "playlistDescription": "",
            "playlistId": "",
            "playlistPuid": "",
            "playlistType": "",
            "progress": 27.0,
            "showPlayer": True,
            "subtitle": "Фиксики, 1 сезон, 1 серия",
            "title": "Фиксики - Сезон 1 - Серия 1 - Сифон",
            "type": "",
        },
        "playing": True,
        "timeSinceLastVoiceActivity": 33,
        "volume": 0.2,
    }

    entity = FakeYandexStation()
    entity.async_set_state({"state": state})

    assert entity.media_artist is None
    assert entity.media_content_id == "4e0a11ba3b549da0b7291235f8a50c2e"
    assert entity.media_content_type == MediaType.TVSHOW
    assert entity.media_series_title == "Фиксики, 1 сезон, 1 серия"
    assert entity.shuffle is None


def test_movie():
    state = {
        "aliceState": "IDLE",
        "canStop": True,
        "hdmi": {"capable": True, "present": False},
        "playerState": {
            "duration": 7950.0,
            "entityInfo": {"description": "", "id": "", "type": ""},
            "extra": {},
            "hasNext": False,
            "hasPause": True,
            "hasPlay": False,
            "hasPrev": False,
            "hasProgressBar": True,
            "id": "402f8e529e4e7a31b3b43f4383cbc10d",
            "liveStreamText": "",
            "playerType": "ru.yandex.quasar.app",
            "playlistDescription": "",
            "playlistId": "",
            "playlistPuid": "",
            "playlistType": "",
            "progress": 15.0,
            "showPlayer": True,
            "subtitle": "военный, боевик, история, биография, 18+, 2019",
            "title": "Мидуэй",
            "type": "",
        },
        "playing": True,
        "volume": 0.2,
    }

    entity = FakeYandexStation()
    entity.async_set_state({"state": state})

    assert entity.media_artist is None
    assert entity.media_content_id == "402f8e529e4e7a31b3b43f4383cbc10d"
    assert entity.media_content_type == MediaType.TVSHOW
    assert entity.media_series_title == "военный, боевик, история, биография, 18+, 2019"
    assert entity.shuffle is None


def test_volume_int():
    base_state = {
        "aliceState": "IDLE",
        "canStop": False,
        "hdmi": {"capable": False, "present": False},
        "playing": False,
        "timeSinceLastVoiceActivity": 10,
    }

    entity = FakeYandexStation()

    # Integer 0 from Glagol should mark entity as muted and keep previous volume_level
    entity.async_set_state({"state": {**base_state, "volume": 0}})
    assert entity.is_volume_muted is True
    assert entity.volume_level == 0.5

    # Integer 1 from Glagol should unmute and set volume_level as float 1.0
    entity.async_set_state({"state": {**base_state, "volume": 1}})
    assert entity.is_volume_muted is False
    assert entity.volume_level == 1.0
    assert isinstance(entity.volume_level, float)

    # Transition from 0.4 to integer 0 should mute and preserve 0.4
    entity.async_set_state({"state": {**base_state, "volume": 0.4}})
    entity.async_set_state({"state": {**base_state, "volume": 0}})
    assert entity.is_volume_muted is True
    assert entity.volume_level == 0.4

    # Bool values should be ignored
    entity.async_set_state({"state": {**base_state, "volume": True}})
    assert entity.is_volume_muted is True
    assert entity.volume_level == 0.4


def test_play_media_without_extra(monkeypatch):
    entity = FakeYandexStation()
    entity.local_state = {"playing": True}
    sent = []

    class FakeGlagol:
        async def send(self, payload):
            sent.append(payload)

    entity.glagol = FakeGlagol()

    async def get_media_payload(session, media_id):
        return {"command": "playMusic", "type": "playlist", "id": "1:2"}

    monkeypatch.setattr(resolver, "get_media_payload", get_media_payload)

    asyncio.run(
        entity.async_play_media(
            "music", "https://music.yandex.ru/users/user/playlists/2"
        )
    )

    assert sent == [{"command": "playMusic", "type": "playlist", "id": "1:2"}]


def test_module_play_media_without_extra():
    device = {
        "id": "",
        "name": "",
        "quasar_info": {"device_id": "", "platform": "yandexmodule"},
        "capabilities": [],
    }
    entity = YandexModule(FakeQuasar(), device)
    entity.local_state = {"playing": True}
    sent = []

    class FakeGlagol:
        async def send(self, payload):
            sent.append(payload)

    entity.glagol = FakeGlagol()
    asyncio.run(entity.async_play_media("command", "test"))

    assert sent == [{"command": "sendText", "text": "test"}]


def test_play_media_cloud(monkeypatch):
    entity = FakeYandexStation()
    sent = []

    async def send(device, text, is_tts=False):
        sent.append((device, text, is_tts))

    monkeypatch.setattr(entity.quasar, "send", send)

    asyncio.run(entity.async_play_media("text", "Hello"))
    asyncio.run(entity.async_play_media("command", "Test"))

    assert sent == [
        (entity.device, "Hello", True),
        (entity.device, "Test", False),
    ]


def test_play_media_source(monkeypatch):
    entity = FakeYandexStation()
    entity.local_state = {"playing": True}
    sent = []

    async def send(payload):
        sent.append(payload)

    async def resolve(hass, media_id, entity_id):
        return SimpleNamespace(url="/media/local/test.mp3")

    def get_stream_url(media_id, ext, metadata):
        return {"url": media_id, "ext": ext, "metadata": metadata}

    entity.glagol = SimpleNamespace(send=send)
    monkeypatch.setattr(media_source, "async_resolve_media", resolve)
    monkeypatch.setattr(commands, "get_stream_url", get_stream_url)

    media_id = "media-source://media_source/local/test.mp3"
    extra = {"metadata": {"artist": "Test"}}
    asyncio.run(entity.async_play_media("music", media_id, extra=extra))

    assert extra == {"metadata": {"artist": "Test"}}
    assert sent == [
        {
            "url": "/media/local/test.mp3",
            "ext": "mp3",
            "metadata": {
                "id": media_id,
                "title": "/media/local/test.mp3",
                "artist": "Test",
            },
        }
    ]


def test_state_does_not_modify_message():
    entity = FakeYandexStation()
    data = {
        "state": {
            "aliceState": "IDLE",
            "playing": False,
            "timeSinceLastVoiceActivity": 123,
            "volume": 0.5,
        },
    }

    entity.async_set_state(data)

    assert data["state"]["timeSinceLastVoiceActivity"] == 123
    assert "timeSinceLastVoiceActivity" not in entity.local_state


def test_speaker_events_preserve_state():
    from unittest.mock import Mock

    entity = FakeYandexStation()
    entity.hass = SimpleNamespace(bus=SimpleNamespace(async_fire=Mock()))
    entity.entity_id = "media_player.test"
    state = {"instance": "text_action", "value": "test"}
    device = {"capabilities": [
        {"type": "devices.capabilities.quasar.server_action", "state": state}
    ]}

    entity.on_update(device)
    event = entity.hass.bus.async_fire.call_args
    assert event.args[0] == "yandex_speaker"
    assert event.args[1]["entity_id"] == entity.entity_id
    assert state == {"instance": "text_action", "value": "test"}

    entity.on_update({**device, "scenario_name": "scenario"})
    event = entity.hass.bus.async_fire.call_args
    assert event.args[0] == "yandex_scenario"
    assert event.args[1]["scenario_name"] == "scenario"
    assert state == {"instance": "text_action", "value": "test"}


def test_clear_media_state_on_idle():
    entity = FakeYandexStation()
    entity._attr_media_artist = "artist"
    entity._attr_media_title = "title"
    entity._attr_media_content_id = "id"
    entity._attr_media_image_url = "cover"
    entity._attr_media_duration = 100
    entity._attr_media_position = 10
    entity._attr_repeat = RepeatMode.ALL
    entity._attr_shuffle = True

    station_state.update_player_state(entity, {"playing": False})

    assert entity.media_artist is None
    assert entity.media_title is None
    assert entity.media_content_id is None
    assert entity.media_image_url is None
    assert entity.media_duration is None
    assert entity.media_position is None
    assert entity.repeat is None
    assert entity.shuffle is None
    assert entity.state == MediaPlayerState.IDLE


def test_sync_sources_preserve_config(monkeypatch):
    from unittest.mock import AsyncMock

    from custom_components.yandex_station.station.base import YandexStationBase
    from custom_components.yandex_station.station.speaker import YandexStation

    config = {"name": "External", "entity_id": "media_player.external"}
    device = {
        "id": "id",
        "name": "Station",
        "quasar_info": {"device_id": "id", "platform": "yandexstation"},
        "capabilities": [],
    }
    entity = YandexStation(FakeQuasar(), device)
    monkeypatch.setattr(YandexStationBase, "init_local_mode", AsyncMock())
    monkeypatch.setattr(hass_media, "get_media_players", lambda *args: [config])
    asyncio.run(entity.init_local_mode())
    assert entity.sync_sources["External"] == config
    assert entity.sync_sources["External"] is not config


def test_station_device_identity():
    from custom_components.yandex_station.station.base import YandexStationBase

    for platform, prefix in (
        ("yandexstation", "yandex_station"),
        ("yandexmodule_2", "yandex_module"),
        ("yandex_tv_test", "yandex_tv"),
        ("goya", "yandex_tv"),
    ):
        device = {
            "id": "id",
            "name": "Test",
            "quasar_info": {"device_id": "ABC123", "platform": platform},
            "capabilities": [],
            "mac": "00:11:22:33:44:55",
        }
        station = YandexStationBase(FakeQuasar(), device)
        assert station.entity_id == f"media_player.{prefix}_abc123"
        assert station.device_info["identifiers"] == {("yandex_station", "ABC123")}
        assert station.device_info["connections"] == {("mac", device["mac"])}


def test_station_volume_commands():
    from unittest.mock import AsyncMock, Mock

    station = FakeYandexStation()
    station.async_write_ha_state = Mock()
    station.quasar.send = AsyncMock()
    station.glagol = SimpleNamespace(send=AsyncMock())

    station.local_state = {"playing": True}
    asyncio.run(station.async_set_volume_level("0.8"))
    station.glagol.send.assert_awaited_once_with(
        {"command": "setVolume", "volume": 0.8}
    )
    station.quasar.send.assert_not_awaited()

    station.local_state = None
    asyncio.run(station.async_set_volume_level(0.7))
    station.quasar.send.assert_awaited_with(station.device, "громкость на 7")
    assert station.volume_level == 0.7
    assert station.is_volume_muted is False

    asyncio.run(station.async_mute_volume(True))
    station.quasar.send.assert_awaited_with(station.device, "громкость на 0")
    assert station.volume_level == 0.7
    assert station.is_volume_muted is True

    station.device["quasar_info"]["platform"] = "goya"
    asyncio.run(station.async_mute_volume(False))
    station.quasar.send.assert_awaited_with(station.device, "громкость на 70")
    assert station.is_volume_muted is False


def test_play_media_tts_modes():
    from unittest.mock import AsyncMock

    from custom_components.yandex_station.station.const import SOUND_MODE1, SOUND_MODE2

    station = FakeYandexStation()
    station.quasar.send = AsyncMock()

    for mode, is_tts in ((SOUND_MODE1, True), (SOUND_MODE2, False)):
        station._attr_sound_mode = mode
        station.quasar.send.reset_mock()
        asyncio.run(station.async_play_media("tts", "Hello"))
        if is_tts:
            station.quasar.send.assert_awaited_once_with(
                station.device, "Hello", is_tts=True
            )
        else:
            station.quasar.send.assert_awaited_once_with(station.device, "Hello")
