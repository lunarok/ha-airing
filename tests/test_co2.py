"""Tests of 1.0: CO2 sensors and the "renew the air" reason."""

from __future__ import annotations

from datetime import UTC, datetime, timedelta

from freezegun.api import FrozenDateTimeFactory
from homeassistant.core import HomeAssistant, ServiceCall
from homeassistant.helpers import entity_registry as er
import pytest
from pytest_homeassistant_custom_component.common import (
    MockConfigEntry,
    async_fire_time_changed,
    async_mock_service,
)

from custom_components.airing import texts
from custom_components.airing.auto import opening_position
from custom_components.airing.card import card_data
from custom_components.airing.config_flow import _windows_schema
from custom_components.airing.const import (
    ADVICE_CLOSE,
    ADVICE_NOTHING,
    ADVICE_OPEN_TO_DRY,
    ADVICE_OPEN_TO_VENTILATE,
    CLOSE_REASON_CO2_LOW,
    CLOSE_REASON_CO2_PLATEAU,
    CLOSE_REASON_ROOM_COLD,
    CLOSE_REASON_TOO_LONG,
    CONF_CO2,
    DOMAIN,
    EVENT_OPENING_CLOSED,
    REASON_CO2,
    REASON_COOL,
    REASON_DRY,
    SUBENTRY_ROOM,
)
from custom_components.airing.engine import (
    OutdoorReadings,
    RoomReadings,
    RoomTracker,
    Thresholds,
    compute_reasons,
)
from custom_components.airing.journal import build_summary

from .conftest import BASE_OPTIONS, room_data, set_home, set_outdoor, set_room
from .test_automatic import ROOF, auto_room, listen
from .test_windows import cover_mocks, make, set_cover, start

TH = Thresholds()
T0 = datetime(2026, 12, 14, 10, 0, tzinfo=UTC)
OUT = OutdoorReadings(temperature=10, humidity=70, absolute_humidity=6.6)
DAY = "2026-12-14 18:00:00+00:00"  # 10:00 in the test time zone (US/Pacific)


def stale(co2: float | None = 1400, is_open: bool | None = False, **kw) -> RoomReadings:
    values = {"temperature": 21, "humidity": 45, "absolute_humidity": 7.0}
    values.update(kw)
    return RoomReadings(co2=co2, is_open=is_open, **values)


def run(tracker: RoomTracker, minute: int, readings: RoomReadings, outdoor=OUT, **kw):
    kw.setdefault("night", False)
    kw.setdefault("tracked", True)
    return tracker.update(T0 + timedelta(minutes=minute), readings, outdoor, TH, **kw)


def open_for_co2(tracker: RoomTracker) -> None:
    """Opportunity for stale air, then the window is opened at minute 20."""
    run(tracker, 0, stale())
    run(tracker, 15, stale())
    assert tracker.active
    run(tracker, 20, stale(is_open=True))
    assert tracker.opening["reasons"] == [REASON_CO2]


# ------------------------------------------------------------------ engine


def test_reason_from_threshold() -> None:
    assert compute_reasons(stale(1400), OUT, TH) == [REASON_CO2]
    assert compute_reasons(stale(1000), OUT, TH) == [REASON_CO2]
    assert compute_reasons(stale(999), OUT, TH) == []
    # No CO2 sensor: exactly the 0.4 reasons.
    assert compute_reasons(stale(None), OUT, TH) == []
    # Independent of the outdoor humidity: humid and warm outside still airs.
    muggy = OutdoorReadings(temperature=24, humidity=90, absolute_humidity=19.6)
    assert compute_reasons(stale(1400), muggy, TH) == [REASON_CO2]
    # With the other reasons.
    humid = stale(1400, humidity=65, absolute_humidity=11.9)
    assert compute_reasons(humid, OUT, TH) == [REASON_DRY, REASON_CO2]
    # A room with temperature sensors only can have CO2.
    no_humidity = RoomReadings(temperature=21, has_humidity=False, co2=1500)
    assert compute_reasons(no_humidity, OUT, TH) == [REASON_CO2]


def test_thresholds_from_options() -> None:
    th = Thresholds.from_options({"co2_high": 1200, "co2_close": 700})
    assert th.co2_high == 1200
    assert th.co2_close == 700
    assert th.useful_co2_drop == 200
    assert compute_reasons(stale(1100), OUT, th) == []


