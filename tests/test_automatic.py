"""Tests of 0.3: automatic windows per room, rooms without humidity, migration."""

from __future__ import annotations

from datetime import UTC, datetime, timedelta
from typing import Any
from unittest.mock import patch

from freezegun.api import FrozenDateTimeFactory
from homeassistant.core import HomeAssistant
from homeassistant.helpers import entity_registry as er, issue_registry as ir
import pytest
from pytest_homeassistant_custom_component.common import MockConfigEntry

from custom_components.airing.auto import AutoWindow, is_blocking, opening_position
from custom_components.airing.const import (
    DOMAIN,
    EVENT_WINDOWS_CLOSED,
    EVENT_WINDOWS_OPENED,
    SUBENTRY_ROOM,
    TAG_PROPOSAL,
)
from custom_components.airing.journal import build_summary

from .conftest import BASE_OPTIONS, room_data, set_home, set_outdoor, set_room
from .test_windows import (
    DAY,
    EVENING,
    advance,
    cover_mocks,
    make,
    set_cover,
    start,
)

ROOF = "cover.bedroom_roof"
TAG = "airing_auto_room0"


def auto_room(**extra: Any) -> dict[str, Any]:
    return {
        **room_data("Bedroom", 0),
        "openings": [ROOF],
        "window_mode": "automatic",
        "dry_position": 40,
        "cool_position": 30,
        **extra,
    }


def room_entity(hass: HomeAssistant, domain: str, key: str, room: str = "room0"):
    entity_id = er.async_get(hass).async_get_entity_id(domain, DOMAIN, f"{room}_{key}")
    return hass.states.get(entity_id) if entity_id else None


def listen(hass: HomeAssistant) -> dict[str, list]:
    events: dict[str, list] = {"opened": [], "closed": []}
    hass.bus.async_listen(EVENT_WINDOWS_OPENED, events["opened"].append)
    hass.bus.async_listen(EVENT_WINDOWS_CLOSED, events["closed"].append)
    return events


@pytest.fixture
def humid(hass: HomeAssistant, freezer: FrozenDateTimeFactory) -> None:
    freezer.move_to(DAY)
    set_outdoor(hass, temperature=12)
    set_room(hass, 0, humidity=70)
    set_cover(hass, ROOF, 0)
    set_home(hass, "resident_a")


@pytest.mark.usefixtures("humid")
async def test_automatic_open_and_close_when_dried(
    hass: HomeAssistant, freezer: FrozenDateTimeFactory
) -> None:
    covers = cover_mocks(hass)
    events = listen(hass)
    entry = make([auto_room()])
    calls = await start(hass, entry)
    assert room_entity(hass, "select", "window_mode").state == "automatic"
    await advance(hass, freezer, 16)

    # Opened to dry, at the drying position.
    assert [c.data for c in covers["set_cover_position"]] == [
        {"entity_id": ROOF, "position": 40}
    ]
    assert events["opened"][0].data == {
        "room_id": "room0",
        "room": "Bedroom",
        "windows": [ROOF],
        "position": 40,
        "automatic": True,
        "reasons": ["dry"],
    }
    # No proposal for a room that opens by itself, an information instead.
    assert not [c for c in calls if c.data["tag"] == TAG_PROPOSAL]
    info = [c.data for c in calls if c.data["tag"] == TAG]
    assert info[0]["message"].startswith(
        "🤖 Bedroom: Bedroom Roof opened to 40 % to dry ("
    )
    assert info[0]["actions"] == [{"action": "AIRING_CLOSE_room0", "title": "Close"}]
    sensor = room_entity(hass, "binary_sensor", "automatic_opening")
    assert sensor.state == "on"
    assert sensor.attributes["position"] == 40
    assert sensor.attributes["closes_at"] is not None
    assert room_entity(hass, "sensor", "time_to_close").state == "30"

    # The window gets there, the air dries: closed with the reason.
    set_cover(hass, ROOF, 40)
    await hass.async_block_till_done()
    await advance(hass, freezer, 6)
    assert covers["close_cover"] == []
    hass.states.async_set("sensor.room0_humidity", "40")
    await hass.async_block_till_done()
    assert [c.data["entity_id"] for c in covers["close_cover"]] == [ROOF]
    assert events["closed"][0].data["reason"] == "close_advice"
    info = [c.data for c in calls if c.data["tag"] == TAG]
    assert info[-1]["message"].startswith("🪟 Bedroom: Bedroom Roof closed (air dried:")
    assert room_entity(hass, "binary_sensor", "automatic_opening").state == "off"
    assert room_entity(hass, "sensor", "time_to_close").state == "unknown"
    # Still closing: no "you can close" for what the room closes itself.
    await advance(hass, freezer, 1)
    assert not [c for c in calls if c.data["tag"] == "airing_close"]

    # The journal marks the opening as automatic.
    set_cover(hass, ROOF, 0)
    await hass.async_block_till_done()
    entries = entry.runtime_data.journal.entries
    assert entries[-1]["automatic"] is True
    assert entries[-1]["useful"] is True
    response = await hass.services.async_call(
        DOMAIN, "get_journal", {}, blocking=True, return_response=True
    )
    assert response["summary"]["automatic_count"] == 1
    assert "Including 1 automatic opening(s)." in response["summary"]["text"]

    # Not opened again right away while the conditions last.
    hass.states.async_set("sensor.room0_humidity", "70")
    await advance(hass, freezer, 20)
    assert len(covers["set_cover_position"]) == 1
    await advance(hass, freezer, 15)
    assert len(covers["set_cover_position"]) == 2


