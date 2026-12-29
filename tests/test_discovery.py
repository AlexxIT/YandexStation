import ipaddress
from types import SimpleNamespace
from unittest.mock import Mock, patch

from custom_components.yandex_station.api.discovery import YandexIOListener


def test_discovery_device():
    callback = Mock()
    listener = YandexIOListener(callback)
    service_type = "_yandexio._tcp.local."
    name = "Station._yandexio._tcp.local."
    info = SimpleNamespace(
        addresses=[ipaddress.ip_address("192.0.2.1").packed],
        properties={b"deviceId": b"id", b"platform": b"yandexstation"},
        port=1961,
    )
    zeroconf = SimpleNamespace(get_service_info=Mock(return_value=info))

    listener._zeroconf_handler(zeroconf, service_type, name, None)

    zeroconf.get_service_info.assert_called_once_with(service_type, name)
    callback.assert_called_once_with(
        {
            "device_id": "id",
            "platform": "yandexstation",
            "host": "192.0.2.1",
            "port": 1961,
        }
    )

    callback.reset_mock()
    info.addresses.append(ipaddress.ip_address("192.0.2.2").packed)
    listener._zeroconf_handler(zeroconf, service_type, name, None)
    callback.assert_not_called()

    info.addresses = []
    listener._zeroconf_handler(zeroconf, service_type, name, None)
    callback.assert_not_called()

    zeroconf.get_service_info.return_value = None
    listener._zeroconf_handler(zeroconf, service_type, name, None)
    callback.assert_not_called()


def test_discovery_browser_lifecycle():
    listener = YandexIOListener(Mock())
    zeroconf = Mock()
    with patch(
        "custom_components.yandex_station.api.discovery.ServiceBrowser"
    ) as browser:
        listener.start(zeroconf)
        browser.assert_called_once_with(
            zeroconf, "_yandexio._tcp.local.", handlers=[listener._zeroconf_handler]
        )

        listener.stop()
        browser.return_value.cancel.assert_called_once()
        browser.return_value.zc.close.assert_called_once()
