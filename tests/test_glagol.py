"""Family Glagol token cache, independent of local WebSockets."""

import asyncio
import json
from types import SimpleNamespace
from unittest import IsolatedAsyncioTestCase
from unittest.mock import AsyncMock, MagicMock, Mock, patch

from aiohttp import WSMsgType

from custom_components.yandex_station.api import glagol
from custom_components.yandex_station.api.session import YandexSession


def response(*devices):
    return json.dumps(
        {
            "status": "ok",
            "devices": [
                {
                    "id": device_id,
                    "token": token,
                    "another_family_member_device": family,
                }
                for device_id, token, family in devices
            ],
        }
    )


class TestGlagolTokens(IsolatedAsyncioTestCase):
    def setUp(self):
        self.now = 100
        glagol.get_token_cache.cache_clear()
        self.addCleanup(glagol.get_token_cache.cache_clear)
        clock = patch.object(
            glagol, "time", SimpleNamespace(monotonic=lambda: self.now, time=lambda: 1)
        )
        clock.start()
        self.addCleanup(clock.stop)

    def session(self, oauth="account"):
        session = YandexSession(Mock(), iot_token=oauth)
        session.request = AsyncMock()
        return session

    def station(self, session, device_id):
        return glagol.YandexGlagol(session, device_id, Mock())

    async def test_batch_and_reload(self):
        session = self.session()

        async def fetch(*args, **kwargs):
            await asyncio.sleep(0)
            return response(("own", "one", False), ("family", "two", True))

        session.request.side_effect = fetch
        own = self.station(session, "own")
        family = self.station(session, "family")
        self.assertEqual(
            await asyncio.gather(own.device_token(), family.device_token()),
            ["one", "two"],
        )
        session.request.assert_awaited_once_with(
            "GET",
            "https://quasar.yandex.net/glagol/family_device_list",
            auth="OAuth account",
            raw=True,
        )

        reloaded = self.session()
        station = self.station(reloaded, "family")
        self.now += glagol.TOKEN_TTL - 1
        self.assertEqual(await station.device_token(), "two")
        reloaded.request.assert_not_awaited()

        self.now += 1
        reloaded.request.return_value = response(
            ("own", "new-one", False), ("family", "new-two", True)
        )
        self.assertEqual(await station.device_token(), "new-two")
        self.assertEqual(await self.station(reloaded, "own").device_token(), "new-one")
        reloaded.request.assert_awaited_once()

    async def test_invalidate_and_isolate_accounts(self):
        session = self.session()
        session.request.side_effect = [
            response(("device", "old", False)),
            response(("device", "new", False)),
        ]
        station = self.station(session, "device")
        station.ws = SimpleNamespace(closed=False, send_json=AsyncMock())
        await station._write({"command": "ping"})
        self.assertEqual(
            station.ws.send_json.await_args.args[0]["conversationToken"], "old"
        )

        other = self.session("other")
        other.request.return_value = response(("device", "other-token", True))
        self.assertEqual(
            await self.station(other, "device").device_token(), "other-token"
        )
        other.request.assert_awaited_once()

        station.token_cache.updated = float("-inf")
        await station._write({"command": "ping"})
        self.assertEqual(
            station.ws.send_json.await_args.args[0]["conversationToken"], "new"
        )
        self.assertEqual(await station.device_token(), "new")
        self.assertEqual(session.request.await_count, 2)
        self.assertEqual(
            await self.station(other, "device").device_token(), "other-token"
        )
        other.request.assert_awaited_once()

    async def test_close_4000_refreshes_batch(self):
        session = self.session()
        session.request.side_effect = [
            response(("device", "old", False), ("family", "old-family", True)),
            response(("device", "new", False), ("family", "new-family", True)),
        ]
        station = self.station(session, "device")
        ws = SimpleNamespace(
            closed=False,
            send_json=AsyncMock(),
            receive=AsyncMock(
                return_value=SimpleNamespace(type=WSMsgType.CLOSE, data=4000, extra="")
            ),
        )
        connection = MagicMock()
        connection.__aenter__.return_value = ws
        session.session.ws_connect.return_value = connection
        with patch.object(glagol.asyncio, "sleep", side_effect=asyncio.CancelledError):
            with self.assertRaises(asyncio.CancelledError):
                await station.run("127.0.0.1", 1)

        self.assertEqual(
            await self.station(session, "family").device_token(), "new-family"
        )
        self.assertEqual(await station.device_token(), "new")
        self.assertEqual(session.request.await_count, 2)

    async def test_missing_station_is_retried_without_repeated_requests(self):
        session = self.session()
        session.request.side_effect = [
            response(("own", "one", False)),
            response(("own", "one", False), ("new", "two", True)),
        ]
        station = self.station(session, "new")
        for _ in range(2):
            with self.assertRaises(RuntimeError):
                await station.device_token()
        session.request.assert_awaited_once()
        self.now += glagol.RETRY_TTL
        self.assertEqual(await station.device_token(), "two")
        self.assertEqual(session.request.await_count, 2)

    async def test_rejected_response_does_not_cache(self):
        session = self.session()
        session.request.side_effect = [
            json.dumps({"status": "error"}),
            response(("device", "token", False)),
        ]
        station = self.station(session, "device")
        with self.assertRaises(RuntimeError):
            await station.device_token()
        self.assertEqual(await station.device_token(), "token")
        self.assertEqual(session.request.await_count, 2)
