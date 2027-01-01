"""Announcement behavior on Yandex Stations."""

from types import SimpleNamespace
from unittest import IsolatedAsyncioTestCase
from unittest.mock import AsyncMock, Mock, patch

from homeassistant.components.assist_satellite import AssistSatelliteEntityFeature
from homeassistant.components.assist_satellite.entity import AssistSatelliteState
from homeassistant.components.assist_satellite.errors import SatelliteBusyError
from homeassistant.const import STATE_UNAVAILABLE, STATE_UNKNOWN
from homeassistant.core import Context
from homeassistant.exceptions import HomeAssistantError

from tests.common import capability, create_entities, device


class TestAssistSatellite(IsolatedAsyncioTestCase):
    async def create_satellite(self, quasar=True, cloud_tts=True):
        entities = await create_entities(
            device(
                "smart_speaker.yandex.station.mini",
                [capability("quasar.server_action", "phrase_action", None)]
                if cloud_tts
                else [],
                quasar_info={"device_id": "station", "platform": "yandexmini"},
            ),
            quasar,
        )
        satellite = entities["assist_satellite"][0]
        self.assertEqual(satellite.device_info, entities["media_player"][0].device_info)
        self.assertEqual(satellite.unique_id, "station_assist_satellite")
        self.assertEqual(
            satellite.supported_features, AssistSatelliteEntityFeature.ANNOUNCE
        )
        satellite.hass = SimpleNamespace(
            services=SimpleNamespace(async_call=AsyncMock()),
            states=Mock(),
        )
        satellite.hass.states.get.return_value = SimpleNamespace(state="idle")
        satellite.async_write_ha_state = Mock()
        registry = Mock()
        registry.async_get_entity_id.return_value = "media_player.kitchen"
        return satellite, registry

    async def test_announces_via_media_player_service(self):
        for quasar in (True, False):
            with self.subTest(quasar=quasar):
                satellite, registry = await self.create_satellite(quasar)
                self.assertTrue(satellite.available)
                satellite._set_state()
                self.assertEqual(
                    satellite._stringify_state(satellite.available), STATE_UNKNOWN
                )

                async def play_media(*args, satellite=satellite, **kwargs):
                    self.assertIsNone(satellite.state)
                    with self.assertRaises(SatelliteBusyError):
                        await satellite.async_internal_announce(message="Again")

                satellite.hass.services.async_call.side_effect = play_media
                context = Context()
                satellite.async_set_context(context)
                with patch(
                    "custom_components.yandex_station.assist_satellite.er.async_get",
                    return_value=registry,
                ):
                    await satellite.async_internal_announce(message="Hello")
                registry.async_get_entity_id.assert_called_once_with(
                    "media_player", "yandex_station", "station"
                )
                satellite.hass.services.async_call.assert_awaited_once_with(
                    "media_player",
                    "play_media",
                    {
                        "entity_id": "media_player.kitchen",
                        "media_content_type": "text",
                        "media_content_id": "Hello",
                    },
                    blocking=True,
                    context=context,
                )
                self.assertIsNone(satellite.state)

    async def test_renamed_media_player(self):
        satellite, registry = await self.create_satellite()
        with patch(
            "custom_components.yandex_station.assist_satellite.er.async_get",
            return_value=registry,
        ):
            await satellite.async_internal_announce(message="Hello")
            registry.async_get_entity_id.return_value = "media_player.renamed"
            await satellite.async_internal_announce(message="Again")
        self.assertEqual(
            satellite.hass.services.async_call.await_args.args[2]["entity_id"],
            "media_player.renamed",
        )

    async def test_missing_or_unavailable_media_player(self):
        satellite, registry = await self.create_satellite()
        with patch(
            "custom_components.yandex_station.assist_satellite.er.async_get",
            return_value=registry,
        ):
            registry.async_get_entity_id.return_value = None
            with self.assertRaises(HomeAssistantError):
                await satellite.async_internal_announce(message="Hello")
            registry.async_get_entity_id.return_value = "media_player.kitchen"
            for state in (None, SimpleNamespace(state="unavailable")):
                satellite.hass.states.get.return_value = state
                with self.assertRaises(HomeAssistantError):
                    await satellite.async_internal_announce(message="Hello")
        satellite.hass.services.async_call.assert_not_awaited()

    async def test_rejects_audio_and_custom_chime(self):
        satellite, _ = await self.create_satellite()
        with self.assertRaises(HomeAssistantError):
            await satellite.async_internal_announce(
                media_id="https://example.com/a.mp3"
            )
        with self.assertRaises(HomeAssistantError):
            await satellite.async_internal_announce(
                message="Hello", preannounce_media_id="https://example.com/a.mp3"
            )
        satellite.hass.services.async_call.assert_not_awaited()

    async def test_local_availability(self):
        satellite, _ = await self.create_satellite(cloud_tts=False)
        satellite._set_state()
        self.assertFalse(satellite.available)
        self.assertEqual(
            satellite._stringify_state(satellite.available), STATE_UNAVAILABLE
        )
        satellite.coordinator.alice_states["device"] = "IDLE"
        satellite._set_state()
        self.assertTrue(satellite.available)
        self.assertEqual(satellite.state, AssistSatelliteState.IDLE)

    async def test_alice_states(self):
        satellite, _ = await self.create_satellite()
        for value, expected in (
            ("IDLE", AssistSatelliteState.IDLE),
            ("LISTENING", AssistSatelliteState.LISTENING),
            ("BUSY", AssistSatelliteState.PROCESSING),
            ("SPEAKING", AssistSatelliteState.RESPONDING),
            ("NONE", AssistSatelliteState.RESPONDING),
            ("UNKNOWN", None),
        ):
            with self.subTest(value=value):
                satellite.coordinator.alice_states["device"] = value
                satellite._set_state()
                self.assertEqual(satellite.state, expected)

        satellite.coordinator.alice_states.clear()
        satellite._set_state()
        self.assertIsNone(satellite.state)
        self.assertEqual(satellite._stringify_state(satellite.available), STATE_UNKNOWN)

    async def test_announcement_preserves_alice_state(self):
        satellite, registry = await self.create_satellite()

        satellite.coordinator.alice_states["device"] = "LISTENING"
        satellite._set_state()

        async def play_media(*args, **kwargs):
            self.assertEqual(satellite.state, AssistSatelliteState.LISTENING)
            satellite.coordinator.alice_states["device"] = "SPEAKING"
            satellite._set_state()

        satellite.hass.services.async_call.side_effect = play_media
        with patch(
            "custom_components.yandex_station.assist_satellite.er.async_get",
            return_value=registry,
        ):
            await satellite.async_internal_announce(message="Hello")
        self.assertEqual(satellite.state, AssistSatelliteState.RESPONDING)
        satellite.coordinator.alice_states["device"] = "IDLE"
        satellite._set_state()
        self.assertEqual(satellite.state, AssistSatelliteState.IDLE)

    async def test_module_has_state_without_announce(self):
        entities = await create_entities(
            device(
                "media_device.dongle.yandex.module",
                quasar_info={"device_id": "station", "platform": "yandexmodule"},
            ),
            True,
        )
        satellite = entities["assist_satellite"][0]
        self.assertEqual(satellite.supported_features, AssistSatelliteEntityFeature(0))
        self.assertNotIn("sensor", entities)
        self.assertFalse(satellite.available)
        satellite.coordinator.alice_states["device"] = "LISTENING"
        self.assertTrue(satellite.available)

    async def test_exclude_non_station_media_player(self):
        entities = await create_entities(
            device("media_device.tv", [capability("on_off", "on", True)]), True
        )
        self.assertNotIn("assist_satellite", entities)
