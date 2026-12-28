import logging
from typing import List

from homeassistant.components.media_player import MediaPlayerEntityFeature
from homeassistant.core import HomeAssistant, callback
from homeassistant.helpers.entity import Entity
from homeassistant.helpers.entity_component import EntityComponent

from ..core.const import CONF_MEDIA_PLAYERS, DATA_CONFIG, DOMAIN

# Keep the existing logger name.
_LOGGER = logging.getLogger("custom_components.yandex_station.core.utils")


def find_station(devices, name: str = None):
    """Найти станцию по ID, имени или просто первую попавшуюся."""
    for device in devices:
        if device.get("entity") and (
            device["quasar_info"]["device_id"] == name
            or device["name"] == name
            or name is None
        ):
            return device["entity"].entity_id
    return None


@callback
def get_media_players(hass: HomeAssistant, speaker_id: str) -> List[dict]:
    """Get all Hass media_players not from yandex_station with support
    play_media service.
    """
    # check entity_components because MPD not in entity_registry and DLNA has
    # wrong supported_features
    try:
        if conf := hass.data[DOMAIN][DATA_CONFIG].get(CONF_MEDIA_PLAYERS):
            if isinstance(conf, dict):
                return [{"entity_id": k, "name": v} for k, v in conf.items()]
            if isinstance(conf, list):
                # conf item should have entity_id and name
                # conf item may have speaker_id filter
                return [
                    item
                    for item in conf
                    if "entity_id" in item
                    and "name" in item
                    and speaker_id in item.get("speaker_id", speaker_id)
                ]

        ec: EntityComponent = hass.data["entity_components"]["media_player"]
        return [
            {
                "entity_id": entity.entity_id,
                "name": (
                    (entity.registry_entry and entity.registry_entry.name)
                    or entity.name
                    or entity.entity_id
                ),
            }
            for entity in ec.entities
            if (
                entity.platform.platform_name != DOMAIN
                and entity.supported_features & MediaPlayerEntityFeature.PLAY_MEDIA
            )
        ]
    except Exception as e:
        _LOGGER.warning("Can't get media_players", exc_info=e)
        return []


def get_entity(hass: HomeAssistant, entity_id: str) -> Entity | None:
    try:
        ec: EntityComponent = hass.data["entity_components"]["media_player"]
        return next(e for e in ec.entities if e.entity_id == entity_id)
    except:
        pass
    return None
