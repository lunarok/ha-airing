"""Fixtures for the Airing tests."""

from __future__ import annotations

from collections.abc import Iterator
from typing import Any

from homeassistant.core import HomeAssistant
import pytest
from pytest_homeassistant_custom_component.common import MockConfigEntry

from custom_components.airing.const import (
    CONF_ABSOLUTE_HUMIDITY,
    CONF_HUMIDITY,
    CONF_NAME,
    CONF_NIGHT_END,
    CONF_NIGHT_MODE,
    CONF_NIGHT_START,
    CONF_NOTIFY_ACTION,
    CONF_NOTIFY_MODE,
    CONF_OPENINGS,
    CONF_OUTDOOR_HUMIDITY,
    CONF_OUTDOOR_TEMPERATURE,
    CONF_PERSONS,
    CONF_PRESENCE_ZONE,
    CONF_RAIN,
    CONF_TEMPERATURE,
    DOMAIN,
    NIGHT_MODE_TIME,
    NOTIFY_MODE_ACTION,
    SUBENTRY_ROOM,
)


@pytest.fixture(autouse=True)
def fail_on_deprecation_report(caplog: pytest.LogCaptureFixture) -> Iterator[None]:
    """Fail a test when Home Assistant reports a deprecated use by Airing.

    Home Assistant logs these reports instead of raising a ``DeprecationWarning``.
    """
    yield
    reports = [
        record.getMessage()
        for when in ("setup", "call")
        for record in caplog.get_records(when)
        if f"'{DOMAIN}'" in record.getMessage() or f" {DOMAIN}." in record.getMessage()
        if "deprecated" in record.getMessage().lower()
        or record.getMessage().startswith("Detected that custom integration")
    ]
    if reports:
        pytest.fail("Deprecated use reported:\n" + "\n".join(reports))


@pytest.fixture(autouse=True)
def auto_enable_custom_integrations(enable_custom_integrations: None) -> None:
    """Enable the custom integration in every test."""


def room_data(name: str, index: int) -> dict[str, Any]:
    """Return the data of a test room."""
    return {
        CONF_NAME: name,
        CONF_TEMPERATURE: [
            f"sensor.room{index}_temperature",
            f"sensor.room{index}_temperature_2",
        ],
        CONF_HUMIDITY: [f"sensor.room{index}_humidity"],
        CONF_ABSOLUTE_HUMIDITY: [],
        CONF_OPENINGS: [f"binary_sensor.room{index}_window"],
    }


ROOM_NAMES = ["Bedroom", "Living room", "Office", "Kitchen"]

BASE_OPTIONS: dict[str, Any] = {
    CONF_OUTDOOR_TEMPERATURE: ["sensor.outdoor_temperature"],
    CONF_OUTDOOR_HUMIDITY: ["sensor.outdoor_humidity"],
    CONF_RAIN: ["binary_sensor.rain"],
    CONF_PERSONS: ["person.resident_a", "person.resident_b"],
    CONF_PRESENCE_ZONE: "zone.home",
    CONF_NIGHT_MODE: NIGHT_MODE_TIME,
    CONF_NIGHT_START: "22:00:00",
    CONF_NIGHT_END: "07:00:00",
    CONF_NOTIFY_MODE: NOTIFY_MODE_ACTION,
    CONF_NOTIFY_ACTION: "script.notify_test",
}


def make_entry(rooms: int = 2, **options: Any) -> MockConfigEntry:
    """Return a config entry with rooms."""
    return MockConfigEntry(
        domain=DOMAIN,
        title="Airing",
        data={},
        options={**BASE_OPTIONS, **options},
        subentries_data=[
            {
                "data": room_data(ROOM_NAMES[i], i),
                "subentry_type": SUBENTRY_ROOM,
                "title": ROOM_NAMES[i],
                "unique_id": None,
                "subentry_id": f"room{i}",
            }
            for i in range(rooms)
        ],
    )


def set_outdoor(
    hass: HomeAssistant,
    temperature: float = 10,
    humidity: float = 70,
    rain: bool = False,
) -> None:
    """Set the outdoor states."""
    hass.states.async_set(
        "sensor.outdoor_temperature", str(temperature), {"unit_of_measurement": "°C"}
    )
    hass.states.async_set(
        "sensor.outdoor_humidity", str(humidity), {"unit_of_measurement": "%"}
    )
    hass.states.async_set("binary_sensor.rain", "on" if rain else "off")


def set_room(
    hass: HomeAssistant,
    index: int,
    temperature: float = 20,
    humidity: float = 50,
    window: str = "off",
) -> None:
    """Set the states of a room."""
    hass.states.async_set(
        f"sensor.room{index}_temperature",
        str(temperature),
        {"unit_of_measurement": "°C"},
    )
    hass.states.async_set(f"sensor.room{index}_temperature_2", "unavailable")
    hass.states.async_set(
        f"sensor.room{index}_humidity", str(humidity), {"unit_of_measurement": "%"}
    )
    hass.states.async_set(f"binary_sensor.room{index}_window", window)


def set_home(hass: HomeAssistant, *people: str) -> None:
    """Put these persons at home, the others away."""
    for person in ("resident_a", "resident_b"):
        hass.states.async_set(
            f"person.{person}", "home" if person in people else "not_home"
        )
    hass.states.async_set(
        "zone.home",
        str(len(people)),
        {"persons": [f"person.{p}" for p in people]},
    )
