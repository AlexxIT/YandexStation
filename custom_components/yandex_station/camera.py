"""Camera streams provided by Quasar."""

from aiohttp import ClientError
from homeassistant.components.camera import Camera, CameraEntityFeature, async_get_image
from homeassistant.exceptions import HomeAssistantError

from .api.session import InvalidAuth
from .hass.entity import YandexIoTEntity, get_capability

VIDEO_STREAM = "devices.capabilities.video_stream"


async def async_setup_entry(hass, entry, async_add_entities):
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

    def __init__(self, coordinator, device):
        Camera.__init__(self)
        YandexIoTEntity.__init__(self, coordinator, device, "camera")

    @property
    def use_stream_for_stills(self):
        return True

    async def async_camera_image(self, width=None, height=None):
        image = await async_get_image(
            self.hass, self.entity_id, width=width, height=height
        )
        return image.content

    async def stream_source(self):
        try:
            return await self.coordinator.cloud.get_stream(self.device_id)
        except InvalidAuth as exc:
            raise HomeAssistantError("Quasar camera authorization failed") from exc
        except (
            ClientError,
            TimeoutError,
            RuntimeError,
            TypeError,
            ValueError,
            KeyError,
        ) as exc:
            raise HomeAssistantError("Unable to get camera stream") from exc
