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
    CONF_CLOSE_EXCESS_MAX,
    CONF_CLOSE_MIN_OPEN,
    CONF_CLOSE_OUTDOOR_MAX,
    CONF_COOL_DELTA,
    CONF_COOL_INDOOR_MIN,
    CONF_DELAY_OFF,
    CONF_DELAY_ON,
    CONF_DRY_EXCESS_MIN,
    CONF_DRY_HUMIDITY_MIN,
    CONF_MISSED_MIN_DURATION,
    CONF_USEFUL_DROP,
    DEFAULTS,
    REASON_COOL,
    REASON_DRY,
)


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
    delay_on: timedelta = timedelta(minutes=float(DEFAULTS[CONF_DELAY_ON]))
    delay_off: timedelta = timedelta(minutes=float(DEFAULTS[CONF_DELAY_OFF]))
    missed_min_duration: timedelta = timedelta(
        minutes=float(DEFAULTS[CONF_MISSED_MIN_DURATION])
    )
    useful_drop: float = float(DEFAULTS[CONF_USEFUL_DROP])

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
            delay_on=minutes(CONF_DELAY_ON),
            delay_off=minutes(CONF_DELAY_OFF),
            missed_min_duration=minutes(CONF_MISSED_MIN_DURATION),
            useful_drop=num(CONF_USEFUL_DROP),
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

    @property
    def known(self) -> bool:
        """Return True when the room can be evaluated."""
        return (
            self.temperature is not None
            and self.humidity is not None
            and self.absolute_humidity is not None
        )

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
    assert room.temperature is not None and room.humidity is not None
    reasons: list[str] = []
    excess = room.excess(outdoor)
    if (
        excess is not None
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
    ) -> list[RoomEvent]:
        """Evaluate the room and return what happened."""
        events: list[RoomEvent] = []
        self.readings = readings
        self.reasons_now = compute_reasons(readings, outdoor, th)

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
                "outdoor_absolute_humidity": outdoor.absolute_humidity,
                "outdoor_temperature": outdoor.temperature,
                "opportunity": bool(events),
                "reasons": list(events[0].data["reasons"]) if events else [],
                "tracked": tracked,
            }
            self.close_advised_at = None
        elif not readings.is_open and self.is_open:
            self.is_open = False
            if self.opening is not None:
                closed = self._close_opening(now, readings, outdoor, th)
                if closed is not None:
                    events.append(closed)
            self.opening = None
            self.close_advised_at = None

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
        self.advice = self._advice(now, readings, outdoor, th)
        if self.advice == ADVICE_CLOSE and self.close_advised_at is None:
            self.close_advised_at = now
        return events

    def _advice(
        self,
        now: datetime,
        readings: RoomReadings,
        outdoor: OutdoorReadings,
        th: Thresholds,
    ) -> str | None:
        if readings.is_open:
            since = self.open_since
            long_enough = since is not None and now - since >= th.close_min_open
            excess = readings.excess(outdoor)
            done = (
                excess is not None
                and outdoor.temperature is not None
                and excess < th.close_excess_max
                and outdoor.temperature < th.close_outdoor_max
            )
            if outdoor.raining or (long_enough and done):
                return ADVICE_CLOSE
        if not readings.known:
            return None
        if self.active:
            if REASON_DRY in self.active_reasons:
                return ADVICE_OPEN_TO_DRY
            return ADVICE_OPEN_TO_COOL
        return ADVICE_NOTHING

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
        useful = bool(opening.get("opportunity")) or (
            drop is not None and drop >= th.useful_drop
        )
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
                "useful": useful,
                "tracked": bool(opening.get("tracked", True)),
            },
        )

    def persistable_opening(self) -> dict[str, Any] | None:
        """Return the current opening, ready for storage."""
        if self.opening is None:
            return None
        return {k: v for k, v in self.opening.items() if k != "start_dt"}
