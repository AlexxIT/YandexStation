import asyncio
import json
import logging
from datetime import datetime

from aiohttp import WSMsgType

from ..quasar_info import has_quasar
from . import devices as device_api
from .devices import IOT_TYPES, parse_device
from . import scenarios as scenario_api
from .scenarios import (
    MASK_EN,
    MASK_RU,
    encode,
    parse_scenario,
    parse_trigger,
    scenario_speaker_action,
    scenario_speaker_tts,
)
from ..session import YandexSession

# Keep existing logger configuration.
_LOGGER = logging.getLogger("custom_components.yandex_station.core.yandex_quasar")

class Dispatcher:
    dispatcher: dict[str, list] = None

    def __init__(self):
        self.dispatcher = {}

    def subscribe_update(self, signal: str, target):
        targets = self.dispatcher.setdefault(signal, [])
        if target not in targets:
            targets.append(target)

        def unsubscribe():
            if target in targets:
                targets.remove(target)
            if not targets and self.dispatcher.get(signal) is targets:
                self.dispatcher.pop(signal)

        return unsubscribe

    def dispatch_update(self, signal: str, message: dict):
        for target in tuple(self.dispatcher.get(signal, ())):
            try:
                target(message)
            except Exception:
                _LOGGER.exception("Device update callback failed: %s", signal)


