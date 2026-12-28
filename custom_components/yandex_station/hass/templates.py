from typing import Callable

from homeassistant.core import HomeAssistant
from homeassistant.helpers.event import (
    TrackTemplate,
    TrackTemplateResult,
    async_track_template_result,
)
from homeassistant.helpers.template import Template


def track_template(hass: HomeAssistant, template: str, update: Callable) -> Callable:
    template = Template(template, hass)
    update(template.async_render())

    # important to use async because from sync action will be problems with update state
    async def action(event, updates: list[TrackTemplateResult]):
        update(next(i.result for i in updates))

    track = async_track_template_result(
        hass, [TrackTemplate(template=template, variables=None)], action
    )
    return track.async_remove
