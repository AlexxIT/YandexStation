import asyncio
import json
import logging
import time
import uuid
from asyncio import Future, Task
from typing import Callable, Dict, Optional

from aiohttp import ClientWebSocketResponse

from ..session import YandexSession
from . import connection

# Keep existing logger configuration.
_LOGGER = logging.getLogger("custom_components.yandex_station.core.yandex_glagol")


class YandexGlagol:
    """Класс для работы с колонкой по локальному протоколу."""

    device_token = None
    url: Optional[str] = None
    ws: Optional[ClientWebSocketResponse] = None

    next_ping_ts: float = 0
    keep_task: Task | None = None
    connect_task: Task | None = None
    update_handler: Callable = None

    def __init__(self, session: YandexSession, device: dict):
        self.session = session
        self.device = device
        self.loop = asyncio.get_event_loop()
        self.waiters: Dict[str, Future] = {}
        self._connection_lock = asyncio.Lock()

    def debug(self, text: str):
        _LOGGER.debug(f"{self.device['name']} | {text}")

    def is_device(self, device: str):
        return (
            self.device["quasar_info"]["device_id"] == device
            or self.device["name"] == device
        )

    @property
    def name(self):
        return self.device["name"]

    async def get_device_token(self):
        return await connection.get_device_token(self)

    async def start_or_restart(self):
        return await connection.start_or_restart(self)

    async def stop(self):
        return await connection.stop(self)

    async def _stop_connection(self):
        return await connection._stop_connection(self)

    async def _run_forever(self):
        return await connection._run_forever(self)

    async def _connect(self, fails: int) -> int | None:
        return await connection._connect(self, fails)

    def _handle_response(self, data: dict):
        request_id = data.get("requestId")
        future = self.waiters.get(request_id)
        if future is None or future.done():
            return

        result = {"status": data["status"]}

        if vinsResponse := data.get("vinsResponse"):
            try:
                # payload only in yandex module
                if payload := vinsResponse.get("payload"):
                    response = payload["response"]
                else:
                    response = vinsResponse["response"]

                if card := response.get("card"):
                    result.update(card)
                elif cards := response.get("cards"):
                    result.update(cards[0])
                elif is_streaming := response.get("is_streaming"):
                    result["is_streaming"] = is_streaming
                elif output_speech := response.get("output_speech"):
                    result.update(output_speech)

            except Exception as e:
                _LOGGER.debug(f"Response error: {e}")

        future.set_result(result)

    async def _keep_connection(self):
        return await connection._keep_connection(self)

    async def ping(self, command="ping"):
        # _LOGGER.debug("ping")
        try:
            await self.ws.send_json(
                {
                    "conversationToken": self.device_token,
                    "id": str(uuid.uuid4()),
                    "payload": {"command": command},
                    "sentTime": int(round(time.time() * 1000)),
                }
            )
        except Exception:
            pass

    async def send(self, payload: dict) -> Optional[dict]:
        _LOGGER.debug(f"{self.name} => local | {payload}")

        request_id = str(uuid.uuid4())
        future = self.loop.create_future()
        self.waiters[request_id] = future

        try:
            await self.ws.send_json(
                {
                    "conversationToken": self.device_token,
                    "id": request_id,
                    "payload": payload,
                    "sentTime": int(round(time.time() * 1000)),
                }
            )

            # limit future wait time
            result = await asyncio.wait_for(future, 5)

            self.next_ping_ts = time.time() + 0.5

            return result

        except asyncio.TimeoutError as e:
            return {"error": repr(e)}

        except Exception as e:
            _LOGGER.error(f"{self.name} => local | {repr(e)}")
            return {"error": repr(e)}

        finally:
            self.waiters.pop(request_id, None)
            if not future.done():
                future.cancel()

    async def reset_session(self):
        payload = {
            "command": "serverAction",
            "serverActionEventPayload": {
                "type": "server_action",
                "name": "on_reset_session",
            },
        }
        await self.send(payload)

    prev_msg = None

    def debug_msg(self, data: dict):
        data.pop("id")
        data.pop("sentTime")
        data["state"].pop("timeSinceLastVoiceActivity")
        if player := data["state"].get("playerState"):
            player.pop("progress")

        if data == self.prev_msg:
            return

        for k in sorted(data.keys()):
            if self.prev_msg and k in self.prev_msg and data[k] == self.prev_msg[k]:
                continue
            self.debug(f"{k}: {data[k]}")

        if vins := data.get("vinsResponse"):
            with open(f"{time.time()}.json", "w") as f:
                json.dump(vins, f, ensure_ascii=False, indent=2)

        self.prev_msg = data


def debug(data: bytes):
    data: dict = json.loads(data)
    if experiments := data.get("experiments"):
        data["experiments"] = len(experiments)
    if extra := data.get("extra"):
        data["extra"] = {k: len(v) for k, v in extra.items()}
    if features := data.get("supported_features"):
        data["supported_features"] = len(features)
    _LOGGER.debug(json.dumps(data, ensure_ascii=False))
