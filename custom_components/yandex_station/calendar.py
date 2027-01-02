"""Alice alarms and reminders exposed as Home Assistant calendars."""

import logging
from collections.abc import Awaitable
from dataclasses import replace
from datetime import datetime, time, timedelta
from zoneinfo import ZoneInfo

from dateutil.rrule import rrulestr
from homeassistant.components.calendar import (
    CalendarEntity,
    CalendarEntityFeature,
    CalendarEvent,
)
from homeassistant.core import HomeAssistant
from homeassistant.exceptions import HomeAssistantError, ServiceValidationError

from .api.device import get_capability
from .api.quasar_info import is_station
from .hass.account import get_account_device_info
from .hass.entity import get_device_info

_LOGGER = logging.getLogger(__name__)

SCAN_INTERVAL = timedelta(minutes=15)

DAYS = ("Monday", "Tuesday", "Wednesday", "Thursday", "Friday", "Saturday", "Sunday")
RRULE_DAYS = ("MO", "TU", "WE", "TH", "FR", "SA", "SU")
DURATION = timedelta(minutes=1)
ALARM = "devices.capabilities.alarm"
DISABLED = "Выключен"


async def async_setup_entry(hass, entry, async_add_entities):
    account = entry.runtime_data

    if not account.coordinator.quasar:
        return

    async_add_entities(
        YandexAlarmCalendar(account.coordinator, device)
        for device in account.get_devices(entry.options)
        if is_station(device) and get_capability(device, ALARM) is not None
    )

    if account.session.x_token:
        async_add_entities(
            [YandexReminderCalendar(account.coordinator, entry.entry_id)]
        )


class YandexCalendar(CalendarEntity):
    _attr_has_entity_name = True
    _attr_entity_registry_enabled_default = False
    _attr_supported_features = (
        CalendarEntityFeature.CREATE_EVENT
        | CalendarEntityFeature.UPDATE_EVENT
        | CalendarEntityFeature.DELETE_EVENT
    )

    def __init__(self) -> None:
        self.events: list[CalendarEvent] = []

    @property
    def zone(self) -> ZoneInfo:
        return ZoneInfo(self.hass.config.time_zone)

    @property
    def event(self) -> CalendarEvent | None:
        now = datetime.now(self.zone)
        return next((event for event in self.events if event.end > now), None)

    async def async_added_to_hass(self) -> None:
        await super().async_added_to_hass()
        await self.async_update()

    async def async_get_events(
        self, hass: HomeAssistant, start_date: datetime, end_date: datetime
    ) -> list[CalendarEvent]:
        return [e for e in self.events if e.start < end_date and e.end > start_date]

    async def _change(self, request: Awaitable[None]) -> None:
        try:
            await request
        except Exception as exc:
            raise HomeAssistantError("Cloud command failed") from exc

        await self.async_update_ha_state(force_refresh=True)


class YandexAlarmCalendar(YandexCalendar):
    _attr_translation_key = "alarms"

    def __init__(self, coordinator, device: dict) -> None:
        super().__init__()
        self.cloud = coordinator.cloud
        self.device = device
        self.device_id = device["quasar_info"]["device_id"]
        self._attr_unique_id = f"{self.device_id}_calendar"
        self._attr_device_info = get_device_info(coordinator, device)

    @property
    def event(self) -> CalendarEvent | None:
        now = datetime.now(self.zone)
        for event in self.events:
            if event.summary != DISABLED and event.end > now:
                return event
        return None

    async def async_update(self) -> None:
        try:
            alarms = await self.cloud.alarm.get(self.device_id)
            zone = self.zone
            events = [alarm_to_event(alarm, zone) for alarm in alarms]
            self.events = sorted(events, key=lambda event: event.start)
            self._attr_available = True
        except Exception:
            _LOGGER.debug("Cannot fetch station alarms", exc_info=True)
            self._attr_available = False

    async def async_create_event(self, **kwargs) -> None:
        await self.async_update_event("", kwargs)

    async def async_update_event(self, uid: str, event: dict, **kwargs) -> None:
        if kwargs.get("recurrence_id"):
            raise ServiceValidationError("Edit the entire repeating alarm")

        await self._change(
            self.cloud.alarm.set(self.device, event_to_alarm(event, self.zone, uid))
        )

    async def async_delete_event(self, uid: str, **kwargs) -> None:
        if kwargs.get("recurrence_id"):
            raise ServiceValidationError("Delete the entire repeating alarm")

        await self._change(self.cloud.alarm.cancel(self.device_id, uid))


