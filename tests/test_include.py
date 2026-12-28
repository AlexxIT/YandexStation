from custom_components.yandex_station.hass.hass_utils import include_capabilities


def test_include_capabilities():
    on = {"type": "devices.capabilities.on_off", "parameters": {}}
    mute = {
        "type": "devices.capabilities.toggle",
        "parameters": {"instance": "mute"},
    }
    volume = {
        "type": "devices.capabilities.range",
        "parameters": {"instance": "volume"},
    }
    device = {"capabilities": [on, mute, volume]}
    types = ("devices.capabilities.on_off", "devices.capabilities.toggle")

    assert list(include_capabilities(device, {}, types)) == []
    assert list(include_capabilities(device, {"capabilities": []}, types)) == []
    config = {"capabilities": ["volume", "mute", "on"]}
    assert list(include_capabilities(device, config, types)) == [on, mute]
