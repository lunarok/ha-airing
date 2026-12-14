"""Night cooling with motorized windows, free of Home Assistant state handling.

The coordinator reads the floor temperature, the outdoor values and the wind,
and asks `NightCooling.decide` what to do. The decision only says "open" or
"close" with a reason: the coordinator moves the covers, remembers which ones
it opened and notifies.
"""

from __future__ import annotations

from dataclasses import dataclass, field
from typing import Any

from .const import (
    CONF_COOLING_CLOSE_DELTA,
    CONF_COOLING_DELTA,
    CONF_COOLING_POSITION,
    CONF_COOLING_START_MIN,
    CONF_COOLING_STOP_MIN,
    CONF_GUST_CLOSE,
    CONF_GUST_OPEN_MAX,
    COOLING_REASON_COOL_ENOUGH,
    COOLING_REASON_DAY,
    COOLING_REASON_DISABLED,
    COOLING_REASON_RAIN,
    COOLING_REASON_WARM_OUTSIDE,
    COOLING_REASON_WIND,
    DEFAULTS,
)


@dataclass(frozen=True, slots=True)
class CoolingThresholds:
    """Thresholds of the night cooling."""

    start_min: float = float(DEFAULTS[CONF_COOLING_START_MIN])
    delta: float = float(DEFAULTS[CONF_COOLING_DELTA])
    stop_min: float = float(DEFAULTS[CONF_COOLING_STOP_MIN])
    close_delta: float = float(DEFAULTS[CONF_COOLING_CLOSE_DELTA])
    gust_open_max: float = float(DEFAULTS[CONF_GUST_OPEN_MAX])
    gust_close: float = float(DEFAULTS[CONF_GUST_CLOSE])
    position: int = int(DEFAULTS[CONF_COOLING_POSITION])

    @classmethod
    def from_options(cls, options: dict[str, Any]) -> CoolingThresholds:
        """Build from the options."""

        def num(key: str) -> float:
            return float(options.get(key, DEFAULTS[key]))

        return cls(
            start_min=num(CONF_COOLING_START_MIN),
            delta=num(CONF_COOLING_DELTA),
            stop_min=num(CONF_COOLING_STOP_MIN),
            close_delta=num(CONF_COOLING_CLOSE_DELTA),
            gust_open_max=num(CONF_GUST_OPEN_MAX),
            gust_close=num(CONF_GUST_CLOSE),
            position=int(num(CONF_COOLING_POSITION)),
        )


@dataclass(slots=True)
class CoolingInputs:
    """What the decision needs."""

    enabled: bool
    day: bool
    floor: float | None
    outdoor: float | None
    raining: bool
    gust: float | None
    has_gust_sensor: bool


@dataclass(slots=True)
class Decision:
    """Open or close, and why."""

    action: str  # "open" or "close"
    reason: str | None = None


def safety_reason(
    raining: bool, gust: float | None, th: CoolingThresholds
) -> str | None:
    """Return why every motorized window must be closed, if it must."""
    if raining:
        return COOLING_REASON_RAIN
    if gust is not None and gust > th.gust_close:
        return COOLING_REASON_WIND
    return None


@dataclass(slots=True)
class NightCooling:
    """State of the night cooling."""

    active: bool = False
    opened: list[str] = field(default_factory=list)

    def decide(self, data: CoolingInputs, th: CoolingThresholds) -> Decision | None:
        """Return what to do now, or None to keep things as they are."""
        if self.active:
            reason = self._close_reason(data, th)
            return Decision("close", reason) if reason else None
        if self._can_open(data, th):
            return Decision("open")
        return None

    @staticmethod
    def _close_reason(data: CoolingInputs, th: CoolingThresholds) -> str | None:
        if reason := safety_reason(data.raining, data.gust, th):
            return reason
        if not data.enabled:
            return COOLING_REASON_DISABLED
        if data.day:
            return COOLING_REASON_DAY
        if data.floor is None or data.outdoor is None:
            # Sensors not available: keep the windows as they are.
            return None
        if data.floor < th.stop_min:
            return COOLING_REASON_COOL_ENOUGH
        if data.outdoor >= data.floor - th.close_delta:
            return COOLING_REASON_WARM_OUTSIDE
        return None

    @staticmethod
    def _can_open(data: CoolingInputs, th: CoolingThresholds) -> bool:
        if not data.enabled or data.day or data.raining:
            return False
        if data.floor is None or data.outdoor is None:
            return False
        if data.has_gust_sensor and (
            data.gust is None or data.gust >= th.gust_open_max
        ):
            return False
        return data.floor > th.start_min and data.outdoor <= data.floor - th.delta
