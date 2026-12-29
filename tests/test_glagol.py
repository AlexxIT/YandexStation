import asyncio
from types import SimpleNamespace
from unittest.mock import patch

from custom_components.yandex_station.api.glagol import YandexGlagol


def test_waiters():
    async def test():
        first = YandexGlagol(None, {"name": "First"})
        second = YandexGlagol(None, {"name": "Second"})
        first.waiters["request"] = asyncio.get_running_loop().create_future()

        assert second.waiters == {}

    asyncio.run(test())


def test_send_response():
    async def test():
        glagol = YandexGlagol(None, {"name": "Station"})

        async def send_json(message):
            glagol.waiters[message["id"]].set_result({"status": "ok"})

        glagol.ws = SimpleNamespace(send_json=send_json)
        assert await glagol.send({"command": "ping"}) == {"status": "ok"}
        assert glagol.waiters == {}

    asyncio.run(test())


def test_send_error():
    async def test():
        glagol = YandexGlagol(None, {"name": "Station"})

        async def send_json(message):
            raise ConnectionResetError

        glagol.ws = SimpleNamespace(send_json=send_json)
        assert "error" in await glagol.send({"command": "ping"})
        assert glagol.waiters == {}

    asyncio.run(test())


def test_send_cancel():
    async def test():
        glagol = YandexGlagol(None, {"name": "Station"})
        sent = asyncio.Event()

        async def send_json(message):
            sent.set()

        glagol.ws = SimpleNamespace(send_json=send_json)
        task = asyncio.create_task(glagol.send({"command": "ping"}))
        await sent.wait()
        task.cancel()
        try:
            await task
        except asyncio.CancelledError:
            pass
        else:
            assert False, "Cancellation was swallowed"

        assert glagol.waiters == {}

    asyncio.run(test())


def test_send_timeout():
    async def test():
        glagol = YandexGlagol(None, {"name": "Station"})

        async def send_json(message):
            pass

        glagol.ws = SimpleNamespace(send_json=send_json)

        wait_for = asyncio.wait_for

        async def short_wait_for(future, timeout):
            return await wait_for(future, 0)

        with patch("asyncio.wait_for", short_wait_for):
            assert "error" in await glagol.send({"command": "ping"})

        assert glagol.waiters == {}

    asyncio.run(test())


def test_handle_response():
    async def test():
        glagol = YandexGlagol(None, {"name": "Station"})
        future = asyncio.get_running_loop().create_future()
        glagol.waiters["request"] = future

        data = {
            "requestId": "request",
            "status": "ok",
            "vinsResponse": {
                "payload": {"response": {"card": {"text": "Test"}}}
            },
        }
        glagol._handle_response(data)
        assert future.result() == {"status": "ok", "text": "Test"}

        # Duplicate replies must not raise InvalidStateError.
        glagol._handle_response(data)

        glagol.waiters.clear()
        glagol._handle_response(data)

    asyncio.run(test())


def test_connection_restart():
    async def test():
        device = {"name": "Station", "host": "192.0.2.1", "port": 1961}
        glagol = YandexGlagol(None, device)
        glagol.update_handler = lambda data: None
        urls = []
        started = asyncio.Event()

        async def connect(fails):
            urls.append(glagol.url)
            started.set()
            await asyncio.Event().wait()

        glagol._connect = connect
        await glagol.start_or_restart()
        await started.wait()
        task = glagol.connect_task

        await glagol.start_or_restart()
        assert glagol.connect_task is task

        # A change in port alone must restart the connection.
        started.clear()
        device["port"] = 1962
        await glagol.start_or_restart()
        await started.wait()
        assert task.done()
        assert urls == ["wss://192.0.2.1:1961", "wss://192.0.2.1:1962"]

        task = glagol.connect_task
        await glagol.stop()
        assert glagol.connect_task is None
        assert glagol.url is None
        assert task.done()

    asyncio.run(test())


