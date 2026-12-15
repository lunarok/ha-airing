"""Coordinator: reads the sensors, runs the room logic, journals and notifies."""

from __future__ import annotations

from dataclasses import dataclass, field, replace
from datetime import datetime, time, timedelta
import logging
from typing import Any

from homeassistant.components.cover import CoverEntityFeature
from homeassistant.config_entries import ConfigEntry, ConfigSubentry
from homeassistant.const import (
    ATTR_ENTITY_ID,
    ATTR_FRIENDLY_NAME,
    ATTR_SUPPORTED_FEATURES,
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
from homeassistant.exceptions import HomeAssistantError
from homeassistant.helpers import entity_registry as er, issue_registry as ir
from homeassistant.helpers.dispatcher import async_dispatcher_send
from homeassistant.helpers.event import (
    async_call_later,
    async_track_state_change_event,
    async_track_time_change,
)
from homeassistant.helpers.update_coordinator import DataUpdateCoordinator
from homeassistant.util import dt as dt_util

from . import calc, texts
from .auto import AutoOpening, AutoWindow, is_blocking, opening_position
from .const import (
    ACTION_CLOSE_ALL,
    ACTION_CLOSE_HEAT,
    ACTION_CLOSE_PREFIX,
    ACTION_OK_ALL,
    ACTION_OK_PREFIX,
    ACTION_OPEN_ALL,
    ACTION_OPEN_PREFIX,
    ACTION_PREFIX,
    AUTO_CLOSE_ADVICE,
    AUTO_CLOSE_BLOCKED,
    AUTO_CLOSE_DISABLED,
    AUTO_CLOSE_HEAT_IN,
    AUTO_CLOSE_MANUAL,
    AUTO_CLOSE_MAX_DURATION,
    AUTO_CLOSE_NIGHT,
    AUTO_CLOSE_RAIN,
    AUTO_CLOSE_WIND,
    AUTO_REST_SECONDS,
    CLOSE_REASON_RAIN,
    CLOSE_REASON_TOO_LONG,
    CONF_ABSOLUTE_HUMIDITY,
    CONF_AREA,
    CONF_AUTO_COVERS,
    CONF_AUTO_REASONS,
    CONF_BLOCKER_STATES,
    CONF_BLOCKERS,
    CONF_CLEAR_TIME,
    CONF_CO2,
    CONF_COOL_POSITION,
    CONF_COOLING_COVERS,
    CONF_COOLING_TEMPERATURE,
    CONF_DAY_END,
    CONF_DAY_START,
    CONF_DAY_VALUES,
    CONF_DRY_POSITION,
    CONF_EXTRA_WINDOWS,
    CONF_FORGOTTEN_HEAT,
    CONF_FORGOTTEN_INDOOR_TEMPERATURE,
    CONF_HUMIDITY,
    CONF_MAX_DURATION,
    CONF_MAX_DURATION_COLD,
    CONF_NIGHT_END,
    CONF_NIGHT_ENTITY,
    CONF_NIGHT_MODE,
    CONF_NIGHT_START,
    CONF_NIGHT_VALUES,
    CONF_NOTIFY_AUTOMATIC,
    CONF_NOTIFY_AWAY,
    CONF_NOTIFY_MODE,
    CONF_OPEN_AT_NIGHT,
    CONF_OPEN_POSITION,
    CONF_OPENINGS,
    CONF_OUTDOOR_ABSOLUTE_HUMIDITY,
    CONF_OUTDOOR_HUMIDITY,
    CONF_OUTDOOR_TEMPERATURE,
    CONF_PERSONS,
    CONF_PRESENCE_ZONE,
    CONF_RAIN,
    CONF_RETURN_DELAY,
    CONF_ROOM_RAIN,
    CONF_SHORT_AIRING_OUTDOOR,
    CONF_TEMPERATURE,
    CONF_WIND_GUST,
    CONF_WINDOW_MODE,
    COOLING_REASON_RAIN,
    COOLING_REASON_WIND,
    COVER_RETRY_SECONDS,
    DEFAULTS,
    DOMAIN,
    EVENT_NIGHT_COOLING_CLOSED,
    EVENT_NIGHT_COOLING_OPENED,
    EVENT_OPENING_CLOSED,
    EVENT_OPPORTUNITY_ENDED,
    EVENT_OPPORTUNITY_STARTED,
    EVENT_SAFETY_CLOSED,
    EVENT_WINDOW_FORGOTTEN,
    EVENT_WINDOWS_CLOSED,
    EVENT_WINDOWS_OPENED,
    FORGOTTEN_COLD,
    FORGOTTEN_HEAT,
    FORGOTTEN_RAIN,
    MAX_BUTTONS,
    MAX_BUTTONS_PER_ROOM,
    MOBILE_APP_ACTION_EVENT,
    NIGHT_MODE_ENTITY,
    NOTIFY_MODE_MOBILE_APP,
    NOTIFY_MODE_PERSISTENT,
    REASON_CO2,
    REASON_COOL,
    REASON_DRY,
    SIGNAL_UPDATED,
    STARTUP_GRACE_SECONDS,
    SUBENTRY_ROOM,
    TAG_AUTO_PREFIX,
    TAG_CLOSE,
    TAG_COOLING,
    TAG_FORGOTTEN,
    TAG_PROPOSAL,
    UPDATE_INTERVAL_SECONDS,
    WINDOW_MODE_AUTOMATIC,
    WINDOW_MODE_NOTIFY,
    WINDOW_MODE_OFF,
    WINDOW_MODES,
)
from .cooling import (
    CoolingInputs,
    CoolingThresholds,
    NightCooling,
    safety_reason,
)
from .engine import (
    OutdoorReadings,
    RoomEvent,
    RoomReadings,
    RoomTracker,
    Thresholds,
)
from .forgotten import ForgottenThresholds, ForgottenWindows, heat_coming_in
from .journal import TYPE_MISSED, TYPE_OPENING, Journal
from .notifier import Notifier

_LOGGER = logging.getLogger(__name__)

_INVALID = (STATE_UNKNOWN, STATE_UNAVAILABLE, "", None)

type AiringConfigEntry = ConfigEntry[AiringCoordinator]

_SPEED_TO_KMH = {"km/h": 1.0, "m/s": 3.6, "mph": 1.609344, "kn": 1.852, "ft/s": 1.09728}


def _comfort(temperature: float | None, humidity: float | None) -> dict[str, Any]:
    if temperature is None or humidity is None or humidity <= 0:
        return {}
    return calc.comfort(temperature, humidity)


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
    persons: list[str] = field(default_factory=list)
    co2: list[str] = field(default_factory=list)
    open_position: int = int(DEFAULTS[CONF_OPEN_POSITION])
    rain: list[str] = field(default_factory=list)
    # None: the 0.2 rule, notified away from home with motorized windows.
    notify_away: bool | None = None
    max_duration: float = float(DEFAULTS[CONF_MAX_DURATION])
    max_duration_cold: float = float(DEFAULTS[CONF_MAX_DURATION_COLD])
    window_mode: str = WINDOW_MODE_NOTIFY
    auto_covers: list[str] = field(default_factory=list)
    dry_position: int | None = None
    cool_position: int | None = None
    auto_reasons: list[str] = field(default_factory=lambda: [REASON_DRY, REASON_COOL])
    blockers: list[str] = field(default_factory=list)
    blocker_states: list[str] = field(default_factory=list)
    open_at_night: bool = False
    notify_automatic: bool = True

    @classmethod
    def from_subentry(cls, subentry: ConfigSubentry) -> RoomConfig:
        """Build from a subentry."""
        data = subentry.data

        def position(key: str) -> int | None:
            value = data.get(key)
            return int(value) if value else None

        mode = data.get(CONF_WINDOW_MODE, WINDOW_MODE_NOTIFY)
        notify_away = data.get(CONF_NOTIFY_AWAY)
        return cls(
            room_id=subentry.subentry_id,
            name=subentry.title,
            area=data.get(CONF_AREA) or None,
            temperature=list(data.get(CONF_TEMPERATURE, [])),
            humidity=list(data.get(CONF_HUMIDITY, [])),
            absolute_humidity=list(data.get(CONF_ABSOLUTE_HUMIDITY, [])),
            openings=list(data.get(CONF_OPENINGS, [])),
            persons=list(data.get(CONF_PERSONS, [])),
            co2=list(data.get(CONF_CO2, [])),
            open_position=int(
                data.get(CONF_OPEN_POSITION, DEFAULTS[CONF_OPEN_POSITION])
            ),
            rain=list(data.get(CONF_ROOM_RAIN, [])),
            notify_away=None if notify_away is None else bool(notify_away),
            max_duration=float(
                data.get(CONF_MAX_DURATION, DEFAULTS[CONF_MAX_DURATION])
            ),
            max_duration_cold=float(
                data.get(CONF_MAX_DURATION_COLD, DEFAULTS[CONF_MAX_DURATION_COLD])
            ),
            window_mode=mode if mode in WINDOW_MODES else WINDOW_MODE_NOTIFY,
            auto_covers=list(data.get(CONF_AUTO_COVERS, [])),
            dry_position=position(CONF_DRY_POSITION),
            cool_position=position(CONF_COOL_POSITION),
            auto_reasons=list(
                data.get(CONF_AUTO_REASONS, [REASON_DRY, REASON_COOL, REASON_CO2])
            ),
            blockers=list(data.get(CONF_BLOCKERS, [])),
            blocker_states=list(data.get(CONF_BLOCKER_STATES, [])),
            open_at_night=bool(data.get(CONF_OPEN_AT_NIGHT, False)),
            notify_automatic=bool(data.get(CONF_NOTIFY_AUTOMATIC, True)),
        )

    @property
    def covers(self) -> list[str]:
        """Return the motorized windows of the room."""
        return [e for e in self.openings if e.startswith("cover.")]

    @property
    def has_humidity(self) -> bool:
        """Return False for a room with temperature sensors only."""
        return bool(self.humidity)

    @property
    def has_co2(self) -> bool:
        """Return True for a room with CO2 sensors."""
        return bool(self.co2)

    @property
    def controlled_covers(self) -> list[str]:
        """Return the motorized windows the room may move (none when off)."""
        return [] if self.window_mode == WINDOW_MODE_OFF else self.covers

    @property
    def driven_covers(self) -> list[str]:
        """Return the windows opened and closed by the automatic mode."""
        if self.window_mode != WINDOW_MODE_AUTOMATIC:
            return []
        chosen = [c for c in self.auto_covers if c in self.covers]
        return chosen or self.covers

    @property
    def automatic(self) -> bool:
        """Return True when the room opens its windows by itself."""
        return bool(self.driven_covers)

    @property
    def notified_away(self) -> bool:
        """Return True when the room's people are notified away from home."""
        if self.notify_away is None:
            return bool(self.covers)
        return self.notify_away

    @property
    def windows(self) -> list[str]:
        """Return the manual openings (contact sensors) of the room."""
        return [e for e in self.openings if not e.startswith("cover.")]

    @property
    def entities(self) -> list[str]:
        """Return every source entity."""
        return [
            *self.temperature,
            *self.humidity,
            *self.absolute_humidity,
            *self.co2,
            *self.openings,
            *self.rain,
            *self.blockers,
        ]


@dataclass(slots=True)
class NotificationState:
    """What has been sent, to avoid repeating it."""

    # person -> rooms of the notification they received
    proposal: dict[str, tuple[str, ...]] = field(default_factory=dict)
    acknowledged: set[str] = field(default_factory=set)
    close: dict[str, tuple[str, ...]] = field(default_factory=dict)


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
        self.cooling_thresholds = CoolingThresholds.from_options(options)
        self.forgotten_thresholds = ForgottenThresholds.from_options(options)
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
        self.cooling_enabled = False
        self.cooling = NightCooling()
        self.forgotten = ForgottenWindows()
        self.outdoor = OutdoorReadings()
        self.night = False
        self.day = True
        self.gust: float | None = None
        self.floor_temperature: float | None = None
        self.safety: str | None = None
        self._started_at = dt_util.utcnow()
        self._cover_commands: dict[str, datetime] = {}
        self.present: list[str] = []
        self.notifications = NotificationState()
        self.lang = texts.language(hass.config.language)
        self._unsubs: list[CALLBACK_TYPE] = []
        self._return_unsub: CALLBACK_TYPE | None = None
        self._hold_until: datetime | None = None
        self._last_proposal_at: datetime | None = None
        # Windows opened by the rooms themselves (automatic mode)
        self.auto: dict[str, AutoOpening] = {}
        self.auto_last_close: dict[str, str] = {}
        self._auto_rest_until: dict[str, datetime] = {}
        # Windows a room is closing: cover -> until when it is expected closed
        self._auto_closing: dict[str, datetime] = {}
        # Set when the window mode is changed from its select entity: the
        # entry is then updated without a reload.
        self.skip_reload = False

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
            *opts.get(CONF_WIND_GUST, []),
            *opts.get(CONF_EXTRA_WINDOWS, []),
            *opts.get(CONF_FORGOTTEN_INDOOR_TEMPERATURE, []),
            *opts.get(CONF_COOLING_COVERS, []),
            *opts.get(CONF_COOLING_TEMPERATURE, []),
            *self.persons,
            self.zone,
        ]
        if opts.get(CONF_NIGHT_MODE) == NIGHT_MODE_ENTITY and opts.get(
            CONF_NIGHT_ENTITY
        ):
            entities.append(opts[CONF_NIGHT_ENTITY])
        for room in self.rooms.values():
            entities.extend(room.entities)
            entities.extend(room.persons)
        return list(dict.fromkeys(entities))

    async def async_setup(self) -> None:
        """Load the journal and start listening."""
        await self.journal.async_load()
        for room_id, opening in self.journal.ongoing.items():
            if (tracker := self.trackers.get(room_id)) is not None:
                tracker.restore_opening(opening)
        cooling = self.journal.cooling
        self.cooling.active = bool(cooling.get("active"))
        self.cooling.opened = list(cooling.get("opened", []))
        for room_id, data in list(self.journal.auto.items()):
            if room_id not in self.rooms:
                self.journal.set_auto(room_id, None)
                continue
            try:
                self.auto[room_id] = AutoOpening.from_dict(data)
            except (KeyError, TypeError, ValueError):
                _LOGGER.warning("Airing could not restore the windows of %s", room_id)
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

    def is_on(self, entity_id: str) -> bool | None:
        """Return the on/open state of an entity, None when unknown."""
        return self._is_on(entity_id)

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

    def _read_gust(self) -> float | None:
        """Return the strongest gust in km/h."""
        values = []
        for entity_id in self.options.get(CONF_WIND_GUST, []):
            if (value := self._number(entity_id)) is None:
                continue
            state = self.hass.states.get(entity_id)
            unit = state.attributes.get(ATTR_UNIT_OF_MEASUREMENT) if state else None
            values.append(value * _SPEED_TO_KMH.get(str(unit), 1.0))
        return max(values) if values else None

    def _read_outdoor(self) -> OutdoorReadings:
        opts = self.options
        temperature = self._mean(
            opts.get(CONF_OUTDOOR_TEMPERATURE, []), temperature=True
        )
        humidity = self._mean(opts.get(CONF_OUTDOOR_HUMIDITY, []))
        return OutdoorReadings(
            comfort=_comfort(temperature, humidity),
            temperature=temperature,
            humidity=humidity,
            absolute_humidity=self._read_absolute(
                opts.get(CONF_OUTDOOR_ABSOLUTE_HUMIDITY, []), temperature, humidity
            ),
            raining=bool(self._any_on(opts.get(CONF_RAIN, []))),
        )

    def _read_co2(self, entity_ids: list[str]) -> float | None:
        """Return the highest CO2 value: the room is as stale as its worst spot."""
        values = [v for e in entity_ids if (v := self._number(e)) is not None]
        return max(values) if values else None

    def _read_room(self, room: RoomConfig) -> RoomReadings:
        temperature = self._mean(room.temperature, temperature=True)
        is_open = self._any_on(room.openings) if room.openings else False
        co2 = self._read_co2(room.co2)
        if not room.has_humidity:
            return RoomReadings(
                temperature=temperature, is_open=is_open, has_humidity=False, co2=co2
            )
        humidity = self._mean(room.humidity)
        dew = (
            calc.dew_point(temperature, humidity)
            if temperature is not None and humidity is not None
            else None
        )
        return RoomReadings(
            comfort=_comfort(temperature, humidity),
            temperature=temperature,
            humidity=humidity,
            absolute_humidity=self._read_absolute(
                room.absolute_humidity, temperature, humidity
            ),
            dew_point=dew,
            is_open=is_open,
            co2=co2,
        )

    def room_outdoor(self, room: RoomConfig) -> OutdoorReadings:
        """Return the outdoor values seen by a room (with its own rain)."""
        if not room.rain or self.outdoor.raining or not self._any_on(room.rain):
            return self.outdoor
        return replace(self.outdoor, raining=True)

    def max_open(self, room: RoomConfig) -> timedelta | None:
        """Return how long the room may stay open (shorter in the cold)."""
        outdoor = self.outdoor.temperature
        cold = outdoor is not None and outdoor < float(
            self.options.get(
                CONF_SHORT_AIRING_OUTDOOR, DEFAULTS[CONF_SHORT_AIRING_OUTDOOR]
            )
        )
        minutes = room.max_duration_cold if cold else room.max_duration
        return timedelta(minutes=minutes) if minutes > 0 else None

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

    def _is_day(self, now: datetime) -> bool:
        """Return True during the day (no night cooling)."""
        opts = self.options
        if opts.get(CONF_NIGHT_MODE) == NIGHT_MODE_ENTITY:
            values = opts.get(CONF_DAY_VALUES) or []
            if not values:
                return not self.night
            entity_id = opts.get(CONF_NIGHT_ENTITY)
            state = self.hass.states.get(entity_id) if entity_id else None
            # Unknown: treat as day, so that nothing is opened.
            return state is None or state.state in values
        start = _parse_time(opts.get(CONF_DAY_START) or str(DEFAULTS[CONF_DAY_START]))
        end = _parse_time(opts.get(CONF_DAY_END) or str(DEFAULTS[CONF_DAY_END]))
        current = dt_util.as_local(now).time()
        if start == end:
            return True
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

    def known_persons(self) -> list[str]:
        """Return the people allowed by default (all people when none is set)."""
        if self.persons:
            return self.persons
        persons = set(self.hass.states.async_entity_ids("person"))
        if (zone := self.hass.states.get(self.zone)) is not None:
            persons.update(zone.attributes.get("persons", []))
        return sorted(persons)

    def authorized(self, room_id: str) -> list[str]:
        """Return the people who receive the notifications of a room."""
        return self.rooms[room_id].persons or self.known_persons()

    def _room_targets(self, room_id: str) -> list[str]:
        """Return the people to notify about a room.

        People at home, or anywhere when the room says so (by default, the
        rooms with motorized windows, to open or close them from a phone).
        """
        authorized = self.authorized(room_id)
        if self.rooms[room_id].notified_away:
            return authorized
        return [person for person in authorized if person in self.present]

    def _targets(self, rooms: list[str]) -> dict[str, tuple[str, ...]]:
        """Return person -> rooms (in config order) to notify."""
        result: dict[str, list[str]] = {}
        for room_id in self.rooms:
            if room_id not in rooms:
                continue
            for person in self._room_targets(room_id):
                result.setdefault(person, []).append(room_id)
        return {person: tuple(r) for person, r in result.items()}

    def _house_recipients(self) -> list[str]:
        """People at home, or everyone allowed when nobody is at home."""
        return list(self.present) or self.known_persons()

    # ------------------------------------------------------------ evaluation

    @callback
    def async_update_listeners(self) -> None:
        """Update the entities, then the Lovelace cards."""
        super().async_update_listeners()
        async_dispatcher_send(self.hass, SIGNAL_UPDATED)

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
        self.gust = self._read_gust()
        for room_id, room in self.rooms.items():
            tracker = self.trackers[room_id]
            events = tracker.update(
                now,
                self._read_room(room),
                self.room_outdoor(room),
                self.thresholds,
                night=self.night,
                tracked=self.tracked.get(room_id, True),
                night_reasons=self._night_reasons(room),
                max_open=self.max_open(room),
            )
            if (
                tracker.opening is not None
                and room_id in self.auto
                and "automatic" not in tracker.opening
            ):
                # The room opened by itself: journaled as automatic, and the
                # advice to close follows the reasons it opened for.
                tracker.opening["automatic"] = True
                tracker.opening["reasons"] = list(self.auto[room_id].reasons)
            for room_event in events:
                self._handle_event(room, tracker, room_event)
            self.journal.set_ongoing(room_id, tracker.persistable_opening())
        await self._async_update_proposal()
        await self._async_update_close()
        self.day = self._is_day(now)
        self.floor_temperature = self._mean(
            self.options.get(CONF_COOLING_TEMPERATURE, []), temperature=True
        )
        if now - self._started_at >= timedelta(seconds=STARTUP_GRACE_SECONDS):
            # No physical action while the sensors may still be starting.
            await self._async_update_cooling(now)
            await self._async_update_safety(now)
            await self._async_update_automatic(now)
        await self._async_update_forgotten(now)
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
            co2=readings.co2,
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
                "temperature_drop": data["temperature_drop"],
                "useful": data["useful"],
                "automatic": data["automatic"],
            }
            if room.has_co2:
                entry["co2_before"] = _ppm(data["co2_before"])
                entry["co2_after"] = _ppm(data["co2_after"])
                entry["co2_drop"] = data["co2_drop"]
            if data["tracked"]:
                self.journal.add(entry)
            self.hass.bus.async_fire(
                EVENT_OPENING_CLOSED,
                {k: v for k, v in entry.items() if k != "type"},
            )

    # ---------------------------------------------------------- notifications

    def _all_recipients(self) -> list[str]:
        recipients = list(self.persons)
        if not recipients:
            zone = self.hass.states.get(self.zone)
            recipients = list(zone.attributes.get("persons", [])) if zone else []
        for room in self.rooms.values():
            recipients.extend(room.persons)
        return list(dict.fromkeys(recipients))

    def pending_rooms(self) -> list[str]:
        """Active, tracked rooms not acknowledged with Ok, in config order."""
        return [
            room_id
            for room_id, tracker in self.trackers.items()
            if tracker.active
            and self.tracked.get(room_id, True)
            and room_id not in self.notifications.acknowledged
            # A room in automatic mode opens by itself: nothing to propose.
            and not self.rooms[room_id].automatic
        ]

    def _groups(
        self, targets: dict[str, tuple[str, ...]]
    ) -> dict[tuple[str, ...], list[str]]:
        """Group the people who get the same rooms: one notification each."""
        if self.notifier.mode == NOTIFY_MODE_PERSISTENT:
            # A single Home Assistant notification: every room in it.
            rooms = {room for value in targets.values() for room in value}
            ordered = tuple(room_id for room_id in self.rooms if room_id in rooms)
            return {ordered: list(targets)} if ordered else {}
        groups: dict[tuple[str, ...], list[str]] = {}
        for person, rooms in targets.items():
            groups.setdefault(rooms, []).append(person)
        return groups

    async def _async_clear_people(
        self,
        tag: str,
        sent: dict[str, tuple[str, ...]],
        targets: dict[str, tuple[str, ...]],
    ) -> None:
        """Remove the notification of the people who have nothing left."""
        stale = [person for person in sent if person not in targets]
        if not stale:
            return
        for person in stale:
            del sent[person]
        if self.notifier.mode == NOTIFY_MODE_PERSISTENT and sent:
            return
        await self.notifier.async_clear(tag=tag, recipients=stale)

    async def _async_update_proposal(
        self, *, force: bool = False, refresh: bool = False
    ) -> None:
        """Send, update or remove the proposal.

        force: send again to everyone (return home). refresh: send again to the
        people whose list of rooms changed (Ok pressed).
        """
        state = self.notifications
        active = {room_id for room_id, t in self.trackers.items() if t.active}
        # An "Ok" lasts for the airing window: it ends with the opportunity.
        state.acknowledged &= active
        pending = self.pending_rooms()
        targets = self._targets(pending)
        await self._async_clear_people(TAG_PROPOSAL, state.proposal, targets)
        blocked = (
            self.notifications_suspended
            or self.night
            or (self._hold_until is not None and dt_util.utcnow() < self._hold_until)
        )
        due = {
            person: rooms
            for person, rooms in targets.items()
            if force
            or set(rooms) - set(state.proposal.get(person, ()))
            or (refresh and rooms != state.proposal.get(person))
        }
        # What the people still have on their phone: the rooms still pending.
        for person, rooms in state.proposal.items():
            state.proposal[person] = tuple(r for r in rooms if r in pending)
        if due and not blocked:
            await self._async_send_proposal(due)

    def proposal_message(self, pending: list[str] | tuple[str, ...]) -> str:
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

    def _buttons(
        self,
        rooms: list[str] | tuple[str, ...],
        prefix: str,
        all_action: str,
        key: str,
    ) -> tuple[list[dict[str, str]], list[dict[str, str]]]:
        """Return (one button per room, a single button) for these rooms."""
        per_room = [
            {
                "action": f"{prefix}{room_id}",
                "title": texts.text(
                    self.lang, f"{key}_room", room=self.trackers[room_id].name
                ),
            }
            for room_id in rooms
        ]
        single = (
            [{"action": all_action, "title": texts.text(self.lang, key)}]
            if rooms
            else []
        )
        return per_room, single

    def proposal_actions(
        self, pending: list[str] | tuple[str, ...]
    ) -> list[dict[str, str]]:
        """Ok buttons, and Open buttons for the rooms with motorized windows.

        One Ok per room up to 3 rooms, a single Ok beyond. Phones show at most
        3 buttons: when Ok and Open buttons do not fit, the Open buttons are
        grouped first, then the Ok buttons.
        """
        ok_rooms, ok_all = self._buttons(pending, ACTION_OK_PREFIX, ACTION_OK_ALL, "ok")
        if len(pending) > MAX_BUTTONS_PER_ROOM:
            ok_rooms = ok_all
        motorized = [r for r in pending if self.rooms[r].controlled_covers]
        open_rooms, open_all = self._buttons(
            motorized, ACTION_OPEN_PREFIX, ACTION_OPEN_ALL, "open"
        )
        for oks, opens in (
            (ok_rooms, open_rooms),
            (ok_rooms, open_all),
            (ok_all, open_rooms),
        ):
            if len(oks) + len(opens) <= MAX_BUTTONS:
                return oks + opens
        return ok_all + open_all

    async def _async_send_proposal(self, targets: dict[str, tuple[str, ...]]) -> None:
        state = self.notifications
        for rooms, persons in self._groups(targets).items():
            await self.notifier.async_send(
                tag=TAG_PROPOSAL,
                title=texts.text(self.lang, "title"),
                message=self.proposal_message(rooms),
                recipients=persons,
                actions=self.proposal_actions(rooms),
            )
            for person in persons:
                state.proposal[person] = rooms
        self._last_proposal_at = dt_util.utcnow()

    def _closing_rooms(self) -> list[str]:
        return [
            room_id
            for room_id, tracker in self.trackers.items()
            if tracker.close_advised_at is not None
            and tracker.readings.is_open
            and self.tracked.get(room_id, True)
            and not self._opened_by_integration(self.rooms[room_id])
        ]

    def _opened_by_integration(self, room: RoomConfig) -> bool:
        """Return True when only the integration's windows are open.

        What the room or the night cooling opened, they close by themselves:
        no "you can close" for those.
        """
        now = dt_util.utcnow()
        self._auto_closing = {
            cover: until
            for cover, until in self._auto_closing.items()
            if now < until and self._cover_is_open(cover)
        }
        managed = {*self.cooling.opened, *self.auto_owned(), *self._auto_closing}
        opened = [o for o in room.openings if self._is_on(o)]
        return bool(opened) and all(o in managed for o in opened)

    def _close_room_text(self, room_id: str) -> str:
        tracker = self.trackers[room_id]
        readings = tracker.readings
        why = texts.close_reason_text(
            self.lang,
            tracker.close_reason,
            temperature=readings.temperature,
            humidity=readings.humidity,
            absolute_humidity=readings.absolute_humidity,
            outdoor_temperature=self.outdoor.temperature,
            outdoor_absolute_humidity=self.outdoor.absolute_humidity,
            open_minutes=self._open_minutes(tracker),
            co2=readings.co2,
        )
        return texts.text(self.lang, "close_room", room=tracker.name, why=why)

    @staticmethod
    def _open_minutes(tracker: RoomTracker) -> int | None:
        since = tracker.open_since
        return None if since is None else texts.minutes(dt_util.utcnow() - since)

    async def _async_update_close(self) -> None:
        state = self.notifications
        closing = self._closing_rooms()
        targets = self._targets(closing)
        await self._async_clear_people(TAG_CLOSE, state.close, targets)
        for person, rooms in state.close.items():
            state.close[person] = tuple(r for r in rooms if r in closing)
        if not targets or self.notifications_suspended:
            return
        due = {
            person: rooms
            for person, rooms in targets.items()
            if set(rooms) - set(state.close.get(person, ()))
        }
        if not due:
            return
        for rooms, persons in self._groups(due).items():
            parts = [self._close_room_text(room_id) for room_id in rooms]
            motorized = [r for r in rooms if self.rooms[r].controlled_covers]
            per_room, single = self._buttons(
                motorized, ACTION_CLOSE_PREFIX, ACTION_CLOSE_ALL, "close_button"
            )
            await self.notifier.async_send(
                tag=TAG_CLOSE,
                title=texts.text(self.lang, "title"),
                message=texts.text(
                    self.lang,
                    "close",
                    rooms=texts.text(self.lang, "room_sep").join(parts),
                ),
                recipients=persons,
                actions=per_room if len(per_room) <= MAX_BUTTONS else single,
            )
            for person in persons:
                state.close[person] = rooms

    async def _async_notification_action(self, event: Event) -> None:
        await self.async_handle_action(str(event.data.get("action", "")))

    async def async_handle_action(self, action: str) -> None:
        """Handle a button pressed on a notification."""
        if not action.startswith(ACTION_PREFIX):
            return
        state = self.notifications
        pending = self.pending_rooms()
        if action == ACTION_OK_ALL:
            state.acknowledged.update(pending)
        elif action == ACTION_OPEN_ALL:
            rooms = [r for r in pending if self.rooms[r].controlled_covers]
            if await self.async_open_rooms(rooms, raise_on_unsafe=False):
                state.acknowledged.update(rooms)
        elif action == ACTION_CLOSE_ALL:
            await self.async_close_rooms(
                [r for r in self._closing_rooms() if self.rooms[r].controlled_covers]
            )
        elif action == ACTION_CLOSE_HEAT:
            await self.async_close_heat()
        else:
            for prefix in (ACTION_OK_PREFIX, ACTION_OPEN_PREFIX, ACTION_CLOSE_PREFIX):
                if action.startswith(prefix):
                    room_id = action.removeprefix(prefix)
                    break
            else:
                return
            if room_id not in self.trackers:
                return
            if prefix == ACTION_OK_PREFIX:
                state.acknowledged.add(room_id)
            elif prefix == ACTION_OPEN_PREFIX:
                if await self.async_open_rooms([room_id], raise_on_unsafe=False):
                    state.acknowledged.add(room_id)
            else:
                await self.async_close_rooms([room_id])
        await self._async_update_proposal(refresh=True)
        self.async_update_listeners()

    # ------------------------------------------------------ motorized windows

    def _cover_is_open(self, entity_id: str) -> bool | None:
        return self._is_on(entity_id)

    def unsafe_reason(self) -> str | None:
        """Return why motorized windows must not be opened now."""
        return safety_reason(self.outdoor.raining, self.gust, self.cooling_thresholds)

    async def _async_cover_call(
        self, entity_id: str, service: str, data: dict[str, Any] | None = None
    ) -> bool:
        try:
            await self.hass.services.async_call(
                "cover",
                service,
                {ATTR_ENTITY_ID: entity_id, **(data or {})},
                blocking=False,
            )
        except HomeAssistantError as err:
            _LOGGER.warning("Airing could not move %s: %s", entity_id, err)
            return False
        return True

    async def _async_open_cover(self, entity_id: str, position: int) -> bool:
        state = self.hass.states.get(entity_id)
        features = int(state.attributes.get(ATTR_SUPPORTED_FEATURES, 0)) if state else 0
        if position < 100 and features & CoverEntityFeature.SET_POSITION:
            return await self._async_cover_call(
                entity_id, "set_cover_position", {"position": position}
            )
        return await self._async_cover_call(entity_id, "open_cover")

    async def _async_close_cover(self, entity_id: str, *, retry: bool = True) -> bool:
        """Close a cover.

        Without retry, a cover commanded recently is left alone: still open
        after a close command means an obstacle or a fault.
        """
        now = dt_util.utcnow()
        last = self._cover_commands.get(entity_id)
        if (
            not retry
            and last is not None
            and now - last < timedelta(seconds=COVER_RETRY_SECONDS)
        ):
            return False
        self._cover_commands[entity_id] = now
        return await self._async_cover_call(entity_id, "close_cover")

    def _room_raining(self, room: RoomConfig) -> bool:
        """Return True when the room's own rain sensors see rain."""
        return bool(room.rain) and bool(self._any_on(room.rain))

    async def async_open_rooms(
        self,
        rooms: list[str],
        *,
        raise_on_unsafe: bool = True,
        position: int | None = None,
    ) -> bool:
        """Open the motorized windows of these rooms (Open button, action)."""
        if (reason := self.unsafe_reason()) is not None:
            if raise_on_unsafe:
                raise HomeAssistantError(
                    translation_domain=DOMAIN,
                    translation_key="unsafe_to_open",
                    translation_placeholders={
                        "reason": texts.text(self.lang, f"reason_{reason}")
                    },
                )
            _LOGGER.info("Airing does not open the windows: %s", reason)
            return False
        opened = False
        for room_id in rooms:
            room = self.rooms[room_id]
            if self._room_raining(room):
                _LOGGER.info("Airing does not open %s: rain", room.name)
                continue
            target = position or room.open_position
            covers = [
                c
                for c in room.controlled_covers
                if await self._async_open_cover(c, target)
            ]
            if covers:
                opened = True
                self.hass.bus.async_fire(
                    EVENT_WINDOWS_OPENED,
                    {
                        "room_id": room_id,
                        "room": room.name,
                        "windows": covers,
                        "position": target,
                        "automatic": False,
                    },
                )
        return opened

    async def async_close_rooms(self, rooms: list[str]) -> None:
        """Close the motorized windows of these rooms."""
        for room_id in rooms:
            room = self.rooms[room_id]
            for cover in room.controlled_covers:
                await self._async_close_cover(cover)
            if (opening := self.auto.get(room_id)) is not None:
                # Closed by hand (button, action): the room lets them go.
                await self._async_auto_finish(
                    room, opening, AUTO_CLOSE_MANUAL, list(opening.windows)
                )

    def _names(self, entity_ids: list[str]) -> str:
        names = []
        for entity_id in entity_ids:
            state = self.hass.states.get(entity_id)
            names.append(
                str(state.attributes.get(ATTR_FRIENDLY_NAME, entity_id))
                if state
                else entity_id
            )
        return ", ".join(names)

    @property
    def motorized_windows(self) -> list[str]:
        """Return every motorized window: rooms and night cooling."""
        covers = list(self.options.get(CONF_COOLING_COVERS, []))
        for room in self.rooms.values():
            covers.extend(room.controlled_covers)
        return list(dict.fromkeys(covers))

    async def _async_update_safety(self, now: datetime) -> None:
        """Close every open motorized window in the rain or strong wind.

        Even the ones opened by hand. A room's own rain sensors close the
        windows of that room.
        """
        self.safety = self.unsafe_reason()
        if self.safety is not None:
            await self._async_safety_close(self.motorized_windows, self.safety)
            return
        raining = [
            cover
            for room in self.rooms.values()
            if self._room_raining(room)
            for cover in room.controlled_covers
        ]
        if raining:
            await self._async_safety_close(
                list(dict.fromkeys(raining)), COOLING_REASON_RAIN
            )

    async def _async_safety_close(self, covers: list[str], reason: str) -> None:
        closed = [
            cover
            for cover in covers
            if self._cover_is_open(cover)
            and await self._async_close_cover(cover, retry=False)
        ]
        if not closed:
            return
        self.hass.bus.async_fire(
            EVENT_SAFETY_CLOSED, {"windows": closed, "reason": reason}
        )
        if not self.notifications_suspended:
            await self.notifier.async_send(
                tag=TAG_COOLING,
                title=texts.text(self.lang, "title"),
                message=texts.text(
                    self.lang,
                    "safety_closed",
                    reason=texts.text(self.lang, f"reason_{reason}"),
                    windows=self._names(closed),
                ),
                recipients=self._house_recipients(),
            )

    async def _async_update_cooling(self, now: datetime) -> None:
        """Open the cooling windows at night, close what was opened."""
        covers = list(self.options.get(CONF_COOLING_COVERS, []))
        if not covers:
            return
        th = self.cooling_thresholds
        decision = self.cooling.decide(
            CoolingInputs(
                enabled=self.cooling_enabled,
                day=self.day,
                floor=self.floor_temperature,
                outdoor=self.outdoor.temperature,
                raining=self.outdoor.raining,
                gust=self.gust,
                has_gust_sensor=bool(self.options.get(CONF_WIND_GUST)),
            ),
            th,
        )
        if decision is None:
            return
        notify = not self.notifications_suspended
        if decision.action == "open":
            owned = self.auto_owned()
            opened = [
                cover
                for cover in covers
                # A window opened by a room stays the room's, at its position.
                if cover not in owned
                and self._cover_is_open(cover) is False
                and await self._async_open_cover(cover, th.position)
            ]
            self.cooling.active = True
            self.cooling.opened = opened
            self.journal.set_cooling(True, opened)
            if not opened:
                return
            self.hass.bus.async_fire(
                EVENT_NIGHT_COOLING_OPENED,
                {
                    "windows": opened,
                    "position": th.position,
                    "floor_temperature": _round(self.floor_temperature),
                    "outdoor_temperature": _round(self.outdoor.temperature),
                },
            )
            message = texts.text(
                self.lang,
                "cooling_opened",
                count=len(opened),
                position=th.position,
                floor=texts.number(self.lang, self.floor_temperature),
                outside=texts.number(self.lang, self.outdoor.temperature),
            )
        else:
            closed = [
                cover
                for cover in self.cooling.opened
                if self._cover_is_open(cover) and await self._async_close_cover(cover)
            ]
            self.cooling.active = False
            self.cooling.opened = []
            self.journal.set_cooling(False, [])
            if not closed:
                return
            self.hass.bus.async_fire(
                EVENT_NIGHT_COOLING_CLOSED,
                {"windows": closed, "reason": decision.reason},
            )
            message = texts.text(
                self.lang,
                "cooling_closed",
                count=len(closed),
                reason=texts.text(self.lang, f"reason_{decision.reason}"),
            )
        if notify:
            await self.notifier.async_send(
                tag=TAG_COOLING,
                title=texts.text(self.lang, "title"),
                message=message,
                recipients=self._house_recipients(),
            )

    async def async_set_cooling_enabled(self, enabled: bool) -> None:
        """Turn the night cooling on or off (off closes what it opened)."""
        self.cooling_enabled = enabled
        await self.async_evaluate()

    # ------------------------------------------------------ automatic windows

    def auto_owned(self) -> dict[str, str]:
        """Return window -> room id, for the windows the rooms opened."""
        return {
            cover: room_id
            for room_id, opening in self.auto.items()
            for cover in opening.windows
        }

    def _position(self, entity_id: str) -> float | None:
        state = self.hass.states.get(entity_id)
        if state is None:
            return None
        position = state.attributes.get("current_position")
        return float(position) if isinstance(position, (int, float)) else None

    def _effective_position(self, entity_id: str, position: int) -> int:
        """Return where a cover goes: fully open without set_position."""
        state = self.hass.states.get(entity_id)
        features = int(state.attributes.get(ATTR_SUPPORTED_FEATURES, 0)) if state else 0
        if position < 100 and features & CoverEntityFeature.SET_POSITION:
            return position
        return 100

    def active_blockers(self, room: RoomConfig) -> list[str]:
        """Return the conditions that forbid the room to open now."""
        blocking = []
        for entity_id in room.blockers:
            state = self.hass.states.get(entity_id)
            if is_blocking(
                entity_id, state.state if state else None, room.blocker_states
            ):
                blocking.append(entity_id)
        return blocking

    def _gust_too_strong(self) -> bool:
        """Return True when the gusts forbid opening (needs a gust sensor)."""
        if not self.options.get(CONF_WIND_GUST):
            return False
        return self.gust is None or self.gust >= self.cooling_thresholds.gust_open_max

    def closes_at(self, room_id: str) -> datetime | None:
        """Return when the room closes what it opened (maximum duration)."""
        opening = self.auto.get(room_id)
        if opening is None:
            return None
        return opening.closes_at(self.max_open(self.rooms[room_id]))

    @staticmethod
    def _night_reasons(room: RoomConfig) -> list[str] | None:
        """Return the reasons a room in automatic mode may open for at night.

        Cooling, and stale air when the room may renew it by itself: the
        windows open without a proposal (nobody is woken up).
        """
        if not (room.automatic and room.open_at_night):
            return None
        reasons = [REASON_COOL]
        if room.has_co2 and REASON_CO2 in room.auto_reasons:
            reasons.append(REASON_CO2)
        return reasons

    def _auto_reasons(self, room: RoomConfig) -> list[str]:
        """Return the reasons the room may open for right now."""
        tracker = self.trackers[room.room_id]
        reasons = [r for r in tracker.active_reasons if r in room.auto_reasons]
        if self.night:
            allowed = self._night_reasons(room) or []
            return [r for r in reasons if r in allowed]
        return reasons

    async def _async_update_automatic(self, now: datetime) -> None:
        """Open and close the windows of the rooms in automatic mode."""
        for room_id, room in self.rooms.items():
            opening = self.auto.get(room_id)
            if opening is None:
                await self._async_auto_open(room, now)
                continue
            released = [
                cover
                for cover, window in opening.windows.items()
                if cover not in room.covers
                or not window.check(
                    now, self._cover_is_open(cover), self._position(cover)
                )
            ]
            for cover in released:
                # Moved or closed by hand: no longer the room's.
                del opening.windows[cover]
            if not opening.windows:
                await self._async_auto_finish(room, opening, AUTO_CLOSE_MANUAL, [])
                continue
            reason = self._auto_close_reason(room, opening, now)
            if reason is None:
                self.journal.set_auto(room_id, opening.as_dict())
                continue
            await self._async_auto_close(room, opening, reason, now)

    def _auto_close_reason(
        self, room: RoomConfig, opening: AutoOpening, now: datetime
    ) -> str | None:
        """Return why the room closes what it opened, or None to keep it."""
        if self.safety == COOLING_REASON_WIND:
            return AUTO_CLOSE_WIND
        if self.safety == COOLING_REASON_RAIN or self._room_raining(room):
            return AUTO_CLOSE_RAIN
        if not room.automatic or not self.tracked.get(room.room_id, True):
            return AUTO_CLOSE_DISABLED
        if self.active_blockers(room):
            return AUTO_CLOSE_BLOCKED
        if self.night and not set(opening.reasons) & set(
            self._night_reasons(room) or []
        ):
            return AUTO_CLOSE_NIGHT
        close_reason = self.trackers[room.room_id].close_reason
        if close_reason == CLOSE_REASON_TOO_LONG:
            return AUTO_CLOSE_MAX_DURATION
        if close_reason == CLOSE_REASON_RAIN:
            return AUTO_CLOSE_RAIN
        if close_reason is not None:
            return AUTO_CLOSE_ADVICE
        if (
            now - opening.since >= self.forgotten_thresholds.heat_after
            and self._lets_heat_in(room, opening.reasons)
        ):
            return AUTO_CLOSE_HEAT_IN
        max_open = self.max_open(room)
        if max_open is not None and now - opening.since >= max_open:
            return AUTO_CLOSE_MAX_DURATION
        return None

    def _lets_heat_in(self, room: RoomConfig, reasons: list[str]) -> bool:
        """Return True when opening the room for these reasons lets heat in.

        Only with the heat case on, and not when the room opens to cool or
        to dry: then the opening is wanted.
        """
        if not self.heat_enabled or set(reasons) & {REASON_COOL, REASON_DRY}:
            return False
        return heat_coming_in(
            self.outdoor.temperature,
            self.trackers[room.room_id].readings.temperature,
            self.forgotten_thresholds,
        )

    async def _async_auto_open(self, room: RoomConfig, now: datetime) -> None:
        """Open the room's windows when it has an opportunity."""
        room_id = room.room_id
        tracker = self.trackers[room_id]
        if (
            not room.automatic
            or not self.tracked.get(room_id, True)
            or not tracker.active
            or tracker.readings.is_open
        ):
            return
        reasons = self._auto_reasons(room)
        rest = self._auto_rest_until.get(room_id)
        if not reasons or (rest is not None and now < rest):
            return
        if self._lets_heat_in(room, reasons):
            # Opened only to be closed again for the heat a moment later.
            return
        if (
            self.unsafe_reason() is not None
            or self._room_raining(room)
            or self._gust_too_strong()
            or self.active_blockers(room)
        ):
            return
        position = opening_position(
            reasons, room.open_position, room.dry_position, room.cool_position
        )
        busy = set(self.auto_owned()) | set(self.cooling.opened)
        windows: dict[str, AutoWindow] = {}
        for cover in room.driven_covers:
            if cover in busy or self._cover_is_open(cover) is not False:
                continue
            if await self._async_open_cover(cover, position):
                windows[cover] = AutoWindow(
                    self._effective_position(cover, position), now
                )
        if not windows:
            return
        opening = AutoOpening(
            since=now,
            reasons=reasons,
            position=position,
            windows=windows,
            # Stale air renewed at night: no notification, nobody is woken up.
            silent=self.night and REASON_COOL not in reasons,
        )
        self.auto[room_id] = opening
        self.journal.set_auto(room_id, opening.as_dict())
        self.hass.bus.async_fire(
            EVENT_WINDOWS_OPENED,
            {
                "room_id": room_id,
                "room": room.name,
                "windows": list(windows),
                "position": position,
                "automatic": True,
                "reasons": reasons,
            },
        )
        if not room.notify_automatic or self.notifications_suspended or opening.silent:
            return
        await self.notifier.async_send(
            tag=f"{TAG_AUTO_PREFIX}{room_id}",
            title=texts.text(self.lang, "title"),
            message=texts.text(
                self.lang,
                "auto_opened",
                room=room.name,
                windows=self._names(list(windows)),
                position=position,
                reason=self.reason_text(tracker, reasons),
            ),
            recipients=self._room_targets(room_id),
            actions=[
                {
                    "action": f"{ACTION_CLOSE_PREFIX}{room_id}",
                    "title": texts.text(self.lang, "close_button"),
                }
            ],
        )

    def _auto_close_text(
        self, room: RoomConfig, opening: AutoOpening, reason: str, now: datetime
    ) -> str:
        if reason == AUTO_CLOSE_ADVICE:
            tracker = self.trackers[room.room_id]
            readings = tracker.readings
            return texts.close_reason_text(
                self.lang,
                tracker.close_reason,
                temperature=readings.temperature,
                humidity=readings.humidity,
                absolute_humidity=readings.absolute_humidity,
                outdoor_temperature=self.outdoor.temperature,
                outdoor_absolute_humidity=self.outdoor.absolute_humidity,
                open_minutes=texts.minutes(now - opening.since),
                co2=readings.co2,
            )
        if reason == AUTO_CLOSE_MAX_DURATION:
            return texts.text(
                self.lang,
                "auto_close_max_duration",
                minutes=texts.minutes(now - opening.since),
            )
        if reason == AUTO_CLOSE_HEAT_IN:
            return texts.text(
                self.lang,
                "auto_close_heat_in",
                outside=texts.number(self.lang, self.outdoor.temperature),
                inside=texts.number(
                    self.lang, self.trackers[room.room_id].readings.temperature
                ),
            )
        if reason == AUTO_CLOSE_BLOCKED:
            return texts.text(
                self.lang,
                "auto_close_blocked",
                entities=self._names(self.active_blockers(room)),
            )
        return texts.text(self.lang, f"auto_close_{reason}")

    async def _async_auto_close(
        self, room: RoomConfig, opening: AutoOpening, reason: str, now: datetime
    ) -> None:
        """Close what the room opened."""
        why = self._auto_close_text(room, opening, reason, now)
        windows = list(opening.windows)
        until = now + timedelta(seconds=COVER_RETRY_SECONDS)
        for cover in windows:
            if self._cover_is_open(cover) is not False:
                self._auto_closing[cover] = until
                # Not again right after the rain and wind safety did it.
                await self._async_close_cover(cover, retry=False)
        await self._async_auto_finish(room, opening, reason, windows, why=why)

    async def _async_auto_finish(
        self,
        room: RoomConfig,
        opening: AutoOpening,
        reason: str,
        windows: list[str],
        *,
        why: str | None = None,
    ) -> None:
        """Forget what the room opened, tell it and rest a while."""
        room_id = room.room_id
        now = dt_util.utcnow()
        self.auto.pop(room_id, None)
        self.journal.set_auto(room_id, None)
        self.auto_last_close[room_id] = reason
        self._auto_rest_until[room_id] = now + timedelta(seconds=AUTO_REST_SECONDS)
        self.hass.bus.async_fire(
            EVENT_WINDOWS_CLOSED,
            {
                "room_id": room_id,
                "room": room.name,
                "windows": windows,
                "reason": reason,
                "automatic": True,
            },
        )
        if not room.notify_automatic or opening.silent:
            return
        tag = f"{TAG_AUTO_PREFIX}{room_id}"
        if why is None or not windows:
            # Taken over by hand: the "opened" notification is out of date.
            await self.notifier.async_clear(
                tag=tag, recipients=self.authorized(room_id)
            )
            return
        if self.notifications_suspended:
            return
        await self.notifier.async_send(
            tag=tag,
            title=texts.text(self.lang, "title"),
            message=texts.text(
                self.lang,
                "auto_closed",
                room=room.name,
                windows=self._names(windows),
                why=why,
            ),
            recipients=self._room_targets(room_id),
        )

    async def async_set_window_mode(self, room_id: str, mode: str) -> None:
        """Change a room's window mode (select entity), without a reload."""
        room = self.rooms[room_id]
        room.window_mode = mode
        entry = self.config_entry
        subentry = entry.subentries[room_id]
        if subentry.data.get(CONF_WINDOW_MODE) != mode:
            self.skip_reload = True
            self.hass.config_entries.async_update_subentry(
                entry, subentry, data={**subentry.data, CONF_WINDOW_MODE: mode}
            )
        await self.async_evaluate()

    # ------------------------------------------------------ forgotten windows

    @property
    def manual_windows(self) -> list[str]:
        """Return the manual windows (contact sensors) watched."""
        windows = []
        for room in self.rooms.values():
            windows.extend(room.windows)
        windows.extend(self.options.get(CONF_EXTRA_WINDOWS, []))
        return list(dict.fromkeys(windows))

    @property
    def heat_enabled(self) -> bool:
        """Return True when windows letting the heat in are reported.

        On for a new installation; entries made before 1.1 start with it off
        (migration).
        """
        return bool(self.options.get(CONF_FORGOTTEN_HEAT, True))

    async def async_set_heat_enabled(self, enabled: bool) -> None:
        """Turn the heat case on or off (switch), without a reload."""
        self.options[CONF_FORGOTTEN_HEAT] = enabled
        entry = self.config_entry
        if entry.options.get(CONF_FORGOTTEN_HEAT) != enabled:
            self.skip_reload = True
            self.hass.config_entries.async_update_entry(
                entry, options={**entry.options, CONF_FORGOTTEN_HEAT: enabled}
            )
        await self.async_evaluate()

    def _window_rooms(self) -> dict[str, str]:
        """Return window -> room id (the first room listing it)."""
        rooms: dict[str, str] = {}
        for room_id, room in self.rooms.items():
            for entity_id in room.openings:
                rooms.setdefault(entity_id, room_id)
        return rooms

    def house_temperature(self) -> float | None:
        """Return the indoor temperature for the windows outside the rooms.

        The reference sensors when set, otherwise the mean of the rooms.
        """
        if sensors := self.options.get(CONF_FORGOTTEN_INDOOR_TEMPERATURE):
            return self._mean(sensors, temperature=True)
        return calc.mean(t.readings.temperature for t in self.trackers.values())

    def _heat_covers(self, now: datetime) -> list[str]:
        """Return the motorized windows that may be reported for the heat.

        Those Airing opened (a room in automatic mode, the night cooling) are
        closed by Airing itself; those of a room in mode off are left alone.
        """
        covers = [c for room in self.rooms.values() for c in room.controlled_covers]
        covers.extend(self.options.get(CONF_COOLING_COVERS, []))
        managed = {
            *self.auto_owned(),
            *self.cooling.opened,
            *(c for c, until in self._auto_closing.items() if now < until),
        }
        return [c for c in dict.fromkeys(covers) if c not in managed]

    @staticmethod
    def _opened_on_purpose(tracker: RoomTracker) -> bool:
        """Return True when the room was opened to cool or dry it.

        The window is open on purpose: the advice to close takes care of it.
        """
        opening = tracker.opening
        return opening is not None and bool(
            set(opening.get("reasons", [])) & {REASON_COOL, REASON_DRY}
        )

    async def _async_update_forgotten(self, now: datetime) -> None:
        open_since: dict[str, datetime] = {}
        manual = self.manual_windows
        for entity_id in manual:
            state = self.hass.states.get(entity_id)
            if state is not None and state.state == STATE_ON:
                open_since[entity_id] = state.last_changed
        window_rooms = self._window_rooms()
        heat: set[str] = set()
        indoor: dict[str, float | None] = {}
        covers = self._heat_covers(now)
        for cover in covers:
            state = self.hass.states.get(cover)
            if state is not None and self._cover_is_open(cover):
                open_since[cover] = state.last_changed
        house = self.house_temperature()
        for entity_id in open_since:
            room_id = window_rooms.get(entity_id)
            tracker = self.trackers[room_id] if room_id else None
            indoor[entity_id] = tracker.readings.temperature if tracker else house
            if (
                self.heat_enabled
                # The night cooling lets the outdoor air in on purpose.
                and not self.cooling.active
                and (tracker is None or not self._opened_on_purpose(tracker))
            ):
                heat.add(entity_id)
        forgotten = self.forgotten
        th = self.forgotten_thresholds
        forgotten.update(
            now,
            open_since,
            raining=self.outdoor.raining,
            outdoor_temperature=self.outdoor.temperature,
            th=th,
            indoor=indoor,
            heat=heat,
            weather=set(manual),
        )
        recipients = self._house_recipients()
        if forgotten.to_clear(set(open_since)):
            forgotten.mark_cleared()
            await self.notifier.async_clear(
                tag=TAG_FORGOTTEN, recipients=self._all_recipients() or recipients
            )
            return
        if not forgotten.to_notify(now, th):
            return
        new = sorted(set(forgotten.forgotten) - set(forgotten.notified))
        forgotten.mark_notified(now)
        rain = forgotten.windows(FORGOTTEN_RAIN)
        cold = forgotten.windows(FORGOTTEN_COLD)
        hot = forgotten.windows(FORGOTTEN_HEAT)
        self.hass.bus.async_fire(
            EVENT_WINDOW_FORGOTTEN,
            {
                "windows": sorted(forgotten.forgotten),
                "new": new,
                "reasons": forgotten.reasons,
                "rain": rain,
                "cold": cold,
                "heat": hot,
                "outdoor": _round(self.outdoor.temperature),
                "indoor": {
                    w: _round(indoor.get(w)) for w in sorted(forgotten.forgotten)
                },
            },
        )
        if self.notifications_suspended:
            return
        parts = []
        if rain:
            parts.append(
                texts.text(self.lang, "forgotten_rain", windows=self._names(rain))
            )
        if cold:
            parts.append(
                texts.text(
                    self.lang,
                    "forgotten_cold",
                    windows=self._names(cold),
                    outside=texts.number(self.lang, self.outdoor.temperature),
                )
            )
        # One sentence per place: a room, or the house for the other windows.
        places: dict[str | None, list[str]] = {}
        for entity_id in hot:
            places.setdefault(window_rooms.get(entity_id), []).append(entity_id)
        for room_id, windows in places.items():
            parts.append(
                texts.text(
                    self.lang,
                    "forgotten_heat",
                    windows=self._names(windows),
                    outside=texts.number(self.lang, self.outdoor.temperature),
                    inside=texts.number(self.lang, indoor.get(windows[0])),
                    place=self.rooms[room_id].name
                    if room_id
                    else texts.text(self.lang, "house"),
                )
            )
        actions = (
            [
                {
                    "action": ACTION_CLOSE_HEAT,
                    "title": texts.text(self.lang, "close_button"),
                }
            ]
            if any(w in covers for w in hot)
            else None
        )
        await self.notifier.async_send(
            tag=TAG_FORGOTTEN,
            title=texts.text(self.lang, "title"),
            message=" ".join(parts),
            recipients=recipients,
            actions=actions,
        )

    async def async_close_heat(self) -> None:
        """Close the motorized windows letting the heat in (Close button)."""
        for entity_id in self.forgotten.windows(FORGOTTEN_HEAT):
            if entity_id.startswith("cover.") and self._cover_is_open(entity_id):
                await self._async_close_cover(entity_id)

    async def _async_daily_clear(self, _now: datetime) -> None:
        """Remove yesterday's proposal everywhere."""
        recipients = self._all_recipients()
        await self.notifier.async_clear(tag=TAG_PROPOSAL, recipients=recipients)
        await self.notifier.async_clear(tag=TAG_CLOSE, recipients=recipients)
        for room_id, room in self.rooms.items():
            if room.covers and room.notify_automatic and room_id not in self.auto:
                await self.notifier.async_clear(
                    tag=f"{TAG_AUTO_PREFIX}{room_id}",
                    recipients=self.authorized(room_id),
                )
        self.notifications = NotificationState(
            acknowledged=set(self.notifications.acknowledged)
        )

    # ---------------------------------------------------------------- repairs

    async def _async_check_configuration(self, _now: datetime | None = None) -> None:
        """Raise repair issues for problems the user must fix."""
        ent_reg = er.async_get(self.hass)

        def exists(entity_id: str) -> bool:
            return (
                self.hass.states.get(entity_id) is not None
                or ent_reg.async_get(entity_id) is not None
            )

        blockers = {b for room in self.rooms.values() for b in room.blockers}
        missing = [
            entity_id
            for entity_id in self._watched_entities()
            if entity_id != "zone.home"
            and entity_id not in blockers
            and not exists(entity_id)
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

        for room_id, room in self.rooms.items():
            issue = f"missing_blocker_{room_id}"
            gone = [b for b in room.blockers if not exists(b)]
            if gone:
                # A missing condition blocks the automatic opening for good.
                ir.async_create_issue(
                    self.hass,
                    DOMAIN,
                    issue,
                    is_fixable=False,
                    severity=ir.IssueSeverity.WARNING,
                    translation_key="missing_blocker",
                    translation_placeholders={
                        "room": room.name,
                        "entities": ", ".join(gone),
                    },
                )
            else:
                ir.async_delete_issue(self.hass, DOMAIN, issue)
            issue = f"no_automatic_window_{room_id}"
            available = [
                c for c in room.driven_covers if self._cover_is_open(c) is not None
            ]
            if room.automatic and not available:
                ir.async_create_issue(
                    self.hass,
                    DOMAIN,
                    issue,
                    is_fixable=False,
                    severity=ir.IssueSeverity.WARNING,
                    translation_key="no_automatic_window",
                    translation_placeholders={"room": room.name},
                )
            else:
                ir.async_delete_issue(self.hass, DOMAIN, issue)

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
                        "co2": t.readings.co2,
                        "is_open": t.readings.is_open,
                    },
                    "reasons_now": t.reasons_now,
                    "active": t.active,
                    "active_since": t.active_since.isoformat()
                    if t.active_since
                    else None,
                    "advice": t.advice,
                    "close_reason": t.close_reason,
                    "open_since": t.open_since.isoformat() if t.open_since else None,
                    "has_humidity": self.rooms[room_id].has_humidity,
                    "has_co2": self.rooms[room_id].has_co2,
                    "window_mode": self.rooms[room_id].window_mode,
                    "automatic_opening": self.auto[room_id].as_dict()
                    if room_id in self.auto
                    else None,
                    "last_automatic_close": self.auto_last_close.get(room_id),
                }
                for room_id, t in self.trackers.items()
            },
            "owners": {
                **dict.fromkeys(self.cooling.opened, "night_cooling"),
                **self.auto_owned(),
            },
            "notifications": {
                "proposal_recipients": len(self.notifications.proposal),
                "proposal_rooms": sorted(
                    {r for rooms in self.notifications.proposal.values() for r in rooms}
                ),
                "acknowledged": sorted(self.notifications.acknowledged),
                "close_recipients": len(self.notifications.close),
            },
            "day": self.day,
            "gust": self.gust,
            "safety": self.safety,
            "night_cooling": {
                "enabled": self.cooling_enabled,
                "active": self.cooling.active,
                "opened": len(self.cooling.opened),
                "floor_temperature": self.floor_temperature,
            },
            "forgotten_windows": len(self.forgotten.forgotten),
            "journal_entries": len(self.journal.entries),
        }


def _round(value: float | None, digits: int = 2) -> float | None:
    return None if value is None else round(value, digits)


def _ppm(value: float | None) -> int | None:
    return None if value is None else round(value)
