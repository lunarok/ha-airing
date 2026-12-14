"""Coordinator: reads the sensors, runs the room logic, journals and notifies."""

from __future__ import annotations

from dataclasses import dataclass, field
from datetime import datetime, time, timedelta
import logging
from typing import Any

from homeassistant.config_entries import ConfigEntry, ConfigSubentry
from homeassistant.const import (
    ATTR_UNIT_OF_MEASUREMENT,
    STATE_HOME,
    STATE_ON,
    STATE_OPEN,
    STATE_OPENING,
    STATE_UNAVAILABLE,
    STATE_UNKNOWN,
    UnitOfTemperature,
)
from homeassistant.core import CALLBACK_TYPE, Event, HomeAssistant, callback
from homeassistant.helpers import entity_registry as er, issue_registry as ir
from homeassistant.helpers.event import (
    async_call_later,
    async_track_state_change_event,
    async_track_time_change,
)
from homeassistant.helpers.update_coordinator import DataUpdateCoordinator
from homeassistant.util import dt as dt_util

from . import calc, texts
from .const import (
    ACTION_OK_ALL,
    ACTION_OK_PREFIX,
    CONF_ABSOLUTE_HUMIDITY,
    CONF_AREA,
    CONF_CLEAR_TIME,
    CONF_HUMIDITY,
    CONF_NIGHT_END,
    CONF_NIGHT_ENTITY,
    CONF_NIGHT_MODE,
    CONF_NIGHT_START,
    CONF_NIGHT_VALUES,
    CONF_NOTIFY_MODE,
    CONF_OPENINGS,
    CONF_OUTDOOR_ABSOLUTE_HUMIDITY,
    CONF_OUTDOOR_HUMIDITY,
    CONF_OUTDOOR_TEMPERATURE,
    CONF_PERSONS,
    CONF_PRESENCE_ZONE,
    CONF_RAIN,
    CONF_RETURN_DELAY,
    CONF_SHORT_AIRING_OUTDOOR,
    CONF_TEMPERATURE,
    DEFAULTS,
    DOMAIN,
    EVENT_OPENING_CLOSED,
    EVENT_OPPORTUNITY_ENDED,
    EVENT_OPPORTUNITY_STARTED,
    MAX_BUTTONS_PER_ROOM,
    MOBILE_APP_ACTION_EVENT,
    NIGHT_MODE_ENTITY,
    NOTIFY_MODE_MOBILE_APP,
    STARTUP_GRACE_SECONDS,
    SUBENTRY_ROOM,
    TAG_CLOSE,
    TAG_PROPOSAL,
    UPDATE_INTERVAL_SECONDS,
)
from .engine import (
    OutdoorReadings,
    RoomEvent,
    RoomReadings,
    RoomTracker,
    Thresholds,
)
from .journal import TYPE_MISSED, TYPE_OPENING, Journal
from .notifier import Notifier

_LOGGER = logging.getLogger(__name__)

_INVALID = (STATE_UNKNOWN, STATE_UNAVAILABLE, "", None)

type AiringConfigEntry = ConfigEntry[AiringCoordinator]


@dataclass(slots=True)
class RoomConfig:
    """Configuration of one room (a config subentry)."""

    room_id: str
    name: str
    area: str | None
    temperature: list[str]
    humidity: list[str]
    absolute_humidity: list[str]
    openings: list[str]

    @classmethod
    def from_subentry(cls, subentry: ConfigSubentry) -> RoomConfig:
        """Build from a subentry."""
        data = subentry.data
        return cls(
            room_id=subentry.subentry_id,
            name=subentry.title,
            area=data.get(CONF_AREA) or None,
            temperature=list(data.get(CONF_TEMPERATURE, [])),
            humidity=list(data.get(CONF_HUMIDITY, [])),
            absolute_humidity=list(data.get(CONF_ABSOLUTE_HUMIDITY, [])),
            openings=list(data.get(CONF_OPENINGS, [])),
        )

    @property
    def entities(self) -> list[str]:
        """Return every source entity."""
        return [
            *self.temperature,
            *self.humidity,
            *self.absolute_humidity,
            *self.openings,
        ]


