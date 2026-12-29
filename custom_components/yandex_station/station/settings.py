import yaml
from homeassistant.exceptions import HomeAssistantError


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
