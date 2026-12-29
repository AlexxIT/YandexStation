import logging

from homeassistant.components.media_player import MediaPlayerDeviceClass

# Keep existing logger configuration.
_LOGGER = logging.getLogger("custom_components.yandex_station.core.yandex_station")

SOURCE_STATION = "Станция"
SOURCE_HDMI = "HDMI"


async def init_hdmi_audio(station):
    if station._attr_source_list:
        return

    if station.device_platform not in ("yandexstation", "yandexstation_2"):
        return

    try:
        config, _ = await station.quasar.get_device_config(station.device)
        station.hdmi_audio = config.get("hdmiAudio", False)
    except Exception:
        _LOGGER.warning("Не получается получить настройки HDMI")
        return

    # for HomeKit source list support
    station._attr_device_class = MediaPlayerDeviceClass.TV
    station._attr_source = SOURCE_HDMI if station.hdmi_audio else SOURCE_STATION
    station._attr_source_list = [SOURCE_STATION, SOURCE_HDMI]


async def sync_hdmi_audio(station):
    # if HDMI supported and state loaded
    if station.hdmi_audio is None:
        return

    if station._attr_source == SOURCE_STATION:
        enabled = False
    elif station._attr_source == SOURCE_HDMI:
        enabled = True
    else:
        return

    # check if something changed
    if station.hdmi_audio == enabled:
        return

    try:
        config, version = await station.quasar.get_device_config(station.device)
        if enabled:
            config["hdmiAudio"] = True
        else:
            config.pop("hdmiAudio", None)
        await station.quasar.set_device_config(station.device, config, version)
    except Exception:
        _LOGGER.warning("Не получается изменить настройки HDMI")
        return

    station.hdmi_audio = enabled
