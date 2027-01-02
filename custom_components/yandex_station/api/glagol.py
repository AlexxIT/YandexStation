"""Local Glagol transport and token exchange."""

import asyncio
import json
import logging
import time
import uuid
from collections.abc import Callable, Coroutine
from functools import cache
from typing import Any

from aiohttp import ClientError, ClientResponseError, WSMsgType

from .session import InvalidAuth, YandexSession

_LOGGER = logging.getLogger(__name__)

TOKEN_TTL = 23 * 60 * 60
RETRY_TTL = 60


class GlagolTokenCache:
    def __init__(self) -> None:
        self.tokens: dict[str, str] = {}
        self.updated = float("-inf")
        self.lock = asyncio.Lock()

    async def get(self, session: YandexSession, device_id: str) -> str:
        async with self.lock:
            age = time.monotonic() - self.updated
            if age >= TOKEN_TTL or (device_id not in self.tokens and age >= RETRY_TTL):
                raw = await session.request(
                    "GET",
                    "https://quasar.yandex.net/glagol/family_device_list",
                    auth=f"OAuth {session.iot_token}",
                    raw=True,
                )
                data = json.loads(raw)
                if data.get("status") != "ok":
                    raise RuntimeError("Glagol token request rejected")

                self.tokens = {
                    device["id"]: device["token"]
                    for device in data["devices"]
                    if device.get("token")
                }
                self.updated = time.monotonic()

            if token := self.tokens.get(device_id):
                return token

            raise RuntimeError("Station not found in Glagol family device list")


@cache
def get_token_cache(iot_token: str | None) -> GlagolTokenCache:
    """Preserve tokens across integration reloads, isolated by account OAuth token."""
    return GlagolTokenCache()


class YandexGlagol:
    def __init__(
        self,
        session: YandexSession,
        device_id: str,
        update: Callable[[dict[str, Any] | None], None],
    ) -> None:
        self.session = session
        self.device_id = device_id
        self.token_cache = get_token_cache(session.iot_token)
        self.update = update
        self.ws = None
        self.waiters = {}
        self.write_lock = asyncio.Lock()
        self.connection_lock = asyncio.Lock()
        self.address: tuple[str, int] | None = None
        self.task: asyncio.Task[None] | None = None
        self.create_task: (
            Callable[[Coroutine[Any, Any, None], str], asyncio.Task[None]] | None
        ) = None

    def start(
        self,
        create_task: Callable[[Coroutine[Any, Any, None], str], asyncio.Task[None]],
    ) -> None:
        self.create_task = create_task

        if self.address is not None and self.task is None:
            self._start_connection()

    def update_address(self, host: str, port: int) -> None:
        if self.address == (host, port):
            return

        self.address = (host, port)

        if self.create_task is not None:
            self._start_connection()

    def _start_connection(self) -> None:
        if self.address is None or self.create_task is None:
            return

        if self.task is not None:
            self.task.cancel()

        self.task = self.create_task(
            self._connect(*self.address), f"Glagol {self.device_id}"
        )

    async def _connect(self, host: str, port: int) -> None:
        # Wait until the previous connection has finished its cleanup.
        async with self.connection_lock:
            await self.run(host, port)

    async def stop(self) -> None:
        self.create_task = None

        if self.task is not None:
            self.task.cancel()
            await asyncio.gather(self.task, return_exceptions=True)
            self.task = None

        async with self.connection_lock:
            pass

    async def run(self, host: str, port: int) -> None:
        delay = 5
        while True:
            try:
                async with self.session.session.ws_connect(
                    f"wss://{host}:{port}", ssl=False, heartbeat=30
                ) as self.ws:
                    await self._write({"command": "ping"})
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
                                self.token_cache.updated = float("-inf")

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
            token = await self.token_cache.get(self.session, self.device_id)

            if self.ws is not ws or ws.closed:
                raise RuntimeError("Station disconnected")

            _LOGGER.debug("Glagol %s send: %s", self.device_id, payload)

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
