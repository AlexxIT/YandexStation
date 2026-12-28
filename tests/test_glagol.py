import asyncio

from custom_components.yandex_station.core.yandex_glagol import YandexGlagol


def test_waiters():
    async def test():
        first = YandexGlagol(None, {"name": "First"})
        second = YandexGlagol(None, {"name": "Second"})
        first.waiters["request"] = asyncio.get_running_loop().create_future()

        assert second.waiters == {}

    asyncio.run(test())
