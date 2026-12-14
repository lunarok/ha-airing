"""Pure psychrometric helpers (no Home Assistant import)."""

from __future__ import annotations

from collections.abc import Iterable
import math

# Magnus coefficients (Sonntag 1990), valid from -45 °C to 60 °C over water.
_MAGNUS_A = 17.62
_MAGNUS_B = 243.12
_SATURATION_HPA = 6.112
# Molar mass of water / universal gas constant, scaled to give g/m³ from hPa.
_WATER_FACTOR = 216.74


def saturation_vapor_pressure(temperature: float) -> float:
    """Return the saturation vapor pressure in hPa for a temperature in °C."""
    return _SATURATION_HPA * math.exp(
        _MAGNUS_A * temperature / (_MAGNUS_B + temperature)
    )


def absolute_humidity(temperature: float, relative_humidity: float) -> float:
    """Return the absolute humidity in g/m³.

    temperature in °C, relative_humidity in % (0-100).
    """
    vapor_pressure = saturation_vapor_pressure(temperature) * relative_humidity / 100
    return _WATER_FACTOR * vapor_pressure / (273.15 + temperature)


def dew_point(temperature: float, relative_humidity: float) -> float:
    """Return the dew point in °C."""
    rh = max(relative_humidity, 0.1)
    gamma = math.log(rh / 100) + _MAGNUS_A * temperature / (_MAGNUS_B + temperature)
    return _MAGNUS_B * gamma / (_MAGNUS_A - gamma)


def mean(values: Iterable[float | None]) -> float | None:
    """Return the mean of the known values, or None when none is known.

    This gives both the average of several sensors and the fallback when one
    of them is unavailable.
    """
    known = [value for value in values if value is not None]
    if not known:
        return None
    return sum(known) / len(known)


def fahrenheit_to_celsius(value: float) -> float:
    """Convert °F to °C."""
    return (value - 32) * 5 / 9
