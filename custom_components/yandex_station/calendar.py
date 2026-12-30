"""Station alarms exposed as a Home Assistant calendar."""

from datetime import datetime, timedelta
from zoneinfo import ZoneInfo

from aiohttp import ClientError
from homeassistant.components.calendar import (
    CalendarEntity,
    CalendarEntityFeature,
    CalendarEvent,
)
from homeassistant.exceptions import HomeAssistantError, ServiceValidationError

from .api.session import InvalidAuth
from .hass.entity import get_capability
from .station.entity import is_station, station_device_info

SCAN_INTERVAL = timedelta(minutes=5)
DAYS = ("Monday", "Tuesday", "Wednesday", "Thursday", "Friday", "Saturday", "Sunday")
RRULE_DAYS = ("MO", "TU", "WE", "TH", "FR", "SA", "SU")
DURATION = timedelta(minutes=1)
ALARM = "devices.capabilities.alarm"


def alarm_events(alarms, start, end, zone):
    events = []
    start = start.astimezone(zone)
    end = end.astimezone(zone)

    for alarm in alarms:
        if not alarm.get("enabled"):
            continue

        time = datetime.strptime(alarm["time"], "%H:%M").time()
        recurring = alarm.get("recurring")

        if recurring:
            days = recurring["days_of_week"]
            rule = "FREQ=WEEKLY;BYDAY=" + ",".join(
                RRULE_DAYS[DAYS.index(day)] for day in days
            )
            day = (start - DURATION).date()

            while day <= end.date():
                if DAYS[day.weekday()] in days:
                    dt = datetime.combine(day, time, zone)
                    if dt < end and dt + DURATION > start:
                        events.append(
                            CalendarEvent(
                                dt,
                                dt + DURATION,
                                "Alarm",
                                uid=alarm["alarm_id"],
                                rrule=rule,
                            )
                        )

                day += timedelta(days=1)
        else:
            day = datetime.strptime(alarm["date"], "%Y-%m-%d").date()
            dt = datetime.combine(day, time, zone)

            if dt < end and dt + DURATION > start:
                events.append(
                    CalendarEvent(dt, dt + DURATION, "Alarm", uid=alarm["alarm_id"])
                )

    return sorted(events, key=lambda event: event.start)


def event_to_alarm(event, zone, uid=""):
    start = event["dtstart"]

    if not isinstance(start, datetime):
        raise ServiceValidationError("An alarm requires a time")

    start = start.astimezone(zone)
    alarm = {"enabled": True, "alarm_id": uid, "time": start.strftime("%H:%M")}

    if rule := event.get("rrule"):
        try:
            parts = dict(part.split("=", 1) for part in rule.split(";"))
        except ValueError as exc:
            raise ServiceValidationError("Invalid alarm recurrence") from exc

        frequency = parts.pop("FREQ", None)
        interval = parts.pop("INTERVAL", "1")
        weekdays = parts.pop("BYDAY", None)

        if interval != "1" or parts:
            raise ServiceValidationError("Unsupported alarm recurrence")

        if frequency == "DAILY" and weekdays is None:
            days = RRULE_DAYS
        elif frequency == "WEEKLY" and weekdays:
            days = weekdays.split(",")
        else:
            raise ServiceValidationError("Only daily and weekly alarms are supported")

        if not all(day in RRULE_DAYS for day in days):
            raise ServiceValidationError("Invalid alarm weekday")

        alarm["recurring"] = {
            "days_of_week": [DAYS[RRULE_DAYS.index(day)] for day in days]
        }
    else:
        alarm["date"] = start.strftime("%Y-%m-%d")

    return alarm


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

    def __init__(self, coordinator, device):
        self.cloud = coordinator.cloud
        self.device = device
        self.device_id = device["quasar_info"]["device_id"]
        self.alarms = []
        self._attr_unique_id = f"{self.device_id}_calendar"
        self._attr_device_info = station_device_info(coordinator, device)

    @property
    def zone(self):
        return ZoneInfo(self.hass.config.time_zone)

    @property
    def event(self):
        now = datetime.now(self.zone)
        events = []

        for alarm in self.alarms:
            if not alarm.get("enabled"):
                continue

            if alarm.get("recurring"):
                end = now + timedelta(days=8)
            else:
                day = datetime.strptime(alarm["date"], "%Y-%m-%d").date()
                end = datetime.combine(
                    day + timedelta(days=1), datetime.min.time(), self.zone
                )

            events.extend(alarm_events([alarm], now, end, self.zone))

        return min(events, key=lambda event: event.start, default=None)

    async def async_update(self):
        try:
            self.alarms = await self.cloud.get_alarms(self.device_id)
            self._attr_available = True
        except (
            ClientError,
            InvalidAuth,
            TimeoutError,
            RuntimeError,
            ValueError,
            KeyError,
        ):
            self._attr_available = False

    async def async_get_events(self, hass, start_date, end_date):
        return alarm_events(self.alarms, start_date, end_date, self.zone)

    async def async_create_event(self, **kwargs):
        await self._set_alarm(event_to_alarm(kwargs, self.zone))

    async def async_update_event(self, uid, event, **kwargs):
        if kwargs.get("recurrence_id"):
            raise ServiceValidationError("Edit the entire repeating alarm")

        await self._set_alarm(event_to_alarm(event, self.zone, uid))

    async def async_delete_event(self, uid, **kwargs):
        if kwargs.get("recurrence_id"):
            raise ServiceValidationError("Delete the entire repeating alarm")

        try:
            await self.cloud.cancel_alarm(self.device_id, uid)
        except (
            ClientError,
            InvalidAuth,
            TimeoutError,
            RuntimeError,
            ValueError,
            KeyError,
        ) as exc:
            raise HomeAssistantError("Unable to delete alarm") from exc

        await self.async_update_ha_state(force_refresh=True)

    async def _set_alarm(self, alarm):
        try:
            await self.cloud.set_alarm(self.device, alarm)
        except (
            ClientError,
            InvalidAuth,
            TimeoutError,
            RuntimeError,
            ValueError,
            KeyError,
        ) as exc:
            raise HomeAssistantError("Unable to save alarm") from exc

        await self.async_update_ha_state(force_refresh=True)
