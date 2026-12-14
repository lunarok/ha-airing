"""Tests of 0.4: the Lovelace card, its websocket API and the served module."""

from __future__ import annotations

from typing import Any

from freezegun.api import FrozenDateTimeFactory
from homeassistant.core import HomeAssistant
from homeassistant.setup import async_setup_component
import pytest

from custom_components.airing.card import CARD_FILE, card_hash

from .conftest import room_data, set_outdoor, set_room
from .test_automatic import ROOF, auto_room
from .test_windows import (
    DAY,
    advance,
    cover_mocks,
    humid_day,  # noqa: F401
    make,
    set_cover,
    start,
    three_rooms,
)


def by_id(data: dict[str, Any]) -> dict[str, dict[str, Any]]:
    return {room["id"]: room for room in data["rooms"]}


async def next_event(client) -> dict[str, Any]:
    msg = await client.receive_json()
    assert msg["type"] == "event", msg
    return msg["event"]


@pytest.mark.usefixtures("humid_day")
async def test_subscribe_and_room_actions(
    hass: HomeAssistant, freezer: FrozenDateTimeFactory, hass_ws_client
) -> None:
    covers = cover_mocks(hass)
    entry = make(three_rooms())
    await start(hass, entry)
    await advance(hass, freezer, 16)
    client = await hass_ws_client(hass)

    await client.send_json_auto_id({"type": "airing/subscribe", "language": "fr"})
    result = await client.receive_json()
    assert result["success"]
    data = await next_event(client)
    assert data["entry_id"] == entry.entry_id
    assert data["language"] == "fr"
    rooms = by_id(data)
    assert [r["name"] for r in data["rooms"]] == ["Bedroom", "Living room", "Office"]
    assert rooms["room0"]["opportunity"]
    assert rooms["room0"]["advice"] == "open_to_dry"
    assert rooms["room0"]["reason_text"].startswith("assécher (")
    assert rooms["room0"]["has_humidity"]
    assert rooms["room0"]["can_ok"]
    assert not rooms["room0"]["can_open"]
    assert not rooms["room0"]["covers"]
    assert rooms["room2"]["covers"]
    assert rooms["room2"]["window_mode"] == "notify"
    assert rooms["room2"]["can_open"]
    assert not rooms["room2"]["can_close"]
    assert data["house"]["suspend_entity"].startswith("switch.")
    assert not data["house"]["night_cooling"]["available"]
    assert data["journal"]["entries"] == []

    # Ok on the bedroom: no more Ok for it, pushed to the card.
    await client.send_json_auto_id(
        {"type": "airing/room_action", "room_id": "room0", "action": "ok"}
    )
    assert (await client.receive_json())["success"]
    await advance(hass, freezer, 0.05)
    rooms = by_id(await next_event(client))
    assert not rooms["room0"]["can_ok"]
    assert rooms["room1"]["can_ok"]

    # Open on the office: its motorized window opens.
    await client.send_json_auto_id(
        {"type": "airing/room_action", "room_id": "room2", "action": "open"}
    )
    assert (await client.receive_json())["success"]
    assert covers["open_cover"] or covers["set_cover_position"]

    # Unknown room
    await client.send_json_auto_id(
        {"type": "airing/room_action", "room_id": "nope", "action": "ok"}
    )
    msg = await client.receive_json()
    assert not msg["success"]
    assert msg["error"]["code"] == "unknown_room"


@pytest.mark.usefixtures("humid_day")
async def test_open_refused_in_the_rain(
    hass: HomeAssistant, freezer: FrozenDateTimeFactory, hass_ws_client
) -> None:
    covers = cover_mocks(hass)
    entry = make(three_rooms())
    await start(hass, entry)
    set_outdoor(hass, rain=True)
    await advance(hass, freezer, 1)
    client = await hass_ws_client(hass)
    await client.send_json_auto_id(
        {"type": "airing/room_action", "room_id": "room2", "action": "open"}
    )
    msg = await client.receive_json()
    assert not msg["success"]
    assert msg["error"]["code"] == "unsafe_to_open"
    assert not covers["open_cover"]
    assert not covers["set_cover_position"]

    # A room without motorized window cannot be opened.
    await client.send_json_auto_id(
        {"type": "airing/room_action", "room_id": "room0", "action": "open"}
    )
    msg = await client.receive_json()
    assert msg["error"]["code"] == "no_motorized_window"


@pytest.fixture
def day(freezer: FrozenDateTimeFactory) -> None:
    # Before the websocket client's access token is made.
    freezer.move_to(DAY)


