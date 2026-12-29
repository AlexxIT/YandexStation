from datetime import datetime, timezone

from homeassistant.components.media_player import (
    MediaPlayerEntityFeature,
    MediaPlayerState,
    MediaType,
    RepeatMode,
)


def clear_media_state(station):
    station._attr_media_artist = None
    station._attr_media_channel = None
    station._attr_media_content_id = None
    station._attr_media_content_type = None
    station._attr_media_duration = None
    station._attr_media_image_url = None
    station._attr_media_playlist = None
    station._attr_media_position = None
    station._attr_media_position_updated_at = None
    station._attr_media_series_title = None
    station._attr_media_title = None
    station._attr_repeat = None
    station._attr_shuffle = None


def update_player_state(station, state: dict):
    clear_media_state(station)

    if player_state := state.get("playerState"):
        if player_state["hasPrev"]:
            station._attr_supported_features |= MediaPlayerEntityFeature.PREVIOUS_TRACK
        if player_state["hasNext"]:
            station._attr_supported_features |= MediaPlayerEntityFeature.NEXT_TRACK
        if player_state["duration"]:
            station._attr_supported_features |= MediaPlayerEntityFeature.SEEK

        # https://github.com/home-assistant/frontend/blob/dev/src/data/media-player.ts
        # supported computeMediaDescription: music/image/playlist/tvshow/channel
        if player_state["type"] == "Track":
            station._attr_media_artist = player_state["subtitle"] or None
            station._attr_media_content_type = MediaType.MUSIC
        elif player_state["type"] == "FmRadio":
            station._attr_media_content_type = "radio"
        elif player_state["liveStreamText"] == "Прямой эфир":
            station._attr_media_channel = player_state["subtitle"] or None
            station._attr_media_content_type = MediaType.CHANNEL
        elif player_state["playerType"] == "ru.yandex.quasar.app":
            station._attr_media_content_type = MediaType.TVSHOW
            station._attr_media_series_title = player_state["subtitle"] or None

        if player_state["playlistType"] == "Track":
            station._attr_media_playlist = MediaType.TRACK
        elif player_state["playlistType"] == "Artist":
            station._attr_media_playlist = MediaType.ARTIST
        elif player_state["playlistType"] == "Album":
            station._attr_media_playlist = MediaType.ALBUM
        elif player_state["playlistType"] == "Playlist":
            station._attr_media_playlist = MediaType.PLAYLIST
        elif player_state["playlistType"] == "FmRadio":
            station._attr_media_playlist = "radio"

        if extra := player_state["extra"]:
            if url := extra.get("coverURI"):
                if "://" not in url:
                    # link from YandexMusic without scheme
                    url = "https://" + url.replace("%%", "400x400")
                station._attr_media_image_url = url

        if repeat := player_state["entityInfo"].get("repeatMode"):
            if repeat == "None":
                station._attr_repeat = RepeatMode.OFF
            elif repeat == "All":
                station._attr_repeat = RepeatMode.ALL
            elif repeat == "One":
                station._attr_repeat = RepeatMode.ONE

        if "shuffled" in player_state["entityInfo"]:
            station._attr_shuffle = player_state["entityInfo"]["shuffled"]

        # main attributes for local mode
        station._attr_media_content_id = player_state["id"]
        station._attr_media_duration = player_state["duration"] or None
        station._attr_media_position = player_state["progress"]
        station._attr_media_position_updated_at = datetime.now(timezone.utc)
        station._attr_media_title = player_state["title"]
        station._attr_state = (
            MediaPlayerState.PLAYING
            if state["playing"]
            else MediaPlayerState.PAUSED
        )
    else:
        station._attr_state = MediaPlayerState.IDLE
