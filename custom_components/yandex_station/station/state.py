"""Update media player attributes from local Glagol state."""

from datetime import datetime, timezone
from math import isfinite
from typing import Any

from homeassistant.components.media_player import (
    MediaPlayerEntity,
    MediaPlayerEntityFeature,
    MediaPlayerState,
    MediaType,
)

LOCAL_FEATURES = (
    MediaPlayerEntityFeature.PLAY
    | MediaPlayerEntityFeature.PAUSE
    | MediaPlayerEntityFeature.STOP
    | MediaPlayerEntityFeature.VOLUME_SET
    | MediaPlayerEntityFeature.PLAY_MEDIA
    | MediaPlayerEntityFeature.BROWSE_MEDIA
)


def update_player_state(
    station: MediaPlayerEntity, state: dict[str, Any]
) -> MediaPlayerEntityFeature:
    player = state.get("playerState") or {}

    volume = state.get("volume")
    station._attr_volume_level = (
        volume if type(volume) in (int, float) and 0 <= volume <= 1 else None
    )
    station._attr_media_title = player.get("title") or None
    station._attr_media_artist = player.get("subtitle") or None
    station._attr_media_content_id = player.get("id")
    station._attr_media_content_type = MediaType.MUSIC if player else None
    station._attr_media_channel = None
    station._attr_media_series_title = None

    if player.get("type") == "FmRadio":
        station._attr_media_content_type = "radio"

    elif player.get("liveStreamText") == "Прямой эфир":
        station._attr_media_content_type = MediaType.CHANNEL
        station._attr_media_channel = station._attr_media_artist
        station._attr_media_artist = None

    elif (
        player.get("type") != "Track"
        and player.get("playerType") == "ru.yandex.quasar.app"
    ):
        station._attr_media_content_type = MediaType.TVSHOW
        station._attr_media_series_title = station._attr_media_artist
        station._attr_media_artist = None

    station._attr_media_playlist = {
        "Track": MediaType.TRACK,
        "Artist": MediaType.ARTIST,
        "Album": MediaType.ALBUM,
        "Playlist": MediaType.PLAYLIST,
        "FmRadio": "radio",
    }.get(player.get("playlistType"))

    duration = player.get("duration")
    position = player.get("progress")

    station._attr_media_duration = (
        duration
        if type(duration) in (int, float)
        and isfinite(duration)
        and duration > 0
        and station._attr_media_content_type != "radio"
        else None
    )
    station._attr_media_position = (
        position
        if station._attr_media_duration is not None
        and type(position) in (int, float)
        and isfinite(position)
        and position >= 0
        else None
    )
    station._attr_media_position_updated_at = (
        datetime.now(timezone.utc) if station._attr_media_position is not None else None
    )

    cover = (player.get("extra") or {}).get("coverURI")
    if isinstance(cover, str) and cover:
        cover = cover.replace("%%", "400x400")
        if cover.startswith("//"):
            cover = "https:" + cover
        elif "://" not in cover:
            cover = "https://" + cover
    else:
        cover = None

    station._attr_media_image_url = cover

    station._attr_state = (
        MediaPlayerState.PLAYING
        if state.get("playing")
        else MediaPlayerState.PAUSED if player else MediaPlayerState.IDLE
    )

    features = LOCAL_FEATURES

    if station._attr_volume_level is not None:
        features |= (
            MediaPlayerEntityFeature.VOLUME_MUTE | MediaPlayerEntityFeature.VOLUME_STEP
        )

    entity_info = player.get("entityInfo") or {}
    station._attr_repeat = {"All": "all", "One": "one", "None": "off"}.get(
        entity_info.get("repeatMode")
    )
    station._attr_shuffle = entity_info.get("shuffled")

    if station._attr_repeat is not None:
        features |= MediaPlayerEntityFeature.REPEAT_SET

    if isinstance(station._attr_shuffle, bool):
        features |= MediaPlayerEntityFeature.SHUFFLE_SET

    if player.get("hasNext"):
        features |= MediaPlayerEntityFeature.NEXT_TRACK

    if player.get("hasPrev"):
        features |= MediaPlayerEntityFeature.PREVIOUS_TRACK

    if station._attr_media_duration is not None:
        features |= MediaPlayerEntityFeature.SEEK

    return features
