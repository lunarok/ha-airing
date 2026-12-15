"""Tests of 1.1: windows letting the heat in (forgotten windows)."""

from __future__ import annotations

from datetime import UTC, datetime, timedelta
from typing import Any

from freezegun.api import FrozenDateTimeFactory
from homeassistant.core import HomeAssistant
from homeassistant.helpers import entity_registry as er
from pytest_homeassistant_custom_component.common import MockConfigEntry

from custom_components.airing.config_flow import AiringConfigFlow
from custom_components.airing.const import (
    DOMAIN,
    EVENT_WINDOW_FORGOTTEN,
    SUBENTRY_ROOM,
    TAG_FORGOTTEN,
)
from custom_components.airing.forgotten import (
    ForgottenThresholds,
    ForgottenWindows,
    cold_coming_in,
    heat_coming_in,
)

from .conftest import BASE_OPTIONS, room_data, set_home, set_outdoor, set_room
from .test_automatic import ROOF, auto_room, listen
from .test_windows import advance, cover_mocks, house_entity, make, set_cover, start

DAY = "2026-12-14 18:00:00+00:00"  # 10:00 in the test time zone (US/Pacific)
T0 = datetime(2026, 12, 14, 12, 0, tzinfo=UTC)
TH = ForgottenThresholds()
HEAT = {"forgotten_heat": True}


def forgotten_calls(calls: list) -> list[dict[str, Any]]:
    return [c.data for c in calls if c.data["tag"] == TAG_FORGOTTEN]


def sent(calls: list) -> list[dict[str, Any]]:
    return [c for c in forgotten_calls(calls) if not c["clear"]]


def hot_day(hass: HomeAssistant, freezer: FrozenDateTimeFactory) -> None:
    freezer.move_to(DAY)
    set_outdoor(hass, temperature=31, humidity=40)
    set_room(hass, 0, temperature=25)
    set_home(hass, "resident_a")


# ------------------------------------------------------------------- logic


def test_conditions() -> None:
    assert heat_coming_in(31, 25, TH)
    assert heat_coming_in(26, 25, TH)  # 1 °C margin by default
    assert not heat_coming_in(25.5, 25, TH)
    assert not heat_coming_in(31, 23.5, TH), "below the summer comfort"
    assert not heat_coming_in(None, 25, TH)
    assert not heat_coming_in(31, None, TH)
    # Cold: unchanged by default (the fixed outdoor threshold alone).
    assert cold_coming_in(10, 9, TH)
    assert cold_coming_in(10, None, TH)
    assert not cold_coming_in(15, 20, TH)
    relative = ForgottenThresholds.from_options({"forgotten_cold_delta": 3})
    assert relative.cold_delta == 3
    assert cold_coming_in(10, 13, relative)
    assert not cold_coming_in(10, 12, relative), "barely warmer inside"
    assert cold_coming_in(10, None, relative), "unknown indoor: threshold alone"


def test_thresholds_from_options() -> None:
    th = ForgottenThresholds.from_options(
        {
            "forgotten_heat_after": 5,
            "forgotten_heat_delta": 2,
            "forgotten_heat_indoor_min": 26,
        }
    )
    assert th.heat_after == timedelta(minutes=5)
    assert th.heat_delta == 2
    assert th.heat_indoor_min == 26
    assert TH.heat_after == timedelta(minutes=15)
    assert TH.cold_delta == 0