class YandexReminderCalendar(YandexCalendar):
    _attr_translation_key = "reminders"

    def __init__(self, coordinator, entry_id: str) -> None:
        super().__init__()
        self.coordinator = coordinator
        self.cloud = coordinator.cloud
        self.reminders: dict[str, dict] = {}
        self.names: dict[str, str] = {}
        self._attr_unique_id = f"{entry_id}_reminders"
        self._attr_device_info = get_account_device_info(entry_id)

    async def async_update(self) -> None:
        try:
            reminders = await self.cloud.alarm.get_reminders()
            zone = self.zone
            names = {
                info["device_id"]: device["name"]
                for device in self.coordinator.devices.values()
                if (info := device.get("quasar_info")) and info.get("device_id")
            }
            events = []
            for reminder in reminders:
                if event := reminder_to_event(reminder, zone, names):
                    events.append(event)

            self.reminders = {reminder["id"]: reminder for reminder in reminders}
            self.names = names
            self.events = sorted(events, key=lambda event: event.start)
            self._attr_available = True
        except Exception:
            _LOGGER.debug("Cannot fetch Alice reminders", exc_info=True)
            self._attr_available = False

    async def async_get_events(
        self, hass: HomeAssistant, start_date: datetime, end_date: datetime
    ) -> list[CalendarEvent]:
        events = []
        for event in self.events:
            if event.rrule:
                recurrence = rrulestr(event.rrule, dtstart=event.start)
                for start in recurrence.between(
                    start_date - DURATION, end_date, inc=True
                ):
                    if start < end_date and start + DURATION > start_date:
                        events.append(
                            replace(
                                event,
                                start=start,
                                end=start + DURATION,
                                recurrence_id=start.isoformat(),
                            )
                        )
            elif event.start < end_date and event.end > start_date:
                events.append(event)
        return sorted(events, key=lambda event: event.start)

    async def async_create_event(self, **kwargs) -> None:
        await self.async_update_event("", kwargs)

    async def async_update_event(self, uid: str, event: dict, **kwargs) -> None:
        if kwargs.get("recurrence_id"):
            raise ServiceValidationError("Edit the entire repeating reminder")

        if uid and uid not in self.reminders:
            raise ServiceValidationError("Reminder no longer exists")

        reminder = event_to_reminder(
            event, self.zone, self.names, self.reminders.get(uid)
        )
        await self._change(self.cloud.alarm.set_reminder(reminder))

    async def async_delete_event(self, uid: str, **kwargs) -> None:
        if kwargs.get("recurrence_id"):
            raise ServiceValidationError("Delete the entire repeating reminder")

        await self._change(self.cloud.alarm.cancel_reminder(uid))


def alarm_to_event(alarm: dict, zone: ZoneInfo) -> CalendarEvent:
    enabled = alarm["enabled"]
    time = datetime.strptime(alarm["time"], "%H:%M").time()
    rule = None

    if recurring := alarm.get("recurring"):
        dt, rule = weekly_event_start(recurring["days_of_week"], time, zone, enabled)
    else:
        day = datetime.strptime(alarm["date"], "%Y-%m-%d").date()
        dt = datetime.combine(day, time, zone)

    summary = "Будильник" if enabled else DISABLED
    return CalendarEvent(dt, dt + DURATION, summary, uid=alarm["alarm_id"], rrule=rule)


def event_to_alarm(event: dict, zone: ZoneInfo, uid: str = "") -> dict:
    start = event["dtstart"]

    if not isinstance(start, datetime):
        raise ServiceValidationError("An alarm requires a time")

    start = start.astimezone(zone)
    alarm = {
        "enabled": event.get("summary") != DISABLED,
        "alarm_id": uid,
        "time": start.strftime("%H:%M"),
    }

    if not (rule := event.get("rrule")):
        alarm["date"] = start.strftime("%Y-%m-%d")
        return alarm

    alarm["recurring"] = {"days_of_week": rule_to_days(rule)}
    return alarm


