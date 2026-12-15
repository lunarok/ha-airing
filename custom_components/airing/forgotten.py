"""Windows forgotten open in the rain, the cold or the heat.

Free of Home Assistant state.
"""

from __future__ import annotations

from dataclasses import dataclass, field
from datetime import datetime, timedelta
from typing import Any

from .const import (
    CONF_FORGOTTEN_COLD_AFTER,
    CONF_FORGOTTEN_COLD_DELTA,
    CONF_FORGOTTEN_COLD_OUTDOOR,
    CONF_FORGOTTEN_HEAT_AFTER,
    CONF_FORGOTTEN_HEAT_DELTA,
    CONF_FORGOTTEN_HEAT_INDOOR_MIN,
    CONF_FORGOTTEN_RAIN_DELAY,
    CONF_FORGOTTEN_REMINDER,
    DEFAULTS,
    FORGOTTEN_COLD,
    FORGOTTEN_HEAT,
    FORGOTTEN_RAIN,
    FORGOTTEN_REASONS,
)


@dataclass(frozen=True, slots=True)
class ForgottenThresholds:
    """Thresholds of the forgotten windows."""

    rain_delay: timedelta = timedelta(
        minutes=float(DEFAULTS[CONF_FORGOTTEN_RAIN_DELAY])
    )
    cold_after: timedelta = timedelta(
        minutes=float(DEFAULTS[CONF_FORGOTTEN_COLD_AFTER])
    )
    cold_outdoor: float = float(DEFAULTS[CONF_FORGOTTEN_COLD_OUTDOOR])
    # 0: the fixed outdoor threshold alone, as up to 1.0.
    cold_delta: float = float(DEFAULTS[CONF_FORGOTTEN_COLD_DELTA])
    heat_after: timedelta = timedelta(
        minutes=float(DEFAULTS[CONF_FORGOTTEN_HEAT_AFTER])
    )
    heat_delta: float = float(DEFAULTS[CONF_FORGOTTEN_HEAT_DELTA])
    heat_indoor_min: float = float(DEFAULTS[CONF_FORGOTTEN_HEAT_INDOOR_MIN])
    reminder: timedelta = timedelta(minutes=float(DEFAULTS[CONF_FORGOTTEN_REMINDER]))

    @classmethod
    def from_options(cls, options: dict[str, Any]) -> ForgottenThresholds:
        """Build from the options."""

        def num(key: str) -> float:
            return float(options.get(key, DEFAULTS[key]))

        return cls(
            rain_delay=timedelta(minutes=num(CONF_FORGOTTEN_RAIN_DELAY)),
            cold_after=timedelta(minutes=num(CONF_FORGOTTEN_COLD_AFTER)),
            cold_outdoor=num(CONF_FORGOTTEN_COLD_OUTDOOR),
            cold_delta=num(CONF_FORGOTTEN_COLD_DELTA),
            heat_after=timedelta(minutes=num(CONF_FORGOTTEN_HEAT_AFTER)),
            heat_delta=num(CONF_FORGOTTEN_HEAT_DELTA),
            heat_indoor_min=num(CONF_FORGOTTEN_HEAT_INDOOR_MIN),
            reminder=timedelta(minutes=num(CONF_FORGOTTEN_REMINDER)),
        )


def heat_coming_in(
    outdoor: float | None, indoor: float | None, th: ForgottenThresholds
) -> bool:
    """Return True when an open window lets the heat in.

    Warmer outside than inside by at least the margin, and warm enough inside
    for the coolness to be worth keeping.
    """
    if outdoor is None or indoor is None:
        return False
    return outdoor - indoor >= th.heat_delta and indoor >= th.heat_indoor_min


def cold_coming_in(
    outdoor: float | None, indoor: float | None, th: ForgottenThresholds
) -> bool:
    """Return True when an open window lets the cold in.

    Below the outdoor threshold. With a margin set, also colder outside than
    inside by that much (an unknown indoor temperature keeps the threshold
    alone).
    """
    if outdoor is None or outdoor >= th.cold_outdoor:
        return False
    if th.cold_delta <= 0 or indoor is None:
        return True
    return indoor - outdoor >= th.cold_delta


