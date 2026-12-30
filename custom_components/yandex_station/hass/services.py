"""Home Assistant actions for Yandex accounts."""

import voluptuous as vol
from aiohttp import ClientError
from homeassistant.config_entries import ConfigEntryState
from homeassistant.exceptions import HomeAssistantError, ServiceValidationError
from homeassistant.helpers import config_validation as cv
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


def async_setup_services(hass, domain):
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
