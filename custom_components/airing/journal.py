"""Persistent journal of openings and missed opportunities."""

from __future__ import annotations

from collections.abc import Iterable
from datetime import datetime
from typing import Any

from homeassistant.core import HomeAssistant
from homeassistant.helpers.storage import Store
from homeassistant.util import dt as dt_util

from . import texts
from .const import DOMAIN, JOURNAL_MAX_ENTRIES, STORAGE_VERSION

TYPE_OPENING = "opening"
TYPE_MISSED = "missed"

_SAVE_DELAY = 10


class Journal:
    """Journal kept in Home Assistant storage, so it survives restarts."""

    def __init__(self, hass: HomeAssistant, entry_id: str) -> None:
        """Initialize the journal."""
        self._store: Store[dict[str, Any]] = Store(
            hass, STORAGE_VERSION, f"{DOMAIN}.{entry_id}.journal"
        )
        self.entries: list[dict[str, Any]] = []
        self.reset_at: datetime | None = None
        self.ongoing: dict[str, dict[str, Any]] = {}
        self.cooling: dict[str, Any] = {}
        # room id -> windows the room opened by itself
        self.auto: dict[str, dict[str, Any]] = {}

    async def async_load(self) -> None:
        """Load the journal from storage."""
        data = await self._store.async_load() or {}
        self.entries = list(data.get("entries", []))[-JOURNAL_MAX_ENTRIES:]
        reset_at = data.get("reset_at")
        self.reset_at = dt_util.parse_datetime(reset_at) if reset_at else None
        self.ongoing = dict(data.get("ongoing", {}))
        self.cooling = dict(data.get("cooling", {}))
        self.auto = dict(data.get("auto", {}))

    def _data(self) -> dict[str, Any]:
        return {
            "entries": self.entries,
            "reset_at": self.reset_at.isoformat() if self.reset_at else None,
            "ongoing": self.ongoing,
            "cooling": self.cooling,
            "auto": self.auto,
        }

    def _schedule_save(self) -> None:
        self._store.async_delay_save(self._data, _SAVE_DELAY)

    async def async_save(self) -> None:
        """Save now (on unload)."""
        await self._store.async_save(self._data())

    async def async_remove(self) -> None:
        """Remove the storage file."""
        await self._store.async_remove()

    def add(self, entry: dict[str, Any]) -> None:
        """Add an entry and keep the most recent ones."""
        self.entries.append(entry)
        del self.entries[:-JOURNAL_MAX_ENTRIES]
        self._schedule_save()

    def set_ongoing(self, room_id: str, opening: dict[str, Any] | None) -> None:
        """Remember an opening in progress, or forget it."""
        if opening is None:
            if self.ongoing.pop(room_id, None) is not None:
                self._schedule_save()
            return
        if self.ongoing.get(room_id) != opening:
            self.ongoing[room_id] = opening
            self._schedule_save()

    def set_cooling(self, active: bool, opened: list[str]) -> None:
        """Remember the windows opened by the night cooling (across restarts)."""
        cooling = {"active": active, "opened": list(opened)}
        if cooling != self.cooling:
            self.cooling = cooling
            self._schedule_save()

    def set_auto(self, room_id: str, opening: dict[str, Any] | None) -> None:
        """Remember the windows a room opened by itself, or forget them."""
        if opening is None:
            if self.auto.pop(room_id, None) is not None:
                self._schedule_save()
            return
        if self.auto.get(room_id) != opening:
            self.auto[room_id] = opening
            self._schedule_save()

    def reset(self, now: datetime, *, clear: bool = False) -> None:
        """Start a new day of journal; optionally delete all entries."""
        self.reset_at = now
        if clear:
            self.entries = []
        self._schedule_save()

    def day_start(self, now: datetime) -> datetime:
        """Return the start of the current journal day."""
        midnight = dt_util.start_of_local_day(now)
        if self.reset_at is not None and self.reset_at > midnight:
            return self.reset_at
        return midnight

    def between(
        self,
        start: datetime,
        end: datetime,
        room_ids: Iterable[str] | None = None,
    ) -> list[dict[str, Any]]:
        """Return entries that ended within (start, end]."""
        wanted = set(room_ids) if room_ids is not None else None
        result = []
        for entry in self.entries:
            ended = dt_util.parse_datetime(entry["end"])
            if ended is None or not start < ended <= end:
                continue
            if wanted is not None and entry["room_id"] not in wanted:
                continue
            result.append(entry)
        return result


def build_summary(
    lang: str,
    entries: list[dict[str, Any]],
    *,
    active_opportunities: int = 0,
) -> dict[str, Any]:
    """Build the evening summary, as text and as data."""
    openings = [e for e in entries if e["type"] == TYPE_OPENING]
    useful = [e for e in openings if e.get("useful")]
    others = [e for e in openings if not e.get("useful")]
    missed = len([e for e in entries if e["type"] == TYPE_MISSED])
    missed += active_opportunities
    other_minutes = sum(e.get("duration_min", 0) for e in others)
    automatic = len([e for e in openings if e.get("automatic")])

    lines: list[str] = []
    if useful:
        lines.append(texts.text(lang, "useful_header"))
        for entry in useful:
            start = dt_util.as_local(dt_util.parse_datetime(entry["start"]))
            before = entry.get("absolute_humidity_before")
            after = entry.get("absolute_humidity_after")
            key = "useful_item"
            if (
                "co2" in entry.get("reasons", [])
                and entry.get("co2_before") is not None
                and entry.get("co2_after") is not None
            ):
                # Aired for stale air: the CO2 tells the effect.
                before = entry["co2_before"]
                after = entry["co2_after"]
                key = "useful_item_co2"
            elif before is None or after is None:
                # A room without humidity: the temperature tells the effect.
                before = entry.get("temperature_before")
                after = entry.get("temperature_after")
                key = (
                    "useful_item_temperature"
                    if before is not None and after is not None
                    else "useful_item_no_values"
                )
            lines.append(
                "• "
                + texts.text(
                    lang,
                    key,
                    room=entry["room"],
                    time=texts.clock(start),
                    minutes=entry.get("duration_min", 0),
                    before=texts.number(
                        lang, before, 0 if key == "useful_item_co2" else 1
                    ),
                    after=texts.number(
                        lang, after, 0 if key == "useful_item_co2" else 1
                    ),
                )
            )
    elif openings:
        lines.append(texts.text(lang, "no_useful"))
    if automatic:
        lines.append(texts.text(lang, "automatic_part", count=automatic))
    if others:
        lines.append(
            texts.text(lang, "others", count=len(others), minutes=other_minutes)
        )
    if missed:
        lines.append(texts.text(lang, "missed", count=missed))
    if not lines:
        lines.append(texts.text(lang, "nothing"))

    return {
        "text": "\n".join(lines),
        "useful": useful,
        "useful_count": len(useful),
        "other_count": len(others),
        "other_minutes": other_minutes,
        "missed_count": missed,
        "automatic_count": automatic,
    }
