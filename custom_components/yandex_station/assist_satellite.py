"""Expose Yandex Stations as Assist satellites."""
from typing import Any

from homeassistant.components.assist_pipeline import PipelineEvent
from homeassistant.components.assist_satellite import (
    AssistSatelliteAnnouncement,
    AssistSatelliteConfiguration,
    AssistSatelliteEntity,
    AssistSatelliteEntityFeature,
)
from homeassistant.components.assist_satellite.const import PREANNOUNCE_URL
from homeassistant.components.assist_satellite.entity import AssistSatelliteState
from homeassistant.config_entries import ConfigEntry
from homeassistant.const import STATE_UNAVAILABLE
from homeassistant.core import HomeAssistant, callback
from homeassistant.exceptions import HomeAssistantError
from homeassistant.helpers import entity_registry as er
from homeassistant.helpers.dispatcher import async_dispatcher_connect
from homeassistant.helpers.entity_platform import AddEntitiesCallback

from .api.device import get_capability
from .api.quasar.data import SERVER_ACTION
from .api.quasar_info import is_station
from .hass.account import AccountData
from .hass.const import DOMAIN
from .hass.coordinator import YandexCoordinator
from .hass.entity import YandexIoTEntity

ALICE_STATES = {
    "IDLE": AssistSatelliteState.IDLE,
    "LISTENING": AssistSatelliteState.LISTENING,
    "BUSY": AssistSatelliteState.PROCESSING,
    "SPEAKING": AssistSatelliteState.RESPONDING,
    "NONE": AssistSatelliteState.RESPONDING,
}


async def async_setup_entry(
    hass: HomeAssistant,
    entry: ConfigEntry[AccountData],
    async_add_entities: AddEntitiesCallback,
) -> None:
    account = entry.runtime_data
    entities = []

    for device in account.get_devices(entry.options):
        if is_station(device):
            entities.append(YandexAssistSatellite(account.coordinator, device))

    async_add_entities(entities)


class YandexAssistSatellite(YandexIoTEntity, AssistSatelliteEntity):
    _attr_has_entity_name = True
    _attr_name = None

    def __init__(self, coordinator: YandexCoordinator, device: dict[str, Any]) -> None:
        super().__init__(coordinator, device, "assist_satellite")
        self.station_id = device["quasar_info"]["device_id"]
        self._attr_unique_id = f"{self.station_id}_assist_satellite"

        if (
            (device.get("type") or "").startswith("devices.types.smart_speaker")
            or get_capability(device, SERVER_ACTION, "phrase_action") is not None
        ):
            self._attr_supported_features = AssistSatelliteEntityFeature.ANNOUNCE

    @property
    def available(self) -> bool:
        return self.device_id in self.coordinator.alice_states or (
            super().available
            and get_capability(self.device, SERVER_ACTION, "phrase_action") is not None
        )

    async def async_added_to_hass(self) -> None:
        await super().async_added_to_hass()
        self.async_on_remove(
            async_dispatcher_connect(
                self.hass,
                f"{self.coordinator.device_signal(self.device_id)}_alice",
                self._set_state,
            )
        )
        self._set_state()

    @callback
    def _set_state(self, state: AssistSatelliteState | None = None) -> None:
        # Alice is the source of truth, including while HA sends announcements.
        # None is exposed by HA as unknown when the station is available.
        alice_state = ALICE_STATES.get(
            self.coordinator.alice_states.get(self.device_id)
        )
        super()._set_state(alice_state)  # type: ignore[arg-type]

    @callback
    def async_get_configuration(self) -> AssistSatelliteConfiguration:
        return AssistSatelliteConfiguration([], [], 0)

    async def async_set_configuration(
        self, config: AssistSatelliteConfiguration
    ) -> None:
        if config.active_wake_words:
            raise HomeAssistantError("Yandex Station wake words cannot be configured")

    @callback
    def on_pipeline_event(self, event: PipelineEvent) -> None:
        """Voice pipelines are not supported by this satellite."""

    async def _resolve_announcement_media_id(
        self,
        message: str,
        media_id: str | None,
        preannounce_media_id: str | None = None,
    ) -> AssistSatelliteAnnouncement:
        # Alice synthesizes text herself, so an HA TTS engine is not needed.
        if media_id:
            raise HomeAssistantError("Yandex Station supports only text announcements")
        if not message:
            raise HomeAssistantError("Announcement message is required")
        if preannounce_media_id not in (None, PREANNOUNCE_URL):
            raise HomeAssistantError("Custom preannounce audio is not supported")

        # The default preannounce sound is not supported either.
        return AssistSatelliteAnnouncement(
            message=message,
            media_id="",
            original_media_id="",
            tts_token=None,
            media_id_source="tts",
        )

    async def async_announce(self, announcement: AssistSatelliteAnnouncement) -> None:
        entity_id = er.async_get(self.hass).async_get_entity_id(
            "media_player", DOMAIN, self.station_id
        )
        state = self.hass.states.get(entity_id) if entity_id else None
        if state is None or state.state == STATE_UNAVAILABLE:
            raise HomeAssistantError("Yandex Station media player is unavailable")

        await self.hass.services.async_call(
            "media_player",
            "play_media",
            {
                "entity_id": entity_id,
                "media_content_type": "text",
                "media_content_id": announcement.message,
            },
            blocking=True,
            context=self._context,
        )
