from types import SimpleNamespace
from unittest.mock import patch

from custom_components.yandex_station import config_flow


def test_yandex_session_per_flow():
    first = config_flow.YandexStationFlowHandler()
    second = config_flow.YandexStationFlowHandler()
    first.hass = second.hass = SimpleNamespace()

    with (
        patch.object(config_flow, "async_create_clientsession") as create,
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


def test_token_login_creates_entry():
    import asyncio
    from unittest.mock import AsyncMock

    from custom_components.yandex_station.api.session import LoginResponse

    flow = config_flow.YandexStationFlowHandler()
    flow.yandex = SimpleNamespace(
        validate_token=AsyncMock(
            return_value=LoginResponse(
                {"status": "ok", "display_login": "user", "x_token": "token"}
            )
        )
    )

    with (
        patch.object(
            flow, "async_set_unique_id", new=AsyncMock(return_value=None)
        ) as unique_id,
        patch.object(flow, "async_create_entry") as create,
    ):
        result = asyncio.run(flow.async_step_token({"token": "token"}))
        assert result is create.return_value
        unique_id.assert_awaited_once_with("user")
        create.assert_called_once_with(title="user", data={"x_token": "token"})
        flow.yandex.validate_token.assert_awaited_once_with("token")