def test_heat_logic() -> None:
    windows = ForgottenWindows()
    since = {"w": T0}

    def update(minute: float, outdoor: float, inside: float = 25, **kw: Any) -> None:
        kw.setdefault("heat", {"w"})
        windows.update(
            T0 + timedelta(minutes=minute),
            since,
            raining=False,
            outdoor_temperature=outdoor,
            th=TH,
            indoor={"w": inside},
            **kw,
        )

    update(14, 31)
    assert windows.forgotten == {}
    # Not when the heat case is off, nor for a window that may not be reported.
    update(16, 31, heat=set())
    assert windows.forgotten == {}
    update(16, 31)
    assert windows.forgotten == {"w": "heat"}
    assert windows.reasons == ["heat"]
    assert windows.windows("heat") == ["w"]
    windows.mark_notified(T0)
    # Still warmer outside (below the margin): still reported.
    update(20, 25.5)
    assert windows.forgotten == {"w": "heat"}
    # Cooler outside: the window is no longer reported, the notification goes
    # although the window is still open.
    update(21, 24.5)
    assert windows.forgotten == {}
    assert windows.to_clear({"w"})
    windows.mark_cleared()
    # The rain and the cold keep their notification while the window is open.
    windows.update(
        T0 + timedelta(minutes=22),
        since,
        raining=True,
        outdoor_temperature=31,
        th=TH,
    )
    assert windows.forgotten == {"w": "rain"}
    windows.mark_notified(T0)
    windows.update(
        T0 + timedelta(minutes=23), since, raining=False, outdoor_temperature=31, th=TH
    )
    assert not windows.to_clear({"w"})


def test_heat_only_for_motorized_windows() -> None:
    """The rain and the cold watch the manual windows only."""
    windows = ForgottenWindows()
    windows.update(
        T0 + timedelta(hours=1),
        {"cover.roof": T0},
        raining=True,
        outdoor_temperature=5,
        th=TH,
        indoor={"cover.roof": 20},
        heat={"cover.roof"},
        weather=set(),
    )
    assert windows.forgotten == {}


# ------------------------------------------------------------- integration


async def test_heat_in_room_window(
    hass: HomeAssistant, freezer: FrozenDateTimeFactory
) -> None:
    hot_day(hass, freezer)
    events = []
    hass.bus.async_listen(EVENT_WINDOW_FORGOTTEN, events.append)
    entry = make([room_data("Bedroom", 0)], **HEAT)
    calls = await start(hass, entry)
    set_room(hass, 0, temperature=25, window="on")
    await advance(hass, freezer, 14)
    assert forgotten_calls(calls) == []
    await advance(hass, freezer, 2)
    messages = sent(calls)
    assert len(messages) == 1
    assert messages[0]["message"] == (
        "🌡️ It is 31.0 °C outside and 25.0 °C inside (Bedroom): "
        "close binary_sensor.room0_window to keep the cool."
    )
    assert messages[0]["recipients"] == ["person.resident_a"]
    assert not messages[0].get("actions"), "manual window: no Close button"
    data = events[-1].data
    assert data["reasons"] == ["heat"]
    assert data["heat"] == ["binary_sensor.room0_window"]
    assert data["outdoor"] == 31
    assert data["indoor"] == {"binary_sensor.room0_window": 25}
    sensor = house_entity(hass, entry, "forgotten_windows", "binary_sensor")
    assert sensor.state == "on"
    assert sensor.attributes["reasons"] == ["heat"]
    assert sensor.attributes["window_reasons"] == {"binary_sensor.room0_window": "heat"}

    # Reminder every hour, like the other forgotten windows.
    await advance(hass, freezer, 61)
    assert len(sent(calls)) == 2

    # Cooler outside again: the notification goes, the window may stay open.
    set_outdoor(hass, temperature=24, humidity=40)
    await hass.async_block_till_done()
    assert forgotten_calls(calls)[-1]["clear"] is True
    assert hass.states.get(sensor.entity_id).state == "off"


async def test_heat_message_in_french(
    hass: HomeAssistant, freezer: FrozenDateTimeFactory
) -> None:
    hass.config.language = "fr"
    hot_day(hass, freezer)
    entry = make([room_data("Chambre", 0)], **HEAT)
    calls = await start(hass, entry)
    hass.states.async_set(
        "binary_sensor.room0_window", "on", {"friendly_name": "Fenêtre"}
    )
    await advance(hass, freezer, 16)
    assert sent(calls)[-1]["message"] == (
        "🌡️ Il fait 31,0 °C dehors et 25,0 °C dedans (Chambre) : "
        "ferme Fenêtre pour garder la fraîcheur."
    )


