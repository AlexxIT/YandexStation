import asyncio
import json
import logging
from datetime import datetime

from aiohttp import WSMsgType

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


async def connect(quasar):
    r = await quasar.session.get("https://iot.quasar.yandex.ru/m/v3/user/devices")
    resp = await r.json()
    assert resp["status"] == "ok", resp

    for house in resp["households"]:
        if "sharing_info" in house:
            continue
        for device in house["all"]:
            quasar.dispatch_update(device["id"], device)

    ws = await quasar.session.ws_connect(resp["updates_url"], heartbeat=60)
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
                        quasar.dispatch_update(device["id"], device)
                except Exception as e:
                    _LOGGER.debug(
                        f"Parse quasar update error: {msg.data}", exc_info=e
                    )

            elif operation == "update_scenario_list":
                if '"source":"create_scenario_launch"' in resp["message"]:
                    task = asyncio.create_task(quasar.get_voice_trigger(3))
                    quasar.voice_tasks.add(task)
                    task.add_done_callback(quasar.voice_tasks.discard)
    finally:
        await ws.close()


async def devices_passive_update(quasar, *args):
    try:
        r = await quasar.session.get(
            f"https://iot.quasar.yandex.ru/m/v3/user/devices", timeout=15
        )
        resp = await r.json()
        assert resp["status"] == "ok", resp

        for house in resp["households"]:
            if "sharing_info" in house:
                continue
            for device in house["all"]:
                quasar.dispatch_update(device["id"], device)
    except Exception as e:
        _LOGGER.debug(f"Devices forceupdate problem: {repr(e)}")


async def get_voice_trigger(quasar, retries: int = 0):
    try:
        # 1. Get all scenarios history
        r = await quasar.session.get(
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
                await quasar.get_voice_trigger(retries - 1)
            return

        # 4. Get speakers from launch devices
        r = await quasar.session.get(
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
                quasar.dispatch_update(device["id"], device)

    except Exception as e:
        _LOGGER.debug("Can't get voice scenario", exc_info=e)


async def run_forever(quasar):
    while not quasar.session.closed:
        try:
            await quasar.connect()
        except Exception as e:
            _LOGGER.debug("Quasar update error", exc_info=e)
        await asyncio.sleep(30)