@pytest.mark.usefixtures("day")
async def test_automatic_room_and_window_mode(
    hass: HomeAssistant, freezer: FrozenDateTimeFactory, hass_ws_client
) -> None:
    set_outdoor(hass, temperature=12)
    set_room(hass, 0, humidity=70)
    set_cover(hass, ROOF, 0)
    set_room(hass, 1, temperature=22)
    hass.states.async_remove("sensor.room1_humidity")
    cover_mocks(hass)
    landing = {**room_data("Landing", 1), "humidity": [], "openings": []}
    entry = make([auto_room(), landing])
    await start(hass, entry)
    await advance(hass, freezer, 3)
    await advance(hass, freezer, 16)
    set_cover(hass, ROOF, 40)
    await advance(hass, freezer, 1)

    client = await hass_ws_client(hass)
    await client.send_json_auto_id({"type": "airing/card_data", "language": "en"})
    msg = await client.receive_json()
    assert msg["success"]
    rooms = by_id(msg["result"])
    bedroom = rooms["room0"]
    assert bedroom["window_mode"] == "automatic"
    assert bedroom["automatic"]["position"] == 40
    assert bedroom["automatic"]["reasons"] == ["dry"]
    assert bedroom["automatic"]["closes_at"]
    assert bedroom["automatic"]["windows"] == ["Bedroom Roof"]
    assert bedroom["can_close"]
    # An automatic room is not proposed: no Ok, no Open.
    assert not bedroom["can_ok"]
    assert not bedroom["can_open"]
    landing_data = rooms["room1"]
    assert not landing_data["has_humidity"]
    assert landing_data["humidity"] is None
    assert landing_data["absolute_humidity"] is None
    assert landing_data["excess"] is None
    assert landing_data["temperature"] == 22

    # Close from the card: the room lets its windows go.
    await client.send_json_auto_id(
        {"type": "airing/room_action", "room_id": "room0", "action": "close"}
    )
    assert (await client.receive_json())["success"]
    coordinator = entry.runtime_data
    assert "room0" not in coordinator.auto

    # Window mode from the card, saved in the room settings.
    await client.send_json_auto_id(
        {"type": "airing/set_window_mode", "room_id": "room0", "mode": "off"}
    )
    assert (await client.receive_json())["success"]
    await hass.async_block_till_done()
    assert entry.subentries["room0"].data["window_mode"] == "off"
    assert coordinator.rooms["room0"].window_mode == "off"

    # Not for a room without motorized window.
    await client.send_json_auto_id(
        {"type": "airing/set_window_mode", "room_id": "room1", "mode": "automatic"}
    )
    assert not (await client.receive_json())["success"]


@pytest.mark.usefixtures("day")
async def test_journal_marks_automatic_openings(
    hass: HomeAssistant, freezer: FrozenDateTimeFactory, hass_ws_client
) -> None:
    set_outdoor(hass, temperature=12)
    set_room(hass, 0, humidity=70)
    set_cover(hass, ROOF, 0)
    cover_mocks(hass)
    entry = make([auto_room()])
    await start(hass, entry)
    await advance(hass, freezer, 3)
    await advance(hass, freezer, 16)
    set_cover(hass, ROOF, 40)
    await advance(hass, freezer, 10)
    set_cover(hass, ROOF, 0)
    await advance(hass, freezer, 1)

    client = await hass_ws_client(hass)
    await client.send_json_auto_id({"type": "airing/card_data"})
    data = (await client.receive_json())["result"]
    openings = [e for e in data["journal"]["entries"] if e["type"] == "opening"]
    assert len(openings) == 1
    assert openings[0]["automatic"]
    assert openings[0]["room"] == "Bedroom"


async def test_not_loaded(hass: HomeAssistant, hass_ws_client) -> None:
    assert await async_setup_component(hass, "airing", {})
    client = await hass_ws_client(hass)
    await client.send_json_auto_id({"type": "airing/card_data"})
    msg = await client.receive_json()
    assert msg["error"]["code"] == "not_loaded"
    await client.send_json_auto_id({"type": "airing/subscribe"})
    assert (await client.receive_json())["success"]
    assert (await next_event(client)) == {"loaded": False}


async def test_card_module_served(
    hass: HomeAssistant, hass_client, freezer: FrozenDateTimeFactory
) -> None:
    assert await async_setup_component(hass, "http", {})
    assert await async_setup_component(hass, "airing", {})
    url = f"/airing_static/{card_hash()}/{CARD_FILE}"
    client = await hass_client()
    response = await client.get(url)
    assert response.status == 200
    body = await response.text()
    assert 'customElements.define("airing-card"' in body
    assert hass.data["airing_card_url"] == url
