"""Shared local discovery of Yandex Stations."""

import asyncio
from collections.abc import Callable
from typing import Any

from homeassistant.components import zeroconf
from homeassistant.const import EVENT_HOMEASSISTANT_STOP
from homeassistant.core import Event, HomeAssistant
from zeroconf import ServiceStateChange, Zeroconf
from zeroconf.asyncio import AsyncServiceBrowser, AsyncServiceInfo

SERVICE_TYPE = "_yandexio._tcp.local."


class StationDiscovery:
    def __init__(self, hass: HomeAssistant) -> None:
        self.hass = hass
        self.stations = {}
        self.listeners = []
        self.tasks = set()
        self.browser = None
        self.stopped = False

    async def async_start(self) -> None:
        aiozc = await zeroconf.async_get_async_instance(self.hass)
        self.browser = AsyncServiceBrowser(
            aiozc.zeroconf, SERVICE_TYPE, handlers=[self.service_changed]
        )
        self.hass.bus.async_listen_once(EVENT_HOMEASSISTANT_STOP, self.async_stop)

    def subscribe(
        self, listener: Callable[[dict[str, Any]], None]
    ) -> Callable[[], None]:
        self.listeners.append(listener)

        for station in self.stations.values():
            listener(station)

        def unsubscribe() -> None:
            if listener in self.listeners:
                self.listeners.remove(listener)

        return unsubscribe

    def service_changed(
        self,
        zeroconf: Zeroconf,
        service_type: str,
        name: str,
        state_change: ServiceStateChange,
    ) -> None:
        if self.stopped or state_change == ServiceStateChange.Removed:
            return

        task = self.hass.async_create_task(self.resolve(zeroconf, service_type, name))
        self.tasks.add(task)
        task.add_done_callback(self.tasks.discard)

    async def resolve(self, zeroconf: Zeroconf, service_type: str, name: str) -> None:
        info = AsyncServiceInfo(service_type, name)

        if not await info.async_request(zeroconf, 3000) or self.stopped:
            return

        properties = info.decoded_properties
        device_id = properties.get("deviceId")
        platform = properties.get("platform")
        addresses = info.parsed_addresses()
        host = next((address for address in addresses if ":" not in address), None)

        if not device_id or not platform or not host or not info.port:
            return

        station = {
            "device_id": device_id,
            "platform": platform,
            "host": host,
            "port": info.port,
        }
        self.stations[device_id] = station

        for listener in tuple(self.listeners):
            listener(station)

    async def async_stop(self, event: Event) -> None:
        self.stopped = True

        tasks = tuple(self.tasks)
        for task in tasks:
            task.cancel()

        await self.browser.async_cancel()
        await asyncio.gather(*tasks, return_exceptions=True)
        self.listeners.clear()
