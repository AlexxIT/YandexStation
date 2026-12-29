import asyncio
import json
from types import SimpleNamespace
from unittest.mock import AsyncMock, MagicMock, Mock, call

import pytest
from homeassistant.exceptions import HomeAssistantError

from custom_components.yandex_station.core import yandex_glagol

from . import FakeYandexStation


@pytest.mark.parametrize(
    "reply",
    [
        {"error": "TimeoutError()"},
        {"status": "FAILURE"},
        {"status": "UNSUPPORTED"},
        {"status": "UNKNOWN"},
        {"status": None},
        {"status": "SUCCESS", "error": "rejected"},
        {},
        None,
    ],
)
def test_local_volume_requires_confirmation(reply):
    async def run():
        entity = FakeYandexStation()
        entity.local_state = {"volume": 0.5}
        entity.glagol = SimpleNamespace(send=AsyncMock(return_value=reply))

        with pytest.raises(HomeAssistantError):
            await entity.async_set_volume_level(0.7)
        with pytest.raises(HomeAssistantError):
            await entity.async_volume_up()
        with pytest.raises(HomeAssistantError):
            await entity.async_volume_down()
        with pytest.raises(HomeAssistantError):
            await entity.async_mute_volume(True)

        assert entity.glagol.send.await_count == 4
        assert entity.volume_level == 0.5

    asyncio.run(run())


def test_local_volume_success_and_background_error():
    async def run():
        entity = FakeYandexStation()
        entity.local_state = {"volume": 0.5}
        send = AsyncMock(return_value={"status": "SUCCESS"})
        entity.glagol = SimpleNamespace(send=send)
        await entity.async_set_volume_level(0.7)
        send.assert_awaited_once_with({"command": "setVolume", "volume": 0.7})
        await entity.async_volume_up()
        await entity.async_volume_down()
        await entity.async_mute_volume(True)
        assert send.await_count == 4

        entity.debug = Mock()
        for reply in ({"error": "TimeoutError()"}, {"status": "FAILURE"}):
            send.return_value = reply
            await entity.async_mute_volume(True, raise_on_error=False)
            send.assert_awaited_with({"command": "setVolume", "volume": 0})
            entity.debug.assert_called_once()
            entity.debug.reset_mock()

    asyncio.run(run())


def test_glagol_times_out_during_websocket_write(monkeypatch):
    monkeypatch.setattr(yandex_glagol, "COMMAND_TIMEOUT", 0.01, raising=False)

    async def run():
        glagol = yandex_glagol.YandexGlagol(None, {"name": "Test speaker"})

        async def never_write(_):
            await asyncio.Event().wait()

        glagol.ws = SimpleNamespace(send_json=never_write)
        result = await asyncio.wait_for(glagol.send({"command": "setVolume"}), 1)
        assert "error" in result
        assert not glagol.waiters

    asyncio.run(run())


def test_glagol_write_error():
    async def run():
        glagol = yandex_glagol.YandexGlagol(None, {"name": "Test speaker"})
        send = AsyncMock(side_effect=ConnectionResetError("closed"))
        glagol.ws = SimpleNamespace(send_json=send)
        result = await glagol.send({"command": "setVolume"})
        assert "ConnectionResetError" in result["error"]
        send.assert_awaited_once()
        assert not glagol.waiters

    asyncio.run(run())


async def receive(glagol, *messages):
    """Feed frames through the real receive loop, then close without reconnecting."""
    ws = MagicMock()
    ws.__aiter__.return_value = [
        SimpleNamespace(data=json.dumps(message)) for message in messages
    ]
    glagol.session = SimpleNamespace(ws_connect=AsyncMock(return_value=ws))
    glagol.device_token = "test"
    glagol.ping = AsyncMock()
    glagol.update_handler = Mock()
    await glagol._connect(0)


def test_glagol_accepts_first_reply_before_write_returns():
    async def run():
        glagol = yandex_glagol.YandexGlagol(None, {"name": "Test speaker"})

        async def acknowledge(request):
            first = {"requestId": request["id"], "status": "SUCCESS"}
            duplicate = {**first, "status": "FAILURE"}
            await receive(
                glagol,
                {**first, "state": {"volume": 0.7}},
                {**duplicate, "state": {"volume": 0.6}},
            )

        glagol.ws = SimpleNamespace(send_json=acknowledge)
        result = await asyncio.wait_for(glagol.send({"command": "setVolume"}), 1)
        assert result == {"status": "SUCCESS"}
        first, second, closed = glagol.update_handler.call_args_list
        assert first.args[0]["state"]["volume"] == 0.7
        assert second.args[0]["state"]["volume"] == 0.6
        assert closed == call(None)
        assert not glagol.waiters

    asyncio.run(run())


def test_glagol_reply_timeout_and_late_reply(monkeypatch):
    async def run():
        glagol = yandex_glagol.YandexGlagol(None, {"name": "Test speaker"})
        write = AsyncMock()
        glagol.ws = SimpleNamespace(send_json=write)
        with monkeypatch.context() as patch:
            patch.setattr(yandex_glagol, "COMMAND_TIMEOUT", 0.01)
            result = await asyncio.wait_for(glagol.send({"command": "setVolume"}), 1)
        write.assert_awaited_once()
        assert "TimeoutError" in result["error"]
        assert not glagol.waiters
        old_id = write.await_args.args[0]["id"]

        next_call = asyncio.create_task(glagol.send({"command": "setVolume"}))
        await asyncio.sleep(0)
        new_id = write.await_args.args[0]["id"]
        assert old_id != new_id
        await receive(
            glagol,
            {"requestId": old_id, "status": "SUCCESS"},
            {"requestId": new_id, "status": "FAILURE"},
        )
        assert await asyncio.wait_for(next_call, 1) == {"status": "FAILURE"}
        assert not glagol.waiters

    asyncio.run(run())


@pytest.mark.parametrize(
    "reply",
    [
        {},
        {"status": "SUCCESS", "error": "rejected"},
        {
            "status": "FAILURE",
            "vinsResponse": {"response": {"card": {"status": "SUCCESS"}}},
        },
    ],
)
def test_local_volume_rejects_invalid_websocket_reply(reply):
    async def run():
        entity = FakeYandexStation()
        entity.local_state = {"volume": 0.5}
        entity.glagol = yandex_glagol.YandexGlagol(None, {"name": "Test speaker"})

        write = AsyncMock()
        entity.glagol.ws = SimpleNamespace(send_json=write)
        task = asyncio.create_task(entity.async_set_volume_level(0.7))
        await asyncio.sleep(0)
        request_id = write.await_args.args[0]["id"]
        await receive(entity.glagol, {"requestId": request_id, **reply})
        with pytest.raises(HomeAssistantError):
            await asyncio.wait_for(task, 1)
        entity.glagol.update_handler.assert_called_once_with(None)
        assert not entity.glagol.waiters

    asyncio.run(run())


def test_glagol_cancellation_removes_pending_reply():
    async def run():
        glagol = yandex_glagol.YandexGlagol(None, {"name": "Test speaker"})
        glagol.ws = SimpleNamespace(send_json=AsyncMock())
        task = asyncio.create_task(glagol.send({"command": "setVolume"}))
        await asyncio.sleep(0)
        assert len(glagol.waiters) == 1
        try:
            task.cancel()
            with pytest.raises(asyncio.CancelledError):
                await task
            assert not glagol.waiters
        finally:
            glagol.waiters.clear()

    asyncio.run(run())
