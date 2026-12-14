"""Tests of the integration at runtime."""

from __future__ import annotations

from datetime import timedelta
from unittest.mock import patch

from freezegun.api import FrozenDateTimeFactory
from homeassistant.config_entries import ConfigEntryState
from homeassistant.core import HomeAssistant, ServiceCall
from homeassistant.exceptions import ServiceValidationError
from homeassistant.helpers import device_registry as dr, entity_registry as er
import pytest
from pytest_homeassistant_custom_component.common import (
    async_fire_time_changed,
    async_mock_service,
)

from custom_components.airing import _room_device
from custom_components.airing.const import (
    ACTION_OK_ALL,
    CONF_NOTIFY_DATA,
    DOMAIN,
    EVENT_OPENING_CLOSED,
    EVENT_OPPORTUNITY_ENDED,
    EVENT_OPPORTUNITY_STARTED,
    TAG_CLOSE,
    TAG_PROPOSAL,
)

from .conftest import make_entry, set_home, set_outdoor, set_room

DAY = "2026-12-14 18:00:00+00:00"  # 10:00 in the test time zone (US/Pacific)


async def advance(
    hass: HomeAssistant, freezer: FrozenDateTimeFactory, minutes: float
) -> None:
    """Move time forward and let the coordinator run."""
    freezer.tick(timedelta(minutes=minutes))
    async_fire_time_changed(hass)
    await hass.async_block_till_done()


async def setup(hass: HomeAssistant, rooms: int = 2, **options) -> tuple:
    calls: list[ServiceCall] = async_mock_service(hass, "script", "notify_test")
    entry = make_entry(rooms, **options)
    entry.add_to_hass(hass)
    assert await hass.config_entries.async_setup(entry.entry_id)
    await hass.async_block_till_done()
    return entry, calls


def room_device(hass: HomeAssistant, entry_id: str, room: str) -> dr.DeviceEntry | None:
    """Return the device of a room, on any supported Home Assistant version."""
    return _room_device(dr.async_get(hass), entry_id, room)


def entity_id(hass: HomeAssistant, room: str, key: str, domain: str = "sensor") -> str:
    ent_reg = er.async_get(hass)
    found = ent_reg.async_get_entity_id(domain, DOMAIN, f"{room}_{key}")
    assert found, f"{room}_{key}"
    return found


@pytest.fixture
def humid_day(hass: HomeAssistant, freezer: FrozenDateTimeFactory) -> None:
    freezer.move_to(DAY)
    set_outdoor(hass)
    set_room(hass, 0, humidity=70)
    for index in (1, 2, 3):
        set_room(hass, index)
    set_home(hass, "resident_a")


@pytest.mark.usefixtures("humid_day")
async def test_entities_and_values(hass: HomeAssistant) -> None:
    entry, _ = await setup(hass)
    assert entry.state is ConfigEntryState.LOADED
    ah = hass.states.get(entity_id(hass, "room0", "absolute_humidity"))
    assert float(ah.state) == pytest.approx(12.08, abs=0.05)
    excess = hass.states.get(entity_id(hass, "room0", "humidity_excess"))
    assert float(excess.state) > 5
    assert hass.states.get(entity_id(hass, "room0", "advice")).state == "nothing"
    assert hass.states.get(entity_id(hass, "room0", "dew_point")).state != "unknown"
    assert (
        hass.states.get(entity_id(hass, "room0", "open", "binary_sensor")).state
        == "off"
    )
    assert hass.states.get(entity_id(hass, "room0", "tracked", "switch")).state == "on"
    house = er.async_get(hass).async_get_entity_id(
        "sensor", DOMAIN, f"{entry.entry_id}_outdoor_absolute_humidity"
    )
    assert float(hass.states.get(house).state) == pytest.approx(6.6, abs=0.1)
    # One device per room, linked to its subentry
    device = room_device(hass, entry.entry_id, "room0")
    assert device.name == "Bedroom"
    if hasattr(device, "config_subentry_id"):  # Home Assistant 2026.8+
        assert device.config_entry_id == entry.entry_id
        assert device.config_subentry_id == "room0"
    else:
        assert "room0" in device.config_entries_subentries[entry.entry_id]


