"""Alice shopping list exposed as a Home Assistant to-do list."""

import logging
import re
from datetime import timedelta
from typing import Any

from homeassistant.components.todo import (
    TodoItem,
    TodoItemStatus,
    TodoListEntity,
    TodoListEntityFeature,
)
from homeassistant.exceptions import HomeAssistantError, ServiceValidationError

from .api.quasar import YandexQuasar
from .api.quasar.alice import QuasarAlice
from .hass.account import get_account_device_info

_LOGGER = logging.getLogger(__name__)

SCAN_INTERVAL = timedelta(minutes=15)
PARALLEL_UPDATES = 1

QUERY = "Что в списке покупок"
EMPTY = re.compile(
    r"(?:(?:ваш )?список покупок (?:пока )?пуст|"
    r"в (?:вашем )?списке покупок (?:пока )?ничего нет)[.!]?",
    re.IGNORECASE,
)
HEADER = re.compile(
    r"в (?:вашем )?списке покупок (?:сейчас )?(?:лежит |лежат )?"
    r"([1-9][0-9]*) товар(?:а|ов)?:?",
    re.IGNORECASE,
)


async def async_setup_entry(hass, entry, async_add_entities):
    account = entry.runtime_data
    if account.session.x_token and isinstance(account.cloud, YandexQuasar):
        async_add_entities([YandexShoppingList(entry.entry_id, account.cloud.alice)])


class YandexShoppingList(TodoListEntity):
    _attr_has_entity_name = True
    _attr_entity_registry_enabled_default = False
    _attr_translation_key = "shopping_list"
    _attr_supported_features = (
        TodoListEntityFeature.CREATE_TODO_ITEM
        | TodoListEntityFeature.UPDATE_TODO_ITEM
        | TodoListEntityFeature.DELETE_TODO_ITEM
    )

    def __init__(self, entry_id: str, alice: QuasarAlice) -> None:
        self.alice = alice
        self._attr_unique_id = entry_id
        self._attr_device_info = get_account_device_info(entry_id)

    async def _refresh(self) -> None:
        names = parse_items(await self.alice.request(QUERY))
        self._attr_todo_items = [
            TodoItem(summary=name, uid=name.casefold(), status=TodoItemStatus.NEEDS_ACTION)
            for name in names
        ]
        self._attr_available = True

    async def async_added_to_hass(self) -> None:
        await super().async_added_to_hass()
        await self.async_update()

    async def async_update(self) -> None:
        if not self.enabled:
            return

        try:
            await self._refresh()
        except Exception:
            _LOGGER.debug("Cannot fetch Alice shopping list", exc_info=True)
            self._attr_available = False

    async def async_create_todo_item(self, item: TodoItem) -> None:
        await self._change(add=item.summary)

    async def async_update_todo_item(self, item: TodoItem) -> None:
        assert item.uid is not None
        if item.status == TodoItemStatus.COMPLETED:
            await self.async_delete_todo_items([item.uid])
        elif item.summary and item.summary.casefold() != item.uid:
            await self._change(add=item.summary, remove=[item.uid])

    async def async_delete_todo_items(self, uids: list[str]) -> None:
        await self._change(remove=uids)

    async def _change(
        self, add: str | None = None, remove: list[str] | None = None
    ) -> None:
        names = {item.uid: item.summary for item in self.todo_items or []}
        if add and remove and add.casefold() in names:
            raise ServiceValidationError("An item with this name already exists")

        try:
            if add:
                await self.alice.request(f"Добавь в список покупок {add}")

            # HA refreshes polling entities after service calls. Only renaming
            # needs an extra refresh, before removing the old item.
            if add and remove:
                await self._refresh()
                if not any(item.uid == add.casefold() for item in self.todo_items or []):
                    raise HomeAssistantError("Alice did not confirm the new item")

            for uid in dict.fromkeys(remove or []):
                await self.alice.request(f"Удали из списка покупок {names.get(uid, uid)}")
        except Exception as exc:
            self._attr_available = False
            self.async_write_ha_state()
            raise HomeAssistantError("Alice shopping list command failed") from exc


def parse_items(payload: dict[str, Any]) -> list[str]:
    response = payload["response"]
    cards = [response.get("card") or {}, *response.get("cards", [])]
    for card in cards:
        body = card.get("body") or {}
        if isinstance(body, dict) and body.get("log_id") == "shopping_list_card":
            names = [
                next(
                    child["text"]
                    for container in item["items"]
                    if container.get("type") == "container"
                    for child in container["items"]
                    if child.get("type") == "shoppingListItemTitle"
                )
                for item in body["states"][0]["div"]["items"]
            ]
            break
    else:
        text = next((card["text"] for card in cards if card.get("text")), "").strip()
        if EMPTY.fullmatch(text):
            return []

        lines = text.splitlines()
        names = re.findall(r"^\d+\) (.+)$", text, re.MULTILINE)
        header = HEADER.fullmatch(lines[0]) if lines else None
        if not names or not (
            (header and int(header[1]) == len(names))
            or lines[0].casefold() == "вот что сейчас в вашем списке покупок:"
        ):
            raise ValueError("Alice did not return a shopping list")

    # Names are also used as UIDs.
    if len({name.casefold() for name in names}) != len(names):
        raise ValueError("Duplicate Alice shopping items")

    return names
