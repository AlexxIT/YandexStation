"""Alice and scenarios belong to one service per account."""

import unittest
from types import SimpleNamespace
from unittest.mock import Mock, patch

from homeassistant.helpers.device_registry import DeviceEntryType

from custom_components.yandex_station import async_remove_stale_devices
from custom_components.yandex_station.button import YandexScenario
from custom_components.yandex_station.conversation import YandexConversation
from custom_components.yandex_station.hass.account import get_account_device_info


class AccountServiceTests(unittest.TestCase):
    def test_entities_share_service(self):
        entry = SimpleNamespace(entry_id="account", title="login")
        coordinator = SimpleNamespace(config_entry=entry)
        alice = YandexConversation(entry, Mock())
        scenario = YandexScenario(coordinator, {"id": "test", "name": "Сценарий"})

        self.assertEqual(alice.name, "Алиса")
        self.assertEqual(scenario.name, "Сценарий")
        self.assertEqual(alice.unique_id, "account")
        self.assertEqual(scenario.unique_id, "scenario_test")
        self.assertEqual(
            alice.device_info.identifiers, scenario.device_info.identifiers
        )
        self.assertEqual(alice.device_info.entry_type, DeviceEntryType.SERVICE)
        self.assertNotEqual(
            alice.device_info.identifiers,
            get_account_device_info("other").identifiers,
        )

    def test_service_is_not_removed_on_reload(self):
        identifiers = get_account_device_info("account").identifiers
        device = SimpleNamespace(id="service", identifiers=identifiers)
        stale = SimpleNamespace(id="stale", identifiers={("yandex_station", "old")})
        registry = Mock()

        for token, scenarios, expected in (
            ("test", [], ["stale"]),
            (None, [{"id": "test"}], ["stale"]),
            (None, [], ["service", "stale"]),
        ):
            with self.subTest(token=token, scenarios=scenarios):
                entry = SimpleNamespace(
                    entry_id="account",
                    options={},
                    runtime_data=SimpleNamespace(
                        session=SimpleNamespace(x_token=token),
                        user_info={"scenarios": scenarios},
                        get_devices=lambda _: [],
                    ),
                )
                registry.reset_mock()
                with (
                    patch(
                        "custom_components.yandex_station.dr.async_get", return_value=registry
                    ),
                    patch(
                        "custom_components.yandex_station.dr.async_entries_for_config_entry",
                        return_value=[device, stale],
                    ),
                ):
                    async_remove_stale_devices(Mock(), entry)
                self.assertEqual(
                    [call.args[0] for call in registry.async_remove_device.call_args_list],
                    expected,
                )