@pytest.mark.usefixtures("humid_day")
async def test_room_unknown_when_sensors_unavailable(hass: HomeAssistant) -> None:
    await setup(hass)
    hass.states.async_set("sensor.room0_humidity", "unavailable")
    await hass.async_block_till_done()
    assert hass.states.get(entity_id(hass, "room0", "advice")).state == "unknown"
    # Second temperature sensor takes over when the first one fails
    hass.states.async_set("sensor.room0_humidity", "70")
    hass.states.async_set("sensor.room0_temperature", "unavailable")
    hass.states.async_set("sensor.room0_temperature_2", "22")
    await hass.async_block_till_done()
    assert hass.states.get(entity_id(hass, "room0", "advice")).state == "nothing"


@pytest.mark.usefixtures("humid_day")
async def test_proposal_ok_and_journal(
    hass: HomeAssistant, freezer: FrozenDateTimeFactory
) -> None:
    started = []
    ended = []
    closed = []
    hass.bus.async_listen(EVENT_OPPORTUNITY_STARTED, started.append)
    hass.bus.async_listen(EVENT_OPPORTUNITY_ENDED, ended.append)
    hass.bus.async_listen(EVENT_OPENING_CLOSED, closed.append)
    _, calls = await setup(hass)
    opportunity = entity_id(hass, "room0", "opportunity", "binary_sensor")

    await advance(hass, freezer, 16)
    state = hass.states.get(opportunity)
    assert state.state == "on"
    assert state.attributes["reasons"] == ["dry"]
    assert "g/m³" in state.attributes["reason_text"]
    assert len(started) == 1
    assert hass.states.get(entity_id(hass, "room0", "advice")).state == "open_to_dry"

    assert len(calls) == 1
    data = calls[0].data
    assert data["tag"] == TAG_PROPOSAL
    assert data["recipients"] == ["person.resident_a"]
    assert "Bedroom" in data["message"]
    assert "15 to 30 min" in data["message"]
    assert data["actions"] == [{"action": "AIRING_OK_room0", "title": "Ok Bedroom"}]
    assert data["clear"] is False

    # Ok silences the room for the whole airing window: the notification is cleared
    hass.bus.async_fire("mobile_app_notification_action", {"action": "AIRING_OK_room0"})
    await hass.async_block_till_done()
    assert calls[-1].data["clear"] is True
    assert hass.states.get(opportunity).attributes["acknowledged"] is True
    count = len(calls)
    await advance(hass, freezer, 5)
    assert len(calls) == count

    # Open the window: opportunity seized, then close it
    set_room(hass, 0, humidity=70, window="on")
    await hass.async_block_till_done()
    assert hass.states.get(opportunity).state == "off"
    assert ended[-1].data["seized"] is True
    await advance(hass, freezer, 6)
    hass.states.async_set("sensor.room0_humidity", "40")
    await hass.async_block_till_done()
    # The room can be closed: notification to the people at home
    advice = hass.states.get(entity_id(hass, "room0", "advice"))
    assert advice.state == "close"
    assert advice.attributes["close_reason"] == "dried"
    assert calls[-1].data["tag"] == TAG_CLOSE
    assert (
        calls[-1].data["message"].startswith("🪟 You can close: Bedroom (air dried: ")
    )
    set_room(hass, 0, humidity=40, window="off")
    await hass.async_block_till_done()
    assert calls[-1].data["tag"] == TAG_CLOSE
    assert calls[-1].data["clear"] is True
    assert closed[-1].data["useful"] is True
    assert closed[-1].data["duration_min"] == 6

    assert hass.states.get(entity_id(hass, "room0", "openings_today")).state == "1"
    assert (
        hass.states.get(entity_id(hass, "room0", "useful_openings_today")).state == "1"
    )
    assert hass.states.get(entity_id(hass, "room0", "minutes_open_today")).state == "6"
    assert float(hass.states.get(entity_id(hass, "room0", "last_drop")).state) > 3

    response = await hass.services.async_call(
        DOMAIN, "get_journal", {}, blocking=True, return_response=True
    )
    assert len(response["openings"]) == 1
    assert response["summary"]["useful_count"] == 1
    assert "Bedroom at" in response["summary"]["text"]

    await hass.services.async_call(DOMAIN, "reset_journal", {}, blocking=True)
    await hass.async_block_till_done()
    assert hass.states.get(entity_id(hass, "room0", "openings_today")).state == "0"
    response = await hass.services.async_call(
        DOMAIN,
        "get_journal",
        {"rooms": ["bedroom"]},
        blocking=True,
        return_response=True,
    )
    assert response["openings"] == []
    assert response["summary"]["text"] == "No airing today."


