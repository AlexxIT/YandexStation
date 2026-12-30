"""Set up Yandex Smart Home media players."""

from . import DOMAIN
from .hass.entity import is_media_device
from .hass.media_player import YandexMediaPlayer
from .station.speaker import YandexStation


async def async_setup_entry(hass, entry, async_add_entities):
    account = entry.runtime_data
    coordinator = account.coordinator
    entities = []
    stations = {}

    for device in account.get_devices(entry.options):
        if not is_media_device(device):
            continue

        quasar = device.get("quasar_info") or {}
        device_id = quasar.get("device_id")
        platform = quasar.get("platform")

        if device_id and platform:
            station = YandexStation(coordinator, device, account.session)
            stations[device_id] = station
            entities.append(station)

        else:
            player = YandexMediaPlayer(coordinator, device)

            if player.cloud_features:
                entities.append(player)

    async_add_entities(entities)

    def discovered(info):
        if station := stations.get(info["device_id"]):
            station.update_address(info["host"], info["port"])

    entry.async_on_unload(hass.data[DOMAIN].subscribe(discovered))
