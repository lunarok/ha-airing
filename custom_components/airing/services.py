"""Actions of the Airing integration."""

from __future__ import annotations

from datetime import datetime, timedelta
from typing import Any

from homeassistant.config_entries import ConfigEntryState
from homeassistant.core import (
    HomeAssistant,
    ServiceCall,
    ServiceResponse,
    SupportsResponse,
    callback,
)
from homeassistant.exceptions import ServiceValidationError
from homeassistant.helpers import config_validation as cv
from homeassistant.util import dt as dt_util
import voluptuous as vol

from .const import (
    DOMAIN,
    SERVICE_CLOSE_WINDOWS,
    SERVICE_EVALUATE,
    SERVICE_GET_JOURNAL,
    SERVICE_OPEN_WINDOWS,
    SERVICE_RESET_JOURNAL,
)
from .coordinator import AiringCoordinator
from .journal import TYPE_MISSED, TYPE_OPENING, build_summary

ATTR_PERIOD = "period"
ATTR_START = "start"
ATTR_END = "end"
ATTR_ROOMS = "rooms"
ATTR_ALL = "all"
ATTR_POSITION = "position"

PERIOD_TODAY = "today"
PERIOD_YESTERDAY = "yesterday"
PERIOD_CUSTOM = "custom"

GET_JOURNAL_SCHEMA = vol.Schema(
    {
        vol.Optional(ATTR_PERIOD, default=PERIOD_TODAY): vol.In(
            [PERIOD_TODAY, PERIOD_YESTERDAY, PERIOD_CUSTOM]
        ),
        vol.Optional(ATTR_START): cv.datetime,
        vol.Optional(ATTR_END): cv.datetime,
        vol.Optional(ATTR_ROOMS): vol.All(cv.ensure_list, [cv.string]),
    }
)
RESET_JOURNAL_SCHEMA = vol.Schema({vol.Optional(ATTR_ALL, default=False): cv.boolean})
EVALUATE_SCHEMA = vol.Schema({})
WINDOWS_SCHEMA = vol.Schema(
    {vol.Optional(ATTR_ROOMS): vol.All(cv.ensure_list, [cv.string])}
)
OPEN_WINDOWS_SCHEMA = WINDOWS_SCHEMA.extend(
    {vol.Optional(ATTR_POSITION): vol.All(vol.Coerce(int), vol.Range(min=1, max=100))}
)


def _coordinator(hass: HomeAssistant) -> AiringCoordinator:
    for entry in hass.config_entries.async_entries(DOMAIN):
        if entry.state is ConfigEntryState.LOADED:
            return entry.runtime_data
    raise ServiceValidationError(
        translation_domain=DOMAIN, translation_key="not_loaded"
    )


def _aware(value: datetime) -> datetime:
    if value.tzinfo is None:
        return value.replace(tzinfo=dt_util.get_default_time_zone())
    return value


def _period(
    coordinator: AiringCoordinator, call: ServiceCall, now: datetime
) -> tuple[datetime, datetime]:
    period = call.data.get(ATTR_PERIOD, PERIOD_TODAY)
    if period == PERIOD_TODAY:
        return coordinator.journal.day_start(now), now
    if period == PERIOD_YESTERDAY:
        today = dt_util.start_of_local_day(now)
        yesterday = dt_util.start_of_local_day(today - timedelta(hours=12))
        return yesterday, today
    if ATTR_START not in call.data:
        raise ServiceValidationError(
            translation_domain=DOMAIN, translation_key="start_required"
        )
    start = _aware(call.data[ATTR_START])
    end = _aware(call.data[ATTR_END]) if ATTR_END in call.data else now
    if end <= start:
        raise ServiceValidationError(
            translation_domain=DOMAIN, translation_key="invalid_period"
        )
    return start, end


def _rooms(coordinator: AiringCoordinator, call: ServiceCall) -> list[str] | None:
    """Return the rooms named in the call, None when none is named."""
    if not call.data.get(ATTR_ROOMS):
        return None
    room_ids = []
    for value in call.data[ATTR_ROOMS]:
        room_id = coordinator.room_id_for(value)
        if room_id is None:
            raise ServiceValidationError(
                translation_domain=DOMAIN,
                translation_key="unknown_room",
                translation_placeholders={"room": value},
            )
        room_ids.append(room_id)
    return room_ids


def _motorized_rooms(coordinator: AiringCoordinator, call: ServiceCall) -> list[str]:
    room_ids = _rooms(coordinator, call)
    if room_ids is None:
        return [r for r, room in coordinator.rooms.items() if room.controlled_covers]
    for room_id in room_ids:
        # A room in "off" mode never moves its windows.
        if not coordinator.rooms[room_id].controlled_covers:
            raise ServiceValidationError(
                translation_domain=DOMAIN,
                translation_key="no_motorized_window",
                translation_placeholders={"room": coordinator.rooms[room_id].name},
            )
    return room_ids


async def _async_open_windows(call: ServiceCall) -> None:
    coordinator = _coordinator(call.hass)
    await coordinator.async_open_rooms(
        _motorized_rooms(coordinator, call), position=call.data.get(ATTR_POSITION)
    )


async def _async_close_windows(call: ServiceCall) -> None:
    coordinator = _coordinator(call.hass)
    await coordinator.async_close_rooms(_motorized_rooms(coordinator, call))


async def _async_get_journal(call: ServiceCall) -> ServiceResponse:
    coordinator = _coordinator(call.hass)
    now = dt_util.utcnow()
    start, end = _period(coordinator, call, now)

    room_ids = _rooms(coordinator, call)

    entries = coordinator.journal.between(start, end, room_ids)
    active = 0
    if call.data.get(ATTR_PERIOD, PERIOD_TODAY) == PERIOD_TODAY:
        active = len(
            [
                room_id
                for room_id, tracker in coordinator.trackers.items()
                if tracker.active and (room_ids is None or room_id in room_ids)
            ]
        )
    summary = build_summary(coordinator.lang, entries, active_opportunities=active)
    response: dict[str, Any] = {
        "start": start.isoformat(),
        "end": end.isoformat(),
        "openings": [e for e in entries if e["type"] == TYPE_OPENING],
        "missed": [e for e in entries if e["type"] == TYPE_MISSED],
        "active_opportunities": active,
        "summary": summary,
    }
    return response


async def _async_reset_journal(call: ServiceCall) -> None:
    _coordinator(call.hass).reset_journal(clear=call.data.get(ATTR_ALL, False))


async def _async_evaluate(call: ServiceCall) -> None:
    await _coordinator(call.hass).async_evaluate()


@callback
def async_setup_services(hass: HomeAssistant) -> None:
    """Register the actions."""
    hass.services.async_register(
        DOMAIN,
        SERVICE_GET_JOURNAL,
        _async_get_journal,
        schema=GET_JOURNAL_SCHEMA,
        supports_response=SupportsResponse.ONLY,
    )
    hass.services.async_register(
        DOMAIN,
        SERVICE_RESET_JOURNAL,
        _async_reset_journal,
        schema=RESET_JOURNAL_SCHEMA,
    )
    hass.services.async_register(
        DOMAIN, SERVICE_EVALUATE, _async_evaluate, schema=EVALUATE_SCHEMA
    )
    hass.services.async_register(
        DOMAIN, SERVICE_OPEN_WINDOWS, _async_open_windows, schema=OPEN_WINDOWS_SCHEMA
    )
    hass.services.async_register(
        DOMAIN, SERVICE_CLOSE_WINDOWS, _async_close_windows, schema=WINDOWS_SCHEMA
    )
