"""Station equalizer configuration and entity tests."""

from copy import deepcopy
from unittest import IsolatedAsyncioTestCase
from unittest.mock import Mock, call

from homeassistant.exceptions import HomeAssistantError

from tests.common import create_entities, device

# Excerpt of a station configuration response. Presets and hardware bands come
# from the top-level equalizer description, not from quasar_config.
CONFIG = {
    "equalizer": {
        "bands": [
            {"gain_amplitude": 12, "freq": 60, "width": 90},
            {"gain_amplitude": 12, "freq": 230, "width": 340},
            {"gain_amplitude": 12, "freq": 910, "width": 1340},
            {"gain_amplitude": 12, "freq": 3600, "width": 5200},
            {"gain_amplitude": 12, "freq": 14000, "width": 13000},
        ],
        "presets": {
            "tv": {"bands_gain": [-2, 0.6000000238, 2, 1.899999976, 1], "name": "ТВ"},
            "house ": {"bands_gain": [2, 0, -2, 0.400000006, 4], "name": "Хаус"},
        },
    },
    "quasar_config": {"locale": "ru-RU"},
    "quasar_config_version": "0",
}

STATION = device(
    "smart_speaker.yandex.station",
    quasar_info={"device_id": "station", "platform": "orion"},
)


class TestEqualizer(IsolatedAsyncioTestCase):
    async def asyncSetUp(self):
        self.result = deepcopy(CONFIG)
        entities = await create_entities(STATION, True, self.result)
        self.entity = entities["select"][0]
        self.entity.async_write_ha_state = Mock()
        self.request = self.entity.settings.request
        self.request.side_effect = self.handle_request
        self.version = 0
        self.request.assert_not_awaited()
        await self.entity.async_added_to_hass()

    async def handle_request(self, method, path, **kwargs):
        if method == "GET":
            return deepcopy(self.result)
        self.assertEqual(kwargs["json"]["version"], str(self.version))
        self.result["quasar_config"] = deepcopy(kwargs["json"]["config"])
        self.version += 1
        self.result["quasar_config_version"] = str(self.version)
        return {}

    async def test_presets(self):
        entity = self.entity
        self.assertFalse(entity.entity_registry_enabled_default)
        self.assertEqual(entity.unique_id, "station_equalizer")
        self.assertEqual(entity.options, ["off", "custom", "ТВ", "Хаус"])
        self.assertEqual(entity.current_option, "off")
        self.assertTrue(entity.should_poll)
        self.request.assert_awaited_once_with(
            "GET", "v2/user/devices/device/configuration"
        )

        await entity.async_select_option("Хаус")
        self.assertEqual(entity.current_option, "Хаус")
        config = self.result["quasar_config"]
        eq = config["equalizer"]
        self.assertTrue(eq["enabled"])
        self.assertEqual(eq["active_preset_id"], "house ")
        self.assertEqual(
            [band["gain"] for band in eq["bands"]], [2, 0, -2, 0.400000006, 4]
        )
        self.assertEqual(
            [band["freq"] for band in eq["bands"]], [60, 230, 910, 3600, 14000]
        )
        self.assertEqual(config["locale"], "ru-RU")
        self.assertEqual(
            self.request.await_args_list[1:],
            [
                call("GET", "v2/user/devices/device/configuration"),
                call(
                    "POST",
                    "v3/user/devices/device/configuration/quasar",
                    json={"config": config, "version": "0"},
                ),
            ],
        )

        eq["custom_preset_bands"] = [1, 2, 3, 4, 5]
        await entity.async_select_option("custom")
        self.assertEqual(entity.current_option, "custom")
        eq = self.result["quasar_config"]["equalizer"]
        self.assertEqual([band["gain"] for band in eq["bands"]], [1, 2, 3, 4, 5])

        await entity.async_select_option("off")
        eq = self.result["quasar_config"]["equalizer"]
        self.assertFalse(eq["enabled"])
        self.assertEqual(eq["active_preset_id"], "custom")
        self.assertEqual(eq["custom_preset_bands"], [1, 2, 3, 4, 5])
        await entity.async_update()
        self.assertEqual(entity.current_option, "off")

        eq.update(enabled=True, active_preset_id="tv")
        await entity.async_update()
        self.assertEqual(entity.current_option, "ТВ")
        self.assertEqual(entity.async_write_ha_state.call_count, 3)

    async def test_discovery(self):
        entities = await create_entities(STATION, False, CONFIG)
        self.assertNotIn("select", entities)

        entities = await create_entities(STATION, True, {})
        entity = entities["select"][0]
        entity.settings.request.assert_not_awaited()
        await entity.async_added_to_hass()
        self.assertFalse(entity.available)
        self.assertEqual(entity.options, [])
        self.assertIsNone(entity.current_option)

    async def test_support_detection(self):
        for platform, capabilities, supported in (
            ("yandexmini", [], True),
            ("yandexmini_2", [], True),
            ("yandexmicro", [], True),
            ("blackthorn", [], True),
            ("future_station", [{"type": "devices.capabilities.equalizer"}], False),
            ("future_station", [], False),
            ("yandexmodule", [], False),
        ):
            with self.subTest(platform=platform, capabilities=capabilities):
                data = device(
                    "smart_speaker",
                    capabilities,
                    quasar_info={"device_id": "station", "platform": platform},
                )
                entities = await create_entities(data, True, CONFIG)
                self.assertEqual("select" in entities, supported)
                if supported:
                    entity = entities["select"][0]
                    self.assertFalse(entity.entity_registry_enabled_default)
                    entity.settings.request.assert_not_awaited()

    async def test_api_failure(self):
        self.request.side_effect = RuntimeError("API error")
        await self.entity.async_update()
        self.assertFalse(self.entity.available)
        with self.assertRaises(HomeAssistantError):
            await self.entity.async_select_option("ТВ")
        self.assertEqual(self.entity.current_option, "off")
        self.entity.async_write_ha_state.assert_not_called()
