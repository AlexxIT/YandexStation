def dispatch(station, device: dict):
    if "scenario_name" in device:
        for item in device["capabilities"]:
            event_data = item["state"].copy()
            event_data["entity_id"] = station.entity_id
            event_data["name"] = station.name
            event_data["scenario_name"] = device["scenario_name"]
            station.debug(f"yandex_scenario: {event_data}")
            station.hass.bus.async_fire("yandex_scenario", event_data)
    elif "capabilities" in device:
        for item in device["capabilities"]:
            if (
                item["type"] != "devices.capabilities.quasar.server_action"
                or not item["state"]
            ):
                continue

            event_data = item["state"].copy()
            event_data["entity_id"] = station.entity_id
            event_data["name"] = station.name
            station.debug(f"yandex_speaker: {event_data}")
            station.hass.bus.async_fire("yandex_speaker", event_data)