@pytest.mark.usefixtures("humid_day")
async def test_missed_opportunity(
    hass: HomeAssistant, freezer: FrozenDateTimeFactory
) -> None:
    await setup(hass)
    await advance(hass, freezer, 16)
    await advance(hass, freezer, 20)
    hass.states.async_set("sensor.room0_humidity", "45")
    await hass.async_block_till_done()
    await advance(hass, freezer, 6)
    assert hass.states.get(entity_id(hass, "room0", "missed_today")).state == "1"
    response = await hass.services.async_call(
        DOMAIN, "get_journal", {}, blocking=True, return_response=True
    )
    assert response["summary"]["missed_count"] == 1
    assert response["missed"][0]["room"] == "Bedroom"


@pytest.mark.usefixtures("humid_day")
async def test_single_ok_for_four_rooms(
    hass: HomeAssistant, freezer: FrozenDateTimeFactory
) -> None:
    for index in range(4):
        set_room(hass, index, humidity=70)
    _, calls = await setup(hass, rooms=4)
    await advance(hass, freezer, 16)
    assert calls[-1].data["actions"] == [{"action": ACTION_OK_ALL, "title": "Ok"}]
    hass.bus.async_fire("mobile_app_notification_action", {"action": ACTION_OK_ALL})
    await hass.async_block_till_done()
    assert calls[-1].data["clear"] is True


@pytest.mark.usefixtures("humid_day")
async def test_ok_one_room_resends_the_others(
    hass: HomeAssistant, freezer: FrozenDateTimeFactory
) -> None:
    set_room(hass, 1, humidity=70)
    _, calls = await setup(hass)
    await advance(hass, freezer, 16)
    assert len(calls[-1].data["actions"]) == 2
    hass.bus.async_fire("mobile_app_notification_action", {"action": "AIRING_OK_room1"})
    hass.bus.async_fire(
        "mobile_app_notification_action", {"action": "AIRING_OK_unknown"}
    )
    hass.bus.async_fire("mobile_app_notification_action", {"action": "OTHER"})
    await hass.async_block_till_done()
    assert calls[-1].data["clear"] is False
    assert "Living room" not in calls[-1].data["message"]
    assert calls[-1].data["actions"] == [
        {"action": "AIRING_OK_room0", "title": "Ok Bedroom"}
    ]


@pytest.mark.usefixtures("humid_day")
async def test_nobody_home_then_return(
    hass: HomeAssistant, freezer: FrozenDateTimeFactory
) -> None:
    set_home(hass)
    _, calls = await setup(hass)
    await advance(hass, freezer, 16)
    assert calls == []
    set_home(hass, "resident_b")
    await hass.async_block_till_done()
    assert calls == []
    await advance(hass, freezer, 11)
    assert len(calls) == 1
    assert calls[0].data["recipients"] == ["person.resident_b"]


