"""Automatic motorized windows of a room, free of Home Assistant state handling.

A room in automatic mode opens some of its motorized windows when it has an
opportunity, and closes them when the airing is done. It only closes what it
opened, and gives a window up as soon as someone moves it by hand. The
coordinator reads the states, moves the covers and notifies; this module keeps
what was opened and decides.
"""

from __future__ import annotations

from dataclasses import dataclass, field
from datetime import datetime, timedelta
from typing import Any

from .const import (
    AUTO_POSITION_TOLERANCE,
    COVER_RETRY_SECONDS,
    REASON_CO2,
    REASON_COOL,
    REASON_DRY,
)

_ON_STATES = {"on", "true", "home", "open"}
_ALARM_DISARMED = "disarmed"
_INVALID = {"unknown", "unavailable", ""}


def opening_position(
    reasons: list[str],
    open_position: int,
    dry_position: int | None,
    cool_position: int | None,
) -> int:
    """Return the position for these reasons: the largest one when several.

    Stale air (CO2) is renewed at the open position.
    """
    positions = []
    if REASON_DRY in reasons:
        positions.append(dry_position or open_position)
    if REASON_COOL in reasons:
        positions.append(cool_position or open_position)
    if REASON_CO2 in reasons:
        positions.append(open_position)
    return max(positions) if positions else open_position


def is_blocking(entity_id: str, state: str | None, blocking_states: list[str]) -> bool:
    """Return True when this entity forbids opening the windows.

    With states given, the entity blocks in one of them. Otherwise an alarm
    panel blocks unless disarmed, and any other entity blocks when on. A
    missing or unavailable entity blocks: when unsure, nothing is opened.
    """
    if state is None or state in _INVALID:
        return True
    if blocking_states:
        return state in blocking_states
    if entity_id.startswith("alarm_control_panel."):
        return state != _ALARM_DISARMED
    return state.lower() in _ON_STATES


@dataclass(slots=True)
class AutoWindow:
    """A window opened by the room, and the position it was sent to."""

    position: int
    commanded_at: datetime
    # True once the window got there: from then on, a move is a manual one.
    reached: bool = False

    def check(
        self, now: datetime, is_open: bool | None, position: float | None
    ) -> bool:
        """Return False when the window is no longer the room's to manage."""
        if is_open is None:
            # Unavailable: keep it, it will be seen again.
            return True
        near = position is None or abs(position - self.position) <= (
            AUTO_POSITION_TOLERANCE
        )
        if not self.reached:
            if is_open and near:
                self.reached = True
                return True
            # Never got there: an obstacle, a failure or a hand on it.
            return now - self.commanded_at < timedelta(seconds=COVER_RETRY_SECONDS)
        return bool(is_open) and near


@dataclass(slots=True)
class AutoOpening:
    """What a room opened by itself, kept across restarts."""

    since: datetime
    reasons: list[str]
    position: int
    windows: dict[str, AutoWindow] = field(default_factory=dict)
    # Opened at night to renew the air: neither the opening nor the closing
    # is notified.
    silent: bool = False

    def as_dict(self) -> dict[str, Any]:
        """Return the data to store."""
        return {
            "since": self.since.isoformat(),
            "reasons": list(self.reasons),
            "position": self.position,
            **({"silent": True} if self.silent else {}),
            "windows": {
                entity_id: {
                    "position": window.position,
                    "commanded_at": window.commanded_at.isoformat(),
                    "reached": window.reached,
                }
                for entity_id, window in self.windows.items()
            },
        }

    @classmethod
    def from_dict(cls, data: dict[str, Any]) -> AutoOpening:
        """Build from stored data."""
        return cls(
            since=datetime.fromisoformat(data["since"]),
            reasons=list(data.get("reasons", [])),
            position=int(data.get("position", 100)),
            silent=bool(data.get("silent", False)),
            windows={
                entity_id: AutoWindow(
                    position=int(window["position"]),
                    commanded_at=datetime.fromisoformat(window["commanded_at"]),
                    reached=bool(window.get("reached", False)),
                )
                for entity_id, window in data.get("windows", {}).items()
            },
        )

    def closes_at(self, max_open: timedelta | None) -> datetime | None:
        """Return when the maximum duration is reached (None: no limit)."""
        return None if max_open is None else self.since + max_open
