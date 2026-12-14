"""Sensors of the Airing integration."""

from __future__ import annotations

from collections.abc import Callable
from dataclasses import dataclass
from typing import Any

from homeassistant.components.sensor import (
    SensorDeviceClass,
    SensorEntity,
    SensorEntityDescription,
    SensorStateClass,
)
from homeassistant.const import UnitOfTemperature, UnitOfTime
from homeassistant.core import HomeAssistant
from homeassistant.helpers.entity_platform import AddConfigEntryEntitiesCallback

from .const import ADVICE_OPTIONS
from .coordinator import AiringConfigEntry, AiringCoordinator
from .engine import RoomTracker
from .entity import AiringEntity, AiringRoomEntity

PARALLEL_UPDATES = 0

ABSOLUTE_HUMIDITY_UNIT = "g/m³"


@dataclass(frozen=True, kw_only=True)
class RoomSensorDescription(SensorEntityDescription):
    """Describe a room sensor."""

    value_fn: Callable[[AiringCoordinator, RoomTracker], Any]


def _rounded(value: float | None, digits: int = 2) -> float | None:
    return None if value is None else round(value, digits)


ROOM_SENSORS: tuple[RoomSensorDescription, ...] = (
    RoomSensorDescription(
        key="advice",
        translation_key="advice",
        device_class=SensorDeviceClass.ENUM,
        options=ADVICE_OPTIONS,
        value_fn=lambda c, t: t.advice,
    ),
    RoomSensorDescription(
        key="absolute_humidity",
        translation_key="absolute_humidity",
        native_unit_of_measurement=ABSOLUTE_HUMIDITY_UNIT,
        state_class=SensorStateClass.MEASUREMENT,
        suggested_display_precision=1,
        value_fn=lambda c, t: _rounded(t.readings.absolute_humidity),
    ),
    RoomSensorDescription(
        key="humidity_excess",
        translation_key="humidity_excess",
        native_unit_of_measurement=ABSOLUTE_HUMIDITY_UNIT,
        state_class=SensorStateClass.MEASUREMENT,
        suggested_display_precision=1,
        value_fn=lambda c, t: _rounded(t.readings.excess(c.outdoor)),
    ),
    RoomSensorDescription(
        key="dew_point",
        translation_key="dew_point",
        device_class=SensorDeviceClass.TEMPERATURE,
        native_unit_of_measurement=UnitOfTemperature.CELSIUS,
        state_class=SensorStateClass.MEASUREMENT,
        suggested_display_precision=1,
        value_fn=lambda c, t: _rounded(t.readings.dew_point),
    ),
    RoomSensorDescription(
        key="openings_today",
        translation_key="openings_today",
        state_class=SensorStateClass.TOTAL,
        value_fn=lambda c, t: c.counters(t.room_id)["openings"],
    ),
    RoomSensorDescription(
        key="useful_openings_today",
        translation_key="useful_openings_today",
        state_class=SensorStateClass.TOTAL,
        value_fn=lambda c, t: c.counters(t.room_id)["useful_openings"],
    ),
    RoomSensorDescription(
        key="minutes_open_today",
        translation_key="minutes_open_today",
        device_class=SensorDeviceClass.DURATION,
        native_unit_of_measurement=UnitOfTime.MINUTES,
        state_class=SensorStateClass.TOTAL,
        value_fn=lambda c, t: c.counters(t.room_id)["minutes_open"],
    ),
    RoomSensorDescription(
        key="missed_today",
        translation_key="missed_today",
        state_class=SensorStateClass.TOTAL,
        value_fn=lambda c, t: c.counters(t.room_id)["missed"],
    ),
    RoomSensorDescription(
        key="last_drop",
        translation_key="last_drop",
        native_unit_of_measurement=ABSOLUTE_HUMIDITY_UNIT,
        suggested_display_precision=1,
        value_fn=lambda c, t: c.counters(t.room_id)["last_drop"],
    ),
)


async def async_setup_entry(
    hass: HomeAssistant,
    entry: AiringConfigEntry,
    async_add_entities: AddConfigEntryEntitiesCallback,
) -> None:
    """Set up the sensors."""
    coordinator = entry.runtime_data
    async_add_entities([OutdoorAbsoluteHumiditySensor(coordinator)])
    for room in coordinator.rooms.values():
        async_add_entities(
            [
                AiringRoomSensor(coordinator, room, description)
                for description in ROOM_SENSORS
            ],
            config_subentry_id=room.room_id,
        )


class AiringRoomSensor(AiringRoomEntity, SensorEntity):
    """A sensor of a room."""

    entity_description: RoomSensorDescription

    def __init__(
        self,
        coordinator: AiringCoordinator,
        room: Any,
        description: RoomSensorDescription,
    ) -> None:
        """Initialize."""
        super().__init__(coordinator, room, description.key)
        self.entity_description = description

    @property
    def native_value(self) -> Any:
        """Return the value."""
        return self.entity_description.value_fn(self.coordinator, self.tracker)


class OutdoorAbsoluteHumiditySensor(AiringEntity, SensorEntity):
    """Outdoor absolute humidity."""

    _attr_native_unit_of_measurement = ABSOLUTE_HUMIDITY_UNIT
    _attr_state_class = SensorStateClass.MEASUREMENT
    _attr_suggested_display_precision = 1

    def __init__(self, coordinator: AiringCoordinator) -> None:
        """Initialize."""
        super().__init__(coordinator, "outdoor_absolute_humidity")

    @property
    def native_value(self) -> float | None:
        """Return the value."""
        return _rounded(self.coordinator.outdoor.absolute_humidity)
