import time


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
