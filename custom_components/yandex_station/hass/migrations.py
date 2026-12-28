import json
import os

from homeassistant.core import HomeAssistant


def clean_v1(hass_dir):
    """Подчищаем за первой версией компонента."""
    path = hass_dir.path(".yandex_station.txt")
    if os.path.isfile(path):
        os.remove(path)

    path = hass_dir.path(".yandex_station_cookies.pickle")
    if os.path.isfile(path):
        os.remove(path)


def load_token_from_json(hass: HomeAssistant):
    """Load token from .yandex_station.json"""
    filename = hass.config.path(".yandex_station.json")
    if os.path.isfile(filename):
        with open(filename, "rt") as f:
            raw = json.load(f)
        return raw["main_token"]["access_token"]
    return None