def test_advice_and_blockers() -> None:
    tracker = RoomTracker("r", "Bedroom")
    run(tracker, 0, stale())
    run(tracker, 15, stale())
    assert tracker.advice == ADVICE_OPEN_TO_VENTILATE
    # Drying wins the advice when both.
    run(tracker, 16, stale(humidity=65, absolute_humidity=11.9))
    assert tracker.advice == ADVICE_OPEN_TO_DRY

    # Rain and night still block an opportunity for stale air.
    for kw in ({"night": True}, {"tracked": False}):
        tracker = RoomTracker("r", "Bedroom")
        run(tracker, 0, stale(), **kw)
        run(tracker, 15, stale(), **kw)
        assert not tracker.active
    rain = OutdoorReadings(temperature=10, absolute_humidity=6.6, raining=True)
    tracker = RoomTracker("r", "Bedroom")
    run(tracker, 0, stale(), outdoor=rain)
    run(tracker, 15, stale(), outdoor=rain)
    assert not tracker.active
    # At night, a room that may open by itself to cool does not open for CO2.
    tracker = RoomTracker("r", "Bedroom")
    run(tracker, 0, stale(), night=True, night_reasons=[REASON_COOL])
    run(tracker, 15, stale(), night=True, night_reasons=[REASON_COOL])
    assert not tracker.active


def test_close_when_co2_low() -> None:
    tracker = RoomTracker("r", "Bedroom")
    open_for_co2(tracker)
    assert tracker.opening["co2_before"] == 1400
    # Not before the minimum opening time.
    run(tracker, 22, stale(700, is_open=True))
    assert tracker.advice != ADVICE_CLOSE
    run(tracker, 26, stale(900, is_open=True))
    assert tracker.close_reason is None
    run(tracker, 27, stale(750, is_open=True))
    assert tracker.advice == ADVICE_CLOSE
    assert tracker.close_reason == CLOSE_REASON_CO2_LOW
    events = run(tracker, 30, stale(700, is_open=False))
    closed = events[-1]
    assert closed.kind == "closed"
    assert closed.data["co2_before"] == 1400
    assert closed.data["co2_after"] == 700
    assert closed.data["co2_drop"] == 700
    assert closed.data["useful"] is True


def test_close_on_co2_plateau() -> None:
    tracker = RoomTracker("r", "Bedroom")
    open_for_co2(tracker)
    run(tracker, 25, stale(1100, is_open=True))
    run(tracker, 30, stale(1090, is_open=True))
    assert tracker.close_reason is None
    run(tracker, 35, stale(1085, is_open=True))
    assert tracker.close_reason == CLOSE_REASON_CO2_PLATEAU


def test_close_when_room_gets_cold() -> None:
    tracker = RoomTracker("r", "Bedroom")
    cold = OutdoorReadings(temperature=2, humidity=80, absolute_humidity=4.5)
    run(tracker, 0, stale(), outdoor=cold)
    run(tracker, 15, stale(), outdoor=cold)
    run(tracker, 20, stale(is_open=True), outdoor=cold)
    run(tracker, 26, stale(1300, is_open=True, temperature=18.5), outdoor=cold)
    assert tracker.close_reason == CLOSE_REASON_ROOM_COLD


def test_close_too_long_when_sensor_lost() -> None:
    tracker = RoomTracker("r", "Bedroom")
    open_for_co2(tracker)
    run(tracker, 29, stale(None, is_open=True), max_open=timedelta(minutes=10))
    assert tracker.close_reason is None
    run(tracker, 30, stale(None, is_open=True), max_open=timedelta(minutes=10))
    assert tracker.close_reason == CLOSE_REASON_TOO_LONG


def test_useful_by_co2_drop_only() -> None:
    tracker = RoomTracker("r", "Bedroom")
    run(tracker, 0, stale(900))
    run(tracker, 1, stale(900, is_open=True))
    assert not tracker.opening["opportunity"]
    events = run(tracker, 10, stale(650, is_open=False))
    assert events[-1].data["useful"] is True
    run(tracker, 11, stale(650, is_open=True))
    events = run(tracker, 20, stale(600, is_open=False))
    assert events[-1].data["useful"] is False