async def test_closed_window_removes_notification(
    hass: HomeAssistant, freezer: FrozenDateTimeFactory
) -> None:
    hot_day(hass, freezer)
    calls = await start(hass, make([room_data("Bedroom", 0)], **HEAT))
    set_room(hass, 0, temperature=25, window="on")
    await advance(hass, freezer, 16)
    assert len(sent(calls)) == 1
    set_room(hass, 0, temperature=25, window="off")
    await hass.async_block_till_done()
    assert forgotten_calls(calls)[-1]["clear"] is True


async def test_not_below_summer_comfort(
    hass: HomeAssistant, freezer: FrozenDateTimeFactory
) -> None:
    hot_day(hass, freezer)
    set_room(hass, 0, temperature=23)
    calls = await start(hass, make([room_data("Bedroom", 0)], **HEAT))
    set_room(hass, 0, temperature=23, window="on")
    await advance(hass, freezer, 30)
    assert forgotten_calls(calls) == []


async def test_off_by_switch_and_after_update(
    hass: HomeAssistant, freezer: FrozenDateTimeFactory
) -> None:
    """An entry of 1.0 keeps its behavior: the heat case starts off."""
    hot_day(hass, freezer)
    entry = make([room_data("Bedroom", 0)])  # minor version 1: migrated
    calls = await start(hass, entry)
    assert entry.minor_version == 3
    assert entry.options["forgotten_heat"] is False
    switch = house_entity(hass, entry, "forgotten_heat", "switch")
    assert switch.state == "off"
    set_room(hass, 0, temperature=25, window="on")
    await advance(hass, freezer, 30)
    assert forgotten_calls(calls) == []

    # Turned on from its switch: saved in the options, without a reload.
    coordinator = entry.runtime_data
    await hass.services.async_call(
        "switch", "turn_on", {"entity_id": switch.entity_id}, blocking=True
    )
    await hass.async_block_till_done()
    assert entry.runtime_data is coordinator
    assert entry.options["forgotten_heat"] is True
    assert hass.states.get(switch.entity_id).state == "on"
    assert len(sent(calls)) == 1
    await hass.services.async_call(
        "switch", "turn_off", {"entity_id": switch.entity_id}, blocking=True
    )
    await hass.async_block_till_done()
    assert entry.options["forgotten_heat"] is False
    assert forgotten_calls(calls)[-1]["clear"] is True


async def test_on_for_a_new_installation(
    hass: HomeAssistant, freezer: FrozenDateTimeFactory
) -> None:
    hot_day(hass, freezer)
    assert AiringConfigFlow.MINOR_VERSION == 3
    entry = MockConfigEntry(
        domain=DOMAIN,
        title="Airing",
        data={},
        options=dict(BASE_OPTIONS),
        version=1,
        minor_version=3,
        subentries_data=[
            {
                "data": room_data("Bedroom", 0),
                "subentry_type": SUBENTRY_ROOM,
                "title": "Bedroom",
                "unique_id": None,
                "subentry_id": "room0",
            }
        ],
    )
    await start(hass, entry)
    assert "forgotten_heat" not in entry.options
    assert house_entity(hass, entry, "forgotten_heat", "switch").state == "on"


async def test_not_when_opened_to_cool(
    hass: HomeAssistant, freezer: FrozenDateTimeFactory
) -> None:
    """Opened for an opportunity to cool: the advice to close handles it."""
    freezer.move_to(DAY)
    set_outdoor(hass, temperature=20, humidity=40)
    set_room(hass, 0, temperature=26)
    set_home(hass, "resident_a")
    calls = await start(hass, make([room_data("Bedroom", 0)], **HEAT))
    await advance(hass, freezer, 16)
    assert entry_tracker(hass).active
    set_room(hass, 0, temperature=26, window="on")
    await hass.async_block_till_done()
    assert entry_tracker(hass).opening["reasons"] == ["cool"]
    set_outdoor(hass, temperature=31, humidity=40)
    await advance(hass, freezer, 30)
    assert forgotten_calls(calls) == []
    assert entry_tracker(hass).close_reason == "outdoor_warmer"


