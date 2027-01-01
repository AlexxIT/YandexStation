import logging
import re

from homeassistant.core import HomeAssistant
from homeassistant.helpers.storage import Store

from ..core.yandex_glagol import YandexGlagol
from .shopping_list import shopping_get

_LOGGER = logging.getLogger(__package__)

RE_TODO = re.compile(r"^\d+\) (.+)$", re.MULTILINE)

STORE_VERSION = 1
STORE_KEY = "yandex_station.todo"


async def get_todo_items(hass: HomeAssistant, entity_id: str) -> list[dict]:
    response = await hass.services.async_call(
        "todo",
        "get_items",
        {"entity_id": entity_id},
        blocking=True,
        return_response=True,
    )

    if not response:
        return []

    data = response.get(entity_id)

    if not data:
        return []

    return data.get("items", [])


def todo_for_remove(
    todo_items: list[dict], alice_data: str, previous_alice_items: set[str]
) -> list[str]:
    alice_items = RE_TODO.findall(alice_data)

    current_todo_items = {
        item.get("summary") for item in todo_items if item.get("summary")
    }

    for_remove = []

    # Помечены как завершенные
    for item in todo_items:
        summary = item.get("summary")
        if summary and item.get("status") == "completed" and summary in alice_items:
            for_remove.append(summary)

    # Удалены пользователем из ToDo
    for summary in previous_alice_items - current_todo_items:
        if summary in alice_items:
            for_remove.append(summary)

    return for_remove


async def todo_for_add(
    todo_items: list[dict], alice_data: str, previous_alice_items: set[str]
) -> list[str]:
    alice_items = set(RE_TODO.findall(alice_data))

    result = []

    for item in todo_items:
        status = item.get("status", "needs_action")
        summary = item.get("summary")

        if status == "completed" or not summary:
            continue

        # Элемент уже есть у Алисы
        if summary in alice_items:
            continue

        # Раньше был у Алисы, но пользователь удалил
        if summary in previous_alice_items:
            continue

        result.append(summary)

    return result


async def todo_save(hass: HomeAssistant, entity_id: str, alice_data: str) -> None:
    alice_items = set(RE_TODO.findall(alice_data))

    items = await get_todo_items(hass, entity_id)

    existing = {item.get("summary"): item for item in items if item.get("summary")}

    # Удаляем отсутствующие
    for summary, item in existing.items():
        if summary not in alice_items:
            uid = item.get("uid") or item.get("id") or item.get("item_id")

            if uid:
                try:
                    await hass.services.async_call(
                        "todo",
                        "remove_item",
                        {"entity_id": entity_id, "item": uid},
                        blocking=True,
                    )
                except Exception:
                    _LOGGER.exception("Failed to remove todo item: %s", summary)

    # Добавляем новые
    for summary in alice_items:
        if summary not in existing:
            try:
                await hass.services.async_call(
                    "todo",
                    "add_item",
                    {"entity_id": entity_id, "item": summary},
                    blocking=True,
                )
            except Exception:
                _LOGGER.exception("Failed to add todo item: %s", summary)


async def shopping_sync(
    hass: HomeAssistant, glagol: YandexGlagol, entity_id: str
) -> None:
    try:
        # Элементы из списка Home Assistant
        items = await get_todo_items(hass, entity_id)

        text = await shopping_get(glagol)

        store = Store(hass, STORE_VERSION, STORE_KEY)
        store_data = await store.async_load() or {}

        # Элементы ранее синхронизированные с алисой
        previous_alice_items = set(store_data.get(entity_id) or [])

        for_remove = todo_for_remove(items, text, previous_alice_items)
        for_add = await todo_for_add(items, text, previous_alice_items)

        # Удаляем выполненные и добавляем новые элементы по одному
        for item in for_remove:
            await glagol.send_cloud(f"Удали из списка покупок {item}")
        for item in for_add:
            await glagol.send_cloud(f"Добавь в список покупок {item}")

        if for_remove or for_add:
            text = await shopping_get(glagol)

        # Сохраняем изменения из Алисы в ToDo
        await todo_save(hass, entity_id, text)

        # Обновляем Store
        current_alice_items = set(RE_TODO.findall(text))
        store_data[entity_id] = current_alice_items
        await store.async_save(store_data)

    except Exception as e:
        _LOGGER.error("todo_sync", exc_info=e)
