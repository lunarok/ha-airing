"""Tests of the config flow, options flow and room subentries."""

from __future__ import annotations

from homeassistant import config_entries
from homeassistant.core import HomeAssistant
from homeassistant.data_entry_flow import FlowResultType
from pytest_homeassistant_custom_component.common import async_mock_service
import voluptuous as vol

from custom_components.airing.const import DOMAIN, SUBENTRY_ROOM

from .conftest import make_entry, room_data

SENSORS = {
    "outdoor_temperature": ["sensor.outdoor_temperature"],
    "outdoor_humidity": ["sensor.outdoor_humidity"],
    "rain": [],
    "persons": ["person.resident_a"],
    "presence_zone": "zone.home",
}


async def test_full_flow_time_night(hass: HomeAssistant) -> None:
    result = await hass.config_entries.flow.async_init(
        DOMAIN, context={"source": config_entries.SOURCE_USER}
    )
    assert result["type"] is FlowResultType.FORM
    result = await hass.config_entries.flow.async_configure(
        result["flow_id"],
        {**SENSORS, "outdoor_temperature": [], "outdoor_humidity": []},
    )
    assert result["errors"] == {
        "outdoor_temperature": "temperature_required",
        "outdoor_humidity": "humidity_required",
    }
    result = await hass.config_entries.flow.async_configure(result["flow_id"], SENSORS)
    assert result["step_id"] == "night"
    result = await hass.config_entries.flow.async_configure(
        result["flow_id"], {"night_mode": "time"}
    )
    assert result["step_id"] == "night_time"
    result = await hass.config_entries.flow.async_configure(
        result["flow_id"], {"night_start": "22:00:00", "night_end": "22:00:00"}
    )
    assert result["errors"] == {"base": "invalid_night_range"}
    result = await hass.config_entries.flow.async_configure(
        result["flow_id"], {"night_start": "22:00:00", "night_end": "07:00:00"}
    )
    assert result["step_id"] == "notifications"
    result = await hass.config_entries.flow.async_configure(
        result["flow_id"], {"notify_mode": "action"}
    )
    assert result["errors"] == {"notify_action": "action_required"}
    result = await hass.config_entries.flow.async_configure(
        result["flow_id"], {"notify_mode": "action", "notify_action": "script.nope"}
    )
    assert result["errors"] == {"notify_action": "unknown_action"}
    async_mock_service(hass, "script", "notify_family")
    result = await hass.config_entries.flow.async_configure(
        result["flow_id"],
        {
            "notify_mode": "action",
            "notify_action": " script.notify_family ",
            "dashboard_link": "",
        },
    )
    assert result["type"] is FlowResultType.CREATE_ENTRY
    assert result["data"] == {}
    options = result["options"]
    assert options["notify_action"] == "script.notify_family"
    assert "dashboard_link" not in options
    assert options["night_end"] == "07:00:00"


async def test_flow_entity_night_and_single_instance(hass: HomeAssistant) -> None:
    result = await hass.config_entries.flow.async_init(
        DOMAIN, context={"source": config_entries.SOURCE_USER}
    )
    result = await hass.config_entries.flow.async_configure(result["flow_id"], SENSORS)
    result = await hass.config_entries.flow.async_configure(
        result["flow_id"], {"night_mode": "entity"}
    )
    assert result["step_id"] == "night_entity"
    result = await hass.config_entries.flow.async_configure(
        result["flow_id"],
        {"night_entity": "input_select.time_of_day", "night_values": [" "]},
    )
    assert result["errors"] == {"night_values": "night_values_required"}
    result = await hass.config_entries.flow.async_configure(
        result["flow_id"],
        {"night_entity": "input_select.time_of_day", "night_values": ["Night "]},
    )
    result = await hass.config_entries.flow.async_configure(
        result["flow_id"], {"notify_mode": "persistent", "notify_data": {"a": 1}}
    )
    assert result["type"] is FlowResultType.CREATE_ENTRY
    assert result["options"]["night_values"] == ["Night"]

    result = await hass.config_entries.flow.async_init(
        DOMAIN, context={"source": config_entries.SOURCE_USER}
    )
    assert result["type"] is FlowResultType.ABORT
    assert result["reason"] == "single_instance_allowed"


