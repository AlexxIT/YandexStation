"""The native Alice shopping list over Uniproxy (no speaker commands).

Protocol reference: AlexxIT/YandexStation#688, comment 6324074230.
The old notes RPC is a different store and must not be used as a fallback.
"""
import asyncio
import re
import time
import unicodedata
import uuid

from aiohttp import WSMsgType


# Match only constrained spelling and agreement changes. A similar-looking
# product or a different quantity must never authorize a deletion.
ALOE = re.compile(r"\bс алое\b")
ACCUSATIVE = re.compile(r"([а-я]{2,})ую ([а-я]{2,})у")


def item_key(name: str) -> str:
    name = " ".join(unicodedata.normalize("NFKC", name).casefold().replace("ё", "е").split())
    name = name.replace("\u200b", "").replace("\ufeff", "").strip()
    name = ALOE.sub("с алоэ", name)
    # A two-word adjective + noun in the feminine accusative.
    if match := ACCUSATIVE.fullmatch(name):
        name = f"{match[1]}ая {match[2]}а"
    words = "ноль один два три четыре пять шесть семь восемь девять десять одиннадцать двенадцать тринадцать четырнадцать пятнадцать шестнадцать семнадцать восемнадцать девятнадцать двадцать".split()
    numbers = {word: str(i) for i, word in enumerate(words)}
    numbers.update({"одна": "1", "две": "2"})
    return " ".join(numbers.get(word, word) for word in name.split())


def parse_items(text: str) -> dict[str, str]:
    """Reject partial/unrelated replies instead of interpreting them as empty."""
    text = text.strip()
    if re.fullmatch(
        r"(?:(?:ваш )?список покупок (?:пока )?пуст|"
        r"в (?:вашем )?списке покупок (?:пока )?ничего нет)[.!]?",
        text, re.IGNORECASE,
    ):
        return {}

    lines = text.splitlines()
    header = re.fullmatch(
        r"в (?:вашем )?списке покупок (?:сейчас )?(?:лежит |лежат )?"
        r"([1-9][0-9]*) товар(?:а|ов)?:?", lines[0] if lines else "", re.IGNORECASE,
    )
    if not header or int(header[1]) != len(lines) - 1:
        raise ValueError("Incomplete or unrecognized Alice shopping-list response")

    items = {}
    for number, line in enumerate(lines[1:], 1):
        match = re.fullmatch(r"([0-9]+)\)[ \t]+(.+)", line.strip())
        if not match or int(match[1]) != number or not (key := item_key(match[2])):
            raise ValueError("Invalid Alice shopping item")
        if key in items:
            raise ValueError("Ambiguous duplicate Alice shopping items")
        items[key] = match[2].strip()
    return items


