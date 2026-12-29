from homeassistant.const import EVENT_HOMEASSISTANT_STOP
from homeassistant.core import HomeAssistant

from ..api.glagol import YandexIOListener
from ..api.quasar import YandexQuasar
from ..station.base import YandexStationBase
from .const import DATA_SPEAKERS, DOMAIN


# Only local discovery data should survive a reload, not API state or entities.
DISCOVERY_KEYS = ("device_id", "platform", "host", "port")


def register_speakers(hass: HomeAssistant, quasar: YandexQuasar):
    speakers = hass.data[DOMAIN][DATA_SPEAKERS]
    for device in quasar.speakers + quasar.modules:
        did = device["quasar_info"]["device_id"]
        old = speakers.get(did, {})
        device.update({key: old[key] for key in DISCOVERY_KEYS if key in old})
        speakers[did] = device


def unregister_speakers(hass: HomeAssistant, quasar: YandexQuasar):
    speakers = hass.data[DOMAIN][DATA_SPEAKERS]
    for device in quasar.speakers + quasar.modules:
        device.pop("entity", None)
        did = (device.get("quasar_info") or {}).get("device_id")
        if did is None or speakers.get(did) is not device:
            continue
        if discovery := {key: device[key] for key in DISCOVERY_KEYS if key in device}:
            speakers[did] = discovery
        else:
            speakers.pop(did)


async def init_local_discovery(hass: HomeAssistant):
    """Init descovery local speakers with Zeroconf (mDNS)."""
    speakers: dict = hass.data[DOMAIN][DATA_SPEAKERS]

    async def found_local_speaker(info: dict):
        speaker = speakers.setdefault(info["device_id"], {})
        entity: YandexStationBase = speaker.get("entity")

        # If speaker has active local connection - we are skipping this update
        # because of bug https://github.com/AlexxIT/YandexStation/issues/568
        if entity and entity.local_state:
            return

        speaker.update(info)

        if entity and entity.hass:
            await entity.init_local_mode()
            entity.async_write_ha_state()

    zeroconf = await get_zeroconf_singleton(hass)

    listener = YandexIOListener(
        lambda info: hass.create_task(found_local_speaker(info))
    )
    listener.start(zeroconf)

    hass.bus.async_listen_once(EVENT_HOMEASSISTANT_STOP, listener.stop)


async def get_zeroconf_singleton(hass: HomeAssistant):
    try:
        # Home Assistant 0.110.0 and above
        from homeassistant.components.zeroconf import async_get_instance

        return await async_get_instance(hass)
    except Exception:
        # The listener creates and owns its fallback instance.
        return None
