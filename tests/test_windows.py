"""Tests of 0.2: people per room, motorized windows, forgotten windows, night cooling."""

from __future__ import annotations

from datetime import datetime, timedelta
from typing import Any
from unittest.mock import patch

from freezegun.api import FrozenDateTimeFactory
from homeassistant.core import HomeAssistant, ServiceCall
from homeassistant.exceptions import HomeAssistantError, ServiceValidationError
from homeassistant.helpers import entity_registry as er
import pytest
from pytest_homeassistant_custom_component.common import (
    MockConfigEntry,
    async_fire_time_changed,
    async_mock_service,
)

from custom_components.airing.const import (
    DOMAIN,
    EVENT_NIGHT_COOLING_CLOSED,
    EVENT_NIGHT_COOLING_OPENED,
    EVENT_SAFETY_CLOSED,
    EVENT_WINDOW_FORGOTTEN,
    EVENT_WINDOWS_OPENED,
    SUBENTRY_ROOM,
    TAG_CLOSE,
    TAG_COOLING,
    TAG_FORGOTTEN,
    TAG_PROPOSAL,
)
from custom_components.airing.cooling import (
    CoolingInputs,
    CoolingThresholds,
    NightCooling,
)
from custom_components.airing.forgotten import ForgottenThresholds, ForgottenWindows

from .conftest import BASE_OPTIONS, room_data, set_home, set_outdoor, set_room

DAY = "2026-12-14 18:00:00+00:00"  # 10:00 in the test time zone (US/Pacific)
EVENING = "2026-12-15 05:00:00+00:00"  # 21:00: neither day nor night
SET_POSITION = 4


async def advance(
    hass: HomeAssistant, freezer: FrozenDateTimeFactory, minutes: float
) -> None:
    freezer.tick(timedelta(minutes=minutes))
    async_fire_time_changed(hass)
    await hass.async_block_till_done()


def make(rooms: list[dict[str, Any]], **options: Any) -> MockConfigEntry:
    return MockConfigEntry(
        domain=DOMAIN,
        title="Airing",
        data={},
        options={**BASE_OPTIONS, **options},
        subentries_data=[
            {
                "data": data,
                "subentry_type": SUBENTRY_ROOM,
                "title": data["name"],
                "unique_id": None,
                "subentry_id": f"room{i}",
            }
            for i, data in enumerate(rooms)
        ],
    )


async def start(hass: HomeAssistant, entry: MockConfigEntry) -> list[ServiceCall]:
    calls = async_mock_service(hass, "script", "notify_test")
    entry.add_to_hass(hass)
    assert await hass.config_entries.async_setup(entry.entry_id)
    await hass.async_block_till_done()
    return calls


def cover_mocks(hass: HomeAssistant) -> dict[str, list[ServiceCall]]:
    return {
        service: async_mock_service(hass, "cover", service)
        for service in ("open_cover", "close_cover", "set_cover_position")
    }


def set_cover(hass: HomeAssistant, entity_id: str, position: int) -> None:
    hass.states.async_set(
        entity_id,
        "open" if position else "closed",
        {
            "current_position": position,
            "supported_features": SET_POSITION | 3,
            "friendly_name": entity_id.split(".")[1].replace("_", " ").title(),
        },
    )


def house_entity(hass: HomeAssistant, entry: MockConfigEntry, key: str, domain: str):
    entity_id = er.async_get(hass).async_get_entity_id(
        domain, DOMAIN, f"{entry.entry_id}_{key}"
    )
    assert entity_id, key
    return hass.states.get(entity_id)


def three_rooms() -> list[dict[str, Any]]:
    bedroom = {**room_data("Bedroom", 0), "persons": ["person.resident_b"]}
    living = room_data("Living room", 1)
    office = {
        **room_data("Office", 2),
        "openings": ["cover.office_roof"],
        "persons": ["person.resident_a"],
    }
    return [bedroom, living, office]


@pytest.fixture
def humid_day(hass: HomeAssistant, freezer: FrozenDateTimeFactory) -> None:
    freezer.move_to(DAY)
    set_outdoor(hass)
    for index in range(3):
        set_room(hass, index, humidity=70)
    set_cover(hass, "cover.office_roof", 0)
    set_home(hass, "resident_b")