@pytest.mark.usefixtures("humid")
async def test_automatic_refused_then_blocked(
    hass: HomeAssistant, freezer: FrozenDateTimeFactory
) -> None:
    covers = cover_mocks(hass)
    events = listen(hass)
    hass.states.async_set("alarm_control_panel.house", "armed_away")
    hass.states.async_set("sensor.gust", "45", {"unit_of_measurement": "km/h"})
    entry = make(
        [auto_room(blockers=["alarm_control_panel.house"])], wind_gust=["sensor.gust"]
    )
    await start(hass, entry)
    await advance(hass, freezer, 16)
    assert covers["set_cover_position"] == []  # gusts and alarm
    hass.states.async_set("sensor.gust", "10", {"unit_of_measurement": "km/h"})
    await hass.async_block_till_done()
    assert covers["set_cover_position"] == []  # alarm
    hass.states.async_set("binary_sensor.rain", "on")
    hass.states.async_set("alarm_control_panel.house", "disarmed")
    await hass.async_block_till_done()
    assert covers["set_cover_position"] == []  # rain
    hass.states.async_set("binary_sensor.rain", "off")
    await hass.async_block_till_done()
    await advance(hass, freezer, 16)
    assert len(covers["set_cover_position"]) == 1
    set_cover(hass, ROOF, 40)
    await hass.async_block_till_done()

    # The alarm is armed while open: closed.
    hass.states.async_set("alarm_control_panel.house", "armed_home")
    await hass.async_block_till_done()
    assert [c.data["entity_id"] for c in covers["close_cover"]] == [ROOF]
    assert events["closed"][0].data["reason"] == "blocked"


@pytest.mark.usefixtures("humid")
async def test_automatic_max_duration_in_the_cold(
    hass: HomeAssistant, freezer: FrozenDateTimeFactory
) -> None:
    covers = cover_mocks(hass)
    events = listen(hass)
    set_outdoor(hass, temperature=5)
    entry = make([auto_room(max_duration_cold=8)])
    await start(hass, entry)
    await advance(hass, freezer, 16)
    set_cover(hass, ROOF, 40)
    await hass.async_block_till_done()
    # Colder than the short airing threshold: the cold duration.
    assert room_entity(hass, "sensor", "time_to_close").state == "8"
    await advance(hass, freezer, 7)
    assert covers["close_cover"] == []
    await advance(hass, freezer, 1.5)
    assert len(covers["close_cover"]) == 1
    assert events["closed"][0].data["reason"] == "max_duration"


