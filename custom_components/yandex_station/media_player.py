"""Set up Yandex Smart Home media players."""

from typing import Any

from homeassistant.config_entries import ConfigEntry
from homeassistant.core import HomeAssistant
from homeassistant.helpers.entity_platform import AddEntitiesCallback

from .api.device import is_media_device
from .api.quasar_info import is_station
from .hass.account import AccountData
from .hass.const import DOMAIN
from .hass.media_player import YandexMediaPlayer
from .station import play_media  # noqa: F401 - preload before async playback
from .station.speaker import YandexStation


async def async_setup_entry(
    hass: HomeAssistant,
    entry: ConfigEntry[AccountData],
    async_add_entities: AddEntitiesCallback,
) -> None:
    account = entry.runtime_data
    coordinator = account.coordinator
    entities = []
    stations = {}

    for device in account.get_devices(entry.options):
        if not is_media_device(device):
            continue

        if is_station(device):
            station = YandexStation(coordinator, device, account.session)
            stations[device["quasar_info"]["device_id"]] = station
            entities.append(station)

        else:
            player = YandexMediaPlayer(coordinator, device)

            if player.cloud_features:
                entities.append(player)

    async_add_entities(entities)

    def discovered(info: dict[str, Any]) -> None:
        if station := stations.get(info["device_id"]):
            station.glagol.update_address(info["host"], info["port"])

    entry.async_on_unload(hass.data[DOMAIN].subscribe(discovered))
