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


SUMMER = OutdoorReadings(temperature=25, humidity=45, absolute_humidity=10.4)


def open_for(tracker: RoomTracker, reasons_room: RoomReadings, outdoor) -> None:
    """Seize an opportunity: active at minute 15, opened at minute 20."""
    run(tracker, 0, reasons_room, outdoor=outdoor)
    run(tracker, 15, reasons_room, outdoor=outdoor)
    assert tracker.active
    run(
        tracker,
        20,
        RoomReadings(
            reasons_room.temperature,
            reasons_room.humidity,
            reasons_room.absolute_humidity,
            is_open=True,
        ),
        outdoor=outdoor,
    )
    assert tracker.opening["reasons"]


def test_close_after_drying_in_summer() -> None:
    """Before 0.2.1 a warm day blocked the advice: only rain gave it."""
    tracker = RoomTracker("r", "Bedroom")
    open_for(tracker, RoomReadings(24, 70, 15.2), SUMMER)
    assert tracker.opening["reasons"] == [REASON_DRY]
    run(tracker, 26, RoomReadings(24, 58, 12.6, is_open=True), outdoor=SUMMER)
    assert tracker.advice != ADVICE_CLOSE
    run(tracker, 27, RoomReadings(24, 50, 11.0, is_open=True), outdoor=SUMMER)
    assert tracker.advice == ADVICE_CLOSE
    assert tracker.close_reason == "dried"


def test_close_when_humidity_back_under_threshold() -> None:
    tracker = RoomTracker("r", "Bedroom")
    open_for(tracker, RoomReadings(24, 70, 15.2), SUMMER)
    run(tracker, 26, RoomReadings(24, 54, 11.8, is_open=True), outdoor=SUMMER)
    assert tracker.close_reason == "humidity_back"


def test_close_on_drying_plateau() -> None:
    tracker = RoomTracker("r", "Bedroom")
    open_for(tracker, RoomReadings(24, 70, 15.2), SUMMER)
    run(tracker, 25, RoomReadings(24, 66, 14.3, is_open=True), outdoor=SUMMER)
    # Still dropping fast: no advice
    run(tracker, 30, RoomReadings(24, 64, 13.8, is_open=True), outdoor=SUMMER)
    assert tracker.advice != ADVICE_CLOSE
    # 10 min after minute 25: only 0.1 g/m³ less
    run(tracker, 35, RoomReadings(24, 65, 14.2, is_open=True), outdoor=SUMMER)
    assert tracker.close_reason == "dry_plateau"
    # The advice stays until the window is closed
    run(tracker, 36, RoomReadings(24, 66, 14.6, is_open=True), outdoor=SUMMER)
    assert tracker.advice == ADVICE_CLOSE
    run(tracker, 40, RoomReadings(24, 66, 14.6, is_open=False), outdoor=SUMMER)
    assert tracker.close_reason is None


def test_close_after_cooling() -> None:
    evening = OutdoorReadings(temperature=20, humidity=60, absolute_humidity=10.4)
    tracker = RoomTracker("r", "Bedroom")
    open_for(tracker, RoomReadings(27, 45, 11.6), evening)
    assert tracker.opening["reasons"] == [REASON_COOL]
    run(tracker, 26, RoomReadings(24, 50, 10.9, is_open=True), outdoor=evening)
    assert tracker.advice != ADVICE_CLOSE
    run(tracker, 27, RoomReadings(22.8, 52, 10.6, is_open=True), outdoor=evening)
    assert tracker.close_reason == "cooled"


def test_close_when_outdoor_no_longer_cooler() -> None:
    tracker = RoomTracker("r", "Bedroom")
    open_for(
        tracker,
        RoomReadings(27, 45, 11.6),
        OutdoorReadings(temperature=22, absolute_humidity=10.4),
    )
    run(
        tracker,
        26,
        RoomReadings(25.5, 48, 11.2, is_open=True),
        outdoor=OutdoorReadings(temperature=25.2, absolute_humidity=10.4),
    )
    assert tracker.close_reason == "outdoor_warmer"


def test_close_on_cooling_plateau() -> None:
    out = OutdoorReadings(temperature=20, absolute_humidity=10.4)
    tracker = RoomTracker("r", "Bedroom")
    open_for(tracker, RoomReadings(27, 45, 11.6), out)
    run(tracker, 25, RoomReadings(25.5, 48, 11.2, is_open=True), outdoor=out)
    run(tracker, 30, RoomReadings(25.0, 48, 11.2, is_open=True), outdoor=out)
    assert tracker.advice != ADVICE_CLOSE
    run(tracker, 35, RoomReadings(25.4, 48, 11.2, is_open=True), outdoor=out)
    assert tracker.close_reason == "cool_plateau"


