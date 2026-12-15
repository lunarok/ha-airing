"""Switches of the Airing integration."""

from __future__ import annotations

from typing import Any

from homeassistant.components.switch import SwitchEntity
from homeassistant.const import STATE_OFF, STATE_ON
from homeassistant.core import HomeAssistant
from homeassistant.helpers.entity import EntityCategory
from homeassistant.helpers.entity_platform import AddConfigEntryEntitiesCallback
from homeassistant.helpers.restore_state import RestoreEntity

from .coordinator import AiringConfigEntry, AiringCoordinator, RoomConfig
from .entity import AiringEntity, AiringRoomEntity

PARALLEL_UPDATES = 0


async def async_setup_entry(
    hass: HomeAssistant,
    entry: AiringConfigEntry,
    async_add_entities: AddConfigEntryEntitiesCallback,
) -> None:
    """Set up the switches."""
    coordinator = entry.runtime_data
    async_add_entities(
        [
            SuspendNotificationsSwitch(coordinator),
            NightCoolingSwitch(coordinator),
            HeatInSwitch(coordinator),
        ]
    )
    for room in coordinator.rooms.values():
        async_add_entities(
            [RoomTrackedSwitch(coordinator, room)], config_subentry_id=room.room_id
        )


class RoomTrackedSwitch(AiringRoomEntity, SwitchEntity, RestoreEntity):
    """Follow the room for proposals and the journal."""

    _attr_entity_category = EntityCategory.CONFIG

    def __init__(self, coordinator: AiringCoordinator, room: RoomConfig) -> None:
        """Initialize."""
        super().__init__(coordinator, room, "tracked")

    async def async_added_to_hass(self) -> None:
        """Restore the last state."""
        await super().async_added_to_hass()
        last = await self.async_get_last_state()
        if last is not None and last.state in (STATE_ON, STATE_OFF):
            self.coordinator.set_tracked(self.room.room_id, last.state == STATE_ON)

    @property
    def is_on(self) -> bool:
        """Return True when the room is followed."""
        return self.coordinator.tracked.get(self.room.room_id, True)

    async def async_turn_on(self, **kwargs: Any) -> None:
        """Follow the room."""
        self.coordinator.set_tracked(self.room.room_id, True)
        await self.coordinator.async_evaluate()

    async def async_turn_off(self, **kwargs: Any) -> None:
        """Stop following the room."""
        self.coordinator.set_tracked(self.room.room_id, False)
        await self.coordinator.async_evaluate()


class SuspendNotificationsSwitch(AiringEntity, SwitchEntity, RestoreEntity):
    """Suspend all notifications (holidays)."""

    _attr_entity_category = EntityCategory.CONFIG

    def __init__(self, coordinator: AiringCoordinator) -> None:
        """Initialize."""
        super().__init__(coordinator, "suspend_notifications")

    async def async_added_to_hass(self) -> None:
        """Restore the last state."""
        await super().async_added_to_hass()
        last = await self.async_get_last_state()
        if last is not None and last.state in (STATE_ON, STATE_OFF):
            self.coordinator.notifications_suspended = last.state == STATE_ON

    @property
    def is_on(self) -> bool:
        """Return True when notifications are suspended."""
        return self.coordinator.notifications_suspended

    async def async_turn_on(self, **kwargs: Any) -> None:
        """Suspend notifications."""
        self.coordinator.notifications_suspended = True
        await self.coordinator.async_evaluate()

    async def async_turn_off(self, **kwargs: Any) -> None:
        """Resume notifications."""
        self.coordinator.notifications_suspended = False
        await self.coordinator.async_evaluate()


class NightCoolingSwitch(AiringEntity, SwitchEntity, RestoreEntity):
    """Let the integration open and close the cooling windows at night."""

    def __init__(self, coordinator: AiringCoordinator) -> None:
        """Initialize."""
        super().__init__(coordinator, "night_cooling")

    async def async_added_to_hass(self) -> None:
        """Restore the last state (off by default)."""
        await super().async_added_to_hass()
        last = await self.async_get_last_state()
        if last is not None and last.state in (STATE_ON, STATE_OFF):
            self.coordinator.cooling_enabled = last.state == STATE_ON

    @property
    def is_on(self) -> bool:
        """Return True when the night cooling is allowed."""
        return self.coordinator.cooling_enabled

    async def async_turn_on(self, **kwargs: Any) -> None:
        """Allow the night cooling."""
        await self.coordinator.async_set_cooling_enabled(True)

    async def async_turn_off(self, **kwargs: Any) -> None:
        """Stop the night cooling: what it opened is closed."""
        await self.coordinator.async_set_cooling_enabled(False)


class HeatInSwitch(AiringEntity, SwitchEntity):
    """Report the windows letting the heat in (forgotten windows).

    Kept in the options: on for a new installation, off after an update.
    """

    _attr_entity_category = EntityCategory.CONFIG

    def __init__(self, coordinator: AiringCoordinator) -> None:
        """Initialize."""
        super().__init__(coordinator, "forgotten_heat")

    @property
    def is_on(self) -> bool:
        """Return True when the heat case is on."""
        return self.coordinator.heat_enabled

    async def async_turn_on(self, **kwargs: Any) -> None:
        """Report the windows letting the heat in."""
        await self.coordinator.async_set_heat_enabled(True)

    async def async_turn_off(self, **kwargs: Any) -> None:
        """Stop reporting them."""
        await self.coordinator.async_set_heat_enabled(False)
