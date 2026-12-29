import asyncio
from types import SimpleNamespace
from unittest.mock import AsyncMock, MagicMock, patch

from aiohttp import WSMsgType

from custom_components.yandex_station.api.quasar import YandexQuasar
from custom_components.yandex_station.api.quasar.updates import Dispatcher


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


def test_device_actions_payload():
    async def test():
        device = {"id": "id", "item_type": "device"}
        response = {"status": "ok", "devices": [device]}
        post = AsyncMock(
            return_value=SimpleNamespace(json=AsyncMock(return_value=response))
        )
        quasar = YandexQuasar(SimpleNamespace(post=post))
        updated = []
        quasar.subscribe_update("id", updated.append)
        quasar.get_device = AsyncMock(return_value=device)
        url = "https://iot.quasar.yandex.ru/m/user/devices/id/actions"

        with patch("asyncio.sleep", new=AsyncMock()) as sleep:
            await quasar.device_action(device, "custom", 1, relative=True)
            sleep.assert_awaited_once_with(1)
        post.assert_awaited_with(
            url,
            json={"actions": [
                {
                    "type": "devices.capabilities.custom.button",
                    "state": {"instance": "custom", "value": 1, "relative": True},
                }
            ]},
        )
        assert updated == [device]

        assert await quasar.get_device_action(device, "on", True) == [device]
        post.assert_awaited_with(
            url,
            json={"actions": [
                {
                    "type": "devices.capabilities.on_off",
                    "state": {"instance": "on", "value": True},
                }
            ]},
        )
        assert updated == [device]

        await quasar.device_actions(device, volume=1, on=False)
        post.assert_awaited_with(url, json={"actions": [
            {"type": "devices.capabilities.range",
             "state": {"instance": "volume", "value": 1, "relative": True}},
            {"type": "devices.capabilities.on_off",
             "state": {"instance": "on", "value": False}}
        ]})
        assert updated == [device, device]

    asyncio.run(test())


def test_speaker_scenario_payloads():
    from custom_components.yandex_station.api.quasar.scenarios import (
        scenario_speaker_action,
        scenario_speaker_tts,
    )

    for scenario, capability in (
        (
            scenario_speaker_tts("name", "trigger", "id", "text"),
            {"type": "devices.capabilities.quasar",
             "state": {"instance": "tts", "value": {"text": "text"}}},
        ),
        (
            scenario_speaker_action("name", "trigger", "id", "command"),
            {"type": "devices.capabilities.quasar.server_action",
             "state": {"instance": "text_action", "value": "command"}},
        ),
    ):
        assert scenario == {
            "name": "name",
            "icon": "home",
            "triggers": [{"trigger": {"type": "scenario.trigger.voice", "value": "trigger"}}],
            "steps": [{
                "type": "scenarios.steps.actions.v2",
                "parameters": {"items": [{
                    "id": "id",
                    "type": "step.action.item.device",
                    "value": {
                        "id": "id",
                        "item_type": "device",
                        "capabilities": [capability],
                    },
                }]},
            }],
        }


def test_alarm_requests():
    async def test():
        response = AsyncMock()
        response.__aenter__.return_value = SimpleNamespace(ok=True)
        post = AsyncMock(return_value=response)
        quasar = YandexQuasar(SimpleNamespace(post=post))
        device = {"type": "speaker", "quasar_info": {"device_id": "id"}}
        alarm = {"alarm_id": "test"}

        for action in (quasar.create_alarm, quasar.change_alarm):
            assert await action(device, alarm)
            assert alarm == {"alarm_id": "test"}
            assert post.call_args.kwargs["json"] == {
                "alarm": {"alarm_id": "test", "device_id": "id"},
                "device_type": "speaker",
            }

        assert await quasar.cancel_alarms(device, "test")
        assert response.__aenter__.await_count == 3
        assert response.__aexit__.await_count == 3

    asyncio.run(test())


def test_cloud_scenario_requests():
    from custom_components.yandex_station.api.quasar.scenarios import (
        encode,
        scenario_speaker_action,
        scenario_speaker_tts,
    )

    async def test():
        response = SimpleNamespace(json=AsyncMock(return_value={"status": "ok"}))
        session = SimpleNamespace(
            put=AsyncMock(return_value=response), post=AsyncMock(return_value=response)
        )
        quasar = YandexQuasar(session)
        device = {"id": "abc", "name": "Station", "scenario_id": "sid"}

        await quasar.send({"id": "module"}, "skip")
        session.put.assert_not_awaited()
        session.post.assert_not_awaited()

        for is_tts, builder in (
            (False, scenario_speaker_action),
            (True, scenario_speaker_tts),
        ):
            session.put.reset_mock()
            session.post.reset_mock()
            await quasar.send(device, "text", is_tts)
            session.put.assert_awaited_once_with(
                "https://iot.quasar.yandex.ru/m/v4/user/scenarios/sid",
                json=builder("ХА abc", encode("abc"), "abc", "text"),
            )
            session.post.assert_awaited_once_with(
                "https://iot.quasar.yandex.ru/m/user/scenarios/sid/actions"
            )

    asyncio.run(test())


def test_account_config_requests():
    async def test():
        get = AsyncMock(
            return_value=SimpleNamespace(json=AsyncMock(return_value={
                "status": "ok", "config": {"jingle": True, "other": 1}
            }))
        )
        post = AsyncMock(
            return_value=SimpleNamespace(json=AsyncMock(return_value={"status": "ok"}))
        )
        quasar = YandexQuasar(SimpleNamespace(get=get, post=post))

        await quasar.set_account_config("ответить шепотом", "да")
        get.assert_not_awaited()
        post.assert_awaited_once_with(
            "https://iot.quasar.yandex.ru/m/user/settings", json={"tts_whisper": True}
        )

        post.reset_mock()
        await quasar.set_account_config("звук активации", "нет")
        get.assert_awaited_once_with("https://quasar.yandex.ru/get_account_config")
        post.assert_awaited_once_with(
            "https://quasar.yandex.ru/set_account_config",
            json={"jingle": False, "other": 1},
        )

    asyncio.run(test())

def test_get_alarms_releases_response():
    async def test():
        response = MagicMock(json=AsyncMock(return_value={"alarms": [{"alarm_id": "id"}]}))
        response.__aenter__.return_value = response
        session = SimpleNamespace(post=AsyncMock(return_value=response))
        quasar = YandexQuasar(session)

        alarms = await quasar.get_alarms({"quasar_info": {"device_id": "id"}})
        assert alarms == [{"alarm_id": "id"}]
        response.__aexit__.assert_awaited_once()

    asyncio.run(test())