@pytest.mark.usefixtures("humid_day")
async def test_suspend_and_untracked(
    hass: HomeAssistant, freezer: FrozenDateTimeFactory
) -> None:
    _, calls = await setup(hass)
    suspend = er.async_get(hass).async_get_entity_id(
        "switch",
        DOMAIN,
        f"{hass.config_entries.async_entries(DOMAIN)[0].entry_id}_suspend_notifications",
    )
    await hass.services.async_call(
        "switch", "turn_on", {"entity_id": suspend}, blocking=True
    )
    await advance(hass, freezer, 16)
    assert calls == []
    tracked = entity_id(hass, "room0", "tracked", "switch")
    await hass.services.async_call(
        "switch", "turn_off", {"entity_id": tracked}, blocking=True
    )
    assert (
        hass.states.get(entity_id(hass, "room0", "opportunity", "binary_sensor")).state
        == "off"
    )
    await hass.services.async_call(
        "switch", "turn_on", {"entity_id": tracked}, blocking=True
    )
    await hass.services.async_call(
        "switch", "turn_off", {"entity_id": suspend}, blocking=True
    )
    await hass.services.async_call(DOMAIN, "evaluate", {}, blocking=True)
    assert hass.states.get(suspend).state == "off"


@pytest.mark.usefixtures("humid_day")
async def test_daily_clear(hass: HomeAssistant, freezer: FrozenDateTimeFactory) -> None:
    _, calls = await setup(hass)
    await advance(hass, freezer, 16)
    freezer.move_to("2026-12-15 12:00:00+00:00")  # 04:00 local
    async_fire_time_changed(hass)
    await hass.async_block_till_done()
    cleared = [c.data for c in calls if c.data["clear"]]
    assert {c["tag"] for c in cleared} >= {TAG_PROPOSAL, TAG_CLOSE}
    # The night ends the opportunity: removed for the people who received it,
    # then the daily clear removes everything for everyone.
    assert cleared[0]["recipients"] == ["person.resident_a"]
    assert cleared[-1]["recipients"] == ["person.resident_a", "person.resident_b"]


@pytest.mark.usefixtures("humid_day")
async def test_notify_data_template(
    hass: HomeAssistant, freezer: FrozenDateTimeFactory
) -> None:
    _, calls = await setup(
        hass,
        **{
            CONF_NOTIFY_DATA: {
                "titre": "{{ title }}",
                "effacer": "{{ clear }}",
                "boutons": "{{ actions }}",
            }
        },
    )
    await advance(hass, freezer, 16)
    assert calls[0].data["titre"] == "Airing"
    assert calls[0].data["effacer"] is False
    assert calls[0].data["boutons"][0]["action"] == "AIRING_OK_room0"


@pytest.mark.usefixtures("humid_day")
async def test_mobile_app_and_persistent(
    hass: HomeAssistant, freezer: FrozenDateTimeFactory
) -> None:
    notify_calls = async_mock_service(hass, "notify", "mobile_app_resident_a_phone")
    config_entry = make_entry(1)
    config_entry.add_to_hass(hass)
    device = dr.async_get(hass).async_get_or_create(
        config_entry_id=config_entry.entry_id,
        identifiers={("mobile_app", "resident_a")},
        name="Resident A phone",
    )
    er.async_get(hass).async_get_or_create(
        "device_tracker",
        "mobile_app",
        "resident_a",
        device_id=device.id,
        suggested_object_id="resident_a_phone",
    )
    hass.states.async_set(
        "person.resident_a",
        "home",
        {"device_trackers": ["device_tracker.resident_a_phone"]},
    )
    hass.config_entries.async_update_entry(
        config_entry,
        options={
            **config_entry.options,
            "notify_mode": "mobile_app",
            "dashboard_link": "/lovelace/airing",
        },
    )
    assert await hass.config_entries.async_setup(config_entry.entry_id)
    await hass.async_block_till_done()
    await advance(hass, freezer, 16)
    assert len(notify_calls) == 1
    assert notify_calls[0].data["data"]["tag"] == TAG_PROPOSAL
    assert notify_calls[0].data["data"]["url"] == "/lovelace/airing"
    assert notify_calls[0].data["data"]["actions"][0]["action"] == "AIRING_OK_room0"
    hass.bus.async_fire("mobile_app_notification_action", {"action": "AIRING_OK_room0"})
    await hass.async_block_till_done()
    assert notify_calls[-1].data["message"] == "clear_notification"

    # Resident B has no phone: Home Assistant notification instead
    notifier = config_entry.runtime_data.notifier
    with patch(
        "custom_components.airing.notifier.persistent_notification.async_create"
    ) as create:
        await notifier.async_send(
            tag="t", title="Airing", message="hello", recipients=["person.resident_b"]
        )
    create.assert_called_once()
    assert "/lovelace/airing" in create.call_args.args[1]
    with patch(
        "custom_components.airing.notifier.persistent_notification.async_dismiss"
    ) as dismiss:
        await notifier.async_clear(tag="t", recipients=["person.resident_b"])
    dismiss.assert_called_once()