async def test_options_flow(hass: HomeAssistant) -> None:
    async_mock_service(hass, "script", "notify_test")
    entry = make_entry(1)
    entry.add_to_hass(hass)
    assert await hass.config_entries.async_setup(entry.entry_id)
    await hass.async_block_till_done()

    result = await hass.config_entries.options.async_init(entry.entry_id)
    assert result["type"] is FlowResultType.MENU
    result = await hass.config_entries.options.async_configure(
        result["flow_id"], {"next_step_id": "thresholds"}
    )
    assert result["step_id"] == "thresholds"
    defaults = {key.schema: key.default() for key in result["data_schema"].schema}
    result = await hass.config_entries.options.async_configure(
        result["flow_id"], {**defaults, "dry_humidity_min": 65}
    )
    assert result["type"] is FlowResultType.CREATE_ENTRY
    await hass.async_block_till_done()
    assert entry.options["dry_humidity_min"] == 65
    assert entry.runtime_data.thresholds.dry_humidity_min == 65

    result = await hass.config_entries.options.async_init(entry.entry_id)
    result = await hass.config_entries.options.async_configure(
        result["flow_id"], {"next_step_id": "sensors"}
    )
    result = await hass.config_entries.options.async_configure(
        result["flow_id"], {**SENSORS, "outdoor_temperature": []}
    )
    assert result["errors"] == {"outdoor_temperature": "temperature_required"}
    result = await hass.config_entries.options.async_configure(
        result["flow_id"], SENSORS
    )
    assert result["type"] is FlowResultType.CREATE_ENTRY
    await hass.async_block_till_done()

    result = await hass.config_entries.options.async_init(entry.entry_id)
    result = await hass.config_entries.options.async_configure(
        result["flow_id"], {"next_step_id": "night"}
    )
    result = await hass.config_entries.options.async_configure(
        result["flow_id"], {"night_mode": "entity"}
    )
    result = await hass.config_entries.options.async_configure(
        result["flow_id"], {"night_entity": "input_select.x", "night_values": []}
    )
    assert result["errors"] == {"night_values": "night_values_required"}
    result = await hass.config_entries.options.async_configure(
        result["flow_id"], {"night_entity": "input_select.x", "night_values": ["N"]}
    )
    assert result["type"] is FlowResultType.CREATE_ENTRY
    await hass.async_block_till_done()
    assert entry.options["night_mode"] == "entity"

    result = await hass.config_entries.options.async_init(entry.entry_id)
    result = await hass.config_entries.options.async_configure(
        result["flow_id"], {"next_step_id": "night"}
    )
    result = await hass.config_entries.options.async_configure(
        result["flow_id"], {"night_mode": "time"}
    )
    result = await hass.config_entries.options.async_configure(
        result["flow_id"], {"night_start": "01:00:00", "night_end": "01:00:00"}
    )
    assert result["errors"] == {"base": "invalid_night_range"}
    result = await hass.config_entries.options.async_configure(
        result["flow_id"], {"night_start": "23:00:00", "night_end": "06:00:00"}
    )
    assert result["type"] is FlowResultType.CREATE_ENTRY
    await hass.async_block_till_done()

    result = await hass.config_entries.options.async_init(entry.entry_id)
    result = await hass.config_entries.options.async_configure(
        result["flow_id"], {"next_step_id": "notifications"}
    )
    result = await hass.config_entries.options.async_configure(
        result["flow_id"], {"notify_mode": "action", "notify_action": "bad"}
    )
    assert result["errors"] == {"notify_action": "unknown_action"}
    result = await hass.config_entries.options.async_configure(
        result["flow_id"], {"notify_mode": "mobile_app", "dashboard_link": "/x"}
    )
    assert result["type"] is FlowResultType.CREATE_ENTRY
    await hass.async_block_till_done()
    assert "notify_action" not in entry.options
    assert entry.options["dashboard_link"] == "/x"


