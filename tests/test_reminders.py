"""Alice reminder RPC and calendar tests."""

from copy import deepcopy
from datetime import datetime, timedelta
from types import SimpleNamespace
from unittest import IsolatedAsyncioTestCase
from unittest.mock import AsyncMock, MagicMock, Mock, patch
from zoneinfo import ZoneInfo

from homeassistant.exceptions import HomeAssistantError, ServiceValidationError

from custom_components.yandex_station import calendar
from custom_components.yandex_station.api.quasar import YandexQuasar
from custom_components.yandex_station.api.quasar.alarm import ALARM_BASE, ALARM_HEADERS
from custom_components.yandex_station.api.session import YandexSession

ZONE = ZoneInfo("Europe/Moscow")
NOW = datetime(2027, 1, 4, 6, 0, tzinfo=ZONE)

REMINDER = {
    "id": "reminder",
    "text": "Сходить за хлебом",
    "trigger_policy": {"single_trigger_policy": {"datetime": "2027-01-03T14:00:00"}},
    "play_settings": {
        "send_push": {"state": "Disabled"},
        "play_location": {"selected_devices": {"selected_device_ids": ["station"]}},
    },
}

NAMES = {"station": "Кухня", "second": "Зал"}


class FrozenDatetime(datetime):
    @classmethod
    def now(cls, tz=None):
        return NOW.astimezone(tz) if tz else NOW.replace(tzinfo=None)


class TestReminders(IsolatedAsyncioTestCase):
    async def test_rpc(self):
        session = Mock()
        cloud = YandexQuasar(YandexSession(session, x_token="test"))
        cloud.csrf_token = "csrf"
        response = Mock(
            status=200, json=AsyncMock(return_value={"reminders": [REMINDER]})
        )
        context = MagicMock()
        context.__aenter__.return_value = response
        session.request.return_value = context

        self.assertEqual(await cloud.alarm.get_reminders(), [REMINDER])
        self.assertEqual(
            session.request.call_args.args, ("GET", f"{ALARM_BASE}/get_reminders")
        )
        self.assertEqual(session.request.call_args.kwargs["headers"], ALARM_HEADERS)
        self.assertNotIn("json", session.request.call_args.kwargs)

        response.json.return_value = {}
        new = {k: v for k, v in REMINDER.items() if k != "id"}
        for path, data in (("create_reminder", new), ("update_reminder", REMINDER)):
            await cloud.alarm.set_reminder(data)
            self.assertEqual(
                session.request.call_args.args, ("POST", f"{ALARM_BASE}/{path}")
            )
            self.assertEqual(session.request.call_args.kwargs["json"], data)

        await cloud.alarm.cancel_reminder("reminder")
        self.assertEqual(
            session.request.call_args.args, ("POST", f"{ALARM_BASE}/cancel_reminders")
        )
        self.assertEqual(
            session.request.call_args.kwargs["json"],
            {"cancel_selected": {"reminder_ids": ["reminder"]}},
        )

    def test_conversion_and_delivery(self):
        event = calendar.reminder_to_event(REMINDER, ZONE, NAMES)
        self.assertEqual(event.start, datetime(2027, 1, 3, 14, tzinfo=ZONE))
        self.assertEqual(event.end, event.start + timedelta(minutes=1))
        self.assertEqual(event.summary, REMINDER["text"])
        self.assertEqual(event.location, "Кухня")
        data = {
            "dtstart": event.start,
            "summary": event.summary,
            "location": event.location,
        }
        self.assertEqual(
            calendar.event_to_reminder(data, ZONE, NAMES, REMINDER), REMINDER
        )

        data["location"] = "Зал, Кухня"
        new = calendar.event_to_reminder(data, ZONE, NAMES)
        self.assertNotIn("id", new)
        self.assertEqual(
            new["play_settings"],
            {
                "send_push": {"state": "Disabled"},
                "play_location": {
                    "selected_devices": {"selected_device_ids": ["second", "station"]}
                },
            },
        )
        data.pop("location")
        self.assertEqual(
            calendar.event_to_reminder(data, ZONE, NAMES)["play_settings"],
            {"send_push": {"state": "Enabled"}},
        )
        data["location"] = "unknown"
        with self.assertRaises(ServiceValidationError):
            calendar.event_to_reminder(data, ZONE, NAMES)
        with self.assertRaises(ServiceValidationError):
            calendar.event_to_reminder({**data, "dtstart": NOW.date()}, ZONE, NAMES)

    async def test_calendar(self):
        coordinator = Mock()
        coordinator.devices = {
            "device": {"name": "Кухня", "quasar_info": {"device_id": "station"}}
        }
        entity = calendar.YandexReminderCalendar(coordinator, "account")
        entity.hass = SimpleNamespace(config=SimpleNamespace(time_zone=str(ZONE)))
        entity.async_update_ha_state = AsyncMock()
        weekly = {
            **deepcopy(REMINDER),
            "id": "weekly",
            "trigger_policy": {
                "weekdays_trigger_policy": {
                    "day_of_week": ["Monday", "Wednesday"],
                    "time": "07:00:00",
                }
            },
        }
        archived = {
            **weekly,
            "id": "archive",
            "properties": {
                "archived_property": {"manual_archived_datetime": "2027-01-01T10:00:00"}
            },
        }
        entity.cloud.alarm.get_reminders = AsyncMock(
            return_value=[REMINDER, weekly, archived]
        )
        entity.cloud.alarm.set_reminder = AsyncMock()
        entity.cloud.alarm.cancel_reminder = AsyncMock()

        with patch.object(calendar, "datetime", FrozenDatetime):
            await entity.async_added_to_hass()
            self.assertEqual(entity.event.uid, "weekly")
        self.assertTrue(entity.available)
        self.assertFalse(entity.entity_registry_enabled_default)
        self.assertEqual(entity.unique_id, "account_reminders")

        events = await entity.async_get_events(
            entity.hass, NOW, NOW + timedelta(days=8)
        )
        self.assertEqual([e.start.day for e in events], [4, 6, 11])
        self.assertEqual([e.uid for e in events], ["weekly"] * 3)
        entity.cloud.alarm.get_reminders.assert_awaited_once()

        data = {"dtstart": events[0].start, "summary": "Хлеб", "rrule": events[0].rrule}
        await entity.async_update_event("weekly", data)
        entity.cloud.alarm.set_reminder.assert_awaited_once_with(
            {**weekly, "text": "Хлеб"}
        )
        entity.async_update_ha_state.assert_awaited_once_with(force_refresh=True)
        with self.assertRaises(ServiceValidationError):
            await entity.async_delete_event(
                "weekly", recurrence_id=events[0].recurrence_id
            )
        await entity.async_delete_event("weekly")
        entity.cloud.alarm.cancel_reminder.assert_awaited_once_with("weekly")

        entity.cloud.alarm.get_reminders.side_effect = RuntimeError("Cloud down")
        await entity.async_update()
        self.assertFalse(entity.available)
        self.assertEqual(len(entity.events), 2)
        entity.cloud.alarm.cancel_reminder.side_effect = RuntimeError("Cloud down")
        with self.assertRaises(HomeAssistantError):
            await entity.async_delete_event("weekly")
