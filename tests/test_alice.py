"""Cloud Alice protocol tests without network access."""

import asyncio
import unittest
from types import SimpleNamespace
from unittest.mock import AsyncMock, Mock

from aiohttp import WSMsgType, WSServerHandshakeError

from custom_components.yandex_station.api.quasar import YandexQuasar
from custom_components.yandex_station.api.quasar.alice import APP_KEY
from custom_components.yandex_station.api.session import YandexSession


class FakeWebSocket:
    def __init__(self, fail=False):
        self.sent = []
        self.pending = []
        self.closed = False
        self.fail = fail

    async def close(self):
        self.closed = True

    async def send_json(self, message):
        event = message["event"]
        self.sent.append(event)
        header = event["header"]

        if header["name"] == "SynchronizeState":
            self.pending.extend([
                self.message("Ping", {}, messageId="ping"),
                self.message("SynchronizeStateResponse", {}),
            ])
        elif header["name"] == "TextInput":
            if self.fail:
                self.pending.append(SimpleNamespace(type=WSMsgType.CLOSED))
            else:
                self.pending.extend([
                    self.message("VinsResponse", {}, refMessageId="unrelated"),
                    self.message(
                        "VinsResponse",
                        {
                            "header": {"dialog_id": "alice-dialog"},
                            "response": {"card": {"text": "Ответ"}},
                        },
                        refMessageId=header["messageId"],
                    ),
                ])

    async def receive(self):
        await asyncio.sleep(0)
        return self.pending.pop(0)

    @staticmethod
    def message(name, payload, **header):
        data = {"directive": {"header": {"name": name, **header}, "payload": payload}}
        return SimpleNamespace(type=WSMsgType.TEXT, json=lambda: data)


class AliceTests(unittest.IsolatedAsyncioTestCase):
    def make_client(self, *connections):
        session = SimpleNamespace(
            cookie_jar=Mock(),
            ws_connect=AsyncMock(side_effect=connections),
        )
        self.quasar = YandexQuasar(YandexSession(session, x_token="test"))
        self.quasar.csrf_token = "csrf"
        self.quasar.authorize = AsyncMock()
        return self.quasar.alice

    async def test_dialog_and_cookie_session(self):
        first, second = FakeWebSocket(), FakeWebSocket()
        alice = self.make_client(first, second)
        alice.timezone = "Europe/Amsterdam"
        self.assertEqual(await alice.ask("Привет"), ("Ответ", "alice-dialog"))
        self.assertEqual(
            await alice.ask("Продолжим", "alice-dialog"),
            ("Ответ", "alice-dialog"),
        )

        self.assertEqual(first.sent[0]["payload"]["auth_token"], APP_KEY)
        self.assertEqual(first.sent[1]["header"]["name"], "Pong")
        self.assertEqual(first.sent[2]["payload"]["header"]["dialog_id"], "")
        self.assertEqual(
            second.sent[2]["payload"]["header"]["dialog_id"], "alice-dialog"
        )
        self.assertEqual(
            first.sent[0]["payload"]["uuid"], second.sent[0]["payload"]["uuid"]
        )
        self.assertEqual(
            first.sent[2]["payload"]["application"]["timezone"], "Europe/Amsterdam"
        )
        self.assertEqual(
            second.sent[2]["payload"]["application"]["timezone"], "Europe/Amsterdam"
        )
        self.assertTrue(first.closed and second.closed)
        self.assertNotIn(
            "headers", self.quasar.session.ws_connect.await_args.kwargs
        )
        self.quasar.authorize.assert_not_awaited()

    async def test_minimal_payload(self):
        ws = FakeWebSocket()
        alice = self.make_client(ws)
        await alice.ask("Привет")

        sync = ws.sent[0]["payload"]
        self.assertNotIn("supported_features", sync)
        self.assertEqual(sync["request"], {"experiments": []})

        event = ws.sent[2]
        payload = event["payload"]
        self.assertEqual(payload["header"]["request_id"], event["header"]["messageId"])
        self.assertNotIn("app_version", payload["application"])
        self.assertEqual(
            payload["request"],
            {
                "event": {"type": "text_input", "text": "Привет"},
                "voice_session": False,
            },
        )
        self.assertNotIn("compress", self.quasar.session.ws_connect.await_args.kwargs)

    async def test_parallel_dialogs_have_independent_sequences(self):
        first, second = FakeWebSocket(), FakeWebSocket()
        alice = self.make_client(first, second)
        alice.timezone = "Asia/Tokyo"
        await asyncio.gather(
            alice.ask("Один", "first-dialog"),
            alice.ask("Два", "second-dialog"),
        )

        for ws, dialog_id in (
            (first, "first-dialog"),
            (second, "second-dialog"),
        ):
            self.assertEqual(ws.sent[0]["header"]["seqNumber"], 1)
            self.assertEqual(ws.sent[2]["header"]["seqNumber"], 2)
            self.assertEqual(ws.sent[2]["payload"]["header"]["dialog_id"], dialog_id)
            self.assertEqual(ws.sent[2]["payload"]["application"]["timezone"], "Asia/Tokyo")
            self.assertTrue(ws.closed)

    async def test_timezone_is_per_account(self):
        first, second = FakeWebSocket(), FakeWebSocket()
        configured = self.make_client(first)
        configured.timezone = "Asia/Tokyo"
        default = self.make_client(second)

        await asyncio.gather(configured.ask("Один"), default.ask("Два"))

        self.assertEqual(first.sent[2]["payload"]["application"]["timezone"], "Asia/Tokyo")
        self.assertEqual(second.sent[2]["payload"]["application"]["timezone"], "UTC")

    async def test_expired_cookies_refresh_before_command(self):
        rejected = WSServerHandshakeError(None, (), status=401)
        ws = FakeWebSocket()
        alice = self.make_client(rejected, ws)
        self.assertEqual(await alice.ask("Привет"), ("Ответ", "alice-dialog"))
        self.quasar.authorize.assert_awaited_once()
        self.quasar.session.cookie_jar.clear.assert_called_once()
        self.assertEqual(self.quasar.session.ws_connect.await_count, 2)

    async def test_failed_command_is_not_replayed(self):
        ws = FakeWebSocket(fail=True)
        alice = self.make_client(ws)
        with self.assertRaises(ConnectionError):
            await alice.ask("Команда")
        self.assertTrue(ws.closed)
        self.quasar.session.ws_connect.assert_awaited_once()
