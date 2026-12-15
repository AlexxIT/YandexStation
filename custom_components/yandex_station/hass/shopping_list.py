"""Compatibility for media_content_id: update, using the HA To-do API."""
import re

from homeassistant.helpers import entity_registry as er

from .todo_list import shopping_sync as todo_sync

RE_SHOPPING = re.compile(r"^\d+\) (.+)$", re.MULTILINE)


async def shopping_sync(hass, quasar):
    candidates = [
        entry.entity_id
        for entry in er.async_get(hass).entities.values()
        if entry.platform == "shopping_list"
        and entry.entity_id.startswith("todo.")
        and entry.disabled_by is None
    ]
    if len(candidates) != 1:
        raise ValueError("Expected one enabled Shopping List entity; specify todo.* explicitly")
    await todo_sync(hass, quasar, candidates[0])
