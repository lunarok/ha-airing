"""Tests of the room logic."""

from datetime import UTC, datetime, timedelta

from custom_components.airing.const import (
    ADVICE_CLOSE,
    ADVICE_NOTHING,
    ADVICE_OPEN_TO_COOL,
    ADVICE_OPEN_TO_DRY,
    REASON_COOL,
    REASON_DRY,
)
from custom_components.airing.engine import (
    OutdoorReadings,
    RoomReadings,
    RoomTracker,
    Thresholds,
    compute_reasons,
)

TH = Thresholds()
T0 = datetime(2026, 12, 14, 10, 0, tzinfo=UTC)
OUT = OutdoorReadings(temperature=10, humidity=70, absolute_humidity=6.6)


def humid(is_open: bool | None = False) -> RoomReadings:
    return RoomReadings(
        temperature=21, humidity=65, absolute_humidity=11.9, is_open=is_open
    )


def dry_room(is_open: bool | None = False) -> RoomReadings:
    return RoomReadings(
        temperature=21, humidity=45, absolute_humidity=7.0, is_open=is_open
    )


def run(tracker: RoomTracker, minute: int, readings: RoomReadings, outdoor=OUT, **kw):
    kw.setdefault("night", False)
    kw.setdefault("tracked", True)
    return tracker.update(T0 + timedelta(minutes=minute), readings, outdoor, TH, **kw)


def test_reasons() -> None:
    assert compute_reasons(humid(), OUT, TH) == [REASON_DRY]
    hot = RoomReadings(temperature=27, humidity=40, absolute_humidity=10.3)
    assert compute_reasons(
        hot, OutdoorReadings(temperature=24, absolute_humidity=12), TH
    ) == [REASON_COOL]
    assert (
        compute_reasons(hot, OutdoorReadings(temperature=26, absolute_humidity=12), TH)
        == []
    )
    assert compute_reasons(RoomReadings(), OUT, TH) == []
    assert compute_reasons(humid(), OutdoorReadings(), TH) == []


def test_opportunity_debounce_and_missed() -> None:
    tracker = RoomTracker("r", "Bedroom")
    assert run(tracker, 0, humid()) == []
    assert run(tracker, 14, humid()) == []
    assert not tracker.active
    events = run(tracker, 15, humid())
    assert [e.kind for e in events] == ["started"]
    assert tracker.advice == ADVICE_OPEN_TO_DRY
    # Conditions gone: 5 min delay before ending
    assert run(tracker, 40, dry_room()) == []
    assert tracker.active
    events = run(tracker, 45, dry_room())
    assert events[0].kind == "ended"
    assert events[0].data["missed"] is True
    assert events[0].data["duration"] == timedelta(minutes=25)
    assert tracker.advice == ADVICE_NOTHING


def test_short_opportunity_not_missed_and_rain_ends() -> None:
    tracker = RoomTracker("r", "Bedroom")
    run(tracker, 0, humid())
    run(tracker, 15, humid())
    events = run(
        tracker, 20, humid(), outdoor=OutdoorReadings(10, 70, 6.6, raining=True)
    )
    assert events[0].kind == "ended"
    assert events[0].data["missed"] is False


def test_never_at_night_or_untracked() -> None:
    tracker = RoomTracker("r", "Bedroom")
    run(tracker, 0, humid(), night=True)
    run(tracker, 30, humid(), night=True)
    assert not tracker.active
    run(tracker, 31, humid(), tracked=False)
    run(tracker, 60, humid(), tracked=False)
    assert not tracker.active


def test_opening_seizes_and_journals() -> None:
    tracker = RoomTracker("r", "Bedroom")
    run(tracker, 0, humid())
    run(tracker, 15, humid())
    events = run(tracker, 20, humid(is_open=True))
    assert events[0].kind == "ended"
    assert events[0].data["seized"] is True
    assert events[0].data["missed"] is False
    assert tracker.open_since == T0 + timedelta(minutes=20)
    assert tracker.opening["opportunity"] is True
    # Close advice only after 5 minutes and when the excess is low
    low = RoomReadings(temperature=19, humidity=50, absolute_humidity=7.2, is_open=True)
    run(tracker, 22, low)
    assert tracker.advice != ADVICE_CLOSE
    run(tracker, 26, low)
    assert tracker.advice == ADVICE_CLOSE
    assert tracker.close_advised_at is not None
    events = run(
        tracker,
        30,
        RoomReadings(temperature=19, humidity=50, absolute_humidity=7.2, is_open=False),
    )
    closed = events[0]
    assert closed.kind == "closed"
    assert closed.data["useful"] is True
    assert closed.data["drop"] == 4.7
    assert closed.data["duration"] == timedelta(minutes=10)
    assert tracker.opening is None


def test_opening_without_opportunity_useful_by_drop() -> None:
    tracker = RoomTracker("r", "Bedroom")
    run(tracker, 0, dry_room())
    run(tracker, 1, RoomReadings(21, 45, 7.0, is_open=True))
    events = run(tracker, 10, RoomReadings(21, 45, 6.8, is_open=False))
    assert events[0].data["useful"] is False
    run(tracker, 11, RoomReadings(21, 45, 7.0, is_open=True))
    events = run(tracker, 20, RoomReadings(21, 45, 6.4, is_open=False))
    assert events[0].data["useful"] is True


def test_unknown_position_and_first_reading() -> None:
    tracker = RoomTracker("r", "Bedroom")
    # Starting open does not create a journal entry
    assert run(tracker, 0, dry_room(is_open=True)) == []
    assert tracker.opening is None
    # Unknown position keeps the previous one
    assert run(tracker, 1, dry_room(is_open=None)) == []
    assert tracker.is_open is True


def test_restore_opening() -> None:
    tracker = RoomTracker("r", "Bedroom")
    tracker.restore_opening({"start": T0.isoformat(), "absolute_humidity_before": 9.0})
    events = run(tracker, 10, dry_room())
    assert events[0].kind == "closed"
    assert events[0].data["drop"] == 2.0


def test_cool_advice_and_unknown() -> None:
    tracker = RoomTracker("r", "Bedroom")
    hot = RoomReadings(temperature=27, humidity=40, absolute_humidity=10.3)
    out = OutdoorReadings(temperature=20, humidity=50, absolute_humidity=8.6)
    run(tracker, 0, hot, outdoor=out)
    run(tracker, 15, hot, outdoor=out)
    assert tracker.advice == ADVICE_OPEN_TO_COOL
    run(tracker, 16, RoomReadings())
    assert tracker.advice is None
