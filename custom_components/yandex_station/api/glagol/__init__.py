import asyncio
import logging
from asyncio import Future, Task
from typing import Callable, Dict, Optional

from aiohttp import ClientWebSocketResponse

from ..session import YandexSession
from . import connection, protocol
from .protocol import debug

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
        return protocol._handle_response(self, data)

    async def _keep_connection(self):
        return await connection._keep_connection(self)

    async def ping(self, command="ping"):
        return await protocol.ping(self, command)

    async def send(self, payload: dict) -> Optional[dict]:
        return await protocol.send(self, payload)

    async def reset_session(self):
        return await protocol.reset_session(self)

    prev_msg = None

    def debug_msg(self, data: dict):
        return protocol.debug_msg(self, data)
