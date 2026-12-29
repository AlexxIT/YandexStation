import logging

from homeassistant.components.camera import Camera, CameraEntityFeature, async_get_image

from .api.quasar import YandexQuasar
from .hass import hass_utils
from .hass.const import DOMAIN
from .hass.entity import YandexEntity
from .hass.lyrics import YandexLyrics
from .media.lyrics import RE_LYRICS
from .media.mjpeg import write_to_mjpeg_stream

_LOGGER = logging.getLogger(__name__)


async def async_setup_entry(hass, entry, async_add_entities):
    quasar: YandexQuasar = hass.data[DOMAIN][entry.unique_id]

    async_add_entities(
        [YandexLyrics(quasar, speaker) for speaker in quasar.speakers], False
    )

    entities = []

    for quasar, device, config in hass_utils.incluce_devices(hass, entry):
        if instances := device.get("capabilities"):
            for instance in instances:
                if instance["type"] == "devices.capabilities.video_stream":
                    if "hls" in instance["parameters"]["protocols"]:
                        entities.append(YandexHLSCamera(quasar, device, instance))
                    elif "snapshot_url" in device.get("parameters", ""):
                        entities.append(YandexSnapshotCamera(quasar, device, instance))

    async_add_entities(entities)


class YandexHLSCamera(Camera, YandexEntity):
    _attr_supported_features = CameraEntityFeature.STREAM

    def __init__(self, quasar: YandexQuasar, device: dict, config: dict):
        Camera.__init__(self)
        YandexEntity.__init__(self, quasar, device, config)

    def use_stream_for_stills(self) -> bool:
        return True

    async def async_camera_image(
        self, width: int | None = None, height: int | None = None
    ) -> bytes | None:
        image = await async_get_image(self.hass, self.entity_id, width, height)
        return image.content

    async def stream_source(self) -> str | None:
        # This is used by cameras with CameraEntityFeature.STREAM and StreamType.HLS.
        devices = await self.quasar.get_device_action(
            self.device, "get_stream", {"protocols": ["hls"]}
        )
        url = devices[0]["capabilities"][0]["state"]["value"]["stream_url"]
        return url


class YandexSnapshotCamera(Camera, YandexEntity):
    def __init__(self, quasar: YandexQuasar, device: dict, config: dict):
        Camera.__init__(self)
        YandexEntity.__init__(self, quasar, device, config)

    async def async_camera_image(
        self, width: int | None = None, height: int | None = None
    ) -> bytes | None:
        try:
            url = self.device["parameters"]["snapshot_url"] + "/current.jpg"
            r = await self.quasar.session.get(url, timeout=15)
            return await r.read()
        except Exception as e:
            _LOGGER.debug(f"Can't get snapshot: {repr(e)}")
            return None
