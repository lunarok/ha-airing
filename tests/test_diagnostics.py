"""Tests of diagnostics."""

from homeassistant.core import HomeAssistant
from pytest_homeassistant_custom_component.common import async_mock_service

from custom_components.airing.diagnostics import async_get_config_entry_diagnostics

from .conftest import make_entry


async def test_diagnostics(hass: HomeAssistant) -> None:
    async_mock_service(hass, "script", "notify_test")
    entry = make_entry(1, dashboard_link="/secret")
    entry.add_to_hass(hass)
    assert await hass.config_entries.async_setup(entry.entry_id)
    await hass.async_block_till_done()
    result = await async_get_config_entry_diagnostics(hass, entry)
    assert result["options"]["dashboard_link"] == "**REDACTED**"
    assert result["options"]["persons"] == "**REDACTED**"
    assert result["options"]["notify_action"] == "**REDACTED**"
    assert result["rooms"]["room0"]["title"] == "Bedroom"
    assert result["runtime"]["rooms"]["room0"]["advice"] is None
    assert result["runtime"]["journal_entries"] == 0
