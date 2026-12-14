"""Windows forgotten open in the rain or the cold, free of Home Assistant state."""

from __future__ import annotations

from dataclasses import dataclass, field
from datetime import datetime, timedelta
from typing import Any

from .const import (
    CONF_FORGOTTEN_COLD_AFTER,
    CONF_FORGOTTEN_COLD_OUTDOOR,
    CONF_FORGOTTEN_RAIN_DELAY,
    CONF_FORGOTTEN_REMINDER,
    DEFAULTS,
    FORGOTTEN_COLD,
    FORGOTTEN_RAIN,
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
            reminder=timedelta(minutes=num(CONF_FORGOTTEN_REMINDER)),
        )


@dataclass(slots=True)
class ForgottenWindows:
    """Follow the windows and say which ones are forgotten, and why."""

    rain_since: datetime | None = None
    # entity_id -> reason, for the windows forgotten now
    forgotten: dict[str, str] = field(default_factory=dict)
    # Windows the last notification was about
    notified: set[str] = field(default_factory=set)
    notified_at: datetime | None = None

    def update(
        self,
        now: datetime,
        open_since: dict[str, datetime],
        *,
        raining: bool,
        outdoor_temperature: float | None,
        th: ForgottenThresholds,
    ) -> None:
        """Evaluate the open windows (entity_id -> open since)."""
        if raining:
            if self.rain_since is None:
                self.rain_since = now
        else:
            self.rain_since = None
        forgotten: dict[str, str] = {}
        cold = outdoor_temperature is not None and outdoor_temperature < th.cold_outdoor
        for entity_id, since in open_since.items():
            if self.rain_since is not None and (
                since < self.rain_since or now - since >= th.rain_delay
            ):
                forgotten[entity_id] = FORGOTTEN_RAIN
            elif cold and now - since >= th.cold_after:
                forgotten[entity_id] = FORGOTTEN_COLD
        self.forgotten = forgotten

    def to_notify(self, now: datetime, th: ForgottenThresholds) -> bool:
        """Return True when a (new or reminder) notification is due."""
        if not self.forgotten:
            return False
        if set(self.forgotten) - self.notified:
            return True
        return self.notified_at is not None and now - self.notified_at >= th.reminder

    def to_clear(self, open_windows: set[str]) -> bool:
        """Return True when the notification can be removed.

        It stays while a window it was about is still open, even when the
        rain has stopped.
        """
        return (
            bool(self.notified)
            and not self.forgotten
            and not (self.notified & open_windows)
        )

    def mark_notified(self, now: datetime) -> None:
        """Remember the notification just sent."""
        self.notified = set(self.forgotten)
        self.notified_at = now

    def mark_cleared(self) -> None:
        """Forget the notification."""
        self.notified = set()
        self.notified_at = None

    @property
    def reasons(self) -> list[str]:
        """Return the reasons, rain first."""
        values = set(self.forgotten.values())
        return [r for r in (FORGOTTEN_RAIN, FORGOTTEN_COLD) if r in values]