async def test_automatic_cool_night_and_manual_takeover(
    hass: HomeAssistant, freezer: FrozenDateTimeFactory
) -> None:
    covers = cover_mocks(hass)
    events = listen(hass)
    freezer.move_to("2026-12-15 05:30:00+00:00")  # 21:30, night at 22:00
    set_outdoor(hass, temperature=18)
    set_room(hass, 0, temperature=27, humidity=40)
    set_cover(hass, ROOF, 0)
    set_home(hass, "resident_a")
    entry = make([auto_room()])
    await start(hass, entry)
    await advance(hass, freezer, 16)
    assert [c.data["position"] for c in covers["set_cover_position"]] == [30]
    assert events["opened"][0].data["reasons"] == ["cool"]
    # Still moving: not a manual change.
    set_cover(hass, ROOF, 10)
    await hass.async_block_till_done()
    set_cover(hass, ROOF, 30)
    await hass.async_block_till_done()
    # Night: closed (no "open at night").
    await advance(hass, freezer, 15)
    assert events["closed"][0].data["reason"] == "night"
    set_cover(hass, ROOF, 0)
    await hass.async_block_till_done()

    # With "open at night", the room cools at night, and someone moving the
    # window takes it over.
    entry2 = make([auto_room(open_at_night=True)])
    await hass.config_entries.async_unload(entry.entry_id)
    await hass.config_entries.async_remove(entry.entry_id)
    await start(hass, entry2)
    await advance(hass, freezer, 16)
    assert len(covers["set_cover_position"]) == 2
    set_cover(hass, ROOF, 30)
    await hass.async_block_till_done()
    count = len(covers["close_cover"])
    set_cover(hass, ROOF, 70)
    await advance(hass, freezer, 1)
    assert events["closed"][-1].data["reason"] == "manual"
    assert events["closed"][-1].data["windows"] == []
    assert len(covers["close_cover"]) == count
    assert entry2.runtime_data.auto == {}


async def test_restore_mode_off_and_night_cooling(
    hass: HomeAssistant, freezer: FrozenDateTimeFactory
) -> None:
    """An opening survives a restart; the night cooling leaves it alone."""
    covers = cover_mocks(hass)
    events = listen(hass)
    freezer.move_to(EVENING)
    set_outdoor(hass, temperature=18)
    set_room(hass, 0, temperature=22, humidity=40)
    set_room(hass, 1, temperature=22, humidity=40)
    set_cover(hass, ROOF, 30)
    set_cover(hass, "cover.landing_roof", 0)
    set_home(hass, "resident_a")
    hass.states.async_set("sensor.upstairs", "25", {"unit_of_measurement": "°C"})
    since = datetime.now(UTC) - timedelta(minutes=5)
    stored = {
        "auto": {
            "room0": {
                "since": since.isoformat(),
                "reasons": ["cool"],
                "position": 30,
                "windows": {
                    ROOF: {
                        "position": 30,
                        "commanded_at": since.isoformat(),
                        "reached": True,
                    }
                },
            },
            "gone": {"since": since.isoformat(), "windows": {}},
        }
    }
    with patch(
        "custom_components.airing.journal.Store.async_load", return_value=stored
    ):
        entry = make(
            [
                auto_room(open_at_night=True),
                {**room_data("Landing", 1), "openings": ["cover.landing_roof"]},
            ],
            cooling_covers=[ROOF, "cover.landing_roof"],
            cooling_temperature=["sensor.upstairs"],
        )
        calls = await start(hass, entry)
    coordinator = entry.runtime_data
    assert list(coordinator.auto) == ["room0"]
    assert "gone" not in coordinator.journal.auto
    await coordinator.async_set_cooling_enabled(True)
    # Nothing moves during the first 2 minutes after start.
    assert covers["set_cover_position"] == []
    assert covers["close_cover"] == []
    await advance(hass, freezer, 3)
    # The night cooling opens its other window, not the room's.
    assert [c.data["entity_id"] for c in covers["set_cover_position"]] == [
        "cover.landing_roof"
    ]
    assert coordinator.cooling.opened == ["cover.landing_roof"]
    diagnostics = coordinator.diagnostics()
    assert diagnostics["owners"] == {
        "cover.landing_roof": "night_cooling",
        ROOF: "room0",
    }
    assert diagnostics["rooms"]["room0"]["window_mode"] == "automatic"

    # Mode off from the select: the room closes what it opened, no reload.
    select = room_entity(hass, "select", "window_mode")
    await hass.services.async_call(
        "select",
        "select_option",
        {"entity_id": select.entity_id, "option": "off"},
        blocking=True,
    )
    await hass.async_block_till_done()
    assert entry.subentries["room0"].data["window_mode"] == "off"
    assert entry.runtime_data is coordinator
    assert [c.data["entity_id"] for c in covers["close_cover"]] == [ROOF]
    assert events["closed"][0].data["reason"] == "disabled"
    # In "off" mode the room's windows are not offered to the actions.
    with pytest.raises(Exception, match="no motorized window"):
        await hass.services.async_call(
            DOMAIN, "open_windows", {"rooms": ["Bedroom"]}, blocking=True
        )

    # Open long after its start, the night cooling's window gets no reminder.
    set_cover(hass, ROOF, 0)
    set_cover(hass, "cover.landing_roof", 25)
    await hass.async_block_till_done()
    await advance(hass, freezer, 40)
    assert coordinator.trackers["room1"].close_reason is not None
    assert coordinator.cooling.opened == ["cover.landing_roof"]
    assert not [c for c in calls if c.data["tag"] == "airing_close"]


