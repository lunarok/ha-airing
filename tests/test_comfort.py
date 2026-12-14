"""Tests of the comfort values (Thermal Comfort replacements)."""

from __future__ import annotations

from homeassistant.core import HomeAssistant
from homeassistant.helpers import entity_registry as er
import pytest
from pytest_homeassistant_custom_component.common import async_mock_service

from custom_components.airing import calc
from custom_components.airing.const import DOMAIN

from .conftest import make_entry, set_home, set_outdoor, set_room


def test_comfort_values() -> None:
    hot = calc.comfort(30, 60)
    assert hot["dew_point"] == pytest.approx(21.4, abs=0.2)
    assert hot["dew_point_perception"] == "quite_uncomfortable"
    assert hot["heat_index"] == pytest.approx(32.8, abs=0.5)
    assert hot["humidex"] == pytest.approx(38.8, abs=0.5)
    assert hot["humidex_perception"] == "evident_discomfort"
    assert hot["relative_strain_perception"] == "discomfort"
    assert hot["summer_scharlau_perception"] == "highly_uncomfortable"
    assert hot["winter_scharlau_perception"] == "outside_calculable_range"
    assert hot["summer_simmer_perception"] == "extremely_warm"
    assert hot["dew_point"] <= hot["wet_bulb_temperature"] <= 30
    assert hot["thoms_discomfort_perception"] == "more_than_half"
    assert hot["humidity_ratio"] == pytest.approx(16.0, abs=0.3)
    assert hot["moist_air_enthalpy"] == pytest.approx(71, abs=1)
    assert hot["vapor_pressure_deficit"] == pytest.approx(1.7, abs=0.05)

    mild = calc.comfort(20, 50)
    assert mild["heat_index"] == pytest.approx(19.4, abs=0.5)
    assert mild["humidex_perception"] == "comfortable"
    assert mild["dew_point_perception"] == "dry"
    assert mild["frost_risk"] == "no_risk"
    assert mild["summer_simmer_perception"] == "slightly_cool"
    assert calc.summer_simmer_perception(20) == "cool"
    assert mild["relative_strain_perception"] == "outside_calculable_range"
    assert mild["thoms_discomfort_perception"] == "no_discomfort"

    assert calc.comfort(0, 90)["frost_risk"] == "high"
    assert calc.comfort(0, 30)["frost_risk"] == "unlikely"
    assert calc.comfort(3, 95)["frost_risk"] in ("probable", "no_risk")
    assert calc.comfort(3, 60)["winter_scharlau_perception"] != (
        "outside_calculable_range"
    )
    assert calc.summer_simmer_index(10, 50) == 10
    # Very dry heat and humid warmth adjust the heat index.
    assert calc.heat_index(38, 10) < calc.heat_index(38, 20)
    assert calc.heat_index(29, 90) > calc.heat_index(29, 86)
    for index, expected in (
        (55, "heat_stroke"),
        (46, "dangerous_discomfort"),
        (41, "great_discomfort"),
        (31, "noticeable_discomfort"),
    ):
        assert calc.humidex_perception(index) == expected
    assert calc.dew_point_perception(30) == "severely_high"
    assert calc.summer_simmer_perception(70) == "circulatory_collapse_imminent"
    for index, expected in (
        (33, "dangerous"),
        (30, "everyone"),
        (28, "most"),
        (22, "less_than_half"),
    ):
        assert calc.thoms_discomfort_perception(index) == expected
    for index, expected in (
        (0.5, "extreme_discomfort"),
        (0.4, "significant_discomfort"),
        (0.2, "slight_discomfort"),
        (0.1, "comfortable"),
    ):
        assert calc.relative_strain_perception(30, index) == expected
    for index, expected in (
        (-0.5, "slightly_uncomfortable"),
        (-2, "moderately_uncomfortable"),
        (1, "comfortable"),
    ):
        assert calc.summer_scharlau_perception(25, 50, index) == expected


async def test_comfort_entities(hass: HomeAssistant) -> None:
    async_mock_service(hass, "script", "notify_test")
    set_outdoor(hass, temperature=0, humidity=90)
    set_room(hass, 0, temperature=30, humidity=60)
    set_room(hass, 1)
    set_home(hass, "resident_a")
    entry = make_entry(2)
    entry.add_to_hass(hass)
    assert await hass.config_entries.async_setup(entry.entry_id)
    await hass.async_block_till_done()
    ent_reg = er.async_get(hass)

    def state(unique_id: str, domain: str = "sensor"):
        entity_id = ent_reg.async_get_entity_id(domain, DOMAIN, unique_id)
        assert entity_id, unique_id
        return hass.states.get(entity_id)

    assert state("room0_humidex_perception").state == "evident_discomfort"
    assert float(state("room0_heat_index").state) == pytest.approx(32.8, abs=0.5)
    assert state("room0_frost_risk").state == "no_risk"
    assert state(f"{entry.entry_id}_outdoor_frost_risk").state == "high"
    assert float(state(f"{entry.entry_id}_outdoor_dew_point").state) < 0
    # Rarely used values exist but are disabled until the user enables them.
    rsi = ent_reg.async_get(
        ent_reg.async_get_entity_id(
            "sensor", DOMAIN, "room0_relative_strain_perception"
        )
    )
    assert rsi.disabled_by is er.RegistryEntryDisabler.INTEGRATION

    # Unknown humidity: no comfort value.
    hass.states.async_set("sensor.room0_humidity", "unavailable")
    await hass.async_block_till_done()
    assert state("room0_heat_index").state == "unknown"


async def test_perception_attribute(hass: HomeAssistant) -> None:
    async_mock_service(hass, "script", "notify_test")
    set_outdoor(hass)
    set_room(hass, 0, temperature=30, humidity=60)
    set_home(hass, "resident_a")
    entry = make_entry(1)
    entry.add_to_hass(hass)
    ent_reg = er.async_get(hass)
    ent_reg.async_get_or_create(
        "sensor",
        DOMAIN,
        "room0_relative_strain_perception",
        config_entry=entry,
        disabled_by=None,
    )
    assert await hass.config_entries.async_setup(entry.entry_id)
    await hass.async_block_till_done()
    entity_id = ent_reg.async_get_entity_id(
        "sensor", DOMAIN, "room0_relative_strain_perception"
    )
    state = hass.states.get(entity_id)
    assert state.state == "discomfort"
    assert state.attributes["relative_strain_index"] == pytest.approx(0.28, abs=0.01)
