"""Entity layout and behavior tests for switch devices."""

import json

from tests.common import DeviceTestCase

RELEASE_DEVICES = json.loads(r"""
{
  "switch/switch": {
    "type": "devices.types.switch",
    "state": "online",
    "capabilities": [
      {
        "retrievable": true,
        "type": "devices.capabilities.on_off",
        "state": {"instance": "on", "value": true},
        "parameters": {"split": false}
      }
    ],
    "properties": []
  },
  "switch/socket_yandex": {
    "type": "devices.types.socket",
    "state": "online",
    "capabilities": [
      {
        "reportable": true,
        "retrievable": true,
        "type": "devices.capabilities.on_off",
        "state": {"instance": "on", "value": true},
        "parameters": {"split": false}
      }
    ],
    "properties": [
      {
        "type": "devices.properties.float",
        "retrievable": true,
        "reportable": true,
        "parameters": {"instance": "voltage", "name": "текущее напряжение", "unit": "unit.volt"},
        "state": {"percent": null, "status": null, "value": 227},
        "state_changed_at": "2024-01-14T12:08:46Z",
        "last_updated": "2024-01-14T12:09:44Z"
      },
      {
        "type": "devices.properties.float",
        "retrievable": true,
        "reportable": true,
        "parameters": {"instance": "power", "name": "потребляемая мощность", "unit": "unit.watt"},
        "state": {"percent": null, "status": null, "value": 0},
        "state_changed_at": "2024-01-11T05:00:58Z",
        "last_updated": "2024-01-14T12:09:44Z"
      },
      {
        "type": "devices.properties.float",
        "retrievable": true,
        "reportable": true,
        "parameters": {"instance": "amperage", "name": "потребление тока", "unit": "unit.ampere"},
        "state": {"percent": null, "status": null, "value": 0},
        "state_changed_at": "2024-01-11T05:00:58Z",
        "last_updated": "2024-01-14T12:09:44Z"
      }
    ]
  }
}
""")

EXPECTED_RELEASE = {
    "switch/switch": [
        "switch:device_on",
    ],
    "switch/socket_yandex": [
        "sensor:device_float_amperage",
        "sensor:device_float_power",
        "sensor:device_float_voltage",
        "switch:device_on",
    ],
}

SYNTHETIC_DEVICES = json.loads(r"""
{
  "stateless_switch": [{"type": "devices.types.switch", "capabilities": [{"type": "devices.capabilities.on_off", "retrievable": false, "parameters": {"instance": "on", "split": false}, "state": null, "reportable": false}], "properties": []}, ["button:device_button"]],
  "split_switch": [{"type": "devices.types.switch", "capabilities": [{"type": "devices.capabilities.on_off", "retrievable": false, "parameters": {"split": true}, "state": null, "reportable": false}], "properties": []}, ["switch:device_on"]],
  "dimmer": [{"type": "devices.types.switch", "capabilities": [{"type": "devices.capabilities.on_off", "retrievable": true, "parameters": {"instance": "on", "split": false}, "state": {"instance": "on", "value": true}}, {"type": "devices.capabilities.range", "retrievable": true, "parameters": {"instance": "brightness", "random_access": true, "unit": "unit.percent", "range": {"min": 0, "max": 100, "precision": 1}}, "state": {"instance": "brightness", "value": 50}}], "properties": []}, ["light:device_light"]],
  "metadata_only_socket": [{"type": "devices.types.socket", "capabilities": [{"type": "devices.capabilities.on_off", "retrievable": true, "parameters": {"instance": "on", "split": false}}], "properties": [{"type": "devices.properties.float", "parameters": {"instance": "power", "unit": "unit.watt"}, "state": {"instance": "power", "value": 42}}]}, ["switch:device_on", "sensor:device_float_power"]]
}
""")

STATE_CHECKS = {
    "switch/socket_yandex": {
        "device_on": {"is_on": True},
        "device_float_voltage": {"native_value": 227},
        "device_float_power": {"native_value": 0},
    },
}


class TestSwitch(DeviceTestCase):
    async def test_release_devices(self) -> None:
        await self.check_release_devices(RELEASE_DEVICES, EXPECTED_RELEASE)

    async def test_missing_states(self) -> None:
        await self.check_missing_states(RELEASE_DEVICES, EXPECTED_RELEASE)

    async def test_synthetic_devices(self) -> None:
        await self.check_synthetic_devices(SYNTHETIC_DEVICES)

    async def test_release_states(self) -> None:
        await self.check_release_states(RELEASE_DEVICES, STATE_CHECKS)
