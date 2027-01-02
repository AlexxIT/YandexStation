"""Cloud Alice conversation through UniProxy."""

import asyncio
import time
from collections.abc import Awaitable, Callable
from typing import Any
from uuid import uuid4

from aiohttp import ClientWebSocketResponse, WSMsgType

URL = "wss://uniproxy.alice.yandex.ru/uni.ws"
APP_KEY = "effd5a3f-fd42-4a18-83a1-61766a6d0924"


class QuasarAlice:
    timezone = "UTC"

    def __init__(
        self, ws_connect: Callable[..., Awaitable[ClientWebSocketResponse]]
    ) -> None:
        self.ws_connect = ws_connect
        self.device_id = uuid4().hex
        self.application = {
            "app_id": "ru.yandex.searchplugin",
            "platform": "android",
            "device_id": self.device_id,
        }

    async def ask(self, text: str, dialog_id: str = "") -> tuple[str, str]:
        payload = await self.request(text, dialog_id)
        dialog_id = payload.get("header", {}).get("dialog_id") or dialog_id
        response = payload.get("response") or {}
        answer = (response.get("card") or {}).get("text") or "\n".join(
            card["text"] for card in response.get("cards", [])
            if card.get("text")
        )
        if not answer:
            raise ValueError("Alice response has no text")

        return answer, dialog_id

    async def request(self, text: str, dialog_id: str = "") -> dict[str, Any]:
        ws = await self.ws_connect(
            URL,
            origin="https://alice.yandex.ru",
            heartbeat=30,
        )
        try:
            await self.synchronize(ws)
            return await self.text_input(ws, text, dialog_id)
        finally:
            await ws.close()

    async def synchronize(self, ws: ClientWebSocketResponse) -> None:
        async with asyncio.timeout(20):
            await ws.send_json({
                "event": {
                    "header": {
                        "namespace": "System",
                        "name": "SynchronizeState",
                        "messageId": uuid4().hex,
                        "seqNumber": 1,
                    },
                    "payload": {
                        "auth_token": APP_KEY,
                        "uuid": self.device_id,
                        "vins": {"application": self.application},
                        "request": {"experiments": []},
                        "speechkitVersion": "1.0",
                    },
                }
            })
            await self.receive(ws, "SynchronizeStateResponse")

    async def text_input(
        self, ws: ClientWebSocketResponse, text: str, dialog_id: str
    ) -> dict[str, Any]:
        # Never repeat a command automatically after it has been sent.
        async with asyncio.timeout(30):
            mid = uuid4().hex
            await ws.send_json({
                "event": {
                    "header": {
                        "namespace": "Vins",
                        "name": "TextInput",
                        "messageId": mid,
                        "seqNumber": 2,
                    },
                    "payload": {
                        "application": {
                            **self.application,
                            "uuid": self.device_id,
                            "lang": "ru-RU",
                            "timezone": self.timezone,
                            "timestamp": str(int(time.time())),
                        },
                        "header": {
                            "request_id": mid,
                            "dialog_id": dialog_id,
                        },
                        "request": {
                            "event": {"type": "text_input", "text": text},
                            "voice_session": False,
                        },
                        "topic": "general",
                        "format": "audio/ogg;codecs=opus",
                        "mime": "audio/ogg;codecs=opus",
                        "punctuation": False,
                    },
                }
            })
            return await self.receive(ws, "VinsResponse", mid)

    @staticmethod
    async def receive(
        ws: ClientWebSocketResponse, name: str, ref: str | None = None
    ) -> dict[str, Any]:
        while True:
            msg = await ws.receive()
            if msg.type in (
                WSMsgType.CLOSE, WSMsgType.CLOSING, WSMsgType.CLOSED,
                WSMsgType.ERROR,
            ):
                raise ConnectionError("Alice connection closed")
            if msg.type != WSMsgType.TEXT:
                continue

            directive = msg.json().get("directive", {})
            header = directive.get("header", {})
            if header.get("name") == "Ping":
                await ws.send_json({
                    "event": {
                        "header": {
                            "namespace": "System",
                            "name": "Pong",
                            "messageId": uuid4().hex,
                            "refMessageId": header["messageId"],
                        },
                        "payload": {},
                    }
                })
                continue
            if header.get("name") in ("Error", "AuthenticationError"):
                raise RuntimeError("Alice protocol error")
            if header.get("name") == name and (
                ref is None or header.get("refMessageId") == ref
            ):
                return directive.get("payload", {})
