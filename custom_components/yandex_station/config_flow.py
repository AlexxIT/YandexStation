"""Configure full or restricted Yandex authorization."""

from __future__ import annotations

import logging
from functools import cached_property
from typing import Any

import voluptuous as vol
from aiohttp import ClientError, CookieJar
from homeassistant.auth.mfa_modules import totp
from homeassistant.config_entries import (
    ConfigEntry,
    ConfigEntryState,
    ConfigFlow,
    ConfigFlowResult,
    OptionsFlowWithReload,
)
from homeassistant.core import callback
from homeassistant.helpers.aiohttp_client import async_create_clientsession
from homeassistant.helpers.selector import (
    SelectOptionDict,
    SelectSelector,
    SelectSelectorConfig,
    TextSelector,
    TextSelectorConfig,
    TextSelectorType,
)

from .api.session import InvalidAuth, YandexSession
from .hass.account import AccountData
from .hass.const import DOMAIN

_LOGGER = logging.getLogger(__name__)

PASSWORD = TextSelector(TextSelectorConfig(type=TextSelectorType.PASSWORD))


class YandexStationConfigFlow(ConfigFlow, domain=DOMAIN):
    VERSION = 1

    @staticmethod
    @callback
    def async_get_options_flow(
        config_entry: ConfigEntry[AccountData],
    ) -> YandexStationOptionsFlow:
        return YandexStationOptionsFlow()

    @cached_property
    def yandex(self) -> YandexSession:
        from homeassistant.util.ssl import SSLCipherList

        session = async_create_clientsession(
            self.hass,
            ssl_cipher=SSLCipherList.INTERMEDIATE,
            cookie_jar=CookieJar(quote_cookie=False),
        )
        return YandexSession(session)

    async def async_step_user(
        self, user_input: dict[str, Any] | None = None
    ) -> ConfigFlowResult:
        return self.async_show_menu(
            step_id="user",
            menu_options=["qr", "tokens"],
        )

    async def async_step_reauth(self, entry_data: dict[str, Any]) -> ConfigFlowResult:
        return await self.async_step_user()

    def finish_auth(self, title: str, data: dict[str, str]) -> ConfigFlowResult:
        if self.context.get("source") == "reauth":
            entry = self._get_reauth_entry()
            return self.async_update_reload_and_abort(entry, data=data, title=title)

        return self.async_create_entry(title=title, data=data)

    async def async_step_qr(
        self, user_input: dict[str, Any] | None = None
    ) -> ConfigFlowResult:
        errors = {}

        if getattr(self, "qr_url", None) and user_input is not None:
            try:
                if token := await self.yandex.login_qr():
                    return self.finish_auth(
                        title=await self.yandex.validate_full(token),
                        data={"x_token": token},
                    )

                errors["base"] = "qr_pending"
            except InvalidAuth:
                errors["base"] = "invalid_auth"
                self.qr_url = None
            except (ClientError, TimeoutError, ValueError, KeyError) as err:
                _LOGGER.debug("QR login failed: %s", type(err).__name__)
                errors["base"] = "cannot_connect"
                self.qr_url = None

        if not getattr(self, "qr_url", None):
            try:
                self.qr_url = await self.yandex.get_qr()
            except (
                InvalidAuth,
                ClientError,
                TimeoutError,
                ValueError,
                KeyError,
            ) as err:
                _LOGGER.debug("QR creation failed: %s", type(err).__name__)
                errors["base"] = "cannot_connect"
                self.qr_url = None

        description = (
            {"qr_url": self.qr_url, "qr_data": totp._generate_qr_code(self.qr_url)}
            if self.qr_url
            else {"qr_url": "—", "qr_data": ""}
        )

        return self.async_show_form(
            step_id="qr",
            data_schema=vol.Schema({}),
            errors=errors,
            description_placeholders=description,
        )

    async def async_step_tokens(
        self, user_input: dict[str, Any] | None = None
    ) -> ConfigFlowResult:
        errors = {}

        if user_input is not None:
            data = {k: v.strip() for k, v in user_input.items() if v.strip()}

            if data == {"iot_token": "demo"} and self.context.get("source") != "reauth":
                await self.async_set_unique_id("demo")
                self._abort_if_unique_id_configured()
                return self.async_create_entry(
                    title="Yandex Demo",
                    data=data,
                    options={"include_homes": ["demo"]},
                )

            if not data:
                errors["base"] = "token_required"
            else:
                title = "Yandex IoT"

                for key, validator in (
                    ("x_token", self.yandex.validate_full),
                    ("iot_token", self.yandex.validate_iot),
                ):
                    if key not in data:
                        continue

                    try:
                        result = await validator(data[key])

                        if key == "x_token":
                            title = result
                    except InvalidAuth:
                        errors[key] = "invalid_auth"
                    except (ClientError, TimeoutError, ValueError, KeyError):
                        errors[key] = "cannot_connect"

                if not errors:
                    return self.finish_auth(title=title, data=data)

        return self.async_show_form(
            step_id="tokens",
            data_schema=vol.Schema(
                {
                    vol.Optional("x_token"): PASSWORD,
                    vol.Optional("iot_token"): PASSWORD,
                }
            ),
            errors=errors,
        )


class YandexStationOptionsFlow(OptionsFlowWithReload):
    async def async_step_init(
        self, user_input: dict[str, Any] | None = None
    ) -> ConfigFlowResult:
        entry = self.config_entry

        if entry.state != ConfigEntryState.LOADED:
            return self.async_abort(reason="not_loaded")

        if user_input is not None:
            return self.async_create_entry(title="", data=user_input)

        coordinator = entry.runtime_data.coordinator
        data = coordinator.data
        households = {
            house["id"]: house["name"] for house in data.get("households", [])
        }
        rooms = {
            room["id"]: " / ".join(
                filter(None, (households.get(room.get("household_id")), room["name"]))
            )
            for room in data.get("rooms", [])
        }
        devices = {}

        for device in data.get("devices", []):
            label = " / ".join(
                part
                for part in (
                    households.get(device.get("household_id")),
                    coordinator.get_room(device),
                    device["name"],
                )
                if part
            )
            devices[device["id"]] = label

        schema = {}

        for key, choices in (
            ("include_homes", households),
            ("include_rooms", rooms),
            ("include_devices", devices),
            ("exclude_devices", devices),
        ):
            if not choices:
                continue

            selected = [
                value for value in entry.options.get(key, []) if value in choices
            ]
            options = [
                SelectOptionDict(value=value, label=label)
                for value, label in sorted(choices.items(), key=lambda item: item[1])
            ]

            schema[vol.Optional(key, default=selected)] = SelectSelector(
                SelectSelectorConfig(options=options, multiple=True)
            )

        return self.async_show_form(step_id="init", data_schema=vol.Schema(schema))