@pytest.mark.usefixtures("humid_day")
async def test_people_per_room_and_open_button(
    hass: HomeAssistant, freezer: FrozenDateTimeFactory
) -> None:
    covers = cover_mocks(hass)
    opened = []
    hass.bus.async_listen(EVENT_WINDOWS_OPENED, opened.append)
    entry = make(three_rooms())
    calls = await start(hass, entry)
    await advance(hass, freezer, 16)

    by_person = {tuple(c.data["recipients"]): c.data for c in calls}
    # Resident B is at home: the bedroom (theirs) and the living room (everyone).
    home = by_person[("person.resident_b",)]
    assert "Bedroom" in home["message"]
    assert "Living room" in home["message"]
    assert "Office" not in home["message"]
    assert [a["action"] for a in home["actions"]] == [
        "AIRING_OK_room0",
        "AIRING_OK_room1",
    ]
    # Resident A is away, but can open the office's motorized window.
    away = by_person[("person.resident_a",)]
    assert "Office" in away["message"]
    assert "Bedroom" not in away["message"]
    assert away["actions"] == [
        {"action": "AIRING_OK_room2", "title": "Ok Office"},
        {"action": "AIRING_OPEN_room2", "title": "Open Office"},
    ]

    coordinator = entry.runtime_data
    # Ok and Open buttons share the 3 places of a notification.
    assert coordinator.proposal_actions(["room0", "room1", "room2"]) == [
        {"action": "AIRING_OK_ALL", "title": "Ok"},
        {"action": "AIRING_OPEN_room2", "title": "Open Office"},
    ]
    assert len(coordinator.proposal_actions(["room0", "room2"])) == 3

    # Open from the notification: the window opens, Resident A's
    # notification is removed, Resident B's stays.
    count = len(calls)
    hass.bus.async_fire(
        "mobile_app_notification_action", {"action": "AIRING_OPEN_room2"}
    )
    await hass.async_block_till_done()
    assert covers["open_cover"][0].data["entity_id"] == "cover.office_roof"
    assert opened[0].data["room"] == "Office"
    new = calls[count:]
    assert [c.data["recipients"] for c in new] == [["person.resident_a"]]
    assert new[0].data["clear"] is True

    # The window is open, the air dried: "you can close" with a Close button
    set_cover(hass, "cover.office_roof", 100)
    await hass.async_block_till_done()
    await advance(hass, freezer, 6)
    hass.states.async_set("sensor.room2_humidity", "35")
    await hass.async_block_till_done()
    close = [c.data for c in calls if c.data["tag"] == TAG_CLOSE]
    assert close[-1]["recipients"] == ["person.resident_a"]
    assert close[-1]["actions"] == [
        {"action": "AIRING_CLOSE_room2", "title": "Close Office"}
    ]
    hass.bus.async_fire(
        "mobile_app_notification_action", {"action": "AIRING_CLOSE_room2"}
    )
    await hass.async_block_till_done()
    assert covers["close_cover"][-1].data["entity_id"] == "cover.office_roof"
    hass.bus.async_fire(
        "mobile_app_notification_action", {"action": "AIRING_CLOSE_ALL"}
    )
    await hass.async_block_till_done()
    assert len(covers["close_cover"]) == 2

    # Ok for everything left.
    hass.bus.async_fire("mobile_app_notification_action", {"action": "AIRING_OK_ALL"})
    await hass.async_block_till_done()
    proposal = [c.data for c in calls if c.data["tag"] == TAG_PROPOSAL]
    assert proposal[-1]["clear"] is True


@pytest.mark.usefixtures("humid_day")
async def test_open_all_and_rain(
    hass: HomeAssistant, freezer: FrozenDateTimeFactory
) -> None:
    covers = cover_mocks(hass)
    rooms = three_rooms()
    rooms[2]["open_position"] = 30
    entry = make(rooms)
    await start(hass, entry)
    await advance(hass, freezer, 16)
    hass.bus.async_fire("mobile_app_notification_action", {"action": "AIRING_OPEN_ALL"})
    await hass.async_block_till_done()
    assert covers["set_cover_position"][0].data == {
        "entity_id": "cover.office_roof",
        "position": 30,
    }

    # Actions
    await hass.services.async_call(
        DOMAIN, "close_windows", {"rooms": ["office"]}, blocking=True
    )
    assert len(covers["close_cover"]) == 1
    await hass.services.async_call(DOMAIN, "open_windows", {}, blocking=True)
    assert len(covers["set_cover_position"]) == 2
    with pytest.raises(ServiceValidationError):
        await hass.services.async_call(
            DOMAIN, "open_windows", {"rooms": ["Bedroom"]}, blocking=True
        )

    # Never opened in the rain
    hass.states.async_set("binary_sensor.rain", "on")
    await hass.async_block_till_done()
    with pytest.raises(HomeAssistantError, match="rain"):
        await hass.services.async_call(DOMAIN, "open_windows", {}, blocking=True)
    await entry.runtime_data.async_handle_action("AIRING_OPEN_room2")
    assert len(covers["set_cover_position"]) == 2


