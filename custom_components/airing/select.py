"""Selects of the Airing integration."""

from __future__ import annotations

from homeassistant.components.select import SelectEntity
from homeassistant.core import HomeAssistant
from homeassistant.helpers.entity import EntityCategory
from homeassistant.helpers.entity_platform import AddConfigEntryEntitiesCallback

from .const import WINDOW_MODES
from .coordinator import AiringConfigEntry, AiringCoordinator, RoomConfig
from .entity import AiringRoomEntity, remove_stale_entities

PARALLEL_UPDATES = 0

WINDOW_KEYS = ("window_mode",)


async def async_setup_entry(
    hass: HomeAssistant,
    entry: AiringConfigEntry,
    async_add_entities: AddConfigEntryEntitiesCallback,
) -> None:
    """Set up the selects."""
    coordinator = entry.runtime_data
    for room in coordinator.rooms.values():
        if not room.covers:
            remove_stale_entities(hass, "select", room, WINDOW_KEYS)
            continue
        async_add_entities(
            [WindowModeSelect(coordinator, room)], config_subentry_id=room.room_id
        )


class WindowModeSelect(AiringRoomEntity, SelectEntity):
    """How the room uses its motorized windows: notify, automatic or off."""

    _attr_entity_category = EntityCategory.CONFIG
    _attr_options = WINDOW_MODES

    def __init__(self, coordinator: AiringCoordinator, room: RoomConfig) -> None:
        """Initialize."""
        super().__init__(coordinator, room, "window_mode")

    @property
    def current_option(self) -> str:
        """Return the mode."""
        return self.coordinator.rooms[self.room.room_id].window_mode

    async def async_select_option(self, option: str) -> None:
        """Change the mode (saved in the room's settings)."""
        await self.coordinator.async_set_window_mode(self.room.room_id, option)