def test_both_reasons_close_when_both_done() -> None:
    out = OutdoorReadings(temperature=18, humidity=60, absolute_humidity=9.2)
    tracker = RoomTracker("r", "Bedroom")
    open_for(tracker, RoomReadings(27, 70, 18.0), out)
    assert sorted(tracker.opening["reasons"]) == [REASON_COOL, REASON_DRY]
    # Dry, still warm and cooling fast: keep open
    run(tracker, 26, RoomReadings(25.5, 45, 10.0, is_open=True), outdoor=out)
    assert tracker.advice != ADVICE_CLOSE
    run(tracker, 28, RoomReadings(22.5, 52, 10.0, is_open=True), outdoor=out)
    assert tracker.advice == ADVICE_CLOSE


def test_unplanned_opening_room_gets_cold() -> None:
    cold = OutdoorReadings(temperature=2, humidity=90, absolute_humidity=5.0)
    tracker = RoomTracker("r", "Bedroom")
    # Already dry, no opportunity
    room = RoomReadings(21, 30, 5.5)
    run(tracker, 0, room, outdoor=cold)
    run(tracker, 1, RoomReadings(21, 30, 5.5, is_open=True), outdoor=cold)
    # Excess 0.5 < 1: air renewed, whatever the temperature outside
    run(tracker, 6, RoomReadings(20, 31, 5.5, is_open=True), outdoor=cold)
    assert tracker.close_reason == "dried"

    tracker = RoomTracker("r", "Bedroom")
    damp = RoomReadings(21, 45, 8.3)
    run(tracker, 0, damp, outdoor=cold)
    run(tracker, 1, RoomReadings(21, 45, 8.3, is_open=True), outdoor=cold)
    run(tracker, 6, RoomReadings(19.5, 48, 8.0, is_open=True), outdoor=cold)
    assert tracker.advice != ADVICE_CLOSE
    # More than 2 °C lost since the opening
    run(tracker, 8, RoomReadings(18.9, 49, 8.0, is_open=True), outdoor=cold)
    assert tracker.close_reason == "room_cold"


def test_unplanned_opening_warm_outside_no_cold_rule() -> None:
    warm = OutdoorReadings(temperature=22, humidity=40, absolute_humidity=7.8)
    tracker = RoomTracker("r", "Bedroom")
    run(tracker, 0, RoomReadings(21, 60, 11.0), outdoor=warm)
    run(tracker, 1, RoomReadings(21, 60, 11.0, is_open=True), outdoor=warm)
    run(tracker, 10, RoomReadings(17.5, 60, 9.5, is_open=True), outdoor=warm)
    assert tracker.advice != ADVICE_CLOSE


def test_rain_advice_is_not_sticky() -> None:
    tracker = RoomTracker("r", "Bedroom")
    run(tracker, 0, dry_room())
    run(tracker, 1, RoomReadings(21, 45, 9.0, is_open=True))
    run(
        tracker,
        2,
        RoomReadings(21, 45, 9.0, is_open=True),
        outdoor=OutdoorReadings(10, 70, 6.6, raining=True),
    )
    assert tracker.close_reason == "rain"
    run(tracker, 3, RoomReadings(21, 45, 9.0, is_open=True))
    assert tracker.close_reason is None


def test_close_reason_texts() -> None:
    from custom_components.airing import texts

    values = {
        "temperature": 22.8,
        "humidity": 54.0,
        "absolute_humidity": 7.1,
        "outdoor_temperature": 25.0,
        "outdoor_absolute_humidity": 6.8,
    }
    assert (
        texts.close_reason_text("fr", "dried", **values)
        == "air asséché : 7,1 g/m³ contre 6,8 dehors"
    )
    assert texts.close_reason_text("en", "cooled", **values) == (
        "room cooled to 22.8 °C"
    )
    assert texts.close_reason_text("fr", "outdoor_warmer", **values) == (
        "dehors plus chaud que dedans : 25,0 °C contre 22,8 °C"
    )
    assert texts.close_reason_text("en", "humidity_back", **values) == (
        "humidity back to 54 %"
    )