async def test_unload(hass: HomeAssistant, freezer: FrozenDateTimeFactory) -> None:
    freezer.move_to(DAY)
    set_outdoor(hass)
    set_home(hass, "resident_a")
    entry, _ = await setup(hass)
    assert await hass.config_entries.async_unload(entry.entry_id)
    assert entry.state is ConfigEntryState.NOT_LOADED
    with pytest.raises(ServiceValidationError):
        await hass.services.async_call(DOMAIN, "evaluate", {}, blocking=True)


@pytest.mark.usefixtures("humid_day")
async def test_repairs(hass: HomeAssistant, freezer: FrozenDateTimeFactory) -> None:
    from homeassistant.helpers import issue_registry as ir

    hass.states.async_remove("sensor.room1_humidity")
    await setup(hass, notify_mode="mobile_app")
    await advance(hass, freezer, 3)
    issues = ir.async_get(hass).issues
    assert (DOMAIN, "missing_entities") in issues
    assert (
        "sensor.room1_humidity"
        in issues[(DOMAIN, "missing_entities")].translation_placeholders["entities"]
    )
    assert (DOMAIN, "no_notify_target") in issues


@pytest.mark.usefixtures("humid_day")
async def test_night_entity(
    hass: HomeAssistant, freezer: FrozenDateTimeFactory
) -> None:
    hass.states.async_set("input_select.time_of_day", "Night")
    _, calls = await setup(
        hass,
        night_mode="entity",
        night_entity="input_select.time_of_day",
        night_values=["Night"],
    )
    await advance(hass, freezer, 16)
    assert calls == []
    hass.states.async_set("input_select.time_of_day", "Morning")
    await hass.async_block_till_done()
    await advance(hass, freezer, 16)
    assert len(calls) == 1


@pytest.mark.usefixtures("humid_day")
async def test_get_journal_periods(hass: HomeAssistant) -> None:
    from homeassistant.exceptions import ServiceValidationError

    await setup(hass)
    response = await hass.services.async_call(
        DOMAIN,
        "get_journal",
        {"period": "yesterday"},
        blocking=True,
        return_response=True,
    )
    assert response["openings"] == []
    response = await hass.services.async_call(
        DOMAIN,
        "get_journal",
        {
            "period": "custom",
            "start": "2026-12-01 00:00:00",
            "end": "2026-12-15 00:00:00",
        },
        blocking=True,
        return_response=True,
    )
    assert response["missed"] == []
    with pytest.raises(ServiceValidationError):
        await hass.services.async_call(
            DOMAIN,
            "get_journal",
            {"period": "custom"},
            blocking=True,
            return_response=True,
        )
    with pytest.raises(ServiceValidationError):
        await hass.services.async_call(
            DOMAIN,
            "get_journal",
            {
                "period": "custom",
                "start": "2026-12-15 00:00:00",
                "end": "2026-12-01 00:00:00",
            },
            blocking=True,
            return_response=True,
        )
    with pytest.raises(ServiceValidationError):
        await hass.services.async_call(
            DOMAIN,
            "get_journal",
            {"rooms": ["Garage"]},
            blocking=True,
            return_response=True,
        )
    await hass.services.async_call(
        DOMAIN, "reset_journal", {"all": True}, blocking=True
    )


