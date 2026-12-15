"""The Airing integration: when to air, why, and when to close."""

from __future__ import annotations

import logging

from homeassistant.const import Platform
from homeassistant.core import HomeAssistant
from homeassistant.helpers import config_validation as cv, device_registry as dr
from homeassistant.helpers.typing import ConfigType

from .card import async_register_card, async_setup_websocket
from .const import (
    CONF_FORGOTTEN_HEAT,
    CONF_NOTIFY_AWAY,
    CONF_OPENINGS,
    CONF_WINDOW_MODE,
    DOMAIN,
    SUBENTRY_ROOM,
    WINDOW_MODE_NOTIFY,
)
from .coordinator import AiringConfigEntry, AiringCoordinator
from .services import async_setup_services

_LOGGER = logging.getLogger(__name__)

PLATFORMS: list[Platform] = [
    Platform.BINARY_SENSOR,
    Platform.SELECT,
    Platform.SENSOR,
    Platform.SWITCH,
]

# 1.1: up to 0.2.x. 1.2: rooms with a window mode and "notify even away".
# 1.3: the heat case of the forgotten windows, off for older entries.
CURRENT_MINOR_VERSION = 3

CONFIG_SCHEMA = cv.config_entry_only_config_schema(DOMAIN)


async def async_setup(hass: HomeAssistant, config: ConfigType) -> bool:
    """Register the actions and the Lovelace card."""
    async_setup_services(hass)
    async_setup_websocket(hass)
    await async_register_card(hass)
    return True


async def async_setup_entry(hass: HomeAssistant, entry: AiringConfigEntry) -> bool:
    """Set up Airing from a config entry."""
    coordinator = AiringCoordinator(hass, entry)
    await coordinator.async_setup()
    entry.runtime_data = coordinator
    await coordinator.async_config_entry_first_refresh()
    await hass.config_entries.async_forward_entry_setups(entry, PLATFORMS)
    entry.async_on_unload(entry.add_update_listener(_async_reload))
    _assign_areas(hass, entry, coordinator)
    # Entities restore the room switches: evaluate again with their state.
    await coordinator.async_evaluate()
    return True


def _room_device(
    dev_reg: dr.DeviceRegistry, entry_id: str, room_id: str
) -> dr.DeviceEntry | None:
    """Return the device of a room, owned by this config entry.

    Home Assistant 2026.8 scoped device identifiers to their config entry and
    deprecated `async_get_device`; older versions only have the latter.
    """
    identifier = (DOMAIN, room_id)
    get_by_identifier = getattr(dev_reg, "async_get_device_by_identifier", None)
    if get_by_identifier is not None:
        return get_by_identifier(identifier, entry_id)
    return dev_reg.async_get_device(identifiers={identifier})


def _assign_areas(
    hass: HomeAssistant, entry: AiringConfigEntry, coordinator: AiringCoordinator
) -> None:
    """Put each room device in the area chosen for the room."""
    dev_reg = dr.async_get(hass)
    for room in coordinator.rooms.values():
        if not room.area:
            continue
        device = _room_device(dev_reg, entry.entry_id, room.room_id)
        if device is not None and device.area_id != room.area:
            dev_reg.async_update_device(device.id, area_id=room.area)


async def _async_reload(hass: HomeAssistant, entry: AiringConfigEntry) -> None:
    """Reload when options or rooms change."""
    coordinator = entry.runtime_data
    if coordinator.skip_reload:
        # Only the window mode of a room changed, already applied.
        coordinator.skip_reload = False
        return
    await hass.config_entries.async_reload(entry.entry_id)


async def async_migrate_entry(hass: HomeAssistant, entry: AiringConfigEntry) -> bool:
    """Migrate the rooms of an older version, keeping their behavior."""
    if entry.version > 1:
        # Downgraded from a future version.
        return False
    if entry.minor_version < 2:
        for subentry in list(entry.subentries.values()):
            if subentry.subentry_type != SUBENTRY_ROOM:
                continue
            data = dict(subentry.data)
            covers = [e for e in data.get(CONF_OPENINGS, []) if e.startswith("cover.")]
            data.setdefault(CONF_WINDOW_MODE, WINDOW_MODE_NOTIFY)
            # Up to 0.2, the people of a room with motorized windows were
            # notified away from home: now a setting of the room.
            data.setdefault(CONF_NOTIFY_AWAY, bool(covers))
            hass.config_entries.async_update_subentry(entry, subentry, data=data)
    if entry.minor_version < 3:
        # Up to 1.0, no window was reported for the heat: it stays so until
        # the switch is turned on. A new installation has it on.
        options = {**entry.options}
        options.setdefault(CONF_FORGOTTEN_HEAT, False)
        hass.config_entries.async_update_entry(entry, options=options)
    if entry.minor_version < CURRENT_MINOR_VERSION:
        hass.config_entries.async_update_entry(
            entry, minor_version=CURRENT_MINOR_VERSION
        )
        _LOGGER.debug("Airing entry migrated to 1.%s", CURRENT_MINOR_VERSION)
    return True


async def async_unload_entry(hass: HomeAssistant, entry: AiringConfigEntry) -> bool:
    """Unload a config entry."""
    unloaded = await hass.config_entries.async_unload_platforms(entry, PLATFORMS)
    if unloaded:
        await entry.runtime_data.async_shutdown()
    return unloaded


async def async_remove_entry(hass: HomeAssistant, entry: AiringConfigEntry) -> None:
    """Delete the journal when the integration is removed."""
    from .journal import Journal  # noqa: PLC0415

    await Journal(hass, entry.entry_id).async_remove()
