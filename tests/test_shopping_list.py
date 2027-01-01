import asyncio
from unittest.mock import Mock

from custom_components.yandex_station.hass.shopping_list import shopping_sync


class FakeGlagol:
    def __init__(self, *items: str):
        self.items = list(items)

    async def send_cloud(self, text: str) -> dict:
        if text.startswith("Удали из списка покупок "):
            self.items.remove(text[24:])
        elif text.startswith("Добавь в список покупок "):
            self.items.append(text[24:])
        elif not self.items:
            return {"text": "Ваш список покупок пуст."}
        rows = [f"{i}) {item}" for i, item in enumerate(self.items, 1)]
        return {"text": "\n".join(["В вашем списке покупок лежит:"] + rows)}


def sync(glagol, items: list[dict]) -> list[str]:
    data = Mock(items=items)
    hass = Mock()
    hass.config_entries.async_entries.return_value = [Mock(runtime_data=data)]
    asyncio.run(shopping_sync(hass, glagol))
    return [i["name"] for i in data.items]


def test_shopping_sync():
    completed = [f"товар {i}" for i in range(30)]
    glagol = FakeGlagol(*completed, "сыр", "сыр 100 г")
    items = [{"id": "alice", "name": i, "complete": True} for i in completed + ["сыр"]]
    items += [{"id": "1", "name": "хлеб", "complete": False}]

    assert sync(glagol, items) == glagol.items == ["сыр 100 г", "хлеб"]


def test_shopping_sync_wrong_answer():
    async def send_cloud(text: str) -> dict:
        return {"text": "Окей, поехали."}

    items = [{"id": "alice", "name": "сыр", "complete": False}]
    assert sync(Mock(send_cloud=send_cloud), items) == ["сыр"]