def test_room_without_co2_unchanged() -> None:
    tracker = RoomTracker("r", "Bedroom")
    run(tracker, 0, stale(None))
    run(tracker, 1, stale(None, is_open=True))
    assert "co2_before" not in tracker.opening
    events = run(tracker, 10, stale(None, is_open=False))
    assert events[-1].data["co2_drop"] is None
    assert tracker.advice == ADVICE_NOTHING


# ------------------------------------------------------------ texts, auto


def test_texts() -> None:
    kw = {
        "temperature": 21,
        "absolute_humidity": 7,
        "outdoor_temperature": 10,
        "outdoor_absolute_humidity": 6.6,
    }
    assert (
        texts.reason_text("en", [REASON_CO2], co2=1432.4, **kw)
        == "renew the air (CO2 1432 ppm)"
    )
    assert (
        texts.reason_text("fr", [REASON_DRY, REASON_CO2], co2=1200, **kw)
        == "assécher (7,0 g/m³ contre 6,6 dehors) et renouveler l'air (CO2 1200 ppm)"
    )
    close = {**kw, "humidity": 45}
    assert (
        texts.close_reason_text("fr", CLOSE_REASON_CO2_LOW, co2=760, **close)
        == "air renouvelé : CO2 760 ppm"
    )
    assert (
        texts.close_reason_text("en", CLOSE_REASON_CO2_PLATEAU, co2=1050, **close)
        == "CO2 no longer dropping: 1050 ppm"
    )


def test_opening_position() -> None:
    assert opening_position([REASON_CO2], 60, 40, 30) == 60
    assert opening_position([REASON_COOL, REASON_CO2], 60, 40, 80) == 80


def test_summary_line() -> None:
    entry = {
        "type": "opening",
        "room": "Bedroom",
        "start": "2026-12-14T08:00:00+00:00",
        "duration_min": 12,
        "reasons": ["co2"],
        "absolute_humidity_before": 7.0,
        "absolute_humidity_after": 6.9,
        "co2_before": 1450,
        "co2_after": 720,
        "useful": True,
    }
    summary = build_summary("en", [entry])
    assert "CO2 1450 → 720 ppm" in summary["text"]


# ------------------------------------------------------------- integration


async def advance(
    hass: HomeAssistant, freezer: FrozenDateTimeFactory, minutes: float
) -> None:
    freezer.tick(timedelta(minutes=minutes))
    async_fire_time_changed(hass)
    await hass.async_block_till_done()


def _entity(hass: HomeAssistant, room: str, key: str, domain: str = "sensor"):
    return er.async_get(hass).async_get_entity_id(domain, DOMAIN, f"{room}_{key}")