def entry_tracker(hass: HomeAssistant):
    entry = hass.config_entries.async_entries(DOMAIN)[0]
    return entry.runtime_data.trackers["room0"]


async def test_not_during_night_cooling(
    hass: HomeAssistant, freezer: FrozenDateTimeFactory
) -> None:
    hot_day(hass, freezer)
    entry = make([room_data("Bedroom", 0)], **HEAT)
    calls = await start(hass, entry)
    entry.runtime_data.cooling.active = True
    set_room(hass, 0, temperature=25, window="on")
    await advance(hass, freezer, 30)
    assert forgotten_calls(calls) == []


async def test_other_windows_use_the_house_temperature(
    hass: HomeAssistant, freezer: FrozenDateTimeFactory
) -> None:
    hot_day(hass, freezer)
    set_room(hass, 1, temperature=27)
    hass.states.async_set(
        "binary_sensor.kitchen_window", "on", {"friendly_name": "Kitchen window"}
    )
    entry = make(
        [room_data("Bedroom", 0), room_data("Living room", 1)],
        extra_windows=["binary_sensor.kitchen_window"],
        **HEAT,
    )
    calls = await start(hass, entry)
    await advance(hass, freezer, 16)
    # Mean of the rooms: 26 °C.
    assert sent(calls)[-1]["message"] == (
        "🌡️ It is 31.0 °C outside and 26.0 °C inside (house): "
        "close Kitchen window to keep the cool."
    )


async def test_other_windows_with_a_reference_sensor(
    hass: HomeAssistant, freezer: FrozenDateTimeFactory
) -> None:
    hot_day(hass, freezer)
    hass.states.async_set("sensor.hall", "23", {"unit_of_measurement": "°C"})
    hass.states.async_set(
        "binary_sensor.kitchen_window", "on", {"friendly_name": "Kitchen window"}
    )
    entry = make(
        [room_data("Bedroom", 0)],
        extra_windows=["binary_sensor.kitchen_window"],
        forgotten_indoor_temperature=["sensor.hall"],
        **HEAT,
    )
    calls = await start(hass, entry)
    await advance(hass, freezer, 30)
    # 23 °C in the hall: below the summer comfort, nothing to report.
    assert forgotten_calls(calls) == []
    hass.states.async_set("sensor.hall", "25.5", {"unit_of_measurement": "°C"})
    await advance(hass, freezer, 1)
    assert "25.5 °C inside (house)" in sent(calls)[-1]["message"]


async def test_cold_relative_to_the_room(
    hass: HomeAssistant, freezer: FrozenDateTimeFactory
) -> None:
    freezer.move_to(DAY)
    set_outdoor(hass, temperature=12)
    set_room(hass, 0, temperature=13)
    set_home(hass, "resident_a")
    calls = await start(hass, make([room_data("Bedroom", 0)], forgotten_cold_delta=3))
    set_room(hass, 0, temperature=13, window="on")
    await advance(hass, freezer, 31)
    # Only 1 °C warmer inside: not reported for the cold.
    assert forgotten_calls(calls) == []
    set_room(hass, 0, temperature=16, window="on")
    await advance(hass, freezer, 1)
    assert sent(calls)[-1]["message"].startswith("🥶 Open in the cold")


async def test_motorized_window_opened_by_hand(
    hass: HomeAssistant, freezer: FrozenDateTimeFactory
) -> None:
    covers = cover_mocks(hass)
    hot_day(hass, freezer)
    set_cover(hass, ROOF, 0)
    room = {**room_data("Bedroom", 0), "openings": [ROOF]}
    calls = await start(hass, make([room], **HEAT))
    set_cover(hass, ROOF, 100)
    await advance(hass, freezer, 16)
    message = sent(calls)[-1]
    assert "close Bedroom Roof to keep the cool" in message["message"]
    assert message["actions"] == [{"action": "AIRING_HEAT_CLOSE", "title": "Close"}]
    hass.bus.async_fire(
        "mobile_app_notification_action", {"action": "AIRING_HEAT_CLOSE"}
    )
    await hass.async_block_till_done()
    assert [c.data["entity_id"] for c in covers["close_cover"]] == [ROOF]


