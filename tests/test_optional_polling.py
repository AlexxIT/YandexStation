"""Optional entities fetch data only after enablement."""

import asyncio
from types import SimpleNamespace
from unittest import IsolatedAsyncioTestCase
from unittest.mock import AsyncMock, Mock

from homeassistant.helpers.entity_component import DATA_INSTANCES, async_update_entity

from custom_components.yandex_station import calendar, select, todo
from custom_components.yandex_station.api.quasar import YandexQuasar
from custom_components.yandex_station.api.session import YandexSession


class TestOptionalPolling(IsolatedAsyncioTestCase):
    async def test_optional_polling(self):
        session = YandexSession(Mock(), x_token="test")
        cloud = YandexQuasar(session)
        cloud.alarm.get = AsyncMock(return_value=[])
        cloud.settings.request = AsyncMock(
            return_value={
                "equalizer": {"presets": {}, "bands": []},
                "quasar_config": {},
            }
        )
        cloud.alice.request = AsyncMock(
            return_value={"response": {"card": {"text": "Ваш список покупок пуст."}}}
        )
        coordinator = Mock(quasar=True, cloud=cloud)
        coordinator.get_room.return_value = None
        device = {
            "id": "device",
            "name": "Station",
            "type": "devices.types.smart_speaker",
            "quasar_info": {"device_id": "station", "platform": "yandexmini"},
            "capabilities": [{"type": "devices.capabilities.alarm"}],
        }
        account = SimpleNamespace(
            coordinator=coordinator,
            session=session,
            cloud=cloud,
            get_devices=lambda _: [device],
        )
        entry = SimpleNamespace(entry_id="account", runtime_data=account, options={})
        hass = SimpleNamespace(
            loop=asyncio.get_running_loop(),
            config=SimpleNamespace(time_zone="Europe/Moscow"),
            data={DATA_INSTANCES: {}},
        )

        for module, domain, request in (
            (calendar, "calendar", cloud.alarm.get),
            (select, "select", cloud.settings.request),
            (todo, "todo", cloud.alice.request),
        ):
            with self.subTest(domain=domain):
                entities = []

                def add_entities(new_entities, update_before_add=False):
                    self.assertFalse(update_before_add)
                    entities.extend(new_entities)

                await module.async_setup_entry(hass, entry, add_entities)
                self.assertEqual(len(entities), 1)
                entity = entities[0]
                self.assertFalse(entity.entity_registry_enabled_default)
                self.assertTrue(entity.should_poll)
                self.assertEqual(module.SCAN_INTERVAL.total_seconds(), 900)
                request.assert_not_awaited()

                entity.hass = hass
                entity.entity_id = f"{domain}.test"
                entity._async_write_ha_state = Mock()
                entity.registry_entry = SimpleNamespace(disabled=True)
                await entity.async_update()
                request.assert_not_awaited()

                # HA invokes async_added_to_hass only after registry enablement.
                entity.registry_entry.disabled = False
                await entity.async_added_to_hass()
                self.assertEqual(request.await_count, 1)
                self.assertTrue(entity.available)

                # Same helper used by homeassistant.update_entity. It must
                # refresh immediately, including repeated calls.
                hass.data[DATA_INSTANCES][domain] = Mock(
                    get_entity=Mock(return_value=entity)
                )
                await async_update_entity(hass, entity.entity_id)
                await async_update_entity(hass, entity.entity_id)
                self.assertEqual(request.await_count, 3)

                entity.registry_entry.disabled = True
                await entity.async_update()
                self.assertEqual(request.await_count, 3)