@pytest.mark.usefixtures("humid_day")
async def test_persistent_single_notification(
    hass: HomeAssistant, freezer: FrozenDateTimeFactory
) -> None:
    entry = make(three_rooms(), notify_mode="persistent")
    entry.add_to_hass(hass)
    with patch(
        "custom_components.airing.notifier.persistent_notification.async_create"
    ) as create:
        assert await hass.config_entries.async_setup(entry.entry_id)
        await hass.async_block_till_done()
        await advance(hass, freezer, 16)
    create.assert_called_once()
    message = create.call_args.args[1]
    assert "Bedroom" in message and "Office" in message


async def test_forgotten_windows(
    hass: HomeAssistant, freezer: FrozenDateTimeFactory
) -> None:
    freezer.move_to(DAY)
    set_outdoor(hass, temperature=10)
    set_room(hass, 0)
    set_home(hass)
    events = []
    hass.bus.async_listen(EVENT_WINDOW_FORGOTTEN, events.append)
    hass.states.async_set(
        "binary_sensor.kitchen_window", "on", {"friendly_name": "Kitchen window"}
    )
    entry = make(
        [room_data("Bedroom", 0)], extra_windows=["binary_sensor.kitchen_window"]
    )
    calls = await start(hass, entry)
    forgotten = [c for c in calls if c.data["tag"] == TAG_FORGOTTEN]
    assert forgotten == []

    # It starts raining: the open window is reported at once, to everyone
    # since nobody is at home.
    freezer.tick(timedelta(minutes=1))
    set_outdoor(hass, temperature=10, rain=True)
    await hass.async_block_till_done()
    forgotten = [c.data for c in calls if c.data["tag"] == TAG_FORGOTTEN]
    assert len(forgotten) == 1
    assert forgotten[0]["message"] == "🌧️ Open in the rain: Kitchen window."
    assert forgotten[0]["recipients"] == ["person.resident_a", "person.resident_b"]
    assert events[0].data["rain"] == ["binary_sensor.kitchen_window"]
    sensor = house_entity(hass, entry, "forgotten_windows", "binary_sensor")
    assert sensor.state == "on"
    assert sensor.attributes["reasons"] == ["rain"]

    # A window opened in the rain is reported after 2 minutes.
    set_home(hass, "resident_a")
    set_room(hass, 0, window="on")
    await advance(hass, freezer, 1)
    assert len([c for c in calls if c.data["tag"] == TAG_FORGOTTEN]) == 1
    await advance(hass, freezer, 1.5)
    forgotten = [c.data for c in calls if c.data["tag"] == TAG_FORGOTTEN]
    assert len(forgotten) == 2
    assert forgotten[-1]["recipients"] == ["person.resident_a"]
    assert events[-1].data["new"] == ["binary_sensor.room0_window"]

    # The rain stops: the notification stays while the windows are open.
    set_outdoor(hass, temperature=10)
    set_room(hass, 0)
    await hass.async_block_till_done()
    assert not [c for c in calls if c.data["tag"] == TAG_FORGOTTEN and c.data["clear"]]
    hass.states.async_set("binary_sensor.kitchen_window", "off")
    await hass.async_block_till_done()
    assert calls[-1].data["tag"] == TAG_FORGOTTEN
    assert calls[-1].data["clear"] is True
    assert (
        house_entity(hass, entry, "forgotten_windows", "binary_sensor").state == "off"
    )

    # Cold: open 30 min with less than 15 °C outside, then every hour.
    hass.states.async_set(
        "binary_sensor.kitchen_window", "on", {"friendly_name": "Kitchen window"}
    )
    await advance(hass, freezer, 29)
    count = len([c for c in calls if c.data["tag"] == TAG_FORGOTTEN])
    await advance(hass, freezer, 2)
    forgotten = [c.data for c in calls if c.data["tag"] == TAG_FORGOTTEN]
    assert len(forgotten) == count + 1
    assert forgotten[-1]["message"] == (
        "🥶 Open in the cold (10.0 °C outside): Kitchen window."
    )
    await advance(hass, freezer, 30)
    assert len([c for c in calls if c.data["tag"] == TAG_FORGOTTEN]) == count + 1
    await advance(hass, freezer, 31)
    assert len([c for c in calls if c.data["tag"] == TAG_FORGOTTEN]) == count + 2


