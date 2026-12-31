"""Developer-only demo using the device regression fixtures."""

import ast
import json
from copy import deepcopy
from pathlib import Path
from typing import Any

from .device import COLOR_SETTING
from .quasar import YandexQuasar
from .quasar.data import normalize_device
from .quasar.updates import QuasarUpdates
from .session import YandexSession


def load_devices() -> dict[str, Any]:
    root = next(
        parent / "tests"
        for parent in Path(__file__).resolve().parents
        if (parent / "tests" / "common.py").is_file()
    )

    devices = []
    rooms = []

    for path in sorted(root.glob("test_*.py")):
        category = path.stem.removeprefix("test_")
        room = f"demo-{category}"
        start = len(devices)

        # Read literal JSON without importing test modules or running their code.
        for node in ast.parse(path.read_text(encoding="utf-8")).body:
            if not isinstance(node, ast.Assign) or len(node.targets) != 1:
                continue
            target = node.targets[0]
            if not isinstance(target, ast.Name) or target.id not in (
                "RELEASE_DEVICES",
                "SYNTHETIC_DEVICES",
            ):
                continue
            fixtures = json.loads(ast.literal_eval(node.value.args[0]))
            synthetic = target.id == "SYNTHETIC_DEVICES"
            for name, value in fixtures.items():
                device = normalize_device(deepcopy(value[0] if synthetic else value))
                uid = f"{room}-{'synthetic' if synthetic else 'release'}-{name}"
                device.update(
                    id=uid, name=f"Demo {name}", room=room, household_id="demo"
                )
                device["state"] = "online"
                if info := device.get("quasar_info"):
                    info["device_id"] = uid
                devices.append(device)

        if len(devices) > start:
            rooms.append(
                {"id": room, "name": f"Demo {category}", "household_id": "demo"}
            )

    if not devices:
        raise ValueError(f"Demo fixtures not found in {root}")

    return {
        "devices": devices,
        "rooms": rooms,
        "households": [{"id": "demo", "name": "Yandex Demo"}],
        "scenarios": [],
    }


class DemoUpdates(QuasarUpdates):
    def start(self, coordinator: Any) -> None:
        pass

    async def stop(self) -> None:
        pass


class YandexDemo(YandexQuasar):
    def __init__(self, session: YandexSession) -> None:
        super().__init__(session)
        self.updates = DemoUpdates(self.session)
        self.data = load_devices()
        self.devices = {device["id"]: device for device in self.data["devices"]}

    async def request(self, method: str, path: str, **kwargs: Any) -> dict[str, Any]:
        raise RuntimeError("This API is not simulated in demo mode")

    async def get_user_info(self) -> dict[str, Any]:
        return deepcopy(self.data)

    async def get_device(self, device_id: str) -> dict[str, Any]:
        return deepcopy(self.devices[device_id])

    async def device_action(
        self, device_id: str, capabilities: list[dict[str, Any]]
    ) -> None:
        device = self.devices[device_id]
        for action in capabilities:
            state = deepcopy(action["state"])
            instance = state["instance"]
            for item in device.get("capabilities", []):
                if item["type"] != action["type"]:
                    continue
                params = item.get("parameters") or {}
                old = item.get("state") or {}
                if (
                    action["type"] != COLOR_SETTING
                    and instance not in (params.get("instance"), old.get("instance"))
                    and not (action["type"].endswith(".on_off") and instance == "on")
                ):
                    continue
                if state.pop("relative", False):
                    value = old.get("value")
                    if isinstance(value, (int, float)):
                        value += state["value"]
                        bounds = params.get("range") or {}
                        state["value"] = max(
                            bounds.get("min", value),
                            min(bounds.get("max", value), value),
                        )
                    else:
                        break
                item["state"] = state
                break