async def test_french_area_fahrenheit_cover_zone_only(
    hass: HomeAssistant, freezer: FrozenDateTimeFactory
) -> None:
    from homeassistant.helpers import area_registry as ar
    from pytest_homeassistant_custom_component.common import MockConfigEntry

    from custom_components.airing.const import SUBENTRY_ROOM

    hass.config.language = "fr"
    freezer.move_to(DAY)
    area = ar.async_get(hass).async_create("Chambre")
    calls = async_mock_service(hass, "script", "notify_test")
    hass.states.async_set("sensor.out_f", "50", {"unit_of_measurement": "°F"})
    hass.states.async_set("sensor.outdoor_humidity", "70")
    hass.states.async_set("sensor.t", "21")
    hass.states.async_set("sensor.h", "70")
    hass.states.async_set("cover.roof", "closed", {"current_position": 0})
    hass.states.async_set("zone.home", "1", {"persons": ["person.guest"]})
    entry = MockConfigEntry(
        domain=DOMAIN,
        options={
            "outdoor_temperature": ["sensor.out_f"],
            "outdoor_humidity": ["sensor.outdoor_humidity"],
            "notify_mode": "action",
            "notify_action": "script.notify_test",
        },
        subentries_data=[
            {
                "data": {
                    "name": "Chambre",
                    "area": area.id,
                    "temperature": ["sensor.t"],
                    "humidity": ["sensor.h"],
                    "openings": ["cover.roof"],
                },
                "subentry_type": SUBENTRY_ROOM,
                "title": "Chambre",
                "unique_id": None,
                "subentry_id": "roomfr",
            }
        ],
    )
    entry.add_to_hass(hass)
    assert await hass.config_entries.async_setup(entry.entry_id)
    await hass.async_block_till_done()
    device = room_device(hass, entry.entry_id, "roomfr")
    assert device.area_id == area.id
    await advance(hass, freezer, 16)
    assert calls[0].data["recipients"] == ["person.guest"]
    assert calls[0].data["message"].startswith("🌬️ Aérer : Chambre : assécher (12,")
    assert "15 à 30 min" in calls[0].data["message"]
    assert calls[0].data["title"] == "Aération"
    hass.states.async_set("cover.roof", "open", {"current_position": 25})
    await hass.async_block_till_done()
    assert (
        hass.states.get(entity_id(hass, "roomfr", "open", "binary_sensor")).state
        == "on"
    )
    await hass.config_entries.async_remove(entry.entry_id)
    await hass.async_block_till_done()


async def test_room_devices_areas_and_removal(hass: HomeAssistant) -> None:
    """Each room keeps its own device and area; removing a room removes its device."""
    from homeassistant.helpers import area_registry as ar
    from pytest_homeassistant_custom_component.common import MockConfigEntry

    from custom_components.airing.const import SUBENTRY_ROOM

    from .conftest import BASE_OPTIONS, ROOM_NAMES, room_data

    areas = ar.async_get(hass)
    bedroom = areas.async_create("Bedroom")
    living = areas.async_create("Living room")
    entry = MockConfigEntry(
        domain=DOMAIN,
        options=dict(BASE_OPTIONS),
        subentries_data=[
            {
                "data": {**room_data(ROOM_NAMES[i], i), "area": area.id},
                "subentry_type": SUBENTRY_ROOM,
                "title": ROOM_NAMES[i],
                "unique_id": None,
                "subentry_id": f"room{i}",
            }
            for i, area in enumerate((bedroom, living))
        ],
    )
    for i in range(2):
        set_room(hass, i)
    set_outdoor(hass)
    entry.add_to_hass(hass)
    assert await hass.config_entries.async_setup(entry.entry_id)
    await hass.async_block_till_done()

    assert room_device(hass, entry.entry_id, "room0").area_id == bedroom.id
    assert room_device(hass, entry.entry_id, "room1").area_id == living.id

    hass.config_entries.async_remove_subentry(entry, "room1")
    await hass.async_block_till_done()
    assert entry.state is ConfigEntryState.LOADED
    assert room_device(hass, entry.entry_id, "room1") is None
    assert room_device(hass, entry.entry_id, "room0").area_id == bedroom.id
