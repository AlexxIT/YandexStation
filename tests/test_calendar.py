import os
import time
from datetime import datetime, timedelta

import pytest
from dateutil.rrule import rrule

from custom_components.yandex_station import calendar


@pytest.fixture
def freeze_time(monkeypatch):
    original_timezone = os.environ.get("TZ")

    def freeze(value, timezone="UTC"):
        monkeypatch.setenv("TZ", timezone)
        time.tzset()
        now = datetime.fromisoformat(value)

        class FrozenDatetime(datetime):
            @classmethod
            def now(cls, tz=None):
                return now.astimezone(tz) if tz else now

        monkeypatch.setattr(calendar, "datetime", FrozenDatetime)

    yield freeze
    if original_timezone is None:
        os.environ.pop("TZ", None)
    else:
        os.environ["TZ"] = original_timezone
    time.tzset()


@pytest.mark.parametrize(
    "now,day,enabled,expected",
    [
        ("2026-10-27T06:59:00", "Tuesday", True, "2026-10-27T07:00:00"),
        ("2026-10-27T07:01:00", "Tuesday", True, "2026-11-03T07:00:00"),
        ("2026-10-27T06:59:00", "Tuesday", False, "2026-10-20T07:00:00"),
        ("2026-10-27T07:01:00", "Tuesday", False, "2026-10-27T07:00:00"),
        ("2026-10-27T07:00:00", "Tuesday", True, "2026-11-03T07:00:00"),
        ("2026-10-27T07:00:00", "Tuesday", False, "2026-10-20T07:00:00"),
        ("2026-10-27T12:00:00", "Sunday", True, "2026-11-01T07:00:00"),
        ("2026-10-27T12:00:00", "Sunday", False, "2026-10-25T07:00:00"),
        ("2026-12-31T12:00:00", "Friday", True, "2027-01-01T07:00:00"),
        ("2027-01-01T06:00:00", "Thursday", False, "2026-12-31T07:00:00"),
        ("2024-02-28T12:00:00", "Thursday", True, "2024-02-29T07:00:00"),
        ("2024-03-01T12:00:00", "Thursday", False, "2024-02-29T07:00:00"),
    ],
)
def test_weekly_alarm(freeze_time, now, day, enabled, expected):
    freeze_time(now)
    alarm = {
        "alarm_id": "weekly",
        "time": "07:00",
        "enabled": enabled,
        "recurring": {"days_of_week": [day]},
    }

    event = calendar.alarm_to_event(alarm)

    assert event.start == datetime.fromisoformat(expected).astimezone()
    assert event.end == event.start + timedelta(minutes=1)
    assert event.summary == ("Будильник" if enabled else "Выключен")
    assert event.uid == "weekly"
    assert (
        event.rrule
        == "FREQ=WEEKLY;BYDAY=" + calendar.DAYS_EVENT[calendar.DAYS_ALARM.index(day)]
    )


@pytest.mark.parametrize(
    "enabled,expected",
    [(True, "2026-10-28T07:00:00"), (False, "2026-10-26T07:00:00")],
)
def test_multiple_weekdays(freeze_time, enabled, expected):
    freeze_time("2026-10-27T12:00:00")
    event = calendar.alarm_to_event(
        {
            "alarm_id": "weekdays",
            "time": "07:00",
            "enabled": enabled,
            "recurring": {"days_of_week": ["Wednesday", "Monday", "Friday"]},
        }
    )
    assert event.start == datetime.fromisoformat(expected).astimezone()
    assert event.rrule == "FREQ=WEEKLY;BYDAY=WE,MO,FR"


@pytest.mark.parametrize(
    "now,enabled,expected",
    [
        ("2026-03-28T12:00:00", True, "2026-03-29T07:00:00+02:00"),
        ("2026-03-30T12:00:00", False, "2026-03-29T07:00:00+02:00"),
        ("2026-10-24T12:00:00", True, "2026-10-25T07:00:00+01:00"),
        ("2026-10-26T12:00:00", False, "2026-10-25T07:00:00+01:00"),
    ],
)
def test_weekly_alarm_across_dst(freeze_time, now, enabled, expected):
    freeze_time(now, "Europe/Madrid")
    event = calendar.alarm_to_event(
        {
            "alarm_id": "dst",
            "time": "07:00",
            "enabled": enabled,
            "recurring": {"days_of_week": ["Sunday"]},
        }
    )
    assert event.start.isoformat() == expected


@pytest.mark.parametrize("enabled", [True, False])
def test_one_off_alarm(freeze_time, enabled):
    freeze_time("2026-10-27T12:00:00")
    event = calendar.alarm_to_event(
        {
            "alarm_id": "one-off",
            "date": "2026-11-01",
            "time": "08:30",
            "enabled": enabled,
        }
    )
    assert event.start == datetime(2026, 11, 1, 8, 30).astimezone()
    assert event.end == event.start + timedelta(minutes=1)
    assert event.summary == ("Будильник" if enabled else "Выключен")
    assert event.uid == "one-off"
    assert event.rrule is None


@pytest.mark.parametrize("enabled", [True, False])
@pytest.mark.parametrize("year", [2026, 2099])
def test_weekly_alarm_search_is_bounded(freeze_time, monkeypatch, enabled, year):
    freeze_time(f"{year}-10-27T12:00:00")
    original_iter = rrule._iter
    occurrences = 0

    def bounded_iter(self):
        nonlocal occurrences
        for occurrence in original_iter(self):
            occurrences += 1
            assert occurrences <= 16, "Weekly alarm search traverses old occurrences"
            yield occurrence

    monkeypatch.setattr(rrule, "_iter", bounded_iter)
    calendar.alarm_to_event(
        {
            "alarm_id": "daily",
            "time": "07:00",
            "enabled": enabled,
            "recurring": {"days_of_week": calendar.DAYS_ALARM},
        }
    )
    assert occurrences > 0
