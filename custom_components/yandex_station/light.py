"""Yandex Smart Home lights."""

from colorsys import hsv_to_rgb, rgb_to_hsv
from typing import Any

from homeassistant.components.light import (
    ATTR_BRIGHTNESS,
    ATTR_COLOR_TEMP_KELVIN,
    ATTR_EFFECT,
    ATTR_HS_COLOR,
    ColorMode,
    LightEntity,
    LightEntityFeature,
)
from homeassistant.config_entries import ConfigEntry
from homeassistant.core import HomeAssistant
from homeassistant.helpers.entity_platform import AddEntitiesCallback

from .api.device import (
    COLOR_SETTING,
    RANGE,
    get_capability,
    get_light_power,
    make_action,
)
from .hass.account import AccountData
from .hass.coordinator import YandexCoordinator
from .hass.entity import YandexIoTEntity


async def async_setup_entry(
    hass: HomeAssistant,
    entry: ConfigEntry[AccountData],
    async_add_entities: AddEntitiesCallback,
) -> None:
    account = entry.runtime_data
    entities = []

    for device in account.get_devices(entry.options):
        if power := get_light_power(device):
            entities.append(YandexLight(account.coordinator, device, power))

    async_add_entities(entities)


class YandexLight(YandexIoTEntity, LightEntity):
    def __init__(
        self,
        coordinator: YandexCoordinator,
        device: dict[str, Any],
        power: tuple[str, str],
    ) -> None:
        super().__init__(coordinator, device, "light")
        self.power_type, self.power_instance = power

        if self.power_instance == "backlight":
            self._attr_translation_key = "backlight"
        else:
            self._attr_name = None
            self._attr_translation_key = "light"

        modes = set()

        capability = get_capability(device, RANGE, "brightness") or {}
        parameters = capability.get("parameters") or {}

        self.brightness_range = None

        if capability and parameters.get("random_access", True):
            self.brightness_range = parameters.get("range") or {}

        capability = get_capability(device, COLOR_SETTING) or {}
        # Color animation uses a separate command protocol (e.g. Station 3).
        if get_capability(device, "devices.capabilities.color_animation") is not None:
            capability = {}

        parameters = capability.get("parameters") or {}
        self.color_model = parameters.get("color_model")

        if self.color_model in ("rgb", "hsv"):
            modes.add(ColorMode.HS)

        if isinstance(temperature := parameters.get("temperature_k"), dict):
            modes.add(ColorMode.COLOR_TEMP)
            self._attr_min_color_temp_kelvin = temperature.get("min", 2000)
            self._attr_max_color_temp_kelvin = temperature.get("max", 9000)

        scenes = parameters.get("scenes") or []
        if isinstance(scene_parameters := parameters.get("color_scene"), dict):
            scenes = scene_parameters.get("scenes") or scenes

        self.scenes = {
            scene.get("name") or scene["id"]: scene["id"]
            for scene in scenes
            if isinstance(scene, dict) and isinstance(scene.get("id"), str)
        }
        if self.scenes:
            self._attr_effect_list = list(self.scenes)
            self._attr_supported_features = LightEntityFeature.EFFECT

        if not modes:
            modes.add(
                ColorMode.BRIGHTNESS
                if self.brightness_range is not None
                else ColorMode.ONOFF
            )

        self._attr_supported_color_modes = modes

    @property
    def is_on(self) -> bool | None:
        value = self.get_value(self.power_type, self.power_instance)

        return value if isinstance(value, bool) else None

    @property
    def color_mode(self) -> ColorMode:
        modes = self.supported_color_modes

        if len(modes) == 1:
            return next(iter(modes))

        capability = get_capability(self.device, COLOR_SETTING) or {}
        instance = (capability.get("state") or {}).get("instance")

        if instance in ("rgb", "hsv"):
            return ColorMode.HS

        if instance == "temperature_k":
            return ColorMode.COLOR_TEMP

        return ColorMode.UNKNOWN

    def get_hsv(self) -> tuple[float, float, float] | None:
        if self.color_model == "hsv":
            value = self.get_value(COLOR_SETTING, "hsv")

            if isinstance(value, dict) and all(key in value for key in ("h", "s", "v")):
                return value["h"], value["s"], value["v"]

        elif self.color_model == "rgb":
            value = self.get_value(COLOR_SETTING, "rgb")

            if isinstance(value, int) and 0 <= value <= 0xFFFFFF:
                red = (value >> 16) & 255
                green = (value >> 8) & 255
                blue = value & 255

                h, s, v = rgb_to_hsv(red / 255, green / 255, blue / 255)
                return h * 360, s * 100, v * 100

        return None

    @property
    def hs_color(self) -> tuple[float, float] | None:
        if hsv := self.get_hsv():
            return hsv[:2]

        return None

    @property
    def brightness(self) -> int | None:
        value = self.get_value(RANGE, "brightness")

        if value is None and (hsv := self.get_hsv()):
            value = hsv[2]

        if isinstance(value, (int, float)):
            return round(max(0, min(100, value)) * 255 / 100)

        return None

    @property
    def color_temp_kelvin(self) -> int | None:
        return self.get_value(COLOR_SETTING, "temperature_k")

    @property
    def effect(self) -> str | None:
        scene_id = self.get_value(COLOR_SETTING, "scene")
        return next(
            (name for name, value in self.scenes.items() if value == scene_id), None
        )

    def brightness_action(self, brightness: int) -> dict[str, Any]:
        limits = self.brightness_range
        minimum = limits.get("min", 0)
        maximum = limits.get("max", 100)
        precision = limits.get("precision") or 1

        value = brightness * 100 / 255
        value = minimum + round((value - minimum) / precision) * precision
        value = round(max(minimum, min(maximum, value)), 6)

        return make_action(RANGE, "brightness", value)

    def color_action(
        self, hs_color: tuple[float, float], brightness: int | None
    ) -> dict[str, Any]:
        hue, saturation = hs_color
        level = brightness if brightness is not None else self.brightness

        if level is None:
            level = 255

        if self.color_model == "hsv":
            value = {
                "h": round(hue) % 360,
                "s": round(saturation),
                "v": round(level * 100 / 255),
            }
        else:
            if self.brightness_range is not None:
                level = 255

            rgb = hsv_to_rgb(hue / 360, saturation / 100, level / 255)
            red, green, blue = (round(channel * 255) for channel in rgb)
            value = (red << 16) | (green << 8) | blue

        return make_action(COLOR_SETTING, self.color_model, value)

    async def async_turn_on(self, **kwargs: Any) -> None:
        brightness = kwargs.get(ATTR_BRIGHTNESS)

        if brightness == 0:
            await self.async_turn_off()
            return

        actions = [make_action(self.power_type, self.power_instance, True)]

        if (effect := kwargs.get(ATTR_EFFECT)) in self.scenes:
            actions.append(make_action(COLOR_SETTING, "scene", self.scenes[effect]))

        elif ATTR_COLOR_TEMP_KELVIN in kwargs:
            value = max(
                self.min_color_temp_kelvin,
                min(self.max_color_temp_kelvin, kwargs[ATTR_COLOR_TEMP_KELVIN]),
            )
            actions.append(make_action(COLOR_SETTING, "temperature_k", value))

        elif ATTR_HS_COLOR in kwargs:
            actions.append(self.color_action(kwargs[ATTR_HS_COLOR], brightness))

        elif (
            brightness is not None
            and self.brightness_range is None
            and self.color_mode == ColorMode.HS
            and (hs_color := self.hs_color) is not None
        ):
            actions.append(self.color_action(hs_color, brightness))

        if brightness is not None and self.brightness_range is not None:
            actions.append(self.brightness_action(brightness))

        await self.async_send(actions)

    async def async_turn_off(self, **kwargs: Any) -> None:
        await self.async_send(
            [make_action(self.power_type, self.power_instance, False)]
        )
