from custom_components.yandex_station.core.yandex_quasar import Dispatcher


def test_dispatch_unsubscribe():
    dispatcher = Dispatcher()
    received = []

    def first(message):
        received.append("first")
        unsubscribe()

    def second(message):
        received.append("second")

    unsubscribe = dispatcher.subscribe_update("device", first)
    unsubscribe2 = dispatcher.subscribe_update("device", second)
    dispatcher.dispatch_update("device", {})
    assert received == ["first", "second"]

    unsubscribe()
    unsubscribe2()
    assert dispatcher.dispatcher == {}


def test_dispatch_callback_error():
    dispatcher = Dispatcher()
    received = []

    def broken(message):
        raise ValueError("Invalid state")

    dispatcher.subscribe_update("device", broken)
    dispatcher.subscribe_update("device", received.append)

    dispatcher.dispatch_update("device", {"state": "online"})
    assert received == [{"state": "online"}]
