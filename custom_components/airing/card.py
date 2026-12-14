"""Lovelace card: the module served to the browser and its websocket API.

The card is a single JavaScript module shipped with the integration. It is
served from a versioned path (the hash of the file changes the URL at each
update, so browsers never keep an old copy) and loaded on every dashboard,
without a Lovelace resource to add. The card reads its data through
websocket commands rather than large state attributes.
"""

from __future__ import annotations

from datetime import datetime, timedelta
import hashlib
import logging
from pathlib import Path
from typing import Any

from homeassistant.components import websocket_api
from homeassistant.config_entries import ConfigEntryState
from homeassistant.const import ATTR_FRIENDLY_NAME
from homeassistant.core import HomeAssistant, callback
from homeassistant.exceptions import HomeAssistantError
from homeassistant.helpers import entity_registry as er
from homeassistant.helpers.dispatcher import async_dispatcher_connect
from homeassistant.helpers.event import async_call_later
from homeassistant.util import dt as dt_util
import voluptuous as vol

from . import texts
from .const import (
    ACTION_CLOSE_PREFIX,
    ACTION_OK_PREFIX,
    CONF_COOLING_COVERS,
    DOMAIN,
    SIGNAL_UPDATED,
    WINDOW_MODES,
)
from .coordinator import AiringCoordinator
from .journal import TYPE_MISSED, TYPE_OPENING

_LOGGER = logging.getLogger(__name__)

CARD_FILE = "airing-card.js"
CARD_DIR = Path(__file__).parent / "frontend"
STATIC_PREFIX = f"/{DOMAIN}_static"
# Snapshots pushed to a card at most this often (sensors change in bursts).
PUSH_DELAY_SECONDS = 1.0

ROOM_ACTIONS = ("ok", "open", "close")

_DATA_URL = f"{DOMAIN}_card_url"


# ------------------------------------------------------------------ frontend


def card_hash(path: Path = CARD_DIR / CARD_FILE) -> str:
    """Return a short hash of the card, used in its URL."""
    return hashlib.sha256(path.read_bytes()).hexdigest()[:12]


async def async_register_card(hass: HomeAssistant) -> str | None:
    """Serve the card and load it on every dashboard; return its URL."""
    if _DATA_URL in hass.data:
        return hass.data[_DATA_URL]
    if getattr(hass, "http", None) is None:
        # No web server (tests, safe mode): nothing to serve.
        return None
    from homeassistant.components.http import StaticPathConfig  # noqa: PLC0415

    digest = await hass.async_add_executor_job(card_hash)
    base = f"{STATIC_PREFIX}/{digest}"
    await hass.http.async_register_static_paths(
        [StaticPathConfig(base, str(CARD_DIR), cache_headers=True)]
    )
    url = f"{base}/{CARD_FILE}"
    if "frontend" in hass.config.components:
        from homeassistant.components.frontend import (  # noqa: PLC0415
            add_extra_js_url,
        )

        add_extra_js_url(hass, url)
    hass.data[_DATA_URL] = url
    _LOGGER.debug("Airing card served at %s", url)
    return url


# ------------------------------------------------------------------ snapshot


def _iso(value: datetime | None) -> str | None:
    return value.isoformat() if value else None


def _round(value: float | None, digits: int = 1) -> float | None:
    return None if value is None else round(value, digits)


def _name(hass: HomeAssistant, entity_id: str) -> str:
    state = hass.states.get(entity_id)
    if state is None:
        return entity_id
    return str(state.attributes.get(ATTR_FRIENDLY_NAME, entity_id))


def _entity_id(hass: HomeAssistant, domain: str, unique_id: str) -> str | None:
    return er.async_get(hass).async_get_entity_id(domain, DOMAIN, unique_id)


