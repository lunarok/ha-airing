"""Base entities."""

from __future__ import annotations

from homeassistant.helpers.device_registry import DeviceEntryType, DeviceInfo
from homeassistant.helpers.update_coordinator import CoordinatorEntity

from .const import DOMAIN
from .coordinator import AiringCoordinator, RoomConfig
from .engine import RoomTracker


class AiringEntity(CoordinatorEntity[AiringCoordinator]):
    """Entity of the house device."""

    _attr_has_entity_name = True

    def __init__(self, coordinator: AiringCoordinator, key: str) -> None:
        """Initialize."""
        super().__init__(coordinator)
        entry_id = coordinator.config_entry.entry_id
        self._attr_translation_key = key
        self._attr_unique_id = f"{entry_id}_{key}"
        self._attr_device_info = DeviceInfo(
            identifiers={(DOMAIN, entry_id)},
            translation_key="house",
            entry_type=DeviceEntryType.SERVICE,
        )


class AiringRoomEntity(CoordinatorEntity[AiringCoordinator]):
    """Entity of a room device."""

    _attr_has_entity_name = True

    def __init__(
        self, coordinator: AiringCoordinator, room: RoomConfig, key: str
    ) -> None:
        """Initialize."""
        super().__init__(coordinator)
        self.room = room
        self._attr_translation_key = key
        self._attr_unique_id = f"{room.room_id}_{key}"
        self._attr_device_info = DeviceInfo(
            identifiers={(DOMAIN, room.room_id)},
            name=room.name,
            entry_type=DeviceEntryType.SERVICE,
        )

    @property
    def tracker(self) -> RoomTracker:
        """Return the room tracker."""
        return self.coordinator.trackers[self.room.room_id]
