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

    def push_event(self, *ids):
        event = Mock(type=WSMsgType.TEXT)
        event.json.return_value = {
            "operation": "update_states",
            "message": json.dumps({"updated_devices": [{"id": uid} for uid in ids]}),
        }
        return event

    async def test_reconnect_refreshes_household_membership(self):
        client = self.client("B")
        await client.init()
        devices = client.devices
        data = client.session.get.return_value.json.return_value
        data["households"] = [home("A", "b"), home("B", "a")]
        data["updates_url"] = "wss://example.invalid/"
        client.session.ws_connect.return_value.__aiter__.return_value = [
            self.push_event("a", "b")
        ]
        client.dispatch_update = Mock()

        await client.connect()

        self.assertEqual(
            [c.args[0] for c in client.dispatch_update.call_args_list], ["a", "a"]
        )
        self.assertIs(client.devices, devices)
        self.assertEqual(client.speakers[0]["scenario_id"], "scenario")
        client.add_scenario.assert_awaited_once_with("b", encode("b"))

    async def test_passive_refresh_updates_active_websocket_filter(self):
        client = self.client("B")
        await client.init()
        data = client.session.get.return_value.json.return_value
        data["updates_url"] = "wss://example.invalid/"
        event = self.push_event("a", "b")
        client.dispatch_update = Mock()

        async def updates():
            yield event
            data["households"] = [home("A", "b"), home("B", "a")]
            await client.devices_passive_update()
            yield event
            data["households"] = [home("A", "a"), home("B", "b")]
            await client.devices_passive_update()
            yield event

        client.session.ws_connect.return_value.__aiter__.side_effect = updates
        await client.connect()

        self.assertEqual(
            [c.args[0] for c in client.dispatch_update.call_args_list],
            ["b", "b", "a", "a", "b", "b"],
        )
        client.add_scenario.assert_awaited_once_with("b", encode("b"))

    async def test_unfiltered_push_accepts_new_device(self):
        client = self.client()
        await client.init()
        data = client.session.get.return_value.json.return_value
        data["updates_url"] = "wss://example.invalid/"
        client.session.ws_connect.return_value.__aiter__.return_value = [
            self.push_event("a", "b", "c")
        ]
        client.dispatch_update = Mock()
        await client.connect()
        self.assertEqual(
            [c.args[0] for c in client.dispatch_update.call_args_list],
            ["a", "b", "a", "b", "c"],
        )

    async def test_invalid_household_refresh_stops_push_until_valid(self):
        client = self.client("B")
        await client.init()
        data = client.session.get.return_value.json.return_value
        data["updates_url"] = "wss://example.invalid/"
        event = self.push_event("a", "b")
        client.dispatch_update = Mock()

        async def updates():
            data["households"] = [home("A", "a")]
            await client.devices_passive_update()
            yield event
            data["households"] = [home("B", "b"), home("B", "a")]
            await client.devices_passive_update()
            yield event
            data["households"] = [home("A", "a"), home("B", "b")]
            await client.devices_passive_update()
            yield event

        client.session.ws_connect.return_value.__aiter__.side_effect = updates
        await client.connect()

        self.assertEqual(
            [c.args[0] for c in client.dispatch_update.call_args_list],
            ["b", "b", "b"],
        )

    async def test_failed_request_preserves_last_valid_filter(self):
        client = self.client("B")
        await client.init()
        data = client.session.get.return_value.json.return_value
        data["updates_url"] = "wss://example.invalid/"
        event = self.push_event("a", "b")
        client.dispatch_update = Mock()

        async def updates():
            client.session.get.side_effect = TimeoutError
            await client.devices_passive_update()
            client.session.get.side_effect = None
            yield event

        client.session.ws_connect.return_value.__aiter__.side_effect = updates
        await client.connect()

        self.assertEqual(
            [c.args[0] for c in client.dispatch_update.call_args_list], ["b", "b"]
        )

    async def test_voice_trigger_respects_refreshed_household(self):
        client = self.client("B")
        await client.init()
        data = client.session.get.return_value.json.return_value
        data["households"] = [home("A", "b"), home("B", "a")]
        await client.devices_passive_update()
        client.dispatch_update = Mock()

        history = Mock()
        history.headers = {"Date": "Sat, 26 Dec 2026 12:00:00 GMT"}
        history.json = AsyncMock(
            return_value={
                "scenarios": [
                    {
                        "id": "scenario",
                        "trigger_type": "scenario.trigger.voice",
                        "launch_time": "2026-12-26T12:00:00Z",
                    }
                ],
            }
        )
        launch = Mock()
        launch.json = AsyncMock(
            return_value={
                "launch": {
                    "name": "Voice",
                    "steps": [
                        {
                            "parameters": {
                                "items": [
                                    {
                                        "type": "step.action.item.device",
                                        "value": {"id": uid, "quasar_info": {}},
                                    }
                                    for uid in ("a", "b")
                                ],
                            },
                        }
                    ],
                },
            }
        )
        client.session.get.side_effect = [history, launch]

        await client.get_voice_trigger()

        self.assertEqual(
            [c.args[0] for c in client.dispatch_update.call_args_list], ["a"]
        )