class YandexQuasar(Dispatcher):
    # all devices
    devices: list[dict] = None
    scenarios: list[dict] = None
    online_updated: asyncio.Event = None
    updates_task: asyncio.Task = None

    def __init__(self, session: YandexSession):
        super().__init__()
        self.session = session
        self.online_updated = asyncio.Event()
        self.online_updated.set()
        self.voice_tasks: set[asyncio.Task] = set()

    async def init(self):
        """Основная функция. Возвращает список колонок."""
        _LOGGER.debug("Получение списка устройств.")

        r = await self.session.get(
            f"https://iot.quasar.yandex.ru/m/v3/user/devices", timeout=15
        )
        resp = await r.json()
        assert resp["status"] == "ok", resp

        self.devices = []

        for house in resp["households"]:
            self.devices.extend(
                {**device, "house_name": house["name"]} for device in house["all"]
            )

        await self.load_scenarios()
        await self.load_speakers()

    @property
    def speakers(self):
        return [i for i in self.devices if has_quasar(i) and i.get("capabilities")]

    @property
    def modules(self):
        # modules don't have cloud scenarios
        return [i for i in self.devices if has_quasar(i) and not i.get("capabilities")]

    async def load_speakers(self):
        return await scenario_api.load_speakers(self)

    async def load_speaker_config(self, device: dict):
        """Загружаем device_id и platform для колонок. Они не приходят с полным
        списком устройств.
        """
        return await device_api.load_speaker_config(self.session, device)

    async def load_scenarios(self):
        """Получает список сценариев, которые мы ранее создали."""
        return await scenario_api.load_scenarios(self)

    async def update_scenario(self, name: str):
        return await scenario_api.update_scenario(self, name)

    async def add_scenario(self, device_id: str, hash: str) -> str:
        """Добавляет сценарий-пустышку."""
        return await scenario_api.add_scenario(self.session, device_id, hash)

    async def send(self, device: dict, text: str, is_tts: bool = False):
        """Запускает сценарий на выполнение команды или TTS."""
        return await scenario_api.send(self.session, device, text, is_tts)

    async def load_local_speakers(self):
        """Загружает список локальных колонок. Не используется."""
        return await device_api.load_local_speakers(self.session)

    async def get_device_config(self, device: dict) -> (dict, str):
        return await device_api.get_device_config(self.session, device)

    async def set_device_config(self, device: dict, config: dict, version: str):
        return await device_api.set_device_config(self.session, device, config, version)

    async def get_device(self, device: dict):
        return await device_api.get_device(self.session, device)

    async def device_action(self, device: dict, instance: str, value, relative=False):
        return await device_api.device_action(self, device, instance, value, relative)

    async def get_device_action(self, device: dict, instance: str, value) -> list[dict]:
        return await device_api.get_device_action(self, device, instance, value)

    async def device_actions(self, device: dict, **kwargs):
        return await device_api.device_actions(self, device, **kwargs)

    async def _device_actions(self, device: dict, actions: list[dict]) -> dict:
        return await device_api._device_actions(self.session, device, actions)

    async def device_color(self, device: dict, **kwargs):
        return await device_api.device_color(self, device, **kwargs)

    async def _refresh_device(self, device: dict):
        return await device_api._refresh_device(self, device)

    async def update_online_stats(self):
        return await device_api.update_online_stats(self)

    async def connect(self):
        r = await self.session.get("https://iot.quasar.yandex.ru/m/v3/user/devices")
        resp = await r.json()
        assert resp["status"] == "ok", resp

        for house in resp["households"]:
            if "sharing_info" in house:
                continue
            for device in house["all"]:
                self.dispatch_update(device["id"], device)

        ws = await self.session.ws_connect(resp["updates_url"], heartbeat=60)
        try:
            async for msg in ws:
                if msg.type != WSMsgType.TEXT:
                    break
                resp = msg.json()
                # "ping", "update_scenario_list"
                operation = resp.get("operation")
                if operation == "update_states":
                    try:
                        resp = json.loads(resp["message"])
                        for device in resp["updated_devices"]:
                            self.dispatch_update(device["id"], device)
                    except Exception as e:
                        _LOGGER.debug(
                            f"Parse quasar update error: {msg.data}", exc_info=e
                        )

                elif operation == "update_scenario_list":
                    if '"source":"create_scenario_launch"' in resp["message"]:
                        task = asyncio.create_task(self.get_voice_trigger(3))
                        self.voice_tasks.add(task)
                        task.add_done_callback(self.voice_tasks.discard)
        finally:
            await ws.close()

    async def devices_passive_update(self, *args):
        try:
            r = await self.session.get(
                f"https://iot.quasar.yandex.ru/m/v3/user/devices", timeout=15
            )
            resp = await r.json()
            assert resp["status"] == "ok", resp

            for house in resp["households"]:
                if "sharing_info" in house:
                    continue
                for device in house["all"]:
                    self.dispatch_update(device["id"], device)
        except Exception as e:
            _LOGGER.debug(f"Devices forceupdate problem: {repr(e)}")

    async def get_voice_trigger(self, retries: int = 0):
        try:
            # 1. Get all scenarios history
            r = await self.session.get(
                "https://iot.quasar.yandex.ru/m/user/scenarios/history"
            )
            raw = await r.json()

            # 2. Search latest scenario with voice trigger
            for scenario in raw["scenarios"]:
                if scenario["trigger_type"] == "scenario.trigger.voice":
                    break
            else:
                return

            # 3. Check if scenario too old
            d1 = datetime.strptime(r.headers["Date"], "%a, %d %b %Y %H:%M:%S %Z")
            d2 = datetime.strptime(scenario["launch_time"], "%Y-%m-%dT%H:%M:%SZ")
            dt = (d1 - d2).total_seconds()
            if dt > 5:
                # try to get history once more
                if retries:
                    # 3 - 0.5s, 2 - 1.5s, 1 - 2.5s, 0 - skip
                    await asyncio.sleep(3.5 - retries)
                    await self.get_voice_trigger(retries - 1)
                return

            # 4. Get speakers from launch devices
            r = await self.session.get(
                f"https://iot.quasar.yandex.ru/m/v4/user/scenarios/launches/{scenario['id']}"
            )
            raw = await r.json()

            for step in raw["launch"]["steps"]:
                for item in step["parameters"]["items"]:
                    if item["type"] != "step.action.item.device":
                        continue
                    device = item["value"]
                    # 5. Check if speaker device
                    if "quasar_info" not in device:
                        continue
                    device["scenario_name"] = raw["launch"]["name"]
                    self.dispatch_update(device["id"], device)

        except Exception as e:
            _LOGGER.debug("Can't get voice scenario", exc_info=e)

    async def run_forever(self):
        while not self.session.closed:
            try:
                await self.connect()
            except Exception as e:
                _LOGGER.debug("Quasar update error", exc_info=e)
            await asyncio.sleep(30)

    def start(self):
        if not self.updates_task or self.updates_task.done():
            self.updates_task = asyncio.create_task(self.run_forever())

    async def stop(self):
        if self.updates_task:
            self.updates_task.cancel()
            await asyncio.gather(self.updates_task, return_exceptions=True)
            self.updates_task = None

        tasks = list(self.voice_tasks)
        for task in tasks:
            task.cancel()
        if tasks:
            await asyncio.gather(*tasks, return_exceptions=True)
        self.voice_tasks.clear()
        self.dispatcher.clear()

    async def set_account_config(self, key: str, value):
        kv = ACCOUNT_CONFIG.get(key)
        assert kv and value in kv["values"], f"{key}={value}"

        if kv.get("api") == "user/settings":
            # https://iot.quasar.yandex.ru/m/user/settings
            r = await self.session.post(
                f"https://iot.quasar.yandex.ru/m/user/settings",
                json={kv["key"]: kv["values"][value]},
            )

        else:
            r = await self.session.get("https://quasar.yandex.ru/get_account_config")
            resp = await r.json()
            assert resp["status"] == "ok", resp

            payload: dict = resp["config"]
            payload[kv["key"]] = kv["values"][value]

            r = await self.session.post(
                "https://quasar.yandex.ru/set_account_config", json=payload
            )

        resp = await r.json()
        assert resp["status"] == "ok", resp

    async def get_alarms(self, device: dict):
        r = await self.session.post(
            "https://rpc.alice.yandex.ru/gproxy/get_alarms",
            json={"device_ids": [device["quasar_info"]["device_id"]]},
            headers=ALARM_HEADERS,
        )
        resp = await r.json()
        return resp["alarms"]

    async def create_alarm(self, device: dict, alarm: dict) -> bool:
        alarm = {**alarm, "device_id": device["quasar_info"]["device_id"]}
        async with await self.session.post(
            "https://rpc.alice.yandex.ru/gproxy/create_alarm",
            json={"alarm": alarm, "device_type": device["type"]},
            headers=ALARM_HEADERS,
        ) as resp:
            return resp.ok

    async def change_alarm(self, device: dict, alarm: dict) -> bool:
        alarm = {**alarm, "device_id": device["quasar_info"]["device_id"]}
        async with await self.session.post(
            "https://rpc.alice.yandex.ru/gproxy/change_alarm",
            json={"alarm": alarm, "device_type": device["type"]},
            headers=ALARM_HEADERS,
        ) as resp:
            return resp.ok

    async def cancel_alarms(self, device: dict, alarm_id: str) -> bool:
        async with await self.session.post(
            "https://rpc.alice.yandex.ru/gproxy/cancel_alarms",
            json={
                "device_alarm_ids": [
                    {
                        "alarm_id": alarm_id,
                        "device_id": device["quasar_info"]["device_id"],
                    }
                ],
            },
            headers=ALARM_HEADERS,
        ) as resp:
            return resp.ok