async def test_room_with_co2_sensors(
    hass: HomeAssistant, freezer: FrozenDateTimeFactory
) -> None:
    freezer.move_to(DAY)
    calls: list[ServiceCall] = async_mock_service(hass, "script", "notify_test")
    bedroom = {**room_data("Bedroom", 0), CONF_CO2: ["sensor.co2_a", "sensor.co2_b"]}
    entry = MockConfigEntry(
        domain=DOMAIN,
        title="Airing",
        data={},
        options=dict(BASE_OPTIONS),
        subentries_data=[
            {
                "data": data,
                "subentry_type": SUBENTRY_ROOM,
                "title": data["name"],
                "unique_id": None,
                "subentry_id": f"room{i}",
            }
            for i, data in enumerate([bedroom, room_data("Office", 1)])
        ],
    )
    set_outdoor(hass, temperature=12, humidity=90)
    set_room(hass, 0)
    set_room(hass, 1)
    set_home(hass, "resident_a")
    hass.states.async_set("sensor.co2_a", "900", {"unit_of_measurement": "ppm"})
    hass.states.async_set("sensor.co2_b", "1350", {"unit_of_measurement": "ppm"})
    closed = []
    hass.bus.async_listen(EVENT_OPENING_CLOSED, closed.append)
    entry.add_to_hass(hass)
    assert await hass.config_entries.async_setup(entry.entry_id)
    await hass.async_block_till_done()

    # The highest sensor counts; a room without CO2 has no CO2 sensor.
    co2 = _entity(hass, "room0", "co2")
    assert float(hass.states.get(co2).state) == 1350
    assert _entity(hass, "room1", "co2") is None

    await advance(hass, freezer, 16)
    opportunity = hass.states.get(
        _entity(hass, "room0", "opportunity", "binary_sensor")
    )
    assert opportunity.state == "on"
    assert opportunity.attributes["reasons"] == ["co2"]
    assert opportunity.attributes["reason_text"] == "renew the air (CO2 1350 ppm)"
    advice = hass.states.get(_entity(hass, "room0", "advice"))
    assert advice.state == "open_to_ventilate"
    assert hass.states.get(_entity(hass, "room1", "advice")).state == "nothing"
    assert "Bedroom: renew the air (CO2 1350 ppm)" in calls[-1].data["message"]

    data = card_data(entry.runtime_data, "fr")
    rooms = {r["id"]: r for r in data["rooms"]}
    assert rooms["room0"]["has_co2"] is True
    assert rooms["room0"]["co2"] == 1350
    assert rooms["room0"]["reason_text"] == "renouveler l'air (CO2 1350 ppm)"
    assert rooms["room1"]["has_co2"] is False
    assert rooms["room1"]["co2"] is None

    # Opened, then the air is renewed: "you can close", journaled with CO2.
    hass.states.async_set("binary_sensor.room0_window", "on")
    await hass.async_block_till_done()
    await advance(hass, freezer, 6)
    hass.states.async_set("sensor.co2_a", "600", {"unit_of_measurement": "ppm"})
    hass.states.async_set("sensor.co2_b", "700", {"unit_of_measurement": "ppm"})
    await hass.async_block_till_done()
    advice = hass.states.get(_entity(hass, "room0", "advice"))
    assert advice.state == "close"
    assert advice.attributes["close_reason"] == "co2_low"
    assert "air renewed: CO2 700 ppm" in calls[-1].data["message"]
    hass.states.async_set("binary_sensor.room0_window", "off")
    await hass.async_block_till_done()
    assert closed[-1].data["co2_before"] == 1350
    assert closed[-1].data["co2_after"] == 700
    assert closed[-1].data["co2_drop"] == 650
    assert closed[-1].data["reasons"] == ["co2"]
    assert closed[-1].data["useful"] is True

    # A room without CO2 journals exactly as before (no CO2 keys).
    hass.states.async_set("binary_sensor.room1_window", "on")
    await hass.async_block_till_done()
    await advance(hass, freezer, 1)
    hass.states.async_set("binary_sensor.room1_window", "off")
    await hass.async_block_till_done()
    assert "co2_before" not in closed[-1].data

    diagnostics = entry.runtime_data.diagnostics()["rooms"]
    assert diagnostics["room0"]["readings"]["co2"] == 700
    assert diagnostics["room0"]["has_co2"] is True
    assert diagnostics["room1"]["readings"]["co2"] is None


@pytest.mark.parametrize("co2_close", [1000, 1200])
async def test_thresholds_validation(hass: HomeAssistant, co2_close: int) -> None:
    entry = MockConfigEntry(domain=DOMAIN, title="Airing", options=dict(BASE_OPTIONS))
    entry.add_to_hass(hass)
    assert await hass.config_entries.async_setup(entry.entry_id)
    await hass.async_block_till_done()
    result = await hass.config_entries.options.async_init(entry.entry_id)
    result = await hass.config_entries.options.async_configure(
        result["flow_id"], {"next_step_id": "thresholds"}
    )
    assert result["step_id"] == "thresholds"
    values = {
        key.schema: key.default() for key in result["data_schema"].schema if key.default
    }
    result = await hass.config_entries.options.async_configure(
        result["flow_id"], {**values, "co2_high": 1000, "co2_close": co2_close}
    )
    assert result["errors"] == {"co2_close": "co2_close_above_high"}
    result = await hass.config_entries.options.async_configure(
        result["flow_id"], {**values, "co2_high": 1000, "co2_close": 800}
    )
    assert result["type"] == "create_entry"
    assert entry.options["co2_close"] == 800


