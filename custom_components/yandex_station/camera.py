"""Camera streams provided by Quasar."""

from typing import Any

from aiohttp import ClientError
from homeassistant.components.camera import Camera, CameraEntityFeature, async_get_image
from homeassistant.config_entries import ConfigEntry
from homeassistant.core import HomeAssistant
from homeassistant.exceptions import HomeAssistantError
from homeassistant.helpers.entity_platform import AddEntitiesCallback

from .api.device import get_capability
from .api.session import InvalidAuth
from .hass.account import AccountData
from .hass.coordinator import YandexCoordinator
from .hass.entity import YandexIoTEntity

VIDEO_STREAM = "devices.capabilities.video_stream"


async def async_setup_entry(
    hass: HomeAssistant,
    entry: ConfigEntry[AccountData],
    async_add_entities: AddEntitiesCallback,
) -> None:
    account = entry.runtime_data

    if not account.coordinator.quasar:
        return

    entities = []

    for device in account.get_devices(entry.options):
        capability = get_capability(device, VIDEO_STREAM) or {}
        parameters = capability.get("parameters") or {}

        if "hls" in (parameters.get("protocols") or []):
            entities.append(YandexCamera(account.coordinator, device))

    async_add_entities(entities)


class YandexCamera(YandexIoTEntity, Camera):
    _attr_name = None
    _attr_supported_features = CameraEntityFeature.STREAM

    def __init__(self, coordinator: YandexCoordinator, device: dict[str, Any]) -> None:
        Camera.__init__(self)
        YandexIoTEntity.__init__(self, coordinator, device, "camera")

    @property
    def use_stream_for_stills(self) -> bool:
        return True

    async def async_camera_image(
        self, width: int | None = None, height: int | None = None
    ) -> bytes:
        image = await async_get_image(
            self.hass, self.entity_id, width=width, height=height
        )
        return image.content

    async def stream_source(self) -> str:
        try:
            return await self.coordinator.cloud.get_stream(self.device_id)
        except InvalidAuth as exc:
            raise HomeAssistantError("Cloud command authorization failed") from exc
        except (
            ClientError,
            TimeoutError,
            RuntimeError,
            TypeError,
            ValueError,
            KeyError,
        ) as exc:
            raise HomeAssistantError("Cloud command failed") from exc