@pytest.mark.usefixtures("humid")
async def test_notify_mode_position_and_long_open_reminder(
    hass: HomeAssistant, freezer: FrozenDateTimeFactory
) -> None:
    covers = cover_mocks(hass)
    # A small excess (1.1 g/m³), no opportunity.
    set_room(hass, 0, humidity=50)
    entry = make(
        [{**room_data("Bedroom", 0), "openings": [ROOF, "binary_sensor.room0_window"]}]
    )
    calls = await start(hass, entry)
    assert entry.runtime_data.rooms["room0"].window_mode == "notify"
    await hass.services.async_call(
        DOMAIN, "open_windows", {"position": 55}, blocking=True
    )
    assert covers["set_cover_position"][0].data["position"] == 55
    # Opened by hand without an opportunity: reminder after 30 min.
    set_room(hass, 0, humidity=50, window="on")
    await hass.async_block_till_done()
    await advance(hass, freezer, 29)
    assert not [c for c in calls if c.data["tag"] == "airing_close"]
    await advance(hass, freezer, 1.5)
    close = [c.data for c in calls if c.data["tag"] == "airing_close"]
    assert close[0]["message"] == "🪟 You can close: Bedroom (open for 30 min)."
    advice = room_entity(hass, "sensor", "advice")
    assert advice.attributes["close_reason"] == "too_long"


async def test_room_without_humidity(
    hass: HomeAssistant, freezer: FrozenDateTimeFactory
) -> None:
    freezer.move_to(DAY)
    set_outdoor(hass, temperature=18)
    set_room(hass, 0, temperature=27)
    set_room(hass, 1, temperature=27)
    set_home(hass, "resident_a")
    attic = {
        **room_data("Attic", 0),
        "humidity": [],
        "room_rain": ["binary_sensor.attic_rain"],
    }
    hass.states.async_set("binary_sensor.attic_rain", "off")
    entry = make([attic, room_data("Living room", 1)])
    calls = await start(hass, entry)
    for key in ("absolute_humidity", "humidity_excess", "dew_point", "heat_index"):
        assert room_entity(hass, "sensor", key) is None, key
        assert room_entity(hass, "sensor", key, "room1") is not None, key
    assert room_entity(hass, "sensor", "advice").state == "nothing"
    await advance(hass, freezer, 16)
    assert room_entity(hass, "sensor", "advice").state == "open_to_cool"
    assert "Attic: cool (27.0 °C vs 18.0 °C outside)" in calls[-1].data["message"]

    # The room's own rain: no opportunity there, the other room keeps it.
    hass.states.async_set("binary_sensor.attic_rain", "on")
    await hass.async_block_till_done()
    coordinator = entry.runtime_data
    assert not coordinator.trackers["room0"].active
    assert coordinator.trackers["room1"].active
    hass.states.async_set("binary_sensor.attic_rain", "off")
    await advance(hass, freezer, 16)

    # Useful by the temperature drop.
    set_room(hass, 0, temperature=27, window="on")
    await advance(hass, freezer, 10)
    set_room(hass, 0, temperature=26.2, window="off")
    await hass.async_block_till_done()
    entry_data = coordinator.journal.entries[-1]
    assert entry_data["absolute_humidity_before"] is None
    assert entry_data["temperature_drop"] == 0.8
    assert entry_data["useful"] is True
    summary = build_summary("en", [entry_data])
    assert "Attic at" in summary["text"] and "27.0 → 26.2 °C" in summary["text"]

    # Adding humidity back creates the values again; removing it removes them.
    hass.config_entries.async_update_subentry(
        entry,
        entry.subentries["room0"],
        data={**attic, "humidity": ["sensor.room0_humidity"]},
    )
    await hass.async_block_till_done()
    assert room_entity(hass, "sensor", "absolute_humidity") is not None
    hass.config_entries.async_update_subentry(
        entry, entry.subentries["room0"], data=attic
    )
    await hass.async_block_till_done()
    assert room_entity(hass, "sensor", "absolute_humidity") is None
    assert (
        er.async_get(hass).async_get_entity_id(
            "sensor", DOMAIN, "room0_absolute_humidity"
        )
        is None
    )


