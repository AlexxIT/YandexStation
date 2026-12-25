import json
from unittest import IsolatedAsyncioTestCase
from unittest.mock import AsyncMock, Mock

from aiohttp import WSMsgType

from custom_components.yandex_station.core.yandex_quasar import YandexQuasar, encode


def home(name, uid):
    speaker = {
        "id": uid,
        "quasar_info": {"platform": "yandexstation"},
        "capabilities": [{}],
    }
    return {"name": name, "all": [speaker]}


class TestHousehold(IsolatedAsyncioTestCase):
    def client(self, name=None):
        session = AsyncMock()
        session.get.return_value.json.return_value = {
            "status": "ok",
            "households": [home("A", "a"), home("B", "b")],
        }
        client = YandexQuasar(session, name)
        client.scenarios = []
        client.load_scenarios = AsyncMock()
        client.add_scenario = AsyncMock(return_value="scenario")
        return client

    async def test_default_loads_both(self):
        client = self.client()
        await client.init()
        self.assertEqual([s["id"] for s in client.speakers], ["a", "b"])

    async def test_only_selected_home(self):
        client = self.client("B")
        await client.init()
        self.assertEqual([s["id"] for s in client.speakers], ["b"])
        client.add_scenario.assert_awaited_once_with("b", encode("b"))
        client.dispatch_update = Mock()
        await client.devices_passive_update()
        self.assertEqual(client.dispatch_update.call_count, 1)
        self.assertEqual(client.dispatch_update.call_args.args[0], "b")

    async def test_missing_or_ambiguous(self):
        for name in ("missing", "A"):
            client = self.client(name)
            data = client.session.get.return_value.json.return_value
            data["households"].append(home("A", "c"))
            with self.assertRaises(ValueError):
                await client.init()
            client.add_scenario.assert_not_awaited()

    async def test_connect_and_push_updates(self):
        client = self.client("B")
        await client.init()
        client.dispatch_update = Mock()
        data = client.session.get.return_value.json.return_value
        data["updates_url"] = "wss://example.invalid/"
        event = Mock(type=WSMsgType.TEXT)
        event.json.return_value = {
            "operation": "update_states",
            "message": json.dumps({"updated_devices": [{"id": "a"}, {"id": "b"}]}),
        }
        client.session.ws_connect.return_value.__aiter__.return_value = [event]
        await client.connect()
        ids = [call.args[0] for call in client.dispatch_update.call_args_list]
        self.assertEqual(ids, ["b", "b"])