def card_data(
    coordinator: AiringCoordinator, language: str | None = None
) -> dict[str, Any]:
    """Return everything the card shows, texts in the user's language."""
    hass = coordinator.hass
    lang = texts.language(language or coordinator.lang)
    now = dt_util.utcnow()
    entry_id = coordinator.config_entry.entry_id
    outdoor = coordinator.outdoor
    pending = set(coordinator.pending_rooms())
    unsafe = coordinator.unsafe_reason()

    rooms: list[dict[str, Any]] = []
    for room_id, room in coordinator.rooms.items():
        tracker = coordinator.trackers[room_id]
        readings = tracker.readings
        tracked = coordinator.tracked.get(room_id, True)
        opening = coordinator.auto.get(room_id)
        controlled_open = [
            c for c in room.controlled_covers if coordinator.is_on(c) is True
        ]
        excess = readings.excess(outdoor) if room.has_humidity else None
        close_text = None
        if tracker.close_reason is not None:
            close_text = texts.close_reason_text(
                lang,
                tracker.close_reason,
                temperature=readings.temperature,
                humidity=readings.humidity,
                absolute_humidity=readings.absolute_humidity,
                outdoor_temperature=outdoor.temperature,
                outdoor_absolute_humidity=outdoor.absolute_humidity,
                open_minutes=texts.minutes(now - tracker.open_since)
                if tracker.open_since
                else None,
                co2=readings.co2,
            )
        reasons = tracker.active_reasons if tracker.active else tracker.reasons_now
        automatic = None
        if opening is not None:
            closes_at = coordinator.closes_at(room_id)
            automatic = {
                "windows": [_name(hass, w) for w in opening.windows],
                "position": opening.position,
                "since": _iso(opening.since),
                "reasons": list(opening.reasons),
                "closes_at": _iso(closes_at),
            }
        rooms.append(
            {
                "id": room_id,
                "name": room.name,
                "tracked": tracked,
                "tracked_entity": _entity_id(hass, "switch", f"{room_id}_tracked"),
                "has_humidity": room.has_humidity,
                "has_co2": room.has_co2,
                "co2": None if readings.co2 is None else round(readings.co2),
                "temperature": _round(readings.temperature),
                "humidity": _round(readings.humidity, 0),
                "absolute_humidity": _round(readings.absolute_humidity),
                "excess": _round(excess),
                "is_open": bool(readings.is_open),
                "open_since": _iso(tracker.open_since),
                "advice": tracker.advice,
                "reasons": list(reasons),
                "reason_text": texts.reason_text(
                    lang,
                    list(reasons),
                    temperature=readings.temperature,
                    absolute_humidity=readings.absolute_humidity,
                    outdoor_temperature=outdoor.temperature,
                    outdoor_absolute_humidity=outdoor.absolute_humidity,
                    co2=readings.co2,
                )
                if reasons
                else None,
                "close_reason": tracker.close_reason,
                "close_text": close_text,
                "opportunity": tracker.active,
                "opportunity_since": _iso(tracker.active_since)
                if tracker.active
                else None,
                "covers": bool(room.covers),
                "window_mode": room.window_mode,
                "automatic": automatic,
                "last_automatic_close": coordinator.auto_last_close.get(room_id),
                "can_ok": room_id in pending,
                "can_open": room_id in pending
                and bool(room.controlled_covers)
                and unsafe is None,
                "can_close": opening is not None or bool(controlled_open),
            }
        )

    forgotten = coordinator.forgotten.forgotten
    cooling_covers = coordinator.options.get(CONF_COOLING_COVERS, [])
    house = {
        "outdoor_temperature": _round(outdoor.temperature),
        "outdoor_humidity": _round(outdoor.humidity, 0),
        "outdoor_absolute_humidity": _round(outdoor.absolute_humidity),
        "raining": bool(outdoor.raining),
        "gust": _round(coordinator.gust, 0),
        "safety": coordinator.safety,
        "night": coordinator.night,
        "someone_home": coordinator.someone_home,
        "forgotten": [
            {"name": _name(hass, entity_id), "reason": reason}
            for entity_id, reason in sorted(forgotten.items())
        ],
        "notifications_suspended": coordinator.notifications_suspended,
        "suspend_entity": _entity_id(
            hass, "switch", f"{entry_id}_suspend_notifications"
        ),
        "night_cooling": {
            "available": bool(cooling_covers),
            "enabled": coordinator.cooling_enabled,
            "active": coordinator.cooling.active,
            "windows": [_name(hass, w) for w in coordinator.cooling.opened],
            "entity": _entity_id(hass, "switch", f"{entry_id}_night_cooling"),
        },
    }

    day_start = coordinator.journal.day_start(now)
    local_midnight = dt_util.start_of_local_day(now)
    day_end = dt_util.start_of_local_day(local_midnight + timedelta(hours=36))
    entries = coordinator.journal.between(day_start, now)
    journal = [
        {
            "type": entry["type"],
            "room_id": entry["room_id"],
            "room": entry["room"],
            "start": entry["start"],
            "end": entry["end"],
            "duration_min": entry.get("duration_min", 0),
            "useful": bool(entry.get("useful")),
            "automatic": bool(entry.get("automatic")),
            "opportunity": bool(entry.get("opportunity")),
            "reasons": list(entry.get("reasons", [])),
            "absolute_humidity_before": entry.get("absolute_humidity_before"),
            "absolute_humidity_after": entry.get("absolute_humidity_after"),
            "temperature_before": entry.get("temperature_before"),
            "temperature_after": entry.get("temperature_after"),
        }
        for entry in entries
        if entry["type"] in (TYPE_OPENING, TYPE_MISSED)
    ]
    return {
        "entry_id": entry_id,
        "language": lang,
        "now": now.isoformat(),
        "window_modes": list(WINDOW_MODES),
        "rooms": rooms,
        "house": house,
        "journal": {
            "start": day_start.isoformat(),
            "day_start": local_midnight.isoformat(),
            "day_end": day_end.isoformat(),
            "entries": journal,
        },
    }


# ----------------------------------------------------------------- websocket


