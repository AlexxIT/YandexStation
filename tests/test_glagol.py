import asyncio
from types import SimpleNamespace
from unittest.mock import patch

from custom_components.yandex_station.core.yandex_glagol import YandexGlagol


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
