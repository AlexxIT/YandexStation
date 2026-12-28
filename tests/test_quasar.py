import asyncio
from types import SimpleNamespace

from aiohttp import WSMsgType

from custom_components.yandex_station.core.yandex_quasar import Dispatcher, YandexQuasar


def test_dispatch_unsubscribe():
    dispatcher = Dispatcher()
    received = []

    def first(message):
        received.append("first")
        unsubscribe()

    def second(message):
        received.append("second")

    unsubscribe = dispatcher.subscribe_update("device", first)
    unsubscribe2 = dispatcher.subscribe_update("device", second)
    dispatcher.dispatch_update("device", {})
    assert received == ["first", "second"]

    unsubscribe()
    unsubscribe2()
    assert dispatcher.dispatcher == {}


def test_dispatch_callback_error():
    dispatcher = Dispatcher()
    received = []

    def broken(message):
        raise ValueError("Invalid state")

    dispatcher.subscribe_update("device", broken)
    dispatcher.subscribe_update("device", received.append)

    dispatcher.dispatch_update("device", {"state": "online"})
    assert received == [{"state": "online"}]


def test_quasar_stop():
    async def test():
        connected = asyncio.Event()
        voice_started = asyncio.Event()

        class FakeWebSocket:
            closed = False
            first = True

            def __aiter__(self):
                return self

            async def __anext__(self):
                if self.first:
                    self.first = False
                    return SimpleNamespace(
                        type=WSMsgType.TEXT,
                        json=lambda: {
                            "operation": "update_scenario_list",
                            "message": '{"source":"create_scenario_launch"}',
                        },
                    )
                connected.set()
                await asyncio.Event().wait()

            async def close(self):
                self.closed = True

        ws = FakeWebSocket()

        async def json():
            return {"status": "ok", "households": [], "updates_url": "wss://updates"}

        async def get(url):
            return SimpleNamespace(json=json)

        async def ws_connect(*args, **kwargs):
            return ws

        session = SimpleNamespace(closed=False, get=get, ws_connect=ws_connect)
        quasar = YandexQuasar(session)

        async def get_voice_trigger(retries):
            voice_started.set()
            await asyncio.Event().wait()

        quasar.get_voice_trigger = get_voice_trigger
        quasar.start()
        await connected.wait()
        await voice_started.wait()

        task = quasar.updates_task
        voice_task = next(iter(quasar.voice_tasks))
        quasar.start()
        assert quasar.updates_task is task

        await quasar.stop()
        assert ws.closed
        assert task.done()
        assert voice_task.done()
        assert quasar.updates_task is None
        assert not quasar.voice_tasks

    asyncio.run(test())