async def test_room_subentry(hass: HomeAssistant) -> None:
    async_mock_service(hass, "script", "notify_test")
    entry = make_entry(1)
    entry.add_to_hass(hass)
    assert await hass.config_entries.async_setup(entry.entry_id)
    await hass.async_block_till_done()

    result = await hass.config_entries.subentries.async_init(
        (entry.entry_id, SUBENTRY_ROOM), context={"source": config_entries.SOURCE_USER}
    )
    assert result["type"] is FlowResultType.FORM
    result = await hass.config_entries.subentries.async_configure(
        result["flow_id"],
        {
            **room_data("bedroom", 5),
            "temperature": [],
            "humidity": [],
            "absolute_humidity": ["sensor.bedroom_absolute"],
        },
    )
    # Humidity is optional, but absolute humidity alone is not enough.
    assert result["errors"] == {
        "name": "name_exists",
        "temperature": "temperature_required",
        "absolute_humidity": "humidity_for_absolute",
    }
    result = await hass.config_entries.subentries.async_configure(
        result["flow_id"], {**room_data("  ", 5)}
    )
    assert result["errors"] == {"name": "name_required"}
    data = room_data("Office", 5)
    data.pop("area", None)
    result = await hass.config_entries.subentries.async_configure(
        result["flow_id"], data
    )
    assert result["type"] is FlowResultType.CREATE_ENTRY
    await hass.async_block_till_done()
    assert len(entry.subentries) == 2
    assert len(entry.runtime_data.rooms) == 2

    room_id = next(i for i, s in entry.subentries.items() if s.title == "Office")
    result = await entry.start_subentry_reconfigure_flow(hass, room_id)
    assert result["step_id"] == "reconfigure"
    result = await hass.config_entries.subentries.async_configure(
        result["flow_id"], {**data, "name": "Bedroom"}
    )
    assert result["errors"] == {"name": "name_exists"}
    result = await hass.config_entries.subentries.async_configure(
        result["flow_id"], {**data, "name": "Study"}
    )
    assert result["type"] is FlowResultType.ABORT
    assert result["reason"] == "reconfigure_successful"
    await hass.async_block_till_done()
    assert entry.subentries[room_id].title == "Study"
    assert entry.runtime_data.rooms[room_id].name == "Study"


async def test_options_forgotten_and_cooling(hass: HomeAssistant) -> None:
    async_mock_service(hass, "script", "notify_test")
    entry = make_entry(1)
    entry.add_to_hass(hass)
    assert await hass.config_entries.async_setup(entry.entry_id)
    await hass.async_block_till_done()

    result = await hass.config_entries.options.async_init(entry.entry_id)
    result = await hass.config_entries.options.async_configure(
        result["flow_id"], {"next_step_id": "forgotten"}
    )
    assert result["step_id"] == "forgotten"
    defaults = {key.schema: key.default() for key in result["data_schema"].schema}
    result = await hass.config_entries.options.async_configure(
        result["flow_id"], {**defaults, "extra_windows": ["binary_sensor.kitchen"]}
    )
    assert result["type"] is FlowResultType.CREATE_ENTRY
    await hass.async_block_till_done()
    assert entry.options["extra_windows"] == ["binary_sensor.kitchen"]
    assert entry.options["forgotten_cold_after"] == 30

    result = await hass.config_entries.options.async_init(entry.entry_id)
    result = await hass.config_entries.options.async_configure(
        result["flow_id"], {"next_step_id": "cooling"}
    )
    assert result["step_id"] == "cooling"
    defaults = {key.schema: key.default() for key in result["data_schema"].schema}
    result = await hass.config_entries.options.async_configure(
        result["flow_id"], {**defaults, "cooling_covers": ["cover.roof"]}
    )
    assert result["errors"] == {"cooling_temperature": "temperature_required"}
    valid = {
        **defaults,
        "cooling_covers": ["cover.roof"],
        "cooling_temperature": ["sensor.upstairs"],
    }
    result = await hass.config_entries.options.async_configure(
        result["flow_id"], {**valid, "gust_close": 20}
    )
    assert result["errors"] == {"gust_close": "gust_close_too_low"}
    result = await hass.config_entries.options.async_configure(
        result["flow_id"], {**valid, "cooling_stop_min": 24}
    )
    assert result["errors"] == {"cooling_stop_min": "stop_above_start"}
    result = await hass.config_entries.options.async_configure(result["flow_id"], valid)
    assert result["type"] is FlowResultType.CREATE_ENTRY
    await hass.async_block_till_done()
    assert entry.runtime_data.cooling_thresholds.position == 25

    # Night: day range and day values
    result = await hass.config_entries.options.async_init(entry.entry_id)
    result = await hass.config_entries.options.async_configure(
        result["flow_id"], {"next_step_id": "night"}
    )
    result = await hass.config_entries.options.async_configure(
        result["flow_id"], {"night_mode": "time"}
    )
    result = await hass.config_entries.options.async_configure(
        result["flow_id"],
        {
            "night_start": "22:00:00",
            "night_end": "07:00:00",
            "day_start": "09:00:00",
            "day_end": "09:00:00",
        },
    )
    assert result["errors"] == {"base": "invalid_day_range"}
    result = await hass.config_entries.options.async_init(entry.entry_id)
    result = await hass.config_entries.options.async_configure(
        result["flow_id"], {"next_step_id": "night"}
    )
    result = await hass.config_entries.options.async_configure(
        result["flow_id"], {"night_mode": "entity"}
    )
    result = await hass.config_entries.options.async_configure(
        result["flow_id"],
        {
            "night_entity": "input_select.x",
            "night_values": ["Night"],
            "day_values": ["Night"],
        },
    )
    assert result["errors"] == {"day_values": "day_night_overlap"}
    result = await hass.config_entries.options.async_configure(
        result["flow_id"],
        {
            "night_entity": "input_select.x",
            "night_values": ["Night"],
            "day_values": [" Day ", ""],
        },
    )
    assert result["type"] is FlowResultType.CREATE_ENTRY
    await hass.async_block_till_done()
    assert entry.options["day_values"] == ["Day"]