def test_stop_during_backoff():
    async def test():
        device = {"name": "Station", "host": "192.0.2.1", "port": 1961}
        glagol = YandexGlagol(None, device)
        disconnected = asyncio.Event()
        glagol.update_handler = lambda data: disconnected.set()

        async def connect(fails):
            return 2  # 30-second reconnect delay

        glagol._connect = connect
        await glagol.start_or_restart()
        await disconnected.wait()
        task = glagol.connect_task

        await glagol.stop()
        assert task.done()
        assert glagol.connect_task is None

    asyncio.run(test())


def test_stop_closes_connection():
    async def test():
        device = {
            "name": "Station",
            "host": "192.0.2.1",
            "port": 1961,
            "ping": True,
        }
        connected = asyncio.Event()

        class FakeWebSocket:
            closed = False

            def __aiter__(self):
                return self

            async def __anext__(self):
                connected.set()
                await asyncio.Event().wait()

            async def send_json(self, message):
                pass

            async def close(self):
                self.closed = True

        ws = FakeWebSocket()

        async def ws_connect(*args, **kwargs):
            return ws

        glagol = YandexGlagol(SimpleNamespace(ws_connect=ws_connect), device)
        glagol.device_token = "token"
        glagol.update_handler = lambda data: None
        await glagol.start_or_restart()
        await connected.wait()
        keep_task = glagol.keep_task

        await glagol.stop()
        assert ws.closed
        assert glagol.ws is None
        assert keep_task.done()
        assert glagol.keep_task is None

    asyncio.run(test())


def test_legacy_glagol_imports():
    from custom_components.yandex_station.api.discovery import YandexIOListener
    from custom_components.yandex_station.api.glagol import debug
    from custom_components.yandex_station.core import yandex_glagol

    assert yandex_glagol.YandexGlagol is YandexGlagol
    assert yandex_glagol.YandexIOListener is YandexIOListener
    assert yandex_glagol.debug is debug


def test_get_device_token():
    from unittest.mock import AsyncMock

    async def test():
        response = SimpleNamespace(
            text=AsyncMock(return_value='{"status":"ok","token":"token"}')
        )
        session = SimpleNamespace(get=AsyncMock(return_value=response))
        device = {
            "name": "Station",
            "quasar_info": {"device_id": "id", "platform": "yandexstation"},
        }
        glagol = YandexGlagol(session, device)
        assert await glagol.get_device_token() == "token"
        session.get.assert_awaited_once_with(
            "https://quasar.yandex.net/glagol/token",
            params={"device_id": "id", "platform": "yandexstation"},
        )

    asyncio.run(test())


def test_ping_message():
    from unittest.mock import AsyncMock
    from uuid import UUID

    async def test():
        glagol = YandexGlagol(None, {"name": "Station"})
        glagol.device_token = "token"
        glagol.ws = SimpleNamespace(send_json=AsyncMock())
        await glagol.ping("softwareVersion")

        message = glagol.ws.send_json.call_args.args[0]
        assert message["conversationToken"] == "token"
        assert message["payload"] == {"command": "softwareVersion"}
        assert isinstance(message["sentTime"], int)
        assert UUID(message["id"]).version == 4

    asyncio.run(test())


def test_handle_response_variants():
    async def test():
        glagol = YandexGlagol(None, {"name": "Station"})
        for response, expected in (
            ({"cards": [{"text": "first"}, {"text": "second"}]}, {"text": "first"}),
            ({"is_streaming": True}, {"is_streaming": True}),
            ({"output_speech": {"text": "speech"}}, {"text": "speech"}),
            ({}, {}),
        ):
            future = asyncio.get_running_loop().create_future()
            glagol.waiters["request"] = future
            glagol._handle_response(
                {
                    "requestId": "request",
                    "status": "ok",
                    "vinsResponse": {"response": response},
                }
            )
            assert future.result() == {"status": "ok", **expected}

    asyncio.run(test())
