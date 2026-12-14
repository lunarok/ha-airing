"""Binary sensors of the Airing integration."""

from __future__ import annotations

from typing import Any

from homeassistant.components.binary_sensor import (
    BinarySensorDeviceClass,
    BinarySensorEntity,
)
from homeassistant.core import HomeAssistant
from homeassistant.helpers.entity_platform import AddConfigEntryEntitiesCallback

from .coordinator import AiringConfigEntry, AiringCoordinator, RoomConfig
from .entity import AiringEntity, AiringRoomEntity

PARALLEL_UPDATES = 0


async def async_setup_entry(
    hass: HomeAssistant,
    entry: AiringConfigEntry,
    async_add_entities: AddConfigEntryEntitiesCallback,
) -> None:
    """Set up the binary sensors."""
    coordinator = entry.runtime_data
    async_add_entities(
        [
            RainSensor(coordinator),
            SomeoneHomeSensor(coordinator),
            ForgottenWindowsSensor(coordinator),
            NightCoolingSensor(coordinator),
        ]
    )
    for room in coordinator.rooms.values():
        async_add_entities(
            [
                OpportunitySensor(coordinator, room),
                RoomOpenSensor(coordinator, room),
            ],
            config_subentry_id=room.room_id,
        )


class OpportunitySensor(AiringRoomEntity, BinarySensorEntity):
    """On when the room has an opportunity to air."""

    def __init__(self, coordinator: AiringCoordinator, room: RoomConfig) -> None:
        """Initialize."""
        super().__init__(coordinator, room, "opportunity")

    @property
    def is_on(self) -> bool:
        """Return True during an opportunity."""
        return self.tracker.active

    @property
    def extra_state_attributes(self) -> dict[str, Any]:
        """Return the reason and since when."""
        tracker = self.tracker
        reasons = tracker.active_reasons if tracker.active else tracker.reasons_now
        return {
            "reasons": reasons,
            "reason_text": self.coordinator.reason_text(tracker, reasons)
            if reasons
            else None,
            "since": tracker.active_since.isoformat() if tracker.active_since else None,
            "acknowledged": self.room.room_id
            in self.coordinator.notifications.acknowledged,
        }


class RoomOpenSensor(AiringRoomEntity, BinarySensorEntity):
    """On when one of the room's openings is open."""

    _attr_device_class = BinarySensorDeviceClass.WINDOW

    def __init__(self, coordinator: AiringCoordinator, room: RoomConfig) -> None:
        """Initialize."""
        super().__init__(coordinator, room, "open")

    @property
    def is_on(self) -> bool | None:
        """Return True when open."""
        return self.tracker.is_open

    @property
    def extra_state_attributes(self) -> dict[str, Any]:
        """Return since when."""
        since = self.tracker.open_since
        return {"since": since.isoformat() if since else None}


class RainSensor(AiringEntity, BinarySensorEntity):
    """On when it rains."""

    _attr_device_class = BinarySensorDeviceClass.MOISTURE

    def __init__(self, coordinator: AiringCoordinator) -> None:
        """Initialize."""
        super().__init__(coordinator, "rain")

    @property
    def is_on(self) -> bool:
        """Return True when it rains."""
        return self.coordinator.outdoor.raining


class SomeoneHomeSensor(AiringEntity, BinarySensorEntity):
    """On when someone is at home (who receives the proposals)."""

    _attr_device_class = BinarySensorDeviceClass.PRESENCE

    def __init__(self, coordinator: AiringCoordinator) -> None:
        """Initialize."""
        super().__init__(coordinator, "someone_home")

    @property
    def is_on(self) -> bool:
        """Return True when someone is at home."""
        return self.coordinator.someone_home

    @property
    def extra_state_attributes(self) -> dict[str, Any]:
        """Return who is at home."""
        return {"persons": list(self.coordinator.present)}


class ForgottenWindowsSensor(AiringEntity, BinarySensorEntity):
    """On when a window is forgotten open in the rain or the cold."""

    _attr_device_class = BinarySensorDeviceClass.PROBLEM

    def __init__(self, coordinator: AiringCoordinator) -> None:
        """Initialize."""
        super().__init__(coordinator, "forgotten_windows")

    @property
    def is_on(self) -> bool:
        """Return True when a window is forgotten."""
        return bool(self.coordinator.forgotten.forgotten)

    @property
    def extra_state_attributes(self) -> dict[str, Any]:
        """Return the windows and why."""
        forgotten = self.coordinator.forgotten
        return {
            "windows": sorted(forgotten.forgotten),
            "reasons": forgotten.reasons,
        }


class NightCoolingSensor(AiringEntity, BinarySensorEntity):
    """On while the night cooling has opened the windows."""

    _attr_device_class = BinarySensorDeviceClass.WINDOW

    def __init__(self, coordinator: AiringCoordinator) -> None:
        """Initialize."""
        super().__init__(coordinator, "night_cooling_active")

    @property
    def is_on(self) -> bool:
        """Return True during the night cooling."""
        return self.coordinator.cooling.active

    @property
    def extra_state_attributes(self) -> dict[str, Any]:
        """Return the windows it opened."""
        return {"windows": list(self.coordinator.cooling.opened)}
