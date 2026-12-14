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
from homeassistant.const import UnitOfPressure, UnitOfTemperature, UnitOfTime
from homeassistant.core import HomeAssistant
from homeassistant.helpers.entity_platform import AddConfigEntryEntitiesCallback
from homeassistant.util import dt as dt_util

from .const import ADVICE_OPTIONS
from .coordinator import AiringConfigEntry, AiringCoordinator, RoomConfig
from .engine import OutdoorReadings, RoomReadings, RoomTracker
from .entity import AiringEntity, AiringRoomEntity, remove_stale_entities

try:
    from homeassistant.const import UnitOfRatio

    PARTS_PER_MILLION: str = UnitOfRatio.PARTS_PER_MILLION
except ImportError:  # Home Assistant before UnitOfRatio (removed in 2027.8)
    from homeassistant.const import CONCENTRATION_PARTS_PER_MILLION

    PARTS_PER_MILLION = CONCENTRATION_PARTS_PER_MILLION

PARALLEL_UPDATES = 0

ABSOLUTE_HUMIDITY_UNIT = "g/m³"


@dataclass(frozen=True, kw_only=True)
class RoomSensorDescription(SensorEntityDescription):
    """Describe a room sensor."""

    value_fn: Callable[[AiringCoordinator, RoomTracker], Any]
    attr_fn: Callable[[RoomTracker], dict[str, Any]] | None = None
    # Not created for a room with temperature sensors only.
    needs_humidity: bool = False
    # Only created for a room with CO2 sensors.
    needs_co2: bool = False


def _rounded(value: float | None, digits: int = 2) -> float | None:
    return None if value is None else round(value, digits)


ROOM_SENSORS: tuple[RoomSensorDescription, ...] = (
    RoomSensorDescription(
        key="advice",
        translation_key="advice",
        device_class=SensorDeviceClass.ENUM,
        options=ADVICE_OPTIONS,
        value_fn=lambda c, t: t.advice,
        attr_fn=lambda t: {"close_reason": t.close_reason},
    ),
    RoomSensorDescription(
        key="absolute_humidity",
        translation_key="absolute_humidity",
        needs_humidity=True,
        native_unit_of_measurement=ABSOLUTE_HUMIDITY_UNIT,
        state_class=SensorStateClass.MEASUREMENT,
        suggested_display_precision=1,
        value_fn=lambda c, t: _rounded(t.readings.absolute_humidity),
    ),
    RoomSensorDescription(
        key="humidity_excess",
        translation_key="humidity_excess",
        needs_humidity=True,
        native_unit_of_measurement=ABSOLUTE_HUMIDITY_UNIT,
        state_class=SensorStateClass.MEASUREMENT,
        suggested_display_precision=1,
        value_fn=lambda c, t: _rounded(t.readings.excess(c.outdoor)),
    ),
    RoomSensorDescription(
        key="dew_point",
        translation_key="dew_point",
        needs_humidity=True,
        device_class=SensorDeviceClass.TEMPERATURE,
        native_unit_of_measurement=UnitOfTemperature.CELSIUS,
        state_class=SensorStateClass.MEASUREMENT,
        suggested_display_precision=1,
        value_fn=lambda c, t: _rounded(t.readings.dew_point),
    ),
    RoomSensorDescription(
        key="co2",
        translation_key="co2",
        needs_co2=True,
        device_class=SensorDeviceClass.CO2,
        native_unit_of_measurement=PARTS_PER_MILLION,
        state_class=SensorStateClass.MEASUREMENT,
        suggested_display_precision=0,
        value_fn=lambda c, t: _rounded(t.readings.co2, 0),
    ),
    RoomSensorDescription(
        key="openings_today",
        translation_key="openings_today",
        state_class=SensorStateClass.TOTAL_INCREASING,
        value_fn=lambda c, t: c.counters(t.room_id)["openings"],
    ),
    RoomSensorDescription(
        key="useful_openings_today",
        translation_key="useful_openings_today",
        state_class=SensorStateClass.TOTAL_INCREASING,
        value_fn=lambda c, t: c.counters(t.room_id)["useful_openings"],
    ),
    RoomSensorDescription(
        key="minutes_open_today",
        translation_key="minutes_open_today",
        device_class=SensorDeviceClass.DURATION,
        native_unit_of_measurement=UnitOfTime.MINUTES,
        state_class=SensorStateClass.TOTAL_INCREASING,
        value_fn=lambda c, t: c.counters(t.room_id)["minutes_open"],
    ),
    RoomSensorDescription(
        key="missed_today",
        translation_key="missed_today",
        state_class=SensorStateClass.TOTAL_INCREASING,
        value_fn=lambda c, t: c.counters(t.room_id)["missed"],
    ),
    RoomSensorDescription(
        key="last_drop",
        translation_key="last_drop",
        needs_humidity=True,
        native_unit_of_measurement=ABSOLUTE_HUMIDITY_UNIT,
        suggested_display_precision=1,
        value_fn=lambda c, t: c.counters(t.room_id)["last_drop"],
    ),
)