def cooling_options(**extra: Any) -> dict[str, Any]:
    return {
        "cooling_covers": ["cover.roof_1", "cover.roof_2"],
        "cooling_temperature": ["sensor.upstairs"],
        "wind_gust": ["sensor.gust"],
        **extra,
    }


async def test_night_cooling(
    hass: HomeAssistant, freezer: FrozenDateTimeFactory
) -> None:
    freezer.move_to(EVENING)
    covers = cover_mocks(hass)
    set_outdoor(hass, temperature=18)
    set_room(hass, 0)
    set_home(hass, "resident_a")
    hass.states.async_set("sensor.upstairs", "25", {"unit_of_measurement": "°C"})
    hass.states.async_set("sensor.gust", "3", {"unit_of_measurement": "m/s"})
    set_cover(hass, "cover.roof_1", 0)
    set_cover(hass, "cover.roof_2", 50)  # opened by hand
    events = {"opened": [], "closed": [], "safety": []}
    hass.bus.async_listen(EVENT_NIGHT_COOLING_OPENED, events["opened"].append)
    hass.bus.async_listen(EVENT_NIGHT_COOLING_CLOSED, events["closed"].append)
    hass.bus.async_listen(EVENT_SAFETY_CLOSED, events["safety"].append)
    entry = make([room_data("Bedroom", 0)], **cooling_options())
    calls = await start(hass, entry)
    switch = house_entity(hass, entry, "night_cooling", "switch")
    assert switch.state == "off"
    assert float(house_entity(hass, entry, "cooling_temperature", "sensor").state) == 25
    await hass.services.async_call(
        "switch", "turn_on", {"entity_id": switch.entity_id}, blocking=True
    )
    # Nothing moves during the first 2 minutes after start.
    assert covers["set_cover_position"] == []
    await advance(hass, freezer, 3)
    assert [c.data for c in covers["set_cover_position"]] == [
        {"entity_id": "cover.roof_1", "position": 25}
    ]
    assert events["opened"][0].data["windows"] == ["cover.roof_1"]
    assert (
        house_entity(hass, entry, "night_cooling_active", "binary_sensor").state == "on"
    )
    cooling = [c.data for c in calls if c.data["tag"] == TAG_COOLING]
    assert cooling[0]["message"].startswith(
        "🌙 Night cooling: 1 window(s) opened to 25 %"
    )
    assert entry.runtime_data.journal.cooling == {
        "active": True,
        "opened": ["cover.roof_1"],
    }

    # Outdoor no longer cooler: closes only what it opened.
    set_cover(hass, "cover.roof_1", 25)
    hass.states.async_set("sensor.outdoor_temperature", "24.8")
    await hass.async_block_till_done()
    assert [c.data["entity_id"] for c in covers["close_cover"]] == ["cover.roof_1"]
    assert events["closed"][0].data["reason"] == "warm_outside"
    cooling = [c.data for c in calls if c.data["tag"] == TAG_COOLING]
    assert "Remember to close the manual windows" in cooling[-1]["message"]
    assert (
        house_entity(hass, entry, "night_cooling_active", "binary_sensor").state
        == "off"
    )

    # Rain: every open motorized window is closed, even one opened by hand,
    # and a window that does not close is not commanded again at once.
    set_cover(hass, "cover.roof_1", 0)
    set_outdoor(hass, temperature=18, rain=True)
    await hass.async_block_till_done()
    assert [c.data["entity_id"] for c in covers["close_cover"]] == [
        "cover.roof_1",
        "cover.roof_2",
    ]
    assert events["safety"][0].data == {"windows": ["cover.roof_2"], "reason": "rain"}
    await advance(hass, freezer, 1)
    assert len(covers["close_cover"]) == 2
    await advance(hass, freezer, 10)
    assert len(covers["close_cover"]) == 3


