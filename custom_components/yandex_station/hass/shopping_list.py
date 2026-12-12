"""Compatibility for media_content_id: update, using the HA To-do API."""
import re

RE_SHOPPING = re.compile(r"^\d+\) (.+)$", re.MULTILINE)

from .todo_list import shopping_sync as todo_sync


async def shopping_sync(hass, quasar):
    await todo_sync(hass, quasar, "todo.shopping_list")