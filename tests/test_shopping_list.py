"""Tests for the cloud Alice shopping list entity."""

import unittest
from types import SimpleNamespace
from unittest.mock import AsyncMock, Mock

from homeassistant.components.todo import TodoItem, TodoItemStatus
from homeassistant.exceptions import HomeAssistantError, ServiceValidationError

from custom_components.yandex_station.todo import QUERY, SCAN_INTERVAL, YandexShoppingList, parse_items


def card(*names):
    return {
        "response": {
            "card": {"text": "Вот что сейчас в вашем списке покупок:"},
            "cards": [{
                "type": "div2_card",
                "body": {
                    "log_id": "shopping_list_card",
                    "states": [{
                        "div": {
                            "type": "shoppingList",
                            "items": [
                                {"type": "shoppingListItem", "items": [
                                    {"type": "shoppingListItemNumber", "text": str(i)},
                                    {"type": "container", "items": [
                                        {"type": "shoppingListItemTitle", "text": name},
                                    ]},
                                ]}
                                for i, name in enumerate(names, 1)
                            ],
                        },
                    }],
                },
            }],
        }
    }



class ShoppingTests(unittest.IsolatedAsyncioTestCase):
    def make_entity(self, *names):
        self.remote = list(names)
        self.ignore_commands = False

        async def request(text):
            if text == QUERY:
                return card(*self.remote)
            if not self.ignore_commands:
                if text.startswith("Добавь в список покупок "):
                    self.remote.append(text.removeprefix("Добавь в список покупок ").capitalize())
                elif text.startswith("Удали из списка покупок "):
                    self.remote.remove(text.removeprefix("Удали из списка покупок "))
            return {}

        self.alice = SimpleNamespace(request=AsyncMock(side_effect=request))
        self.entity = YandexShoppingList("account", self.alice)
        self.entity.async_write_ha_state = Mock()

    def test_interval(self):
        self.assertEqual(SCAN_INTERVAL.total_seconds(), 900)

    def test_parse(self):
        self.assertEqual(parse_items(card("Хлеб", "Молоко")), ["Хлеб", "Молоко"])
        self.assertEqual(parse_items(card()), [])
        for text, expected in (
            ("В списке покупок 2 товара:\n1) Хлеб\n2) Молоко", ["Хлеб", "Молоко"]),
            ("Ваш список покупок пуст.", []),
        ):
            self.assertEqual(parse_items({"response": {"card": {"text": text}}}), expected)
        for text in (
            "Вот что сейчас в вашем списке покупок:",
            "Не удалось открыть список покупок",
            "В списке покупок 2 товара:\n1) Хлеб",
        ):
            with self.assertRaises(ValueError):
                parse_items({"response": {"card": {"text": text}}})
        with self.assertRaises(ValueError):
            parse_items(card("Хлеб", "хлеб"))

    async def test_poll_and_create(self):
        self.make_entity("Молоко")
        await self.entity.async_update()
        self.assertEqual(self.entity.todo_items[0].uid, "молоко")

        self.alice.request.reset_mock()
        await self.entity.async_create_todo_item(TodoItem(summary="хлеб"))
        self.assertEqual(self.alice.request.await_count, 1)
        await self.entity.async_update()  # Home Assistant refreshes after the action.
        self.assertEqual([i.summary for i in self.entity.todo_items], ["Молоко", "Хлеб"])
        self.remote.reverse()
        await self.entity.async_update()
        self.assertEqual([i.uid for i in self.entity.todo_items], ["хлеб", "молоко"])

    async def test_complete_and_delete(self):
        self.make_entity("Молоко", "Хлеб", "Сыр")
        await self.entity.async_update()
        await self.entity.async_update_todo_item(
            TodoItem(uid="молоко", summary="Молоко", status=TodoItemStatus.COMPLETED)
        )
        self.assertEqual(self.remote, ["Хлеб", "Сыр"])
        await self.entity.async_update()
        await self.entity.async_delete_todo_items(["сыр", "хлеб"])
        await self.entity.async_update()
        self.assertEqual(self.entity.todo_items, [])

    async def test_rename(self):
        self.make_entity("Молоко")
        await self.entity.async_update()
        await self.entity.async_update_todo_item(TodoItem(uid="молоко", summary="Сыр"))
        self.assertEqual(self.remote, ["Сыр"])
        await self.entity.async_update()
        self.assertEqual(self.entity.todo_items[0].uid, "сыр")

    async def test_failed_rename_keeps_old_item(self):
        self.make_entity("Молоко")
        await self.entity.async_update()
        self.ignore_commands = True
        with self.assertRaises(HomeAssistantError):
            await self.entity.async_update_todo_item(TodoItem(uid="молоко", summary="Сыр"))
        self.assertEqual(self.remote, ["Молоко"])
        self.assertFalse(self.entity.available)

    async def test_rename_existing(self):
        self.make_entity("Молоко", "Сыр")
        await self.entity.async_update()
        with self.assertRaises(ServiceValidationError):
            await self.entity.async_update_todo_item(TodoItem(uid="молоко", summary="Сыр"))
        self.assertEqual(self.remote, ["Молоко", "Сыр"])

    async def test_invalid_reply_preserves_items(self):
        self.make_entity("Молоко")
        await self.entity.async_update()
        self.alice.request.side_effect = None
        self.alice.request.return_value = {"response": {"card": {"text": "Ошибка"}}}
        await self.entity.async_update()
        self.assertFalse(self.entity.available)
        self.assertEqual(self.entity.todo_items[0].summary, "Молоко")
