"""Station calendar alarm conversions and cached events."""

from datetime import datetime, timedelta
from types import SimpleNamespace
from unittest import IsolatedAsyncioTestCase
from unittest.mock import AsyncMock, Mock, patch
from zoneinfo import ZoneInfo

from homeassistant.exceptions import HomeAssistantError, ServiceValidationError

from custom_components.yandex_station import calendar

ZONE = ZoneInfo("Europe/Moscow")
NOW = datetime(2027, 1, 4, 6, 0, tzinfo=ZONE)


class FrozenDatetime(datetime):
    @classmethod
    def now(cls, tz=None):
        return NOW.astimezone(tz) if tz else NOW.replace(tzinfo=None)


class TestCalendar(IsolatedAsyncioTestCase):
    async def test_weekly_alarm(self) -> None:
        alarm = {
            "alarm_id": "weekly",
            "time": "07:00",
            "recurring": {"days_of_week": ["Monday", "Wednesday"]},
        }

        for enabled, expected, summary in (
            (True, datetime(2027, 1, 4, 7, tzinfo=ZONE), "Будильник"),
            (False, datetime(2026, 12, 30, 7, tzinfo=ZONE), "Выключен"),
        ):
            with self.subTest(enabled=enabled):
                data = {**alarm, "enabled": enabled}
                with patch.object(calendar, "datetime", FrozenDatetime):
                    event = calendar.alarm_to_event(data, ZONE)

                self.assertEqual(event.start, expected)
                self.assertEqual(event.end, expected + timedelta(minutes=1))
                self.assertEqual(event.summary, summary)
                self.assertEqual(event.rrule, "FREQ=WEEKLY;BYDAY=MO,WE")

                event_data = {
                    "dtstart": event.start,
                    "summary": event.summary,
                    "rrule": event.rrule,
                }
                self.assertEqual(
                    calendar.event_to_alarm(event_data, ZONE, event.uid), data
                )

    async def test_one_off_alarm(self) -> None:
        alarm = {
            "alarm_id": "single",
            "time": "08:00",
            "date": "2027-01-04",
            "enabled": False,
        }
        event = calendar.alarm_to_event(alarm, ZONE)
        self.assertEqual(event.summary, "Выключен")
        self.assertEqual(event.start, datetime(2027, 1, 4, 8, tzinfo=ZONE))
        data = {"dtstart": event.start, "summary": "Будильник"}
        self.assertEqual(
            calendar.event_to_alarm(data, ZONE, event.uid), {**alarm, "enabled": True}
        )

    async def test_cached_events_and_updates(self) -> None:
        coordinator = Mock()
        coordinator.get_room.return_value = None
        device = {
            "id": "device",
            "name": "Station",
            "quasar_info": {"device_id": "station"},
        }
        entity = calendar.YandexAlarmCalendar(coordinator, device)
        entity.hass = SimpleNamespace(config=SimpleNamespace(time_zone=str(ZONE)))
        entity.async_update_ha_state = AsyncMock()
        alarms = [
            {
                "alarm_id": "weekly",
                "enabled": True,
                "time": "07:00",
                "recurring": {"days_of_week": ["Monday"]},
            },
            {
                "alarm_id": "disabled",
                "enabled": False,
                "time": "06:30",
                "date": "2027-01-04",
            },
        ]
        entity.cloud.alarm.get = AsyncMock(return_value=alarms)
        entity.cloud.alarm.set = AsyncMock()
        entity.cloud.alarm.cancel = AsyncMock()

        with patch.object(calendar, "datetime", FrozenDatetime):
            await entity.async_update()
            self.assertTrue(entity.available)
            self.assertEqual(entity.event.uid, "weekly")

        events = await entity.async_get_events(
            entity.hass, NOW, NOW + timedelta(days=14)
        )
        self.assertEqual([event.uid for event in events], ["disabled", "weekly"])
        self.assertEqual([event.summary for event in events], ["Выключен", "Будильник"])
        entity.cloud.alarm.get.assert_awaited_once_with("station")

        await entity.async_update_event(
            "disabled", {"dtstart": events[0].start, "summary": "Будильник"}
        )
        entity.cloud.alarm.set.assert_awaited_once_with(
            device, {**alarms[1], "enabled": True}
        )
        entity.async_update_ha_state.assert_awaited_once_with(force_refresh=True)

        await entity.async_delete_event("disabled")
        entity.cloud.alarm.cancel.assert_awaited_once_with("station", "disabled")

        entity.cloud.alarm.set.reset_mock()
        await entity.async_create_event(dtstart=events[0].start, summary="Будильник")
        entity.cloud.alarm.set.assert_awaited_once_with(
            device, {**alarms[1], "alarm_id": "", "enabled": True}
        )

        entity.cloud.alarm.get.side_effect = RuntimeError("Cloud down")
        with self.assertLogs(calendar.__name__, level="DEBUG"):
            await entity.async_update()
        self.assertFalse(entity.available)
        self.assertEqual(entity.events, events)

        entity.async_update_ha_state.reset_mock()
        entity.cloud.alarm.cancel.side_effect = RuntimeError("Cloud down")
        with self.assertRaises(HomeAssistantError):
            await entity.async_delete_event("disabled")
        entity.async_update_ha_state.assert_not_awaited()

    async def test_recurrence_validation(self) -> None:
        event = {"dtstart": NOW, "rrule": "FREQ=DAILY", "summary": "Будильник"}
        self.assertEqual(
            calendar.event_to_alarm(event, ZONE)["recurring"]["days_of_week"],
            list(calendar.DAYS),
        )

        for rule in ("FREQ=MONTHLY;BYDAY=MO", "FREQ=WEEKLY;BYDAY=MO;INTERVAL=2"):
            with self.subTest(rule=rule), self.assertRaises(ServiceValidationError):
                calendar.event_to_alarm({**event, "rrule": rule}, ZONE)
