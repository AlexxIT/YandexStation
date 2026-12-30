"""Local Glagol transport and token exchange."""

import asyncio
import json
import logging
import time
import uuid
from collections.abc import Callable
from typing import Any

from aiohttp import ClientError, ClientResponseError, WSMsgType

from .session import InvalidAuth, YandexSession

_LOGGER = logging.getLogger(__name__)

# A global variable to preserve tokens when the integration is restarted
TOKENS = {}
TOKEN_TTL = 23 * 60 * 60


class YandexGlagol:
    def __init__(
        self,
        session: YandexSession,
        device_id: str,
        platform: str,
        update: Callable[[dict[str, Any] | None], None],
    ) -> None:
        self.session = session
        self.device_id = device_id
        self.platform = platform
        self.update = update
        self.ws = None
        self.waiters = {}
        self.write_lock = asyncio.Lock()

    async def device_token(self) -> str:
        token = await self.session.get_iot_token()

        raw = await self.session.request(
            "GET",
            "https://quasar.yandex.net/glagol/token",
            params={"device_id": self.device_id, "platform": self.platform},
            auth=f"OAuth {token}",
            raw=True,
        )

        data = json.loads(raw)
        if data.get("status") == "ok" and data.get("token"):
            return data["token"]

        raise RuntimeError("Glagol token rejected")

    async def run(self, host: str, port: int) -> None:
        delay = 5
        while True:
            try:
                async with self.session.session.ws_connect(
                    f"wss://{host}:{port}", ssl=False, heartbeat=30
                ) as self.ws:
                    await self._write({"command": "softwareVersion"})
                    while True:
                        try:
                            msg = await self.ws.receive(timeout=10)
                        except asyncio.TimeoutError:
                            await self._write({"command": "ping"})
                            msg = await self.ws.receive(timeout=10)

                        if msg.type != WSMsgType.TEXT:
                            _LOGGER.debug(
                                "Glagol %s: %s, close code=%s, reason=%s",
                                self.device_id,
                                msg.type.name,
                                msg.data if msg.type == WSMsgType.CLOSE else None,
                                msg.extra if msg.type == WSMsgType.CLOSE else None,
                            )

                            if msg.type == WSMsgType.CLOSE and msg.data == 4000:
                                self.session.glagol_tokens.pop(self.device_id, None)

                            break

                        data = json.loads(msg.data)

                        future = self.waiters.get(data.get("requestId"))
                        if future and not future.done() and "status" in data:
                            future.set_result(data)

                        if state := data.get("state"):
                            delay = 5
                            self.update(state)

            except ClientResponseError as exc:
                _LOGGER.debug(
                    "Glagol %s disconnected: HTTP %s", self.device_id, exc.status
                )
            except (
                ClientError,
                InvalidAuth,
                OSError,
                TimeoutError,
            ) as exc:
                _LOGGER.debug(
                    "Glagol %s disconnected: %s", self.device_id, type(exc).__name__
                )
            except Exception:
                _LOGGER.debug(
                    "Unexpected Glagol error for %s", self.device_id, exc_info=True
                )
            finally:
                self.ws = None
                for future in self.waiters.values():
                    if not future.done():
                        future.set_result(None)
                self.update(None)

            await asyncio.sleep(delay)
            delay = min(delay * 2, 300)

    async def _write(
        self, payload: dict[str, Any], request_id: str | None = None
    ) -> None:
        ws = self.ws
        if ws is None or ws.closed:
            raise RuntimeError("Station disconnected")

        async with self.write_lock:
            token, expires = TOKENS.get(self.device_id, (None, 0))

            if token is None or time.monotonic() >= expires:
                token = await self.device_token()
                TOKENS[self.device_id] = (token, time.monotonic() + TOKEN_TTL)

            if self.ws is not ws or ws.closed:
                raise RuntimeError("Station disconnected")

            await ws.send_json(
                {
                    "conversationToken": token,
                    "id": request_id or str(uuid.uuid4()),
                    "payload": payload,
                    "sentTime": int(time.time() * 1000),
                }
            )

    async def send(self, payload: dict[str, Any]) -> dict[str, Any]:
        request_id = str(uuid.uuid4())
        future = asyncio.get_running_loop().create_future()
        self.waiters[request_id] = future
        try:
            await self._write(payload, request_id)
            result = await asyncio.wait_for(future, 5)
            if result is None:
                raise RuntimeError("Station disconnected")

            _LOGGER.debug(
                "Glagol command %s: status=%r",
                payload["command"],
                result.get("status"),
            )

            return result
        finally:
            self.waiters.pop(request_id, None)
