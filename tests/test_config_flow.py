from types import SimpleNamespace
from unittest.mock import patch

from custom_components.yandex_station import config_flow


def test_yandex_session_per_flow():
    first = config_flow.YandexStationFlowHandler()
    second = config_flow.YandexStationFlowHandler()
    first.hass = second.hass = SimpleNamespace()

    with (
        patch.object(config_flow.network, "async_create_clientsession") as create,
        patch.object(config_flow, "YandexSession", side_effect=lambda session: object()),
    ):
        assert first.yandex is first.yandex
        assert second.yandex is not first.yandex
        assert create.call_count == 2

    assert "yandex" in first.__dict__


def test_empty_options():
    import asyncio

    flow = config_flow.OptionsFlowHandler()
    with patch.object(flow, "async_create_entry") as create:
        assert asyncio.run(flow.async_step_init({})) is create.return_value
        create.assert_called_once_with(title="", data={})