@dataclass(frozen=True, kw_only=True)
class ComfortDescription(SensorEntityDescription):
    """Describe a comfort value (computed from temperature and humidity)."""

    attribute: str | None = None


def _temperature(key: str, *, enabled: bool = True) -> ComfortDescription:
    return ComfortDescription(
        key=key,
        translation_key=key,
        device_class=SensorDeviceClass.TEMPERATURE,
        native_unit_of_measurement=UnitOfTemperature.CELSIUS,
        state_class=SensorStateClass.MEASUREMENT,
        suggested_display_precision=1,
        entity_registry_enabled_default=enabled,
    )


def _perception(
    key: str, options: list[str], attribute: str | None = None, *, enabled: bool
) -> ComfortDescription:
    return ComfortDescription(
        key=key,
        translation_key=key,
        device_class=SensorDeviceClass.ENUM,
        options=options,
        attribute=attribute,
        entity_registry_enabled_default=enabled,
    )


_SCHARLAU = [
    "outside_calculable_range",
    "comfortable",
    "slightly_uncomfortable",
    "moderately_uncomfortable",
    "highly_uncomfortable",
]

# The values of the Thermal Comfort integration. The most useful ones are
# enabled; the others can be enabled from the entity settings.
COMFORT_SENSORS: tuple[ComfortDescription, ...] = (
    _perception(
        "dew_point_perception",
        [
            "dry",
            "very_comfortable",
            "comfortable",
            "ok_but_humid",
            "somewhat_uncomfortable",
            "quite_uncomfortable",
            "extremely_uncomfortable",
            "severely_high",
        ],
        enabled=True,
    ),
    _temperature("frost_point"),
    _perception(
        "frost_risk", ["no_risk", "unlikely", "probable", "high"], enabled=True
    ),
    _temperature("heat_index"),
    ComfortDescription(
        key="humidex",
        translation_key="humidex",
        state_class=SensorStateClass.MEASUREMENT,
        suggested_display_precision=1,
    ),
    _perception(
        "humidex_perception",
        [
            "comfortable",
            "noticeable_discomfort",
            "evident_discomfort",
            "great_discomfort",
            "dangerous_discomfort",
            "heat_stroke",
        ],
        enabled=True,
    ),
    _perception(
        "relative_strain_perception",
        [
            "outside_calculable_range",
            "comfortable",
            "slight_discomfort",
            "discomfort",
            "significant_discomfort",
            "extreme_discomfort",
        ],
        "relative_strain_index",
        enabled=False,
    ),
    _perception(
        "summer_scharlau_perception",
        _SCHARLAU,
        "summer_scharlau_index",
        enabled=False,
    ),
    _perception(
        "winter_scharlau_perception",
        _SCHARLAU,
        "winter_scharlau_index",
        enabled=False,
    ),
    _temperature("summer_simmer_index", enabled=False),
    _perception(
        "summer_simmer_perception",
        [
            "cool",
            "slightly_cool",
            "comfortable",
            "slightly_warm",
            "increasing_discomfort",
            "extremely_warm",
            "danger_of_heatstroke",
            "extreme_danger_of_heatstroke",
            "circulatory_collapse_imminent",
        ],
        enabled=False,
    ),
    _temperature("wet_bulb_temperature", enabled=False),
    _temperature("thoms_discomfort_index", enabled=False),
    _perception(
        "thoms_discomfort_perception",
        [
            "no_discomfort",
            "less_than_half",
            "more_than_half",
            "most",
            "everyone",
            "dangerous",
        ],
        enabled=False,
    ),
    ComfortDescription(
        key="humidity_ratio",
        translation_key="humidity_ratio",
        native_unit_of_measurement="g/kg",
        state_class=SensorStateClass.MEASUREMENT,
        suggested_display_precision=1,
        entity_registry_enabled_default=False,
    ),
    ComfortDescription(
        key="moist_air_enthalpy",
        translation_key="moist_air_enthalpy",
        native_unit_of_measurement="kJ/kg",
        state_class=SensorStateClass.MEASUREMENT,
        suggested_display_precision=1,
        entity_registry_enabled_default=False,
    ),
    ComfortDescription(
        key="vapor_pressure_deficit",
        translation_key="vapor_pressure_deficit",
        device_class=SensorDeviceClass.PRESSURE,
        native_unit_of_measurement=UnitOfPressure.KPA,
        state_class=SensorStateClass.MEASUREMENT,
        suggested_display_precision=2,
        entity_registry_enabled_default=False,
    ),
)

OUTDOOR_DEW_POINT = _temperature("dew_point")