@dataclass(slots=True)
class NotificationState:
    """What has been sent, to avoid repeating it."""

    proposal_rooms: set[str] = field(default_factory=set)
    proposal_sent: bool = False
    acknowledged: set[str] = field(default_factory=set)
    close_rooms: set[str] = field(default_factory=set)
    close_sent: bool = False


def _parse_time(value: str) -> time:
    parsed = dt_util.parse_time(value)
    if parsed is None:
        raise ValueError(value)
    return parsed


class AiringCoordinator(DataUpdateCoordinator[None]):
    """Evaluate all rooms on sensor changes and every 30 seconds."""

    config_entry: AiringConfigEntry

    def __init__(self, hass: HomeAssistant, entry: AiringConfigEntry) -> None:
        """Initialize the coordinator."""
        super().__init__(
            hass,
            _LOGGER,
            config_entry=entry,
            name=DOMAIN,
            update_interval=timedelta(seconds=UPDATE_INTERVAL_SECONDS),
        )
        options = dict(entry.options)
        self.options = options
        self.thresholds = Thresholds.from_options(options)
        self.notifier = Notifier(hass, options)
        self.journal = Journal(hass, entry.entry_id)
        self.rooms: dict[str, RoomConfig] = {
            subentry_id: RoomConfig.from_subentry(subentry)
            for subentry_id, subentry in entry.subentries.items()
            if subentry.subentry_type == SUBENTRY_ROOM
        }
        self.trackers: dict[str, RoomTracker] = {
            room_id: RoomTracker(room_id, room.name)
            for room_id, room in self.rooms.items()
        }
        self.tracked: dict[str, bool] = dict.fromkeys(self.rooms, True)
        self.notifications_suspended = False
        self.outdoor = OutdoorReadings()
        self.night = False
        self.present: list[str] = []
        self.notifications = NotificationState()
        self.lang = texts.language(hass.config.language)
        self._unsubs: list[CALLBACK_TYPE] = []
        self._return_unsub: CALLBACK_TYPE | None = None
        self._hold_until: datetime | None = None
        self._last_proposal_at: datetime | None = None

    # ------------------------------------------------------------------ setup

    @property
    def persons(self) -> list[str]:
        """Return the configured persons."""
        return list(self.options.get(CONF_PERSONS, []))

    @property
    def zone(self) -> str:
        """Return the presence zone."""
        return self.options.get(CONF_PRESENCE_ZONE) or str(DEFAULTS[CONF_PRESENCE_ZONE])

    def _watched_entities(self) -> list[str]:
        opts = self.options
        entities: list[str] = [
            *opts.get(CONF_OUTDOOR_TEMPERATURE, []),
            *opts.get(CONF_OUTDOOR_HUMIDITY, []),
            *opts.get(CONF_OUTDOOR_ABSOLUTE_HUMIDITY, []),
            *opts.get(CONF_RAIN, []),
            *self.persons,
            self.zone,
        ]
        if opts.get(CONF_NIGHT_MODE) == NIGHT_MODE_ENTITY and opts.get(
            CONF_NIGHT_ENTITY
        ):
            entities.append(opts[CONF_NIGHT_ENTITY])
        for room in self.rooms.values():
            entities.extend(room.entities)
        return list(dict.fromkeys(entities))

    async def async_setup(self) -> None:
        """Load the journal and start listening."""
        await self.journal.async_load()
        for room_id, opening in self.journal.ongoing.items():
            if (tracker := self.trackers.get(room_id)) is not None:
                tracker.restore_opening(opening)
        self.present = self._present_persons()

        self._unsubs.append(
            async_track_state_change_event(
                self.hass, self._watched_entities(), self._async_state_changed
            )
        )
        self._unsubs.append(
            self.hass.bus.async_listen(
                MOBILE_APP_ACTION_EVENT, self._async_notification_action
            )
        )
        clear_at = _parse_time(
            self.options.get(CONF_CLEAR_TIME) or str(DEFAULTS[CONF_CLEAR_TIME])
        )
        self._unsubs.append(
            async_track_time_change(
                self.hass,
                self._async_daily_clear,
                hour=clear_at.hour,
                minute=clear_at.minute,
                second=clear_at.second,
            )
        )
        self._unsubs.append(
            async_call_later(
                self.hass, STARTUP_GRACE_SECONDS, self._async_check_configuration
            )
        )

    async def async_shutdown(self) -> None:
        """Stop listening and save the journal."""
        for unsub in self._unsubs:
            unsub()
        self._unsubs.clear()
        if self._return_unsub is not None:
            self._return_unsub()
            self._return_unsub = None
        await self.journal.async_save()
        await super().async_shutdown()

    # --------------------------------------------------------------- reading

    def _number(self, entity_id: str, *, temperature: bool = False) -> float | None:
        state = self.hass.states.get(entity_id)
        if state is None or state.state in _INVALID:
            return None
        try:
            value = float(state.state)
        except ValueError:
            return None
        if (
            temperature
            and state.attributes.get(ATTR_UNIT_OF_MEASUREMENT)
            == UnitOfTemperature.FAHRENHEIT
        ):
            value = calc.fahrenheit_to_celsius(value)
        return value

    def _mean(
        self, entity_ids: list[str], *, temperature: bool = False
    ) -> float | None:
        return calc.mean(
            self._number(entity_id, temperature=temperature) for entity_id in entity_ids
        )

    def _is_on(self, entity_id: str) -> bool | None:
        state = self.hass.states.get(entity_id)
        if state is None or state.state in _INVALID:
            return None
        if entity_id.startswith("cover."):
            if state.state in (STATE_OPEN, STATE_OPENING):
                return True
            position = state.attributes.get("current_position")
            return isinstance(position, (int, float)) and position > 0
        return state.state == STATE_ON

    def _any_on(self, entity_ids: list[str]) -> bool | None:
        values = [self._is_on(entity_id) for entity_id in entity_ids]
        if any(values):
            return True
        if values and all(value is None for value in values):
            return None
        return False

    def _read_absolute(
        self,
        absolute_ids: list[str],
        temperature: float | None,
        humidity: float | None,
    ) -> float | None:
        if absolute_ids and (value := self._mean(absolute_ids)) is not None:
            return value
        if temperature is None or humidity is None:
            return None
        return calc.absolute_humidity(temperature, humidity)

    def _read_outdoor(self) -> OutdoorReadings:
        opts = self.options
        temperature = self._mean(
            opts.get(CONF_OUTDOOR_TEMPERATURE, []), temperature=True
        )
        humidity = self._mean(opts.get(CONF_OUTDOOR_HUMIDITY, []))
        return OutdoorReadings(
            temperature=temperature,
            humidity=humidity,
            absolute_humidity=self._read_absolute(
                opts.get(CONF_OUTDOOR_ABSOLUTE_HUMIDITY, []), temperature, humidity
            ),
            raining=bool(self._any_on(opts.get(CONF_RAIN, []))),
        )

    def _read_room(self, room: RoomConfig) -> RoomReadings:
        temperature = self._mean(room.temperature, temperature=True)
        humidity = self._mean(room.humidity)
        dew = (
            calc.dew_point(temperature, humidity)
            if temperature is not None and humidity is not None
            else None
        )
        is_open = self._any_on(room.openings) if room.openings else False
        return RoomReadings(
            temperature=temperature,
            humidity=humidity,
            absolute_humidity=self._read_absolute(
                room.absolute_humidity, temperature, humidity
            ),
            dew_point=dew,
            is_open=is_open,
        )

    def _is_night(self, now: datetime) -> bool:
        opts = self.options
        if opts.get(CONF_NIGHT_MODE) == NIGHT_MODE_ENTITY:
            entity_id = opts.get(CONF_NIGHT_ENTITY)
            state = self.hass.states.get(entity_id) if entity_id else None
            if state is None:
                return False
            return state.state in opts.get(CONF_NIGHT_VALUES, [])
        start = _parse_time(
            opts.get(CONF_NIGHT_START) or str(DEFAULTS[CONF_NIGHT_START])
        )
        end = _parse_time(opts.get(CONF_NIGHT_END) or str(DEFAULTS[CONF_NIGHT_END]))
        current = dt_util.as_local(now).time()
        if start == end:
            return False
        if start < end:
            return start <= current < end
        return current >= start or current < end

    def _present_persons(self) -> list[str]:
        zone = self.hass.states.get(self.zone)
        in_zone: set[str] = set()
        if zone is not None:
            in_zone = set(zone.attributes.get("persons", []))
        persons = self.persons
        if not persons:
            return sorted(in_zone)
        present = []
        for person in persons:
            state = self.hass.states.get(person)
            if person in in_zone or (
                self.zone == "zone.home"
                and state is not None
                and state.state == STATE_HOME
            ):
                present.append(person)
        return present

    @property
    def someone_home(self) -> bool:
        """Return True when someone is at home."""
        return bool(self.present)

    # ------------------------------------------------------------ evaluation

    async def _async_update_data(self) -> None:
        """Periodic evaluation (timers of the debounce)."""
        await self.async_evaluate(notify_listeners=False)

    @callback
    def _async_state_changed(self, event: Event) -> None:
        entity_id = event.data["entity_id"]
        if entity_id in self.persons or entity_id == self.zone:
            self._presence_changed()
        self.hass.async_create_task(self.async_evaluate(), eager_start=True)

    def _presence_changed(self) -> None:
        previous = set(self.present)
        self.present = self._present_persons()
        arrived = set(self.present) - previous
        if not arrived:
            return
        if self._return_unsub is not None:
            self._return_unsub()
        delay = float(self.options.get(CONF_RETURN_DELAY, DEFAULTS[CONF_RETURN_DELAY]))
        # Give the people who came home a few minutes before proposing.
        arrived_at = dt_util.utcnow()
        self._hold_until = arrived_at + timedelta(minutes=delay)

        async def _after_return(_now: datetime) -> None:
            self._return_unsub = None
            self._hold_until = None
            already_sent = (
                self._last_proposal_at is not None
                and self._last_proposal_at >= arrived_at
            )
            await self._async_update_proposal(force=not already_sent)

        self._return_unsub = async_call_later(self.hass, delay * 60, _after_return)

    async def async_evaluate(self, *, notify_listeners: bool = True) -> None:
        """Evaluate every room, journal, fire events and notify."""
        now = dt_util.utcnow()
        self.outdoor = self._read_outdoor()
        self.night = self._is_night(now)
        self.present = self._present_persons()
        for room_id, room in self.rooms.items():
            tracker = self.trackers[room_id]
            events = tracker.update(
                now,
                self._read_room(room),
                self.outdoor,
                self.thresholds,
                night=self.night,
                tracked=self.tracked.get(room_id, True),
            )
            for room_event in events:
                self._handle_event(room, tracker, room_event)
            self.journal.set_ongoing(room_id, tracker.persistable_opening())
        await self._async_update_proposal()
        await self._async_update_close()
        if notify_listeners:
            self.async_set_updated_data(None)

    def reason_text(self, tracker: RoomTracker, reasons: list[str]) -> str:
        """Return the reason of a room in words."""
        readings = tracker.readings
        return texts.reason_text(
            self.lang,
            reasons,
            temperature=readings.temperature,
            absolute_humidity=readings.absolute_humidity,
            outdoor_temperature=self.outdoor.temperature,
            outdoor_absolute_humidity=self.outdoor.absolute_humidity,
        )

    def _handle_event(
        self, room: RoomConfig, tracker: RoomTracker, room_event: RoomEvent
    ) -> None:
        data = room_event.data
        base = {"room_id": room.room_id, "room": room.name}
        if room_event.kind == "started":
            self.hass.bus.async_fire(
                EVENT_OPPORTUNITY_STARTED,
                {
                    **base,
                    "reasons": data["reasons"],
                    "reason_text": self.reason_text(tracker, data["reasons"]),
                },
            )
        elif room_event.kind == "ended":
            duration = texts.minutes(data["duration"])
            if data["missed"]:
                self.journal.add(
                    {
                        "type": TYPE_MISSED,
                        **base,
                        "start": data["start"].isoformat(),
                        "end": data["end"].isoformat(),
                        "duration_min": duration,
                        "reasons": data["reasons"],
                    }
                )
            self.hass.bus.async_fire(
                EVENT_OPPORTUNITY_ENDED,
                {
                    **base,
                    "reasons": data["reasons"],
                    "seized": data["seized"],
                    "missed": data["missed"],
                    "duration_min": duration,
                },
            )
        elif room_event.kind == "closed":
            entry = {
                "type": TYPE_OPENING,
                **base,
                "start": data["start"].isoformat(),
                "end": data["end"].isoformat(),
                "duration_min": texts.minutes(data["duration"]),
                "temperature_before": _round(data["temperature_before"]),
                "temperature_after": _round(data["temperature_after"]),
                "absolute_humidity_before": _round(data["absolute_humidity_before"]),
                "absolute_humidity_after": _round(data["absolute_humidity_after"]),
                "outdoor_absolute_humidity": _round(data["outdoor_absolute_humidity"]),
                "opportunity": data["opportunity"],
                "reasons": data["reasons"],
                "drop": data["drop"],
                "useful": data["useful"],
            }
            if data["tracked"]:
                self.journal.add(entry)
            self.hass.bus.async_fire(
                EVENT_OPENING_CLOSED,
                {k: v for k, v in entry.items() if k != "type"},
            )

    # ---------------------------------------------------------- notifications

    def _all_recipients(self) -> list[str]:
        if self.persons:
            return self.persons
        zone = self.hass.states.get(self.zone)
        return list(zone.attributes.get("persons", [])) if zone else []

    def _pending_rooms(self) -> list[str]:
        """Active, tracked rooms not acknowledged with Ok, in config order."""
        return [
            room_id
            for room_id, tracker in self.trackers.items()
            if tracker.active
            and self.tracked.get(room_id, True)
            and room_id not in self.notifications.acknowledged
        ]

    async def _async_update_proposal(self, *, force: bool = False) -> None:
        state = self.notifications
        active = {room_id for room_id, t in self.trackers.items() if t.active}
        # An "Ok" lasts for the airing window: it ends with the opportunity.
        state.acknowledged &= active
        pending = self._pending_rooms()
        state.proposal_rooms &= set(pending)
        if not pending:
            if state.proposal_sent:
                state.proposal_sent = False
                await self.notifier.async_clear(
                    tag=TAG_PROPOSAL, recipients=self._all_recipients()
                )
            return
        new_rooms = set(pending) - state.proposal_rooms
        if not new_rooms and not force:
            return
        if self.notifications_suspended or self.night or not self.someone_home:
            return
        if self._hold_until is not None and dt_util.utcnow() < self._hold_until:
            return
        await self._async_send_proposal(pending)

    def proposal_message(self, pending: list[str]) -> str:
        """Return the text of the proposal."""
        parts = []
        for room_id in pending:
            tracker = self.trackers[room_id]
            parts.append(
                f"{tracker.name} : {self.reason_text(tracker, tracker.active_reasons)}"
                if self.lang == "fr"
                else f"{tracker.name}: {self.reason_text(tracker, tracker.active_reasons)}"
            )
        outdoor = self.outdoor.temperature
        short = outdoor is not None and outdoor < float(
            self.options.get(
                CONF_SHORT_AIRING_OUTDOOR, DEFAULTS[CONF_SHORT_AIRING_OUTDOOR]
            )
        )
        return texts.text(
            self.lang,
            "proposal",
            rooms=texts.text(self.lang, "room_sep").join(parts),
            duration=texts.text(
                self.lang, "duration_short" if short else "duration_long"
            ),
        )

    def proposal_actions(self, pending: list[str]) -> list[dict[str, str]]:
        """One Ok per room up to 3 rooms, a single Ok beyond."""
        if len(pending) > MAX_BUTTONS_PER_ROOM:
            return [{"action": ACTION_OK_ALL, "title": texts.text(self.lang, "ok")}]
        return [
            {
                "action": f"{ACTION_OK_PREFIX}{room_id}",
                "title": texts.text(
                    self.lang, "ok_room", room=self.trackers[room_id].name
                ),
            }
            for room_id in pending
        ]

    async def _async_send_proposal(self, pending: list[str]) -> None:
        state = self.notifications
        await self.notifier.async_send(
            tag=TAG_PROPOSAL,
            title=texts.text(self.lang, "title"),
            message=self.proposal_message(pending),
            recipients=list(self.present),
            actions=self.proposal_actions(pending),
        )
        state.proposal_rooms = set(pending)
        state.proposal_sent = True
        self._last_proposal_at = dt_util.utcnow()

    async def _async_update_close(self) -> None:
        state = self.notifications
        closing = {
            room_id
            for room_id, tracker in self.trackers.items()
            if tracker.close_advised_at is not None
            and tracker.readings.is_open
            and self.tracked.get(room_id, True)
        }
        if not closing:
            state.close_rooms = set()
            if state.close_sent:
                state.close_sent = False
                await self.notifier.async_clear(
                    tag=TAG_CLOSE, recipients=self._all_recipients()
                )
            return
        new_rooms = closing - state.close_rooms
        state.close_rooms &= closing
        if not new_rooms:
            return
        if self.notifications_suspended or not self.someone_home:
            return
        parts = []
        for room_id in self.trackers:
            if room_id not in closing:
                continue
            tracker = self.trackers[room_id]
            parts.append(
                texts.text(
                    self.lang,
                    "close_room",
                    room=tracker.name,
                    inside=texts.number(self.lang, tracker.readings.absolute_humidity),
                    outside=texts.number(self.lang, self.outdoor.absolute_humidity),
                )
            )
        await self.notifier.async_send(
            tag=TAG_CLOSE,
            title=texts.text(self.lang, "title"),
            message=texts.text(
                self.lang, "close", rooms=texts.text(self.lang, "room_sep").join(parts)
            ),
            recipients=list(self.present),
        )
        state.close_rooms = set(closing)
        state.close_sent = True

    async def _async_notification_action(self, event: Event) -> None:
        await self.async_handle_action(str(event.data.get("action", "")))

    async def async_handle_action(self, action: str) -> None:
        """Handle an Ok pressed on a notification."""
        if not action.startswith(ACTION_OK_PREFIX):
            return
        state = self.notifications
        pending = self._pending_rooms()
        if action == ACTION_OK_ALL:
            state.acknowledged.update(pending)
        else:
            room_id = action.removeprefix(ACTION_OK_PREFIX)
            if room_id not in self.trackers:
                return
            state.acknowledged.add(room_id)
        remaining = self._pending_rooms()
        if remaining:
            if not self.notifications_suspended and self.someone_home:
                await self._async_send_proposal(remaining)
        elif state.proposal_sent:
            state.proposal_sent = False
            state.proposal_rooms = set()
            await self.notifier.async_clear(
                tag=TAG_PROPOSAL, recipients=self._all_recipients()
            )
        self.async_update_listeners()

    async def _async_daily_clear(self, _now: datetime) -> None:
        """Remove yesterday's proposal everywhere."""
        recipients = self._all_recipients()
        await self.notifier.async_clear(tag=TAG_PROPOSAL, recipients=recipients)
        await self.notifier.async_clear(tag=TAG_CLOSE, recipients=recipients)
        self.notifications = NotificationState(
            acknowledged=set(self.notifications.acknowledged)
        )

    # ---------------------------------------------------------------- repairs

    async def _async_check_configuration(self, _now: datetime | None = None) -> None:
        """Raise repair issues for problems the user must fix."""
        ent_reg = er.async_get(self.hass)
        missing = [
            entity_id
            for entity_id in self._watched_entities()
            if entity_id != "zone.home"
            and self.hass.states.get(entity_id) is None
            and ent_reg.async_get(entity_id) is None
        ]
        if missing:
            ir.async_create_issue(
                self.hass,
                DOMAIN,
                "missing_entities",
                is_fixable=False,
                severity=ir.IssueSeverity.WARNING,
                translation_key="missing_entities",
                translation_placeholders={"entities": ", ".join(missing)},
            )
        else:
            ir.async_delete_issue(self.hass, DOMAIN, "missing_entities")

        unreachable = self.options.get(
            CONF_NOTIFY_MODE, DEFAULTS[CONF_NOTIFY_MODE]
        ) == NOTIFY_MODE_MOBILE_APP and not self.notifier.services_for(
            self._all_recipients()
        )
        if unreachable:
            ir.async_create_issue(
                self.hass,
                DOMAIN,
                "no_notify_target",
                is_fixable=False,
                severity=ir.IssueSeverity.WARNING,
                translation_key="no_notify_target",
            )
        else:
            ir.async_delete_issue(self.hass, DOMAIN, "no_notify_target")

    # ------------------------------------------------------------- journal

    def counters(self, room_id: str) -> dict[str, Any]:
        """Return today's counters of a room."""
        now = dt_util.utcnow()
        start = self.journal.day_start(now)
        entries = self.journal.between(start, now, [room_id])
        openings = [e for e in entries if e["type"] == TYPE_OPENING]
        minutes_open = sum(e.get("duration_min", 0) for e in openings)
        tracker = self.trackers[room_id]
        if tracker.open_since is not None:
            minutes_open += texts.minutes(now - max(tracker.open_since, start))
        last_drop = None
        for entry in reversed(self.journal.entries):
            if entry["room_id"] == room_id and entry["type"] == TYPE_OPENING:
                last_drop = entry.get("drop")
                break
        return {
            "openings": len(openings),
            "useful_openings": len([e for e in openings if e.get("useful")]),
            "minutes_open": minutes_open,
            "missed": len([e for e in entries if e["type"] == TYPE_MISSED]),
            "last_drop": last_drop,
        }

    def reset_journal(self, *, clear: bool = False) -> None:
        """Start a new journal day."""
        self.journal.reset(dt_util.utcnow(), clear=clear)
        self.async_update_listeners()

    def room_id_for(self, value: str) -> str | None:
        """Find a room by id or name."""
        if value in self.rooms:
            return value
        lowered = value.strip().lower()
        for room_id, room in self.rooms.items():
            if room.name.lower() == lowered:
                return room_id
        return None

    def set_tracked(self, room_id: str, tracked: bool) -> None:
        """Enable or disable a room."""
        self.tracked[room_id] = tracked

    def diagnostics(self) -> dict[str, Any]:
        """Return the runtime state for diagnostics."""
        return {
            "outdoor": {
                "temperature": self.outdoor.temperature,
                "humidity": self.outdoor.humidity,
                "absolute_humidity": self.outdoor.absolute_humidity,
                "raining": self.outdoor.raining,
            },
            "night": self.night,
            "someone_home": self.someone_home,
            "notifications_suspended": self.notifications_suspended,
            "rooms": {
                room_id: {
                    "tracked": self.tracked.get(room_id, True),
                    "readings": {
                        "temperature": t.readings.temperature,
                        "humidity": t.readings.humidity,
                        "absolute_humidity": t.readings.absolute_humidity,
                        "is_open": t.readings.is_open,
                    },
                    "reasons_now": t.reasons_now,
                    "active": t.active,
                    "active_since": t.active_since.isoformat()
                    if t.active_since
                    else None,
                    "advice": t.advice,
                    "open_since": t.open_since.isoformat() if t.open_since else None,
                }
                for room_id, t in self.trackers.items()
            },
            "notifications": {
                "proposal_sent": self.notifications.proposal_sent,
                "proposal_rooms": sorted(self.notifications.proposal_rooms),
                "acknowledged": sorted(self.notifications.acknowledged),
                "close_sent": self.notifications.close_sent,
            },
            "journal_entries": len(self.journal.entries),
        }


def _round(value: float | None, digits: int = 2) -> float | None:
    return None if value is None else round(value, digits)
