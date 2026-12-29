import time

from homeassistant.exceptions import HomeAssistantError

from ..api.quasar_info import is_tv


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