async def async_setup_entry(
    hass: HomeAssistant,
    entry: AiringConfigEntry,
    async_add_entities: AddConfigEntryEntitiesCallback,
) -> None:
    """Set up the sensors."""
    coordinator = entry.runtime_data
    async_add_entities(
        [
            OutdoorAbsoluteHumiditySensor(coordinator),
            FloorTemperatureSensor(coordinator),
            *(
                OutdoorComfortSensor(coordinator, description)
                for description in (OUTDOOR_DEW_POINT, *COMFORT_SENSORS)
            ),
        ]
    )
    for room in coordinator.rooms.values():
        entities: list[SensorEntity] = [
            AiringRoomSensor(coordinator, room, description)
            for description in ROOM_SENSORS
            if (room.has_humidity or not description.needs_humidity)
            and (room.has_co2 or not description.needs_co2)
        ]
        if not room.has_co2:
            # CO2 removed from the room (or never set): no stale entity.
            remove_stale_entities(
                hass, "sensor", room, [d.key for d in ROOM_SENSORS if d.needs_co2]
            )
        if room.has_humidity:
            entities.extend(
                RoomComfortSensor(coordinator, room, description)
                for description in COMFORT_SENSORS
            )
        else:
            # Humidity removed from the room: its values are gone.
            remove_stale_entities(
                hass,
                "sensor",
                room,
                [
                    *(d.key for d in ROOM_SENSORS if d.needs_humidity),
                    *(d.key for d in COMFORT_SENSORS),
                ],
            )
        if room.covers:
            entities.append(TimeToCloseSensor(coordinator, room))
        else:
            remove_stale_entities(hass, "sensor", room, ["time_to_close"])
        async_add_entities(entities, config_subentry_id=room.room_id)


def _comfort_value(
    readings: RoomReadings | OutdoorReadings, description: ComfortDescription
) -> Any:
    value = readings.comfort.get(description.key)
    if isinstance(value, float):
        return round(value, 2)
    return value


def _comfort_attributes(
    readings: RoomReadings | OutdoorReadings, description: ComfortDescription
) -> dict[str, Any] | None:
    if description.attribute is None:
        return None
    value = readings.comfort.get(description.attribute)
    return {description.attribute: _rounded(value)}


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

    @property
    def extra_state_attributes(self) -> dict[str, Any] | None:
        """Return the attributes."""
        if self.entity_description.attr_fn is None:
            return None
        return self.entity_description.attr_fn(self.tracker)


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


class RoomComfortSensor(AiringRoomEntity, SensorEntity):
    """A comfort value of a room."""

    entity_description: ComfortDescription

    def __init__(
        self,
        coordinator: AiringCoordinator,
        room: Any,
        description: ComfortDescription,
    ) -> None:
        """Initialize."""
        super().__init__(coordinator, room, description.key)
        self.entity_description = description

    @property
    def native_value(self) -> Any:
        """Return the value."""
        return _comfort_value(self.tracker.readings, self.entity_description)

    @property
    def extra_state_attributes(self) -> dict[str, Any] | None:
        """Return the index behind a perception."""
        return _comfort_attributes(self.tracker.readings, self.entity_description)


class OutdoorComfortSensor(AiringEntity, SensorEntity):
    """A comfort value of the outdoor air."""

    entity_description: ComfortDescription

    def __init__(
        self, coordinator: AiringCoordinator, description: ComfortDescription
    ) -> None:
        """Initialize."""
        super().__init__(coordinator, f"outdoor_{description.key}")
        self.entity_description = description

    @property
    def native_value(self) -> Any:
        """Return the value."""
        return _comfort_value(self.coordinator.outdoor, self.entity_description)

    @property
    def extra_state_attributes(self) -> dict[str, Any] | None:
        """Return the index behind a perception."""
        return _comfort_attributes(self.coordinator.outdoor, self.entity_description)


class FloorTemperatureSensor(AiringEntity, SensorEntity):
    """Average temperature used by the night cooling."""

    _attr_device_class = SensorDeviceClass.TEMPERATURE
    _attr_native_unit_of_measurement = UnitOfTemperature.CELSIUS
    _attr_state_class = SensorStateClass.MEASUREMENT
    _attr_suggested_display_precision = 1

    def __init__(self, coordinator: AiringCoordinator) -> None:
        """Initialize."""
        super().__init__(coordinator, "cooling_temperature")

    @property
    def native_value(self) -> float | None:
        """Return the value."""
        return _rounded(self.coordinator.floor_temperature)


class TimeToCloseSensor(AiringRoomEntity, SensorEntity):
    """Minutes before the room closes what it opened (maximum duration)."""

    _attr_device_class = SensorDeviceClass.DURATION
    _attr_native_unit_of_measurement = UnitOfTime.MINUTES

    def __init__(self, coordinator: AiringCoordinator, room: RoomConfig) -> None:
        """Initialize."""
        super().__init__(coordinator, room, "time_to_close")

    @property
    def native_value(self) -> int | None:
        """Return the minutes left, None without an automatic opening."""
        closes_at = self.coordinator.closes_at(self.room.room_id)
        if closes_at is None:
            return None
        seconds = (closes_at - dt_util.utcnow()).total_seconds()
        return max(0, round(seconds / 60))
