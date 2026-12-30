"""Home Assistant actions for Yandex accounts."""

import voluptuous as vol
from aiohttp import ClientError
from homeassistant.config_entries import ConfigEntryState
from homeassistant.exceptions import HomeAssistantError, ServiceValidationError
from homeassistant.helpers import config_validation as cv
from homeassistant.helpers import device_registry as dr
from homeassistant.helpers.service import async_register_admin_service

from ..api.quasar import YandexQuasar
from ..api.session import InvalidAuth

ALICE_SETTINGS_SCHEMA = vol.Schema(
    {
        vol.Required("config_entry_id"): cv.string,
        vol.Optional("short_answers"): cv.boolean,
        vol.Optional("whisper"): cv.boolean,
        vol.Optional("announce_tracks"): cv.boolean,
        vol.Optional("hide_item_names"): cv.boolean,
        vol.Optional("activation_sound"): cv.boolean,
        vol.Optional("smart_activation"): cv.boolean,
        vol.Optional("recognize_children"): cv.boolean,
        vol.Optional("skill_suggestions"): cv.boolean,
        vol.Optional("adaptive_volume"): cv.boolean,
        vol.Optional("crossfade"): cv.boolean,
        vol.Optional("adult_content"): vol.In(
            ("medium", "children", "safe", "without")
        ),
        vol.Optional("child_content"): vol.In(("safe", "children")),
        vol.Optional("wake_word"): vol.In(("alisa", "yandex")),
    }
)


STATION_SETTINGS_SCHEMA = vol.Schema(
    {
        vol.Required("device_id"): cv.string,
        vol.Optional("config_entry_id"): cv.string,
        vol.Optional("hdmi_audio"): cv.boolean,
        vol.Optional("brightness"): vol.All(
            vol.Coerce(float), vol.Range(min=0, max=100)
        ),
        vol.Optional("auto_brightness"): cv.boolean,
        vol.Optional("visualization"): cv.boolean,
        vol.Optional("do_not_disturb"): cv.boolean,
        vol.Optional("locale"): vol.In(("ru-RU", "en-US", "ar-SA", "kk-KZ", "tr-TR")),
    }
)


def async_setup_services(hass, domain):
    from ..station.entity import is_station

    async def set_alice_settings(call):
        entry = hass.config_entries.async_get_entry(call.data["config_entry_id"])

        if (
            entry is None
            or entry.domain != domain
            or entry.state != ConfigEntryState.LOADED
        ):
            raise ServiceValidationError("Select a loaded Yandex.Station account")

        cloud = entry.runtime_data.cloud
        if not isinstance(cloud, YandexQuasar):
            raise ServiceValidationError(
                "Alice settings require full authorization (x-token)"
            )

        settings = {
            key: value for key, value in call.data.items() if key != "config_entry_id"
        }
        if not settings:
            raise ServiceValidationError("Select at least one Alice setting")

        try:
            await cloud.set_alice_settings(settings)
        except InvalidAuth as exc:
            raise HomeAssistantError("Quasar account authorization failed") from exc
        except (ClientError, TimeoutError, RuntimeError, ValueError, KeyError) as exc:
            raise HomeAssistantError("Unable to update Alice settings") from exc

    async_register_admin_service(
        hass, domain, "set_alice_settings", set_alice_settings, ALICE_SETTINGS_SCHEMA
    )

    async def set_station_settings(call):
        registry_device = dr.async_get(hass).async_get(call.data["device_id"])
        if registry_device is None:
            raise ServiceValidationError("Select a Yandex Station")

        requested_entry = call.data.get("config_entry_id")
        matches = []

        for entry_id in registry_device.config_entries:
            if requested_entry and entry_id != requested_entry:
                continue

            entry = hass.config_entries.async_get_entry(entry_id)
            if (
                entry is None
                or entry.domain != domain
                or entry.state != ConfigEntryState.LOADED
            ):
                continue

            account = entry.runtime_data
            if not isinstance(account.cloud, YandexQuasar):
                continue

            for device in account.get_devices(entry.options):
                if (
                    is_station(device)
                    and (domain, device["quasar_info"]["device_id"])
                    in registry_device.identifiers
                ):
                    matches.append((account.cloud, device))

        if len(matches) != 1:
            raise ServiceValidationError(
                "Select a Station from one loaded, fully authorized Yandex account"
            )

        settings = {
            key: value
            for key, value in call.data.items()
            if key not in ("device_id", "config_entry_id")
        }
        if not settings:
            raise ServiceValidationError("Select at least one Station setting")

        if settings.get("auto_brightness") is True and "brightness" in settings:
            raise ServiceValidationError("Choose automatic or manual brightness")

        cloud, device = matches[0]
        try:
            await cloud.set_station_settings(device, settings)
        except InvalidAuth as exc:
            raise HomeAssistantError("Quasar account authorization failed") from exc
        except ValueError as exc:
            raise ServiceValidationError(str(exc)) from exc
        except (ClientError, TimeoutError, RuntimeError, KeyError) as exc:
            raise HomeAssistantError("Unable to update Station settings") from exc

    async_register_admin_service(
        hass,
        domain,
        "set_station_settings",
        set_station_settings,
        STATION_SETTINGS_SCHEMA,
    )
