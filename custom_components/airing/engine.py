"""Room decision logic, free of Home Assistant state handling.

The manager reads the sensors, builds `RoomReadings` and `OutdoorReadings`,
and calls `RoomTracker.update` on every evaluation. The tracker keeps the
debounced opportunity, follows openings and returns the events the manager
must journal, fire and notify.
"""

from __future__ import annotations

from dataclasses import dataclass, field
from datetime import datetime, timedelta
from typing import Any

from .const import (
    ADVICE_CLOSE,
    ADVICE_NOTHING,
    ADVICE_OPEN_TO_COOL,
    ADVICE_OPEN_TO_DRY,
    ADVICE_OPEN_TO_VENTILATE,
    CLOSE_REASON_CO2_LOW,
    CLOSE_REASON_CO2_PLATEAU,
    CLOSE_REASON_COOL_PLATEAU,
    CLOSE_REASON_COOLED,
    CLOSE_REASON_DRIED,
    CLOSE_REASON_DRY_PLATEAU,
    CLOSE_REASON_HUMIDITY_BACK,
    CLOSE_REASON_OUTDOOR_WARMER,
    CLOSE_REASON_RAIN,
    CLOSE_REASON_ROOM_COLD,
    CLOSE_REASON_TOO_LONG,
    CONF_CLOSE_COOL_MARGIN,
    CONF_CLOSE_EXCESS_MAX,
    CONF_CLOSE_MIN_OPEN,
    CONF_CLOSE_OUTDOOR_MAX,
    CONF_CLOSE_PLATEAU,
    CONF_CO2_CLOSE,
    CONF_CO2_HIGH,
    CONF_COMFORT_MIN,
    CONF_COOL_DELTA,
    CONF_COOL_INDOOR_MIN,
    CONF_COOLING_CLOSE_DELTA,
    CONF_DELAY_OFF,
    CONF_DELAY_ON,
    CONF_DRY_EXCESS_MIN,
    CONF_DRY_HUMIDITY_MIN,
    CONF_MISSED_MIN_DURATION,
    CONF_USEFUL_CO2_DROP,
    CONF_USEFUL_DROP,
    CONF_USEFUL_TEMPERATURE_DROP,
    DEFAULTS,
    REASON_CO2,
    REASON_COOL,
    REASON_DRY,
)

# Advice to close: fixed parts of the rules.
CLOSE_HUMIDITY_MARGIN = 5.0  # % below the drying threshold
PLATEAU_WINDOW = timedelta(minutes=10)
COOL_PLATEAU = 0.2  # °C over PLATEAU_WINDOW
ROOM_COLD_DROP = 2.0  # °C since the opening, when it is cold outside
CO2_PLATEAU = 30.0  # ppm over PLATEAU_WINDOW