@dataclass(slots=True)
class ForgottenWindows:
    """Follow the windows and say which ones are forgotten, and why."""

    rain_since: datetime | None = None
    # entity_id -> reason, for the windows forgotten now
    forgotten: dict[str, str] = field(default_factory=dict)
    # Windows the last notification was about, with their reason
    notified: dict[str, str] = field(default_factory=dict)
    notified_at: datetime | None = None

    def update(
        self,
        now: datetime,
        open_since: dict[str, datetime],
        *,
        raining: bool,
        outdoor_temperature: float | None,
        th: ForgottenThresholds,
        indoor: dict[str, float | None] | None = None,
        heat: set[str] | None = None,
        weather: set[str] | None = None,
    ) -> None:
        """Evaluate the open windows (entity_id -> open since).

        indoor: the indoor temperature next to each window. heat: the windows
        that may be reported for the heat now (none: the heat case is off).
        weather: the windows watched for the rain and the cold (None: all of
        them; the motorized windows are closed by the safety instead).
        """
        if raining:
            if self.rain_since is None:
                self.rain_since = now
        else:
            self.rain_since = None
        indoor = indoor or {}
        heat = heat or set()
        forgotten: dict[str, str] = {}
        for entity_id, since in open_since.items():
            inside = indoor.get(entity_id)
            if weather is None or entity_id in weather:
                if self.rain_since is not None and (
                    since < self.rain_since or now - since >= th.rain_delay
                ):
                    forgotten[entity_id] = FORGOTTEN_RAIN
                    continue
                if (
                    cold_coming_in(outdoor_temperature, inside, th)
                    and now - since >= th.cold_after
                ):
                    forgotten[entity_id] = FORGOTTEN_COLD
                    continue
            if entity_id not in heat or outdoor_temperature is None or inside is None:
                continue
            if self.forgotten.get(entity_id) == FORGOTTEN_HEAT:
                # Reported until the outdoor air is no longer warmer.
                if outdoor_temperature > inside:
                    forgotten[entity_id] = FORGOTTEN_HEAT
            elif (
                heat_coming_in(outdoor_temperature, inside, th)
                and now - since >= th.heat_after
            ):
                forgotten[entity_id] = FORGOTTEN_HEAT
        self.forgotten = forgotten

    def to_notify(self, now: datetime, th: ForgottenThresholds) -> bool:
        """Return True when a (new or reminder) notification is due."""
        if not self.forgotten:
            return False
        if set(self.forgotten) - set(self.notified):
            return True
        return self.notified_at is not None and now - self.notified_at >= th.reminder

    def to_clear(self, open_windows: set[str]) -> bool:
        """Return True when the notification can be removed.

        It stays while a window reported for the rain or the cold is still
        open, even when the rain has stopped. A window reported for the heat
        lets it go once the outdoor air is cooler again.
        """
        if not self.notified or self.forgotten:
            return False
        return not any(
            entity_id in open_windows and reason != FORGOTTEN_HEAT
            for entity_id, reason in self.notified.items()
        )

    def mark_notified(self, now: datetime) -> None:
        """Remember the notification just sent."""
        self.notified = dict(self.forgotten)
        self.notified_at = now

    def mark_cleared(self) -> None:
        """Forget the notification."""
        self.notified = {}
        self.notified_at = None

    def windows(self, reason: str) -> list[str]:
        """Return the windows forgotten for this reason, sorted."""
        return sorted(w for w, r in self.forgotten.items() if r == reason)

    @property
    def reasons(self) -> list[str]:
        """Return the reasons: rain, cold, then heat."""
        values = set(self.forgotten.values())
        return [r for r in FORGOTTEN_REASONS if r in values]