async def test_motorized_window_in_mode_off_left_alone(
    hass: HomeAssistant, freezer: FrozenDateTimeFactory
) -> None:
    cover_mocks(hass)
    hot_day(hass, freezer)
    set_cover(hass, ROOF, 100)
    room = {**room_data("Bedroom", 0), "openings": [ROOF], "window_mode": "off"}
    calls = await start(hass, make([room], **HEAT))
    await advance(hass, freezer, 30)
    assert forgotten_calls(calls) == []


async def test_automatic_opening_closed_for_the_heat(
    hass: HomeAssistant, freezer: FrozenDateTimeFactory
) -> None:
    """Opened to renew the air, closed with the cause heat_in."""
    covers = cover_mocks(hass)
    events = listen(hass)
    freezer.move_to(DAY)
    set_outdoor(hass, temperature=20, humidity=40)
    set_room(hass, 0, temperature=24.5, humidity=40)
    set_cover(hass, ROOF, 0)
    set_home(hass, "resident_a")
    hass.states.async_set("sensor.bedroom_co2", "1400")
    entry = make(
        [auto_room(co2=["sensor.bedroom_co2"], auto_reasons=["dry", "cool", "co2"])],
        forgotten_heat_after=5,
        **HEAT,
    )
    calls = await start(hass, entry)
    await advance(hass, freezer, 16)
    assert events["opened"][0].data["reasons"] == ["co2"]
    set_cover(hass, ROOF, 100)
    set_outdoor(hass, temperature=31, humidity=40)
    await advance(hass, freezer, 4)
    assert covers["close_cover"] == []
    # Opened by Airing: never reported as forgotten, Airing closes it.
    assert forgotten_calls(calls) == []
    await advance(hass, freezer, 2)
    assert [c.data["entity_id"] for c in covers["close_cover"]] == [ROOF]
    assert events["closed"][0].data["reason"] == "heat_in"
    assert calls[-1].data["message"] == (
        "🪟 Bedroom: Bedroom Roof closed (warmer outside: 31.0 °C vs 24.5 °C)."
    )
    automatic = er.async_get(hass).async_get_entity_id(
        "binary_sensor", DOMAIN, "room0_automatic_opening"
    )
    assert hass.states.get(automatic).attributes["last_close_reason"] == "heat_in"
    assert forgotten_calls(calls) == []

    # After the rest, it does not open again while it is hotter outside.
    set_cover(hass, ROOF, 0)
    await advance(hass, freezer, 40)
    assert len(events["opened"]) == 1


async def test_automatic_opening_unchanged_when_off(
    hass: HomeAssistant, freezer: FrozenDateTimeFactory
) -> None:
    covers = cover_mocks(hass)
    events = listen(hass)
    freezer.move_to(DAY)
    set_outdoor(hass, temperature=20, humidity=40)
    set_room(hass, 0, temperature=24.5, humidity=40)
    set_cover(hass, ROOF, 0)
    set_home(hass, "resident_a")
    hass.states.async_set("sensor.bedroom_co2", "1400")
    entry = make(
        [auto_room(co2=["sensor.bedroom_co2"], auto_reasons=["dry", "cool", "co2"])],
        forgotten_heat_after=5,
    )
    await start(hass, entry)
    await advance(hass, freezer, 16)
    set_cover(hass, ROOF, 100)
    set_outdoor(hass, temperature=31, humidity=40)
    await advance(hass, freezer, 6)
    assert covers["close_cover"] == []
    assert len(events["opened"]) == 1
