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