@dataclass(frozen=True, slots=True)
class Thresholds:
    """Thresholds read from the options."""

    cool_indoor_min: float = float(DEFAULTS[CONF_COOL_INDOOR_MIN])
    cool_delta: float = float(DEFAULTS[CONF_COOL_DELTA])
    dry_humidity_min: float = float(DEFAULTS[CONF_DRY_HUMIDITY_MIN])
    dry_excess_min: float = float(DEFAULTS[CONF_DRY_EXCESS_MIN])
    close_excess_max: float = float(DEFAULTS[CONF_CLOSE_EXCESS_MAX])
    close_outdoor_max: float = float(DEFAULTS[CONF_CLOSE_OUTDOOR_MAX])
    close_min_open: timedelta = timedelta(minutes=float(DEFAULTS[CONF_CLOSE_MIN_OPEN]))
    close_plateau: float = float(DEFAULTS[CONF_CLOSE_PLATEAU])
    close_cool_margin: float = float(DEFAULTS[CONF_CLOSE_COOL_MARGIN])
    comfort_min: float = float(DEFAULTS[CONF_COMFORT_MIN])
    cooling_close_delta: float = float(DEFAULTS[CONF_COOLING_CLOSE_DELTA])
    delay_on: timedelta = timedelta(minutes=float(DEFAULTS[CONF_DELAY_ON]))
    delay_off: timedelta = timedelta(minutes=float(DEFAULTS[CONF_DELAY_OFF]))
    missed_min_duration: timedelta = timedelta(
        minutes=float(DEFAULTS[CONF_MISSED_MIN_DURATION])
    )
    useful_drop: float = float(DEFAULTS[CONF_USEFUL_DROP])
    useful_temperature_drop: float = float(DEFAULTS[CONF_USEFUL_TEMPERATURE_DROP])
    co2_high: float = float(DEFAULTS[CONF_CO2_HIGH])
    co2_close: float = float(DEFAULTS[CONF_CO2_CLOSE])
    useful_co2_drop: float = float(DEFAULTS[CONF_USEFUL_CO2_DROP])

    @classmethod
    def from_options(cls, options: dict[str, Any]) -> Thresholds:
        """Build thresholds from config entry options."""

        def num(key: str) -> float:
            return float(options.get(key, DEFAULTS[key]))

        def minutes(key: str) -> timedelta:
            return timedelta(minutes=num(key))

        return cls(
            cool_indoor_min=num(CONF_COOL_INDOOR_MIN),
            cool_delta=num(CONF_COOL_DELTA),
            dry_humidity_min=num(CONF_DRY_HUMIDITY_MIN),
            dry_excess_min=num(CONF_DRY_EXCESS_MIN),
            close_excess_max=num(CONF_CLOSE_EXCESS_MAX),
            close_outdoor_max=num(CONF_CLOSE_OUTDOOR_MAX),
            close_min_open=minutes(CONF_CLOSE_MIN_OPEN),
            close_plateau=num(CONF_CLOSE_PLATEAU),
            close_cool_margin=num(CONF_CLOSE_COOL_MARGIN),
            comfort_min=num(CONF_COMFORT_MIN),
            cooling_close_delta=num(CONF_COOLING_CLOSE_DELTA),
            delay_on=minutes(CONF_DELAY_ON),
            delay_off=minutes(CONF_DELAY_OFF),
            missed_min_duration=minutes(CONF_MISSED_MIN_DURATION),
            useful_drop=num(CONF_USEFUL_DROP),
            useful_temperature_drop=num(CONF_USEFUL_TEMPERATURE_DROP),
            co2_high=num(CONF_CO2_HIGH),
            co2_close=num(CONF_CO2_CLOSE),
            useful_co2_drop=num(CONF_USEFUL_CO2_DROP),
        )


@dataclass(slots=True)
class OutdoorReadings:
    """Outdoor values, in °C, % and g/m³."""

    temperature: float | None = None
    humidity: float | None = None
    absolute_humidity: float | None = None
    raining: bool = False
    comfort: dict[str, Any] = field(default_factory=dict)


@dataclass(slots=True)
class RoomReadings:
    """Values of a room, in °C, % and g/m³."""

    temperature: float | None = None
    humidity: float | None = None
    absolute_humidity: float | None = None
    dew_point: float | None = None
    is_open: bool | None = False
    comfort: dict[str, Any] = field(default_factory=dict)
    # False for a room with temperature sensors only: it can only cool.
    has_humidity: bool = True
    # CO2 in ppm (highest sensor), None without CO2 sensor or when unknown.
    co2: float | None = None

    @property
    def known(self) -> bool:
        """Return True when the room can be evaluated."""
        if self.temperature is None:
            return False
        if not self.has_humidity:
            return True
        return self.humidity is not None and self.absolute_humidity is not None

    def excess(self, outdoor: OutdoorReadings) -> float | None:
        """Return the humidity excess over outdoor, in g/m³."""
        if self.absolute_humidity is None or outdoor.absolute_humidity is None:
            return None
        return self.absolute_humidity - outdoor.absolute_humidity


def compute_reasons(
    room: RoomReadings, outdoor: OutdoorReadings, th: Thresholds
) -> list[str]:
    """Return the reasons to air the room right now, ignoring blockers."""
    if not room.known:
        return []
    assert room.temperature is not None
    reasons: list[str] = []
    excess = room.excess(outdoor)
    if (
        excess is not None
        and room.humidity is not None
        and room.humidity >= th.dry_humidity_min
        and excess >= th.dry_excess_min
    ):
        reasons.append(REASON_DRY)
    if (
        outdoor.temperature is not None
        and room.temperature > th.cool_indoor_min
        and outdoor.temperature <= room.temperature - th.cool_delta
    ):
        reasons.append(REASON_COOL)
    # Stale air: worth airing whatever the outdoor humidity or temperature.
    # Rain, night and the safety rules still apply (see RoomTracker.update).
    if room.co2 is not None and room.co2 >= th.co2_high:
        reasons.append(REASON_CO2)
    return reasons


@dataclass(slots=True)
class RoomEvent:
    """Something the manager must react to."""

    kind: str  # "started", "ended", "closed"
    data: dict[str, Any] = field(default_factory=dict)