def _loaded(hass: HomeAssistant, entry_id: str | None) -> AiringCoordinator | None:
    for entry in hass.config_entries.async_entries(DOMAIN):
        if entry_id and entry.entry_id != entry_id:
            continue
        if entry.state is ConfigEntryState.LOADED:
            return entry.runtime_data
    return None


def _coordinator(
    hass: HomeAssistant, connection: websocket_api.ActiveConnection, msg: dict
) -> AiringCoordinator | None:
    coordinator = _loaded(hass, msg.get("entry_id"))
    if coordinator is None:
        connection.send_error(msg["id"], "not_loaded", "Airing is not loaded")
    return coordinator


_BASE = {vol.Optional("entry_id"): str}


@websocket_api.websocket_command(
    {
        vol.Required("type"): f"{DOMAIN}/card_data",
        **_BASE,
        vol.Optional("language"): str,
    }
)
@callback
def ws_card_data(
    hass: HomeAssistant, connection: websocket_api.ActiveConnection, msg: dict
) -> None:
    """Return the card data once (visual editor)."""
    if (coordinator := _coordinator(hass, connection, msg)) is None:
        return
    connection.send_result(msg["id"], card_data(coordinator, msg.get("language")))


@websocket_api.websocket_command(
    {
        vol.Required("type"): f"{DOMAIN}/subscribe",
        **_BASE,
        vol.Optional("language"): str,
    }
)
@callback
def ws_subscribe(
    hass: HomeAssistant, connection: websocket_api.ActiveConnection, msg: dict
) -> None:
    """Send the card data now and after each update of the integration."""
    msg_id = msg["id"]
    entry_id = msg.get("entry_id")
    language = msg.get("language")
    pending: dict[str, Any] = {"unsub": None}

    @callback
    def send(_now: Any = None) -> None:
        pending["unsub"] = None
        coordinator = _loaded(hass, entry_id)
        data = (
            card_data(coordinator, language)
            if coordinator is not None
            else {"loaded": False}
        )
        connection.send_message(websocket_api.event_message(msg_id, data))

    @callback
    def updated() -> None:
        if pending["unsub"] is None:
            pending["unsub"] = async_call_later(hass, PUSH_DELAY_SECONDS, send)

    unsub_signal = async_dispatcher_connect(hass, SIGNAL_UPDATED, updated)

    @callback
    def unsubscribe() -> None:
        unsub_signal()
        if pending["unsub"] is not None:
            pending["unsub"]()

    connection.subscriptions[msg_id] = unsubscribe
    connection.send_result(msg_id)
    send()


@websocket_api.websocket_command(
    {
        vol.Required("type"): f"{DOMAIN}/room_action",
        **_BASE,
        vol.Required("room_id"): str,
        vol.Required("action"): vol.In(ROOM_ACTIONS),
    }
)
@websocket_api.async_response
async def ws_room_action(
    hass: HomeAssistant, connection: websocket_api.ActiveConnection, msg: dict
) -> None:
    """Ok, Open or Close for one room, as the notification buttons do."""
    if (coordinator := _coordinator(hass, connection, msg)) is None:
        return
    room_id = msg["room_id"]
    if room_id not in coordinator.rooms:
        connection.send_error(msg["id"], "unknown_room", room_id)
        return
    action = msg["action"]
    if action == "open":
        if not coordinator.rooms[room_id].controlled_covers:
            connection.send_error(msg["id"], "no_motorized_window", room_id)
            return
        try:
            # Raises with the reason (rain, wind) instead of doing nothing.
            await coordinator.async_open_rooms([room_id], raise_on_unsafe=True)
        except HomeAssistantError as err:
            connection.send_error(msg["id"], "unsafe_to_open", str(err))
            return
    # Once opened, the room is acknowledged like with Ok.
    prefix = ACTION_CLOSE_PREFIX if action == "close" else ACTION_OK_PREFIX
    await coordinator.async_handle_action(f"{prefix}{room_id}")
    connection.send_result(msg["id"])


@websocket_api.websocket_command(
    {
        vol.Required("type"): f"{DOMAIN}/set_window_mode",
        **_BASE,
        vol.Required("room_id"): str,
        vol.Required("mode"): vol.In(WINDOW_MODES),
    }
)
@websocket_api.async_response
async def ws_set_window_mode(
    hass: HomeAssistant, connection: websocket_api.ActiveConnection, msg: dict
) -> None:
    """Change the window mode of a room (same as its select entity)."""
    if (coordinator := _coordinator(hass, connection, msg)) is None:
        return
    room = coordinator.rooms.get(msg["room_id"])
    if room is None or not room.covers:
        connection.send_error(msg["id"], "unknown_room", msg["room_id"])
        return
    await coordinator.async_set_window_mode(room.room_id, msg["mode"])
    connection.send_result(msg["id"])


@callback
def async_setup_websocket(hass: HomeAssistant) -> None:
    """Register the websocket commands of the card."""
    for command in (ws_card_data, ws_subscribe, ws_room_action, ws_set_window_mode):
        websocket_api.async_register_command(hass, command)