async def test_migration_from_0_2(
    hass: HomeAssistant, freezer: FrozenDateTimeFactory
) -> None:
    freezer.move_to(DAY)
    set_outdoor(hass)
    set_room(hass, 0)
    set_room(hass, 1)
    set_cover(hass, ROOF, 0)
    set_home(hass)
    # An entry of 0.2.1: version 1.1, rooms without the new fields.
    entry = MockConfigEntry(
        domain=DOMAIN,
        title="Airing",
        data={},
        options=dict(BASE_OPTIONS),
        version=1,
        minor_version=1,
        subentries_data=[
            {
                "data": {
                    **room_data("Bedroom", 0),
                    "openings": [ROOF],
                    "open_position": 40,
                },
                "subentry_type": SUBENTRY_ROOM,
                "title": "Bedroom",
                "unique_id": None,
                "subentry_id": "room0",
            },
            {
                "data": room_data("Living room", 1),
                "subentry_type": SUBENTRY_ROOM,
                "title": "Living room",
                "unique_id": None,
                "subentry_id": "room1",
            },
        ],
    )
    await start(hass, entry)
    assert entry.minor_version == 3
    assert entry.options["forgotten_heat"] is False
    bedroom = entry.subentries["room0"].data
    assert bedroom["window_mode"] == "notify"
    assert bedroom["notify_away"] is True
    assert bedroom["open_position"] == 40
    assert entry.subentries["room1"].data["notify_away"] is False
    rooms = entry.runtime_data.rooms
    assert rooms["room0"].notified_away and not rooms["room1"].notified_away
    assert not rooms["room0"].automatic
    # Unique ids unchanged.
    assert room_entity(hass, "sensor", "advice") is not None


async def test_repairs(hass: HomeAssistant, freezer: FrozenDateTimeFactory) -> None:
    freezer.move_to(DAY)
    set_outdoor(hass)
    set_room(hass, 0)
    set_home(hass)
    entry = make([auto_room(blockers=["input_boolean.away"])])
    await start(hass, entry)
    await advance(hass, freezer, 3)
    issues = ir.async_get(hass)
    assert issues.async_get_issue(DOMAIN, "missing_blocker_room0") is not None
    assert issues.async_get_issue(DOMAIN, "no_automatic_window_room0") is not None
    missing = issues.async_get_issue(DOMAIN, "missing_entities")
    assert missing is None or "input_boolean.away" not in str(
        missing.translation_placeholders
    )


# ------------------------------------------------------------ pure logic


def test_positions_and_blockers() -> None:
    assert opening_position(["dry"], 100, 40, 30) == 40
    assert opening_position(["cool"], 100, 40, 30) == 30
    assert opening_position(["dry", "cool"], 100, 40, 30) == 40
    assert opening_position(["cool"], 60, None, None) == 60
    assert opening_position([], 60, None, None) == 60
    assert is_blocking("alarm_control_panel.a", "armed_away", [])
    assert not is_blocking("alarm_control_panel.a", "disarmed", [])
    assert is_blocking("input_boolean.away", "on", [])
    assert not is_blocking("input_boolean.away", "off", [])
    assert is_blocking("sensor.x", "unavailable", [])
    assert is_blocking("sensor.x", None, [])
    assert is_blocking("input_select.mode", "Away", ["Away"])
    assert not is_blocking("input_select.mode", "Home", ["Away"])


def test_auto_window_follow() -> None:
    now = datetime(2026, 12, 14, 12, 0, tzinfo=UTC)
    window = AutoWindow(40, now)
    # Still closed right after the command: waiting.
    assert window.check(now + timedelta(seconds=30), False, 0)
    assert window.check(now + timedelta(minutes=1), True, 20)
    assert not window.reached
    assert window.check(now + timedelta(minutes=2), True, 42)
    assert window.reached
    assert window.check(now + timedelta(minutes=3), None, None)
    assert not window.check(now + timedelta(minutes=3), True, 50)
    assert not window.check(now + timedelta(minutes=3), False, 0)
    # Never got there: given up after 10 min.
    stuck = AutoWindow(40, now)
    assert not stuck.check(now + timedelta(minutes=11), False, 0)