ALARM_HEADERS = {
    "accept": "application/json",
    "origin": "https://yandex.ru",
    "x-ya-app-type": "iot-app",
    "x-ya-application": '{"app_id":"unknown","uuid":"unknown","lang":"ru"}',
}


BOOL_CONFIG = {"да": True, "нет": False}
ACCOUNT_CONFIG = {
    "без лишних слов": {
        "api": "user/settings",
        "key": "iot",
        "values": {
            "да": {"response_reaction_type": "sound"},
            "нет": {"response_reaction_type": "nlg"},
        },
    },
    "ответить шепотом": {
        "api": "user/settings",
        "key": "tts_whisper",
        "values": BOOL_CONFIG,
    },
    "анонсировать треки": {
        "api": "user/settings",
        "key": "music",
        "values": {
            "да": {"announce_tracks": True},
            "нет": {"announce_tracks": False},
        },
    },
    "скрывать названия товаров": {
        "api": "user/settings",
        "key": "order",
        "values": {
            "да": {"hide_item_names": True},
            "нет": {"hide_item_names": False},
        },
    },
    "звук активации": {"key": "jingle", "values": BOOL_CONFIG},  # /get_account_config
    "одним устройством": {
        "key": "smartActivation",  # /get_account_config
        "values": BOOL_CONFIG,
    },
    "понимать детей": {
        "key": "useBiometryChildScoring",  # /get_account_config
        "values": BOOL_CONFIG,
    },
    "рассказывать о навыках": {
        "key": "aliceProactivity",  # /get_account_config
        "values": BOOL_CONFIG,
    },
    "адаптивная громкость": {
        "key": "aliceAdaptiveVolume",  # /get_account_config
        "values": {
            "да": {"enabled": True},
            "нет": {"enabled": False},
        },
    },
    "кроссфейд": {
        "key": "audio_player",  # /get_account_config
        "values": {
            "да": {"crossfadeEnabled": True},
            "нет": {"crossfadeEnabled": False},
        },
    },
    "взрослый голос": {
        "key": "contentAccess",  # /get_account_config
        "values": {
            "умеренный": "medium",
            "семейный": "children",
            "безопасный": "safe",
            "без ограничений": "without",
        },
    },
    "детский голос": {
        "key": "childContentAccess",  # /get_account_config
        "values": {
            "безопасный": "safe",
            "семейный": "children",
        },
    },
    "имя": {
        "key": "spotter",  # /get_account_config
        "values": {
            "алиса": "alisa",
            "яндекс": "yandex",
        },
    },
}
