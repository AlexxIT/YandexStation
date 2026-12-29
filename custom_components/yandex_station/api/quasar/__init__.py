import asyncio
import logging

from ..quasar_info import has_quasar
from ..session import YandexSession
from . import updates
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
from .updates import Dispatcher

# Keep existing logger configuration.
_LOGGER = logging.getLogger("custom_components.yandex_station.core.yandex_quasar")


IOT_TYPES = {
    "on": "devices.capabilities.on_off",
    "lock": "devices.capabilities.lock",
    "temperature": "devices.capabilities.range",
    "fan_speed": "devices.capabilities.mode",
    "thermostat": "devices.capabilities.mode",
    "program": "devices.capabilities.mode",
    "heat": "devices.capabilities.mode",
    "volume": "devices.capabilities.range",
    "pause": "devices.capabilities.toggle",
    "mute": "devices.capabilities.toggle",
    "channel": "devices.capabilities.range",
    "input_source": "devices.capabilities.mode",
    "brightness": "devices.capabilities.range",
    "color": "devices.capabilities.color_setting",
    "work_speed": "devices.capabilities.mode",
    "humidity": "devices.capabilities.range",
    "ionization": "devices.capabilities.toggle",
    "backlight": "devices.capabilities.toggle",
    # fan
    "oscillation": "devices.capabilities.toggle",
    "controls_locked": "devices.capabilities.toggle",
    # climate
    "swing": "devices.capabilities.mode",
    # kettle:
    "keep_warm": "devices.capabilities.toggle",
    "tea_mode": "devices.capabilities.mode",
    # cover
    "open": "devices.capabilities.range",
    # camera
    "camera_pan": "devices.capabilities.range",
    "camera_tilt": "devices.capabilities.range",
    "get_stream": "devices.capabilities.video_stream",
    # devices.types.remote_car.seat
    "heating_mode": "devices.capabilities.range",
    # devices.types.smart_speaker.yandex.station.orion
    "led_array": "devices.capabilities.led_mask",
    "color_animation": "devices.capabilities.color_animation",
    # don't work
    "hsv": "devices.capabilities.color_setting",
    "rgb": "devices.capabilities.color_setting",
    "scene": "devices.capabilities.color_setting",
    "temperature_k": "devices.capabilities.color_setting",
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


ALARM_HEADERS = {
    "accept": "application/json",
    "origin": "https://yandex.ru",
    "x-ya-app-type": "iot-app",
    "x-ya-application": '{"app_id":"unknown","uuid":"unknown","lang":"ru"}',
}


def parse_device(data: dict) -> dict:
    return {
        "id": data["id"],
        "capabilities": [
            {"type": i["type"], "state": i["state"]} for i in data["capabilities"]
        ],
        "directives": data["directives"],
    }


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
        r = await self.session.get(
            f"https://iot.quasar.yandex.ru/m/user/devices/{device['id']}/configuration"
        )
        resp = await r.json()
        assert resp["status"] == "ok", resp
        # device_id and platform
        device.update(resp["quasar_info"])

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
        try:
            r = await self.session.get("https://quasar.yandex.net/glagol/device_list")
            resp = await r.json()
            return [
                {"device_id": d["id"], "name": d["name"], "platform": d["platform"]}
                for d in resp["devices"]
            ]

        except Exception:
            _LOGGER.exception("Load local speakers")
            return None

    async def get_device_config(self, device: dict) -> (dict, str):
        did = device["id"]
        r = await self.session.get(
            f"https://iot.quasar.yandex.ru/m/v2/user/devices/{did}/configuration"
        )
        resp = await r.json()
        assert resp["status"] == "ok", resp
        return resp["quasar_config"], resp["quasar_config_version"]

    async def set_device_config(self, device: dict, config: dict, version: str):
        _LOGGER.debug(f"Меняем конфиг станции: {config}")

        did = device["id"]
        r = await self.session.post(
            f"https://iot.quasar.yandex.ru/m/v3/user/devices/{did}/configuration/quasar",
            json={"config": config, "version": version},
        )
        resp = await r.json()
        assert resp["status"] == "ok", resp

    async def get_device(self, device: dict):
        r = await self.session.get(
            f"https://iot.quasar.yandex.ru/m/user/{device['item_type']}s/{device['id']}"
        )
        resp = await r.json()
        assert resp["status"] == "ok", resp
        return resp

    async def device_action(self, device: dict, instance: str, value, relative=False):
        action = {
            "state": {"instance": instance, "value": value},
            "type": IOT_TYPES.get(instance, "devices.capabilities.custom.button"),
        }

        if relative:
            action["state"]["relative"] = True

        await self._device_actions(device, [action])

        await asyncio.sleep(1)
        await self._refresh_device(device)

    async def get_device_action(self, device: dict, instance: str, value) -> list[dict]:
        _LOGGER.debug(f"Device action: {instance}={value}")

        action = {
            "state": {"instance": instance, "value": value},
            "type": IOT_TYPES[instance],
        }

        resp = await self._device_actions(device, [action])

        return resp["devices"]

    async def device_actions(self, device: dict, **kwargs):
        _LOGGER.debug(f"Device action: {kwargs}")

        actions = []
        for k, v in kwargs.items():
            type_ = (
                "devices.capabilities.custom.button" if k.isdecimal() else IOT_TYPES[k]
            )
            state = (
                {"instance": k, "value": v, "relative": True}
                if k in ("volume", "channel")
                else {"instance": k, "value": v}
            )
            actions.append({"type": type_, "state": state})

        await self._device_actions(device, actions)
        await self._refresh_device(device)

    async def _device_actions(self, device: dict, actions: list[dict]) -> dict:
        url = f"https://iot.quasar.yandex.ru/m/user/{device['item_type']}s/{device['id']}/actions"
        r = await self.session.post(url, json={"actions": actions})
        resp = await r.json()
        assert resp["status"] == "ok", resp
        return resp

    async def device_color(self, device: dict, **kwargs):
        _LOGGER.debug(f"Device color: {kwargs}")

        r = await self.session.post(
            f"https://iot.quasar.yandex.ru/m/v3/user/custom/group/color/apply",
            json={"device_ids": [device["id"]], **kwargs},
        )
        resp = await r.json()
        assert resp["status"] == "ok", resp

        await self._refresh_device(device)

    async def _refresh_device(self, device: dict):
        device = await self.get_device(device)
        self.dispatch_update(device["id"], device)

    async def update_online_stats(self):
        if not self.online_updated.is_set():
            await self.online_updated.wait()
            return

        self.online_updated.clear()

        # _LOGGER.debug(f"Update speakers online status")

        try:
            r = await self.session.get("https://quasar.yandex.ru/devices_online_stats")
            resp = await r.json()
            assert resp["status"] == "ok", resp
        except Exception:
            return
        finally:
            self.online_updated.set()

        for speaker in resp["items"]:
            for device in self.devices:
                if (
                    "quasar_info" not in device
                    or device["quasar_info"]["device_id"] != speaker["id"]
                ):
                    continue
                device["online"] = speaker["online"]
                break

    async def connect(self):
        return await updates.connect(self)

    async def devices_passive_update(self, *args):
        return await updates.devices_passive_update(self, *args)

    async def get_voice_trigger(self, retries: int = 0):
        return await updates.get_voice_trigger(self, retries)

    async def run_forever(self):
        return await updates.run_forever(self)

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