async def test_automatic_reasons_offer_co2(hass: HomeAssistant) -> None:
    def options(values: dict) -> list[str]:
        schema = _windows_schema(hass, values, ["cover.roof"])
        for key, field in schema.schema.items():
            if key.schema == "auto_reasons":
                return [o for o in field.config["options"]]
        raise AssertionError

    assert options({"humidity": ["sensor.h"]}) == ["dry", "cool"]
    assert options({"humidity": ["sensor.h"], "co2": ["sensor.c"]}) == [
        "dry",
        "cool",
        "co2",
    ]
    assert options({"co2": ["sensor.c"]}) == ["cool", "co2"]


NIGHT = "2026-12-15 07:00:00+00:00"  # 23:00 in the test time zone, at night


@pytest.mark.parametrize("open_at_night", [True, False])
async def test_automatic_room_renews_air_at_night_silently(
    hass: HomeAssistant, freezer: FrozenDateTimeFactory, open_at_night: bool
) -> None:
    covers = cover_mocks(hass)
    events = listen(hass)
    freezer.move_to(NIGHT)
    set_outdoor(hass, temperature=12)
    set_room(hass, 0, temperature=20, humidity=40)
    set_cover(hass, ROOF, 0)
    set_home(hass, "resident_a")
    hass.states.async_set("sensor.bedroom_co2", "1400")
    entry = make(
        [
            auto_room(
                co2=["sensor.bedroom_co2"],
                auto_reasons=["dry", "cool", "co2"],
                open_at_night=open_at_night,
            )
        ]
    )
    calls = await start(hass, entry)
    await advance(hass, freezer, 16)
    # Never a proposal at night, and nothing at all for the CO2 opening.
    assert calls == []
    if not open_at_night:
        assert covers["open_cover"] == []
        assert entry.runtime_data.auto == {}
        return
    assert [c.data["entity_id"] for c in covers["open_cover"]] == [ROOF]
    assert events["opened"][0].data["reasons"] == ["co2"]
    assert entry.runtime_data.auto["room0"].as_dict()["silent"] is True
    set_cover(hass, ROOF, 100)
    await hass.async_block_till_done()
    await advance(hass, freezer, 6)
    assert entry.runtime_data.auto, "still open at night"
    hass.states.async_set("sensor.bedroom_co2", "650")
    await hass.async_block_till_done()
    assert [c.data["entity_id"] for c in covers["close_cover"]] == [ROOF]
    assert events["closed"][0].data["reason"] == "close_advice"
    assert calls == []


async def test_default_auto_reasons_include_co2_at_night(
    hass: HomeAssistant, freezer: FrozenDateTimeFactory
) -> None:
    """A room stored without auto reasons may renew the air by itself."""
    covers = cover_mocks(hass)
    freezer.move_to(NIGHT)
    set_outdoor(hass, temperature=12)
    set_room(hass, 0, temperature=20, humidity=40)
    set_cover(hass, ROOF, 0)
    set_home(hass, "resident_a")
    hass.states.async_set("sensor.bedroom_co2", "1400")
    entry = make([auto_room(co2=["sensor.bedroom_co2"], open_at_night=True)])
    entry_data = dict(next(iter(entry.subentries.values())).data)
    assert "auto_reasons" not in entry_data
    calls = await start(hass, entry)
    await advance(hass, freezer, 16)
    # Default reasons include CO2 for a room set without auto reasons.
    assert [c.data["entity_id"] for c in covers["open_cover"]] == [ROOF]
    assert calls == []


async def test_no_night_opening_when_co2_not_ticked(
    hass: HomeAssistant, freezer: FrozenDateTimeFactory
) -> None:
    covers = cover_mocks(hass)
    freezer.move_to(NIGHT)
    set_outdoor(hass, temperature=12)
    set_room(hass, 0, temperature=20, humidity=40)
    set_cover(hass, ROOF, 0)
    set_home(hass, "resident_a")
    hass.states.async_set("sensor.bedroom_co2", "1400")
    entry = make(
        [
            auto_room(
                co2=["sensor.bedroom_co2"],
                auto_reasons=["dry", "cool"],
                open_at_night=True,
            )
        ]
    )
    calls = await start(hass, entry)
    await advance(hass, freezer, 16)
    assert covers["open_cover"] == []
    assert calls == []
