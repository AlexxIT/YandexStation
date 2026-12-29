import logging
import time

import yaml

from homeassistant.components.media_player import MediaPlayerDeviceClass
from homeassistant.exceptions import HomeAssistantError

from ..api.quasar_info import is_tv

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


def check_set_alice_volume(station, volume: int):
    # если уже есть активная громкость, или громкость голоса равна текущей
    # громкости колонки - ничего не делаем
    if station.alice_volume or volume == station.volume_level:
        return

    station.alice_volume = {
        "prev_volume": station.volume_level,
        "wait_state": "SPEAKING",
        "wait_ts": time.time() + 30,
    }

    station.hass.create_task(station.async_set_volume_level(volume))


def process_alice_volume(station, alice_state: str):
    volume = None

    # Fix https://github.com/AlexxIT/YandexStation/issues/740
    if alice_state == "NONE":
        alice_state = "SPEAKING"

    # если что-то пошло не так, через 30 секунд возвращаем громкость
    if time.time() > station.alice_volume["wait_ts"]:
        if "prev_volume" in station.alice_volume:
            volume = station.alice_volume["prev_volume"]
        station.alice_volume = None

    elif station.alice_volume["wait_state"] == alice_state:
        if alice_state == "SPEAKING":
            station.alice_volume["wait_state"] = "IDLE"

        elif alice_state == "IDLE":
            volume = station.alice_volume["prev_volume"]
            station.alice_volume = None

    if volume:
        station.hass.create_task(station.async_set_volume_level(volume))


async def set_volume_level(station, volume: float):
    # https://github.com/AlexxIT/YandexStation/issues/324
    if isinstance(volume, str):
        try:
            volume = float(volume)
        except Exception:
            raise HomeAssistantError(f"Неправильное значение volume: {volume}")

    # fix increasing and decreasing volume by 0.05
    # https://github.com/AlexxIT/YandexStation/issues/687
    if 0.04 < abs(volume - station._attr_volume_level) < 0.06:
        if volume > station._attr_volume_level:
            volume = station._attr_volume_level + 0.06
        else:
            volume = station._attr_volume_level - 0.06

    if volume < 0:
        volume = 0
    if volume > 1:
        volume = 1

    if station.local_state:
        # у станции округление громкости до десятых
        await station.glagol.send({"command": "setVolume", "volume": round(volume, 1)})

    else:
        # на Яндекс ТВ Станция (2023) громкость от 0 до 100
        # на колонках - от 0 до 10
        k = 100 if is_tv(station.device) else 10
        await station.quasar.send(station.device, f"громкость на {round(k * volume)}")
        if volume > 0:
            station._attr_is_volume_muted = False
            station._attr_volume_level = round(volume, 2)
        else:
            # don't change volume_level so can back to previous value
            station._attr_is_volume_muted = True
        station.async_write_ha_state()


async def set_led(station, **kwargs):
    config, version = await station.quasar.get_device_config(station.device)

    led: dict = config.setdefault("led", {})

    if "brightness" in kwargs:
        if station.device_platform not in (
            "yandexstation_2",
            "yandexmini_2",
            "cucumber",
            "plum",
            "bergamot",
            "orion",
        ):
            raise HomeAssistantError("Поддерживаются только станции с часами")

        brightness = led.setdefault("brightness", {"auto": True, "value": 0.5})

        if 0 <= (value := float(kwargs["brightness"])) <= 1:
            brightness["auto"] = False
            brightness["value"] = value
        else:
            brightness["auto"] = True

    # https://github.com/AlexxIT/YandexStation/issues/697
    if "visualization" in kwargs:
        if station.device_platform not in ("yandexstation_2", "orion"):
            raise HomeAssistantError("Поддерживаются только станции с экраном")

        visualization = led.setdefault(
            "music_equalizer_visualization", {"style": "showClock", "auto": False}
        )
        # auto - true, clock - false
        visualization["auto"] = kwargs["visualization"] != "clock"

    await station.quasar.set_device_config(station.device, config, version)


async def set_dnd_mode(station, value: str):
    if value == "True":
        value = True
    elif value == "False":
        value = False
    else:
        return

    config, version = await station.quasar.get_device_config(station.device)

    if config.get("dndMode") is None:
        raise HomeAssistantError(
            "Режим 'не беспокоить' не поддерживается этим устройством"
        )

    config["dndMode"]["enabled"] = value
    await station.quasar.set_device_config(station.device, config, version)


async def set_beta(station, value: str):
    if value == "True":
        value = True
    elif value == "False":
        value = False
    else:
        return

    config, version = await station.quasar.get_device_config(station.device)
    config["beta"] = value
    await station.quasar.set_device_config(station.device, config, version)


async def set_locale(station, value: str):
    assert value in ("ru-RU", "en-US", "ar-SA", "kk-KZ", "tr-TR")

    config, version = await station.quasar.get_device_config(station.device)
    config["locale"] = value
    await station.quasar.set_device_config(station.device, config, version)


async def set_settings(station, value: str):
    data = yaml.safe_load(value)
    for k, v in data.items():
        await station.quasar.set_account_config(k, v)