class YandexShopping:
    # Public application key from the Alice web client, not an account secret.
    APP_KEY = "effd5a3f-fd42-4a18-83a1-61766a6d0924"

    def __init__(self, session):
        self.session = session
        self.lock = asyncio.Lock()
        self.ws = None
        self.device_id = uuid.uuid4().hex
        self.seq = 0
        self.blocked = False
        self.failure = ""
        self.dialog_id = ""

    async def __aenter__(self):
        await self.lock.acquire()
        try:
            if self.blocked:
                raise ValueError(self.failure or "Unexpected Alice mutation; automatic sync paused until integration reload")
            # Refuse an unauthenticated/expired session before any list reconciliation.
            if not await self.session.refresh_cookies():
                raise ConnectionError("Alice shopping session is not authenticated")
            # Reuse the integration's maintained cookie session, proxy and TLS policy.
            self.ws = await self.session.ws_connect(
                "wss://uniproxy.alice.yandex.ru/uni.ws",
                origin="https://alice.yandex.ru", heartbeat=30,
            )
            self.seq = 0
            self.dialog_id = ""
            await self.send("System", "SynchronizeState", {
                "auth_token": self.APP_KEY, "uuid": self.device_id,
                "vins": {"application": {"app_id": "ru.yandex.searchplugin", "platform": "android", "device_id": self.device_id}},
                "supported_features": [], "request": {"experiments": []}, "speechkitVersion": "1.0",
            })
            async with asyncio.timeout(20):
                while True:
                    header, _ = await self.receive()
                    if header.get("name") == "SynchronizeStateResponse":
                        break
            return self
        except BaseException:
            await self.__aexit__(None, None, None)
            raise

    async def __aexit__(self, *_):
        try:
            if self.ws is not None:
                await self.ws.close()
        finally:
            self.ws = None
            self.lock.release()

    async def send(self, namespace, name, payload):
        self.seq += 1
        mid = uuid.uuid4().hex
        await self.ws.send_json({"event": {"header": {
            "namespace": namespace, "name": name, "messageId": mid, "seqNumber": self.seq,
        }, "payload": payload}})
        return mid

    async def receive(self):
        while True:
            msg = await self.ws.receive()
            if msg.type in (WSMsgType.CLOSE, WSMsgType.CLOSED, WSMsgType.ERROR):
                raise ConnectionError("Alice shopping connection closed")
            if msg.type != WSMsgType.TEXT:
                continue
            directive = msg.json().get("directive", {})
            header = directive.get("header", {})
            if header.get("name") == "Ping":
                await self.ws.send_json({"event": {"header": {
                    "namespace": "System", "name": "Pong", "messageId": uuid.uuid4().hex,
                    "refMessageId": header["messageId"],
                }, "payload": {}}})
                continue
            if header.get("name") in ("Error", "AuthenticationError"):
                raise ConnectionError("Alice shopping authentication/protocol error")
            return header, directive.get("payload", {})

    async def ask(self, text):
        async with asyncio.timeout(25):
            mid = await self.send("Vins", "TextInput", {
                "application": {
                    "app_id": "ru.yandex.searchplugin", "app_version": "unknown", "platform": "android",
                    "uuid": self.device_id, "device_id": self.device_id, "lang": "ru-RU",
                    "timezone": "Europe/Moscow", "timestamp": str(int(time.time())),
                },
                "header": {"request_id": uuid.uuid4().hex, "dialog_id": self.dialog_id},
                "request": {"event": {"type": "text_input", "text": text}, "voice_session": False,
                            "experiments": [], "additional_options": {}, "environment_state": {"endpoints": []}},
                "topic": "general", "format": "audio/ogg;codecs=opus", "mime": "audio/ogg;codecs=opus", "punctuation": False,
            })
            while True:
                header, payload = await self.receive()
                if header.get("namespace") != "Vins" or header.get("name") != "VinsResponse" or header.get("refMessageId") != mid:
                    continue
                self.dialog_id = payload.get("header", {}).get("dialog_id", "")
                response = payload.get("response", {})
                text = response.get("card", {}).get("text") or "\n".join(c.get("text", "") for c in response.get("cards", []))
                if not text:
                    raise ValueError("Alice shopping response has no text")
                return text

    async def items(self):
        for prompt in ("Покажи список покупок", "Что в списке покупок"):
            try:
                return parse_items(await self.ask(prompt))
            except ValueError:
                continue
        raise ValueError("Alice did not return a valid shopping list; list preserved")

    async def add(self, name):
        return await self._change(name, adding=True)

    async def remove(self, name):
        return await self._change(name, adding=False)

    async def _change(self, name, *, adding):
        before = await self.items()
        key = item_key(name)
        if (key in before) == adding:
            return before

        expected = set(before) | {key} if adding else set(before) - {key}
        command = "Добавь в список покупок " if adding else "Удали из списка покупок "
        self.failure = ""
        self.blocked = True  # A timeout after sending a write has an unknown outcome.
        await self.ask(command + name)
        items = await self.items()
        if items.keys() == before.keys():
            # A read immediately after a write can be stale. Never repeat the command.
            await asyncio.sleep(1)
            items = await self.items()
        if items.keys() != expected:
            missing = sorted(expected - items.keys())
            extra = sorted(items.keys() - expected)
            operation = "addition" if adding else "removal"
            self.failure = (
                f"Unexpected Alice {operation} result for {key!r}: "
                f"missing={missing!r}, extra={extra!r}; automatic sync paused"
            )
            raise ValueError(self.failure)
        self.blocked = False
        return items
