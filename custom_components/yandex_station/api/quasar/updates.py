"""WebSocket updates from the Quasar cloud."""

import asyncio
import json
import logging
from typing import Any

from aiohttp import ClientError, ClientSession, WSMsgType

from ..session import InvalidAuth

_LOGGER = logging.getLogger(__name__)


class QuasarUpdates:
    def __init__(self, session: ClientSession) -> None:
        self.session = session
        self.url = None
        self.ws = None
        self.task = None

    @property
    def connected(self) -> bool:
        return self.ws is not None and not self.ws.closed

    def start(self, coordinator: Any) -> None:
        if self.task is None:
            self.task = coordinator.hass.async_create_background_task(
                self.run(coordinator), "Yandex Quasar updates"
            )

    async def stop(self) -> None:
        if self.task is not None:
            self.task.cancel()
            await asyncio.gather(self.task, return_exceptions=True)
            self.task = None

    async def run(self, coordinator: Any) -> None:
        while True:
            try:
                await self._listen(coordinator)
            except (
                ClientError,
                InvalidAuth,
                TimeoutError,
                RuntimeError,
                ValueError,
                KeyError,
            ) as exc:
                _LOGGER.debug("Quasar updates disconnected: %s", type(exc).__name__)

            await asyncio.sleep(30)
            await coordinator.async_refresh()

    async def _listen(self, coordinator: Any) -> None:
        if not self.url:
            raise RuntimeError("Quasar updates URL missing")

        try:
            async with self.session.ws_connect(self.url, heartbeat=60) as ws:
                self.ws = ws

                async for msg in ws:
                    if msg.type != WSMsgType.TEXT:
                        if msg.type == WSMsgType.ERROR:
                            raise RuntimeError("Quasar update connection failed")
                        continue

                    try:
                        data = msg.json()

                        if not isinstance(data, dict):
                            continue

                        if data.get("operation") != "update_states":
                            continue

                        message = data["message"]
                        if isinstance(message, str):
                            message = json.loads(message)

                        devices = [
                            device
                            for device in message["updated_devices"]
                            if isinstance(device, dict) and device.get("id")
                        ]
                    except (ValueError, KeyError, TypeError):
                        continue

                    for device in devices:
                        await coordinator.async_push_device(device)
        finally:
            self.ws = None
