"""Station alarms exposed as a Home Assistant calendar."""

import logging
from collections.abc import Awaitable
from datetime import datetime, timedelta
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


class YandexAlarmCalendar(CalendarEntity):
    _attr_has_entity_name = True
    _attr_translation_key = "alarms"
    _attr_entity_registry_enabled_default = False
    _attr_supported_features = (
        CalendarEntityFeature.CREATE_EVENT
        | CalendarEntityFeature.UPDATE_EVENT
        | CalendarEntityFeature.DELETE_EVENT
    )

    def __init__(self, coordinator, device: dict) -> None:
        self.cloud = coordinator.cloud
        self.device = device
        self.device_id = device["quasar_info"]["device_id"]
        self.events: list[CalendarEvent] = []
        self._attr_unique_id = f"{self.device_id}_calendar"
        self._attr_device_info = get_device_info(coordinator, device)

    @property
    def zone(self) -> ZoneInfo:
        return ZoneInfo(self.hass.config.time_zone)

    @property
    def event(self) -> CalendarEvent | None:
        now = datetime.now(self.zone)
        for event in self.events:
            if event.summary != DISABLED and event.end > now:
                return event
        return None

    async def async_added_to_hass(self) -> None:
        await super().async_added_to_hass()
        await self.async_update()

    async def async_update(self) -> None:
        if not self.enabled:
            return

        try:
            alarms = await self.cloud.alarm.get(self.device_id)
            zone = self.zone
            events = [alarm_to_event(alarm, zone) for alarm in alarms]
            self.events = sorted(events, key=lambda event: event.start)
            self._attr_available = True
        except Exception:
            _LOGGER.debug("Cannot fetch station alarms", exc_info=True)
            self._attr_available = False

    async def async_get_events(
        self, hass: HomeAssistant, start_date: datetime, end_date: datetime
    ) -> list[CalendarEvent]:
        return [e for e in self.events if e.start < end_date and e.end > start_date]

    async def async_create_event(self, **kwargs) -> None:
        await self.async_update_event("", kwargs)

    async def async_update_event(self, uid: str, event: dict, **kwargs) -> None:
        if kwargs.get("recurrence_id"):
            raise ServiceValidationError("Edit the entire repeating alarm")

        await self._change_alarm(
            self.cloud.alarm.set(self.device, event_to_alarm(event, self.zone, uid))
        )

    async def async_delete_event(self, uid: str, **kwargs) -> None:
        if kwargs.get("recurrence_id"):
            raise ServiceValidationError("Delete the entire repeating alarm")

        await self._change_alarm(self.cloud.alarm.cancel(self.device_id, uid))

    async def _change_alarm(self, request: Awaitable[None]) -> None:
        try:
            await request
        except Exception as exc:
            raise HomeAssistantError("Cloud command failed") from exc

        await self.async_update_ha_state(force_refresh=True)


def alarm_to_event(alarm: dict, zone: ZoneInfo) -> CalendarEvent:
    enabled = alarm["enabled"]
    time = datetime.strptime(alarm["time"], "%H:%M").time()
    rule = None

    if recurring := alarm.get("recurring"):
        days = [RRULE_DAYS[DAYS.index(day)] for day in recurring["days_of_week"]]
        rule = "FREQ=WEEKLY;BYDAY=" + ",".join(days)

        now = datetime.now(zone)
        start = datetime.combine(now.date() - timedelta(days=7), time, zone)
        recurrence = rrulestr(rule, dtstart=start)
        dt = recurrence.after(now) if enabled else recurrence.before(now)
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
        alarm["recurring"] = {
            "days_of_week": [DAYS[RRULE_DAYS.index(day)] for day in days]
        }
    except (KeyError, ValueError) as exc:
        raise ServiceValidationError(
            "Only daily and weekly alarms are supported"
        ) from exc
    return alarm
