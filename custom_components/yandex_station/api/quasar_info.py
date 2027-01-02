"""Known Quasar platforms and their hardware capabilities."""

from typing import Any

MODELS = {
    # колонки Яндекса
    "yandexstation": ("Яндекс", "Станция (2018)"),
    "yandexstation_2": ("Яндекс", "Станция Макс (2020)"),
    "yandexmini": ("Яндекс", "Станция Мини (2019)"),
    "yandexmini_2": ("Яндекс", "Станция Мини 2 (2021)"),
    "yandexmicro": ("Яндекс", "Станция Лайт (2021)"),
    "yandexmidi": ("Яндекс", "Станция 2 (2022)"),
    "cucumber": ("Яндекс", "Станция Миди (2023)"),
    "chiron": ("Яндекс", "Станция Дуо Макс (2023)"),
    "plum": ("Яндекс", "Станция Лайт 2 (2024)"),
    "bergamot": ("Яндекс", "Станция Мини 3 (2024)"),
    "mango": ("Яндекс", "Станция Стрит (2025)"),
    "prune": ("Яндекс", "Станция Лайт 2 без часов (2025)"),
    "pickle": ("Яндекс", "Станция Мини 3 Про (2025)"),
    "orion": ("Яндекс", "Станция 3 (2025)"),
    "nebula": ("Яндекс", "Станция BORK (2026)"),
    # платформа Яндекс.ТВ (без облачного управления!)
    "yandexmodule": ("Яндекс", "Модуль (2019)"),
    "yandexmodule_2": ("Яндекс", "Модуль 2 (2021)"),
    "yandex_tv": ("Unknown", "ТВ с Алисой"),
    # ТВ с Алисой (неизвестные модели: ТВ Станция Про QLED, ТВ Станция MiniLED)
    "goya": ("Яндекс", "ТВ (2022)"),
    "magritte": ("Яндекс", "ТВ Станция LED (2023)"),
    "magritte_2": ("Яндекс", "ТВ Станция QLED (2025)"),
    "monet": ("Яндекс", "ТВ Станция Бейсик LED (2024)"),
    "monet_2": ("Яндекс", "ТВ Станция Бейсик QLED (2025)"),
    "levitan": ("Яндекс", "ТВ Станция MiniLED (2026)"),
    "malevich": ("Яндекс", "ТВ Станция Про MiniLED (2025)"),
    "kuiper": ("Яндекс", "Приставка с YaOS"),
    # колонки НЕ Яндекса
    "lightcomm": ("DEXP", "SmartBox (2018)"),
    "linkplay_a98": ("IRBIS", "A (2018)"),
    "elari_a98": ("Elari", "SmartBeat (2019)"),
    "wk7y": ("LG", "XBoom AI ThinQ WK7Y (2019)"),
    "prestigio_smart_mate": ("Prestigio", "Smartmate (2020)"),
    "jbl_link_music": ("JBL", "Link Music (2020)"),
    "jbl_link_portable": ("JBL", "Link Portable (2020)"),
    "blackthorn": ("Fiero", "Hi (2024)"),
    # экран с Алисой
    "quinglong": ("Xiaomi", "Smart Display 10R X10G (2023)"),
    # не колонки
    "saturn": ("Яндекс", "Хаб (2023)"),
    "mike": ("Яндекс", "IP камера (2025)"),
    "cherry": ("Яндекс", "Дропс (2026)"),
}

TV_PLATFORMS = {
    "goya",
    "magritte",
    "magritte_2",
    "monet",
    "monet_2",
    "levitan",
    "malevich",
}
NON_STATION_PLATFORMS = {"saturn", "mike", "cherry"}
EQUALIZER_PLATFORMS = {
    "yandexstation",
    "yandexstation_2",
    "yandexmini",
    "yandexmini_2",
    "yandexmicro",
    "yandexmidi",
    "cucumber",
    "chiron",
    "plum",
    "bergamot",
    "mango",
    "prune",
    "pickle",
    "orion",
    "nebula",
    "blackthorn",
}
HDMI_PLATFORMS = {"yandexstation", "yandexstation_2"}
CLOCK_PLATFORMS = {
    "yandexstation_2",
    "yandexmini_2",
    "cucumber",
    "plum",
    "bergamot",
    "orion",
}
VISUALIZATION_PLATFORMS = {"yandexstation_2", "orion"}


def is_station(device: dict[str, Any]) -> bool:
    info = device.get("quasar_info") or {}
    return bool(
        info.get("device_id")
        and info.get("platform")
        and info["platform"] not in NON_STATION_PLATFORMS
    )