def weekly_event_start(days, event_time, zone, enabled=True):
    rule = "FREQ=WEEKLY;BYDAY=" + ",".join(RRULE_DAYS[DAYS.index(day)] for day in days)
    now = datetime.now(zone)
    start = datetime.combine(now.date() - timedelta(days=7), event_time, zone)
    recurrence = rrulestr(rule, dtstart=start)
    return (recurrence.after(now) if enabled else recurrence.before(now)), rule


def rule_to_days(rule: str) -> list[str]:
    try:
        parts = dict(part.split("=", 1) for part in rule.split(";"))
        if parts.pop("INTERVAL", "1") != "1":
            raise ValueError
        weekdays = parts.pop("BYDAY", None)
        if parts == {"FREQ": "DAILY"} and weekdays is None:
            days = RRULE_DAYS
        elif parts == {"FREQ": "WEEKLY"} and weekdays:
            days = weekdays.split(",")
        else:
            raise ValueError
        return [DAYS[RRULE_DAYS.index(day)] for day in days]
    except (KeyError, ValueError) as exc:
        raise ServiceValidationError(
            "Only daily and weekly events are supported"
        ) from exc


def reminder_to_event(
    reminder: dict, zone: ZoneInfo, names: dict[str, str]
) -> CalendarEvent | None:
    if ((reminder.get("properties") or {}).get("archived_property") or {}).get(
        "manual_archived_datetime"
    ):
        return None

    policy = reminder["trigger_policy"]
    rule = None
    if single := policy.get("single_trigger_policy"):
        start = datetime.fromisoformat(single["datetime"])
        start = start.astimezone(zone) if start.tzinfo else start.replace(tzinfo=zone)
    elif weekly := policy.get("weekdays_trigger_policy"):
        start, rule = weekly_event_start(
            weekly["day_of_week"], time.fromisoformat(weekly["time"]), zone
        )
    else:
        return None

    return CalendarEvent(
        start,
        start + DURATION,
        reminder["text"],
        uid=reminder["id"],
        rrule=rule,
        location=reminder_location(reminder, names) or None,
    )


def reminder_location(reminder: dict, names: dict[str, str]) -> str:
    settings = reminder.get("play_settings") or {}
    devices = (settings.get("play_location") or {}).get("selected_devices") or {}
    return ", ".join(
        names.get(device_id, device_id)
        for device_id in devices.get("selected_device_ids", [])
    )


def event_to_reminder(
    event: dict, zone: ZoneInfo, names: dict[str, str], existing: dict | None = None
) -> dict:
    start = event["dtstart"]
    if not isinstance(start, datetime):
        raise ServiceValidationError("A reminder requires a time")

    start = start.astimezone(zone)
    if rule := event.get("rrule"):
        policy = {
            "weekdays_trigger_policy": {
                "day_of_week": rule_to_days(rule),
                "time": start.strftime("%H:%M:%S"),
            }
        }
    else:
        policy = {
            "single_trigger_policy": {"datetime": start.strftime("%Y-%m-%dT%H:%M:%S")}
        }

    reminder = {
        "text": event["summary"],
        "trigger_policy": policy,
        "play_settings": {"send_push": {"state": "Enabled"}},
    }
    if existing is not None:
        reminder["id"] = existing["id"]
        reminder["play_settings"] = (
            existing.get("play_settings") or reminder["play_settings"]
        )

    # The optional calendar location names the stations that play the reminder.
    # Preserve the original delivery settings unless the location is changed.
    if "location" in event and (event["location"] or "") != reminder_location(
        existing or {}, names
    ):
        ids = []
        for name in filter(
            None, (part.strip() for part in (event["location"] or "").split(","))
        ):
            matches = [uid for uid, title in names.items() if name in (uid, title)]
            if len(matches) != 1:
                raise ServiceValidationError(f"Unknown or ambiguous station: {name}")
            ids.append(matches[0])

        reminder["play_settings"] = {
            "send_push": {"state": "Disabled" if ids else "Enabled"}
        }
        if ids:
            reminder["play_settings"]["play_location"] = {
                "selected_devices": {"selected_device_ids": list(dict.fromkeys(ids))}
            }
    return reminder