@dataclass(slots=True)
class RoomTracker:
    """Debounced opportunity, openings and advice for one room."""

    room_id: str
    name: str
    readings: RoomReadings = field(default_factory=RoomReadings)
    reasons_now: list[str] = field(default_factory=list)
    active: bool = False
    active_since: datetime | None = None
    active_reasons: list[str] = field(default_factory=list)
    condition_since: datetime | None = None
    off_since: datetime | None = None
    is_open: bool | None = None
    opening: dict[str, Any] | None = None
    advice: str | None = None
    close_advised_at: datetime | None = None
    close_reason: str | None = None
    # (time, absolute humidity, temperature, CO2) while open, for the plateaus
    samples: list[tuple[datetime, float | None, float | None, float | None]] = field(
        default_factory=list
    )

    @property
    def open_since(self) -> datetime | None:
        """Return when the current opening started."""
        if self.opening is None:
            return None
        return self.opening["start_dt"]

    def restore_opening(self, data: dict[str, Any]) -> None:
        """Restore an opening persisted before a restart."""
        opening = dict(data)
        opening["start_dt"] = datetime.fromisoformat(opening["start"])
        self.opening = opening
        self.is_open = True

    def update(
        self,
        now: datetime,
        readings: RoomReadings,
        outdoor: OutdoorReadings,
        th: Thresholds,
        *,
        night: bool,
        tracked: bool,
        night_reasons: list[str] | None = None,
        max_open: timedelta | None = None,
    ) -> list[RoomEvent]:
        """Evaluate the room and return what happened.

        night_reasons: the reasons still allowed at night (a room that opens
        its windows by itself to cool at night). max_open: how long the room
        may stay open before "you can close" (None: no limit).
        """
        events: list[RoomEvent] = []
        self.readings = readings
        self.reasons_now = compute_reasons(readings, outdoor, th)
        if night and night_reasons:
            self.reasons_now = [r for r in self.reasons_now if r in night_reasons]
            night = False

        # Openings. An unknown position (sensors not ready) keeps the last one.
        if readings.is_open is None:
            readings.is_open = bool(self.is_open)
        elif self.is_open is None:
            # First known position: take it without journaling, unless an
            # opening was restored from storage.
            self.is_open = readings.is_open
            if not readings.is_open:
                self.opening = None
        elif readings.is_open and not self.is_open:
            self.is_open = True
            if self.active:
                events.append(self._end(now, seized=True, tracked=tracked, th=th))
            self.opening = {
                "start": now.isoformat(),
                "start_dt": now,
                "temperature_before": readings.temperature,
                "absolute_humidity_before": readings.absolute_humidity,
                **({"co2_before": readings.co2} if readings.co2 is not None else {}),
                "outdoor_absolute_humidity": outdoor.absolute_humidity,
                "outdoor_temperature": outdoor.temperature,
                "opportunity": bool(events),
                "reasons": list(events[0].data["reasons"]) if events else [],
                "tracked": tracked,
            }
            self.close_advised_at = None
            self.close_reason = None
            self.samples = []
        elif not readings.is_open and self.is_open:
            self.is_open = False
            if self.opening is not None:
                closed = self._close_opening(now, readings, outdoor, th)
                if closed is not None:
                    events.append(closed)
            self.opening = None
            self.close_advised_at = None
            self.close_reason = None
            self.samples = []

        # Opportunity
        blocked = night or outdoor.raining or not tracked
        condition = bool(self.reasons_now) and not readings.is_open and not blocked
        if self.active:
            if blocked:
                events.append(self._end(now, seized=False, tracked=tracked, th=th))
            elif condition:
                self.off_since = None
                self.active_reasons = list(self.reasons_now)
            else:
                if self.off_since is None:
                    self.off_since = now
                if now - self.off_since >= th.delay_off:
                    events.append(
                        self._end(
                            now,
                            seized=False,
                            tracked=tracked,
                            th=th,
                            end=self.off_since,
                        )
                    )
        elif condition:
            if self.condition_since is None:
                self.condition_since = now
            if now - self.condition_since >= th.delay_on:
                self.active = True
                self.active_since = now
                self.active_reasons = list(self.reasons_now)
                self.off_since = None
                events.append(
                    RoomEvent("started", {"reasons": list(self.active_reasons)})
                )
        else:
            self.condition_since = None

        # Advice
        if readings.is_open and self.opening is not None:
            self._add_sample(now, readings)
        self.advice = self._advice(now, readings, outdoor, th, max_open)
        if self.advice == ADVICE_CLOSE and self.close_advised_at is None:
            self.close_advised_at = now
        return events

    def _advice(
        self,
        now: datetime,
        readings: RoomReadings,
        outdoor: OutdoorReadings,
        th: Thresholds,
        max_open: timedelta | None,
    ) -> str | None:
        if readings.is_open:
            self.close_reason = self._close_reason(now, readings, outdoor, th, max_open)
            if self.close_reason is not None:
                return ADVICE_CLOSE
        else:
            self.close_reason = None
        if not readings.known:
            return None
        if self.active:
            if REASON_DRY in self.active_reasons:
                return ADVICE_OPEN_TO_DRY
            if REASON_CO2 in self.active_reasons:
                return ADVICE_OPEN_TO_VENTILATE
            return ADVICE_OPEN_TO_COOL
        return ADVICE_NOTHING

    def _add_sample(self, now: datetime, readings: RoomReadings) -> None:
        self.samples.append(
            (now, readings.absolute_humidity, readings.temperature, readings.co2)
        )
        # Keep one sample older than the window, drop the ones before it.
        limit = now - PLATEAU_WINDOW
        while len(self.samples) > 1 and self.samples[1][0] <= limit:
            self.samples.pop(0)

    def _drop_over_window(self, now: datetime, index: int) -> float | None:
        """Return how much a value dropped over the plateau window.

        `index` 1 is the absolute humidity, 2 the temperature, 3 the CO2. None
        until the
        room has been followed for a whole window.
        """
        if not self.samples or self.samples[0][0] > now - PLATEAU_WINDOW:
            return None
        before = self.samples[0][index]
        after = self.samples[-1][index]
        if before is None or after is None:
            return None
        return before - after

    def _close_reason(
        self,
        now: datetime,
        readings: RoomReadings,
        outdoor: OutdoorReadings,
        th: Thresholds,
        max_open: timedelta | None = None,
    ) -> str | None:
        """Return why the open room can be closed, or None.

        The rule follows the reason the window was opened for: drying ends
        when the air is dry, cooling when the room is cool or the outdoor air
        no longer helps. A window open longer than the room's maximum duration
        is always worth a reminder. Once given (rain aside), the advice stays
        until the window is closed.
        """
        if outdoor.raining:
            return CLOSE_REASON_RAIN
        if self.close_reason not in (None, CLOSE_REASON_RAIN):
            return self.close_reason
        since = self.open_since
        if since is None or now - since < th.close_min_open:
            return None
        why = self._done_reason(now, readings, outdoor, th)
        if why is None and max_open is not None and now - since >= max_open:
            return CLOSE_REASON_TOO_LONG
        return why

    def _done_reason(
        self,
        now: datetime,
        readings: RoomReadings,
        outdoor: OutdoorReadings,
        th: Thresholds,
    ) -> str | None:
        """Return why the airing did its job, or None."""
        reasons = list(self.opening.get("reasons", [])) if self.opening else []
        if not reasons:
            return self._unplanned_close_reason(readings, outdoor, th)
        done: list[str] = []
        for reason in reasons:
            if reason == REASON_DRY:
                why = self._dried(now, readings, outdoor, th)
            elif reason == REASON_CO2:
                why = self._ventilated(now, readings, outdoor, th)
            else:
                why = self._cooled(now, readings, outdoor, th)
            if why is None:
                return None
            done.append(why)
        return done[0]

    def _dried(
        self,
        now: datetime,
        readings: RoomReadings,
        outdoor: OutdoorReadings,
        th: Thresholds,
    ) -> str | None:
        excess = readings.excess(outdoor)
        if excess is not None and excess < th.close_excess_max:
            return CLOSE_REASON_DRIED
        if (
            readings.humidity is not None
            and readings.humidity < th.dry_humidity_min - CLOSE_HUMIDITY_MARGIN
        ):
            return CLOSE_REASON_HUMIDITY_BACK
        drop = self._drop_over_window(now, 1)
        if drop is not None and drop < th.close_plateau:
            return CLOSE_REASON_DRY_PLATEAU
        return None

    def _cooled(
        self,
        now: datetime,
        readings: RoomReadings,
        outdoor: OutdoorReadings,
        th: Thresholds,
    ) -> str | None:
        temperature = readings.temperature
        if temperature is None:
            return None
        if temperature < th.cool_indoor_min - th.close_cool_margin:
            return CLOSE_REASON_COOLED
        if (
            outdoor.temperature is not None
            and outdoor.temperature >= temperature - th.cooling_close_delta
        ):
            return CLOSE_REASON_OUTDOOR_WARMER
        drop = self._drop_over_window(now, 2)
        if drop is not None and drop < COOL_PLATEAU:
            return CLOSE_REASON_COOL_PLATEAU
        return None

    def _ventilated(
        self,
        now: datetime,
        readings: RoomReadings,
        outdoor: OutdoorReadings,
        th: Thresholds,
    ) -> str | None:
        """Return why an airing for stale air can end, or None."""
        co2 = readings.co2
        if co2 is not None and co2 < th.co2_close:
            return CLOSE_REASON_CO2_LOW
        if self._room_cold(readings, outdoor, th):
            # Stale air is aired whatever the season: never at the cost of
            # a cold room.
            return CLOSE_REASON_ROOM_COLD
        drop = self._drop_over_window(now, 3)
        if drop is not None and drop < CO2_PLATEAU:
            return CLOSE_REASON_CO2_PLATEAU
        return None

    def _room_cold(
        self,
        readings: RoomReadings,
        outdoor: OutdoorReadings,
        th: Thresholds,
    ) -> bool:
        """Return True when it is cold outside and the room is cooling down."""
        temperature = readings.temperature
        if (
            temperature is None
            or outdoor.temperature is None
            or outdoor.temperature >= th.close_outdoor_max
        ):
            return False
        before = self.opening.get("temperature_before") if self.opening else None
        return temperature < th.comfort_min or (
            before is not None and before - temperature > ROOM_COLD_DROP
        )

    def _unplanned_close_reason(
        self,
        readings: RoomReadings,
        outdoor: OutdoorReadings,
        th: Thresholds,
    ) -> str | None:
        """Return why a window opened without an opportunity can be closed."""
        excess = readings.excess(outdoor)
        if excess is not None and excess < th.close_excess_max:
            return CLOSE_REASON_DRIED
        if self._room_cold(readings, outdoor, th):
            return CLOSE_REASON_ROOM_COLD
        return None

    def _end(
        self,
        now: datetime,
        *,
        seized: bool,
        tracked: bool,
        th: Thresholds,
        end: datetime | None = None,
    ) -> RoomEvent:
        end = end or now
        start = self.active_since or end
        duration = end - start
        missed = not seized and tracked and duration >= th.missed_min_duration
        event = RoomEvent(
            "ended",
            {
                "start": start,
                "end": end,
                "reasons": list(self.active_reasons),
                "seized": seized,
                "missed": missed,
                "duration": duration,
            },
        )
        self.active = False
        self.active_since = None
        self.active_reasons = []
        self.condition_since = None
        self.off_since = None
        return event

    def _close_opening(
        self,
        now: datetime,
        readings: RoomReadings,
        outdoor: OutdoorReadings,
        th: Thresholds,
    ) -> RoomEvent | None:
        assert self.opening is not None
        opening = self.opening
        before = opening.get("absolute_humidity_before")
        after = readings.absolute_humidity
        drop = None
        if before is not None and after is not None:
            drop = round(before - after, 2)
        temperature_before = opening.get("temperature_before")
        temperature_drop = None
        if temperature_before is not None and readings.temperature is not None:
            temperature_drop = round(temperature_before - readings.temperature, 2)
        if readings.has_humidity:
            effective = drop is not None and drop >= th.useful_drop
        else:
            # Without humidity, the room can only cool: judged on temperature.
            effective = (
                temperature_drop is not None
                and temperature_drop >= th.useful_temperature_drop
            )
        co2_before = opening.get("co2_before")
        co2_drop = None
        if co2_before is not None and readings.co2 is not None:
            co2_drop = round(co2_before - readings.co2)
            effective = effective or co2_drop >= th.useful_co2_drop
        useful = bool(opening.get("opportunity")) or effective
        duration = now - opening["start_dt"]
        return RoomEvent(
            "closed",
            {
                "start": opening["start_dt"],
                "end": now,
                "duration": duration,
                "temperature_before": opening.get("temperature_before"),
                "temperature_after": readings.temperature,
                "absolute_humidity_before": before,
                "absolute_humidity_after": after,
                "outdoor_absolute_humidity": opening.get("outdoor_absolute_humidity"),
                "opportunity": bool(opening.get("opportunity")),
                "reasons": list(opening.get("reasons", [])),
                "drop": drop,
                "temperature_drop": temperature_drop,
                "co2_before": co2_before,
                "co2_after": readings.co2,
                "co2_drop": co2_drop,
                "useful": useful,
                "tracked": bool(opening.get("tracked", True)),
                "automatic": bool(opening.get("automatic", False)),
            },
        )

    def persistable_opening(self) -> dict[str, Any] | None:
        """Return the current opening, ready for storage."""
        if self.opening is None:
            return None
        return {k: v for k, v in self.opening.items() if k != "start_dt"}