async def test_room_with_people_and_motorized_window(hass: HomeAssistant) -> None:
    async_mock_service(hass, "script", "notify_test")
    entry = make_entry(1)
    entry.add_to_hass(hass)
    assert await hass.config_entries.async_setup(entry.entry_id)
    await hass.async_block_till_done()
    result = await hass.config_entries.subentries.async_init(
        (entry.entry_id, SUBENTRY_ROOM), context={"source": config_entries.SOURCE_USER}
    )
    data = {
        **room_data("Attic", 7),
        "openings": ["cover.attic_roof", "cover.attic_side"],
        "persons": ["person.resident_b"],
        "notify_away": True,
    }
    result = await hass.config_entries.subentries.async_configure(
        result["flow_id"], data
    )
    # A room with motorized windows gets a second step for them.
    assert result["step_id"] == "windows"
    defaults = {
        key.schema: key.default()
        for key in result["data_schema"].schema
        if key.default is not vol.UNDEFINED
    }
    assert defaults["window_mode"] == "notify"
    assert defaults["auto_covers"] == ["cover.attic_roof", "cover.attic_side"]
    assert defaults["open_position"] == 100
    assert defaults["auto_reasons"] == ["dry", "cool"]
    result = await hass.config_entries.subentries.async_configure(
        result["flow_id"], {**defaults, "window_mode": "automatic", "auto_reasons": []}
    )
    assert result["errors"] == {"auto_reasons": "reasons_required"}
    result = await hass.config_entries.subentries.async_configure(
        result["flow_id"],
        {
            **defaults,
            "window_mode": "automatic",
            "auto_covers": ["cover.attic_roof"],
            "open_position": 40,
            "cool_position": 30,
            "blockers": ["alarm_control_panel.house"],
            "blocker_states": [" armed_away ", ""],
        },
    )
    assert result["type"] is FlowResultType.CREATE_ENTRY
    await hass.async_block_till_done()
    room = next(r for r in entry.runtime_data.rooms.values() if r.name == "Attic")
    assert room.covers == ["cover.attic_roof", "cover.attic_side"]
    assert room.driven_covers == ["cover.attic_roof"]
    assert room.windows == []
    assert room.open_position == 40
    assert room.cool_position == 30
    assert room.dry_position is None
    assert room.blocker_states == ["armed_away"]
    assert room.persons == ["person.resident_b"]
    assert room.notified_away

    # Reconfigure: the windows step shows the saved values; a room without
    # humidity can only cool.
    room_id = room.room_id
    result = await entry.start_subentry_reconfigure_flow(hass, room_id)
    result = await hass.config_entries.subentries.async_configure(
        result["flow_id"], {**data, "humidity": []}
    )
    assert result["step_id"] == "windows"
    defaults = {
        key.schema: key.default()
        for key in result["data_schema"].schema
        if key.default is not vol.UNDEFINED
    }
    assert defaults["window_mode"] == "automatic"
    assert defaults["auto_reasons"] == ["cool"]
    result = await hass.config_entries.subentries.async_configure(
        result["flow_id"], {**defaults, "open_at_night": True}
    )
    assert result["reason"] == "reconfigure_successful"
    await hass.async_block_till_done()
    room = entry.runtime_data.rooms[room_id]
    assert not room.has_humidity
    assert room.open_at_night
    assert room.auto_reasons == ["cool"]
    # Without a cover, no windows step.
    result = await entry.start_subentry_reconfigure_flow(hass, room_id)
    result = await hass.config_entries.subentries.async_configure(
        result["flow_id"], {**data, "openings": ["binary_sensor.attic_window"]}
    )
    assert result["reason"] == "reconfigure_successful"