async def test_night_cooling_wind_day_and_restore(
    hass: HomeAssistant, freezer: FrozenDateTimeFactory
) -> None:
    freezer.move_to(EVENING)
    covers = cover_mocks(hass)
    set_outdoor(hass, temperature=18)
    set_room(hass, 0)
    set_home(hass, "resident_a")
    hass.states.async_set("sensor.upstairs", "25")
    hass.states.async_set("sensor.gust", "35", {"unit_of_measurement": "km/h"})
    set_cover(hass, "cover.roof_1", 25)
    set_cover(hass, "cover.roof_2", 0)
    # The cooling opened roof 1 before a restart.
    with patch(
        "custom_components.airing.journal.Store.async_load",
        return_value={"cooling": {"active": True, "opened": ["cover.roof_1"]}},
    ):
        entry = make([room_data("Bedroom", 0)], **cooling_options())
        await start(hass, entry)
    coordinator = entry.runtime_data
    assert coordinator.cooling.active
    await advance(hass, freezer, 3)
    # Switched off (restored state): what it opened is closed.
    assert [c.data["entity_id"] for c in covers["close_cover"]] == ["cover.roof_1"]
    await coordinator.async_set_cooling_enabled(True)
    # Gusts of 35 km/h: no opening above 30.
    assert covers["set_cover_position"] == []
    hass.states.async_set("sensor.gust", "45", {"unit_of_measurement": "km/h"})
    set_cover(hass, "cover.roof_2", 10)
    await hass.async_block_till_done()
    assert coordinator.safety == "wind"
    assert covers["close_cover"][-1].data["entity_id"] == "cover.roof_2"
    # Daytime: nothing opens.
    hass.states.async_set("sensor.gust", "5", {"unit_of_measurement": "km/h"})
    freezer.move_to("2026-12-15 18:00:00+00:00")
    await advance(hass, freezer, 1)
    assert coordinator.day
    assert covers["set_cover_position"] == []


async def test_day_from_entity(
    hass: HomeAssistant, freezer: FrozenDateTimeFactory
) -> None:
    freezer.move_to(DAY)
    set_outdoor(hass)
    set_room(hass, 0)
    hass.states.async_set("input_select.time_of_day", "Evening")
    entry = make(
        [room_data("Bedroom", 0)],
        night_mode="entity",
        night_entity="input_select.time_of_day",
        night_values=["Night"],
        day_values=["Day"],
    )
    await start(hass, entry)
    coordinator = entry.runtime_data
    assert not coordinator.day
    hass.states.async_set("input_select.time_of_day", "Day")
    await hass.async_block_till_done()
    assert coordinator.day
    coordinator.options = {**coordinator.options, "day_values": []}
    hass.states.async_set("input_select.time_of_day", "Night")
    await hass.async_block_till_done()
    assert not coordinator.day


# ------------------------------------------------------------ pure logic


def test_cooling_decisions() -> None:
    th = CoolingThresholds()
    cooling = NightCooling()

    def inputs(**kwargs: Any) -> CoolingInputs:
        values = {
            "enabled": True,
            "day": False,
            "floor": 25.0,
            "outdoor": 18.0,
            "raining": False,
            "gust": None,
            "has_gust_sensor": False,
        }
        values.update(kwargs)
        return CoolingInputs(**values)

    assert cooling.decide(inputs(), th).action == "open"
    assert cooling.decide(inputs(floor=22.5), th) is None
    assert cooling.decide(inputs(outdoor=23.5), th) is None
    assert cooling.decide(inputs(has_gust_sensor=True), th) is None
    assert cooling.decide(inputs(floor=None), th) is None
    cooling.active = True
    assert cooling.decide(inputs(), th) is None
    assert cooling.decide(inputs(floor=None), th) is None
    for kwargs, reason in (
        ({"raining": True}, "rain"),
        ({"gust": 41.0}, "wind"),
        ({"enabled": False}, "disabled"),
        ({"day": True}, "day"),
        ({"floor": 20.5, "outdoor": 15.0}, "cool_enough"),
        ({"outdoor": 24.6}, "warm_outside"),
    ):
        assert cooling.decide(inputs(**kwargs), th).reason == reason


def test_forgotten_logic() -> None:
    th = ForgottenThresholds()
    now = datetime(2026, 12, 14, 12, 0)
    windows = ForgottenWindows()
    windows.update(now, {}, raining=False, outdoor_temperature=None, th=th)
    assert not windows.to_notify(now, th)
    assert not windows.to_clear(set())
    windows.update(
        now,
        {"w": now - timedelta(minutes=1)},
        raining=True,
        outdoor_temperature=20,
        th=th,
    )
    assert windows.forgotten == {"w": "rain"}
    windows.mark_notified(now)
    assert not windows.to_notify(now, th)
    assert windows.to_notify(now + timedelta(hours=1), th)
    windows.update(now, {}, raining=False, outdoor_temperature=20, th=th)
    assert windows.to_clear(set())
    windows.mark_cleared()
    assert windows.reasons == []
