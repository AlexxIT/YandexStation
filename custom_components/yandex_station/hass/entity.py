import logging
from typing import Callable

from homeassistant.core import HomeAssistant
from homeassistant.exceptions import HomeAssistantError
from homeassistant.helpers.entity import DeviceInfo, Entity
from homeassistant.helpers.event import (
    TrackTemplate,
    TrackTemplateResult,
    async_track_template_result,
)
from homeassistant.helpers.template import Template

from .const import DOMAIN
from ..api.quasar import YandexQuasar

# Keep existing logger configuration.
_LOGGER = logging.getLogger("custom_components.yandex_station.core.entity")


def extract_instance(item: dict) -> str | None:
    type_ = item.get("type")
    if type_ == "devices.capabilities.on_off":
        return "on"
    if type_ == "devices.capabilities.lock":
        return "lock"
    if type_ == "devices.capabilities.zigbee_node":
        return "zigbee"
    return (item.get("parameters") or {}).get("instance")


def extract_parameters(items: list[dict]) -> dict:
    result = {}
    for item in items:
        # skip none (unknown) instances
        if instance := extract_instance(item):
            result[instance] = {
                "retrievable": item.get("retrievable"),
                **(item.get("parameters") or {}),
            }
    return result


def extract_state(items: list[dict]) -> dict:
    result = {}
    for item in items:
        if "state" in item and (instance := extract_instance(item)):
            state = item["state"]
            result[instance] = state.get("value") if state else None
    return result


class YandexEntity(Entity):
    def __init__(self, quasar: YandexQuasar, device: dict, config: dict = None):
        self.quasar = quasar
        self.device = device
        self.config = config

        # "online", "unknown" or key not exist
        self._attr_available = device.get("state") != "offline"
        self._attr_name = device["name"]
        self._attr_should_poll = False
        self._attr_unique_id = device["id"].replace("-", "")

        device_id = i["device_id"] if (i := device.get("quasar_info")) else device["id"]

        extra_info = {}
        if device_info := device.get("parameters", {}).get("device_info", {}):
            for key in ("manufacturer", "model", "sw_version", "hw_version"):
                if value := device_info.get(key):
                    extra_info[key] = value

        self._attr_device_info: DeviceInfo = DeviceInfo(
            identifiers={(DOMAIN, device_id)},
            name=self.device["name"],
            suggested_area=self.device.get("room_name"),
            **extra_info,
        )

        try:
            self.internal_init(
                extract_parameters(device.get("capabilities", [])),
                extract_parameters(device.get("properties", [])),
            )
            self.internal_update(
                extract_state(device.get("capabilities", [])),
                extract_state(device.get("properties", [])),
            )
        except Exception as e:
            _LOGGER.error("Device init failed", exc_info=e)

        on_remove = self.quasar.subscribe_update(device["id"], self.on_update)
        self.async_on_remove(on_remove)

    def on_update(self, device: dict):
        if "state" in device:
            self._attr_available = device["state"] in ("online", "unknown")

        self.internal_update(
            extract_state(device.get("capabilities", [])),
            extract_state(device.get("properties", [])),
        )

        if self.hass and self.entity_id:
            self._async_write_ha_state()

    def internal_init(self, capabilities: dict, properties: dict):
        """Will be called on Entity init. Capabilities and properties will have all
        variants.
        """
        pass

    def internal_update(self, capabilities: dict, properties: dict):
        """Will be called on Entity init and every data update. Variant
        - instance with some value (str, float, dict)
        - instance with null value
        - no instance (if it not upated)
        """
        pass

    async def async_update(self):
        device = await self.quasar.get_device(self.device)
        self.quasar.dispatch_update(device["id"], device)

    async def device_action(self, instance: str, value, relative=False):
        try:
            await self.quasar.device_action(self.device, instance, value, relative)
        except Exception as e:
            raise HomeAssistantError(f"Device action failed: {repr(e)}")

    async def device_actions(self, **kwargs):
        try:
            await self.quasar.device_actions(self.device, **kwargs)
        except Exception as e:
            raise HomeAssistantError(f"Device action failed: {repr(e)}")

    async def device_color(self, **kwargs):
        try:
            await self.quasar.device_color(self.device, **kwargs)
        except Exception as e:
            raise HomeAssistantError(f"Device action failed: {repr(e)}")


class YandexCustomEntity(YandexEntity):
    def __init__(self, quasar: YandexQuasar, device: dict, config: dict):
        self.instance = extract_instance(config)
        super().__init__(quasar, device, config)
        if name := config["parameters"].get("name"):
            self._attr_name += " " + name
        self._attr_unique_id += " " + self.instance


def track_template(hass: HomeAssistant, template: str, update: Callable) -> Callable:
    template = Template(template, hass)
    update(template.async_render())

    # important to use async because from sync action will be problems with update state
    async def action(event, updates: list[TrackTemplateResult]):
        update(next(i.result for i in updates))

    track = async_track_template_result(
        hass, [TrackTemplate(template=template, variables=None)], action
    )
    return track.async_remove
