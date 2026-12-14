"""Diagnostics of the Airing integration."""

from __future__ import annotations

from typing import Any

from homeassistant.components.diagnostics import async_redact_data
from homeassistant.core import HomeAssistant

from .const import (
    CONF_DASHBOARD_LINK,
    CONF_NOTIFY_ACTION,
    CONF_NOTIFY_DATA,
    CONF_PERSONS,
)
from .coordinator import AiringConfigEntry

TO_REDACT = {CONF_DASHBOARD_LINK, CONF_NOTIFY_DATA, CONF_NOTIFY_ACTION, CONF_PERSONS}


async def async_get_config_entry_diagnostics(
    hass: HomeAssistant, entry: AiringConfigEntry
) -> dict[str, Any]:
    """Return diagnostics for a config entry."""
    coordinator = entry.runtime_data
    runtime = coordinator.diagnostics()
    runtime["present_count"] = len(coordinator.present)
    return {
        "options": async_redact_data(dict(entry.options), TO_REDACT),
        "rooms": {
            subentry_id: {
                "title": subentry.title,
                "data": async_redact_data(dict(subentry.data), TO_REDACT),
            }
            for subentry_id, subentry in entry.subentries.items()
        },
        "runtime": runtime,
    }
