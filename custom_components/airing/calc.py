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


# ----------------------------------------------------------------- comfort
# The comfort values below are the usual indices of thermal comfort, computed
# from the air temperature (°C) and relative humidity (%). Sources are given
# on each function. Perceptions are returned as enum keys, translated by the
# integration.

STANDARD_PRESSURE_PA = 101325.0
_FROST_RISK_ABSOLUTE_HUMIDITY = 2.8


def _to_fahrenheit(value: float) -> float:
    return value * 9 / 5 + 32


def frost_point(temperature: float, relative_humidity: float) -> float:
    """Return the frost point in °C (dew point over ice)."""
    t = temperature + 273.15
    td = dew_point(temperature, relative_humidity) + 273.15
    return (
        td + 2671.02 / (2954.61 / t + 2.193665 * math.log(t) - 13.3448) - t
    ) - 273.15


def frost_risk(temperature: float, relative_humidity: float) -> str:
    """Return the frost risk: no_risk, unlikely, probable or high."""
    absolute = absolute_humidity(temperature, relative_humidity)
    frost = frost_point(temperature, relative_humidity)
    if temperature <= 1 and frost <= 0:
        return "unlikely" if absolute <= _FROST_RISK_ABSOLUTE_HUMIDITY else "high"
    if temperature <= 4 and frost <= 0.5 and absolute > _FROST_RISK_ABSOLUTE_HUMIDITY:
        return "probable"
    return "no_risk"


def heat_index(temperature: float, relative_humidity: float) -> float:
    """Return the heat index in °C (NOAA, Rothfusz regression)."""
    f = _to_fahrenheit(temperature)
    rh = relative_humidity
    hi = 0.5 * (f + 61.0 + (f - 68.0) * 1.2 + rh * 0.094)
    if hi > 79:
        hi = (
            -42.379
            + 2.04901523 * f
            + 10.14333127 * rh
            - 0.22475541 * f * rh
            - 0.00683783 * f * f
            - 0.05481717 * rh * rh
            + 0.00122874 * f * f * rh
            + 0.00085282 * f * rh * rh
            - 0.00000199 * f * f * rh * rh
        )
        if rh < 13 and 80 <= f <= 112:
            hi -= (13 - rh) / 4 * math.sqrt((17 - abs(f - 95)) / 17)
        elif rh > 85 and 80 <= f <= 87:
            hi += (rh - 85) / 10 * (87 - f) / 5
    return fahrenheit_to_celsius(hi)


def humidex(temperature: float, relative_humidity: float) -> float:
    """Return the humidex (Environment Canada)."""
    dew = dew_point(temperature, relative_humidity)
    vapor = 6.11 * math.exp(5417.7530 * (1 / 273.16 - 1 / (dew + 273.15)))
    return temperature + 0.5555 * (vapor - 10.0)


def humidex_perception(value: float) -> str:
    """Return the perception of a humidex."""
    if value > 54:
        return "heat_stroke"
    if value >= 45:
        return "dangerous_discomfort"
    if value >= 40:
        return "great_discomfort"
    if value >= 35:
        return "evident_discomfort"
    if value >= 30:
        return "noticeable_discomfort"
    return "comfortable"


def dew_point_perception(dew: float) -> str:
    """Return how a dew point feels."""
    for limit, perception in (
        (10, "dry"),
        (13, "very_comfortable"),
        (16, "comfortable"),
        (18, "ok_but_humid"),
        (21, "somewhat_uncomfortable"),
        (24, "quite_uncomfortable"),
        (26, "extremely_uncomfortable"),
    ):
        if dew < limit:
            return perception
    return "severely_high"


def relative_strain_index(temperature: float, relative_humidity: float) -> float:
    """Return the relative strain index."""
    vapor = (
        6.112
        * 10 ** (7.5 * temperature / (237.7 + temperature))
        * relative_humidity
        / 100
    )
    return (temperature - 21) / (58 - vapor)


def relative_strain_perception(temperature: float, index: float) -> str:
    """Return the perception of a relative strain index (26 to 35 °C)."""
    if temperature < 26 or temperature > 35:
        return "outside_calculable_range"
    if index >= 0.45:
        return "extreme_discomfort"
    if index >= 0.35:
        return "significant_discomfort"
    if index >= 0.25:
        return "discomfort"
    if index >= 0.15:
        return "slight_discomfort"
    return "comfortable"


def _scharlau_perception(index: float) -> str:
    if index <= -3:
        return "highly_uncomfortable"
    if index <= -1:
        return "moderately_uncomfortable"
    if index < 0:
        return "slightly_uncomfortable"
    return "comfortable"


def summer_scharlau_index(temperature: float, relative_humidity: float) -> float:
    """Return the summer Scharlau index (critical temperature minus air)."""
    critical = -17.089 * math.log(max(relative_humidity, 0.1)) + 94.979
    return critical - temperature


def summer_scharlau_perception(
    temperature: float, relative_humidity: float, index: float
) -> str:
    """Return the summer Scharlau perception (17 to 39 °C, from 30 %)."""
    if temperature < 17 or temperature > 39 or relative_humidity < 30:
        return "outside_calculable_range"
    return _scharlau_perception(index)


def winter_scharlau_index(temperature: float, relative_humidity: float) -> float:
    """Return the winter Scharlau index (air minus critical temperature)."""
    critical = -0.0003 * relative_humidity**2 + 0.1497 * relative_humidity - 7.7133
    return temperature - critical


def winter_scharlau_perception(
    temperature: float, relative_humidity: float, index: float
) -> str:
    """Return the winter Scharlau perception (-5 to 6 °C, from 40 %)."""
    if temperature < -5 or temperature > 6 or relative_humidity < 40:
        return "outside_calculable_range"
    return _scharlau_perception(index)


def summer_simmer_index(temperature: float, relative_humidity: float) -> float:
    """Return the summer simmer index in °C."""
    f = _to_fahrenheit(temperature)
    if f < 58:
        return temperature
    si = 1.98 * (f - (0.55 - 0.0055 * relative_humidity) * (f - 58.0)) - 56.83
    return fahrenheit_to_celsius(si)


def summer_simmer_perception(index: float) -> str:
    """Return the perception of a summer simmer index."""
    for limit, perception in (
        (21.1, "cool"),
        (25.0, "slightly_cool"),
        (28.3, "comfortable"),
        (32.8, "slightly_warm"),
        (37.8, "increasing_discomfort"),
        (44.4, "extremely_warm"),
        (51.7, "danger_of_heatstroke"),
        (65.6, "extreme_danger_of_heatstroke"),
    ):
        if index < limit:
            return perception
    return "circulatory_collapse_imminent"


def wet_bulb_temperature(temperature: float, relative_humidity: float) -> float:
    """Return the wet-bulb temperature in °C (Stull 2011)."""
    t = temperature
    rh = relative_humidity
    tw = (
        t * math.atan(0.151977 * math.sqrt(rh + 8.313659))
        + math.atan(t + rh)
        - math.atan(rh - 1.676331)
        + 0.00391838 * rh**1.5 * math.atan(0.023101 * rh)
        - 4.686035
    )
    # Outside its range the formula can leave the possible values.
    return min(max(tw, dew_point(t, rh)), t)


def thoms_discomfort_index(temperature: float, relative_humidity: float) -> float:
    """Return Thom's discomfort index in °C."""
    return temperature - 0.55 * (1 - 0.01 * relative_humidity) * (temperature - 14.5)


def thoms_discomfort_perception(index: float) -> str:
    """Return the share of people who feel discomfort."""
    if index >= 32:
        return "dangerous"
    if index >= 29:
        return "everyone"
    if index >= 27:
        return "most"
    if index >= 24:
        return "more_than_half"
    if index >= 21:
        return "less_than_half"
    return "no_discomfort"


def humidity_ratio(
    temperature: float,
    relative_humidity: float,
    pressure: float = STANDARD_PRESSURE_PA,
) -> float:
    """Return the humidity ratio in g of water per kg of dry air."""
    vapor = saturation_vapor_pressure(temperature) * 100 * relative_humidity / 100
    return 621.945 * vapor / (pressure - vapor)


def moist_air_enthalpy(temperature: float, relative_humidity: float) -> float:
    """Return the enthalpy of moist air in kJ/kg (ASHRAE)."""
    ratio = humidity_ratio(temperature, relative_humidity) / 1000
    return 1.006 * temperature + ratio * (2501 + 1.86 * temperature)


def vapor_pressure_deficit(temperature: float, relative_humidity: float) -> float:
    """Return the vapor pressure deficit in kPa."""
    saturation = saturation_vapor_pressure(temperature) / 10
    return saturation * (1 - relative_humidity / 100)


def comfort(temperature: float, relative_humidity: float) -> dict[str, float | str]:
    """Return every comfort value of the air."""
    t, rh = temperature, relative_humidity
    dew = dew_point(t, rh)
    hx = humidex(t, rh)
    rsi = relative_strain_index(t, rh)
    summer = summer_scharlau_index(t, rh)
    winter = winter_scharlau_index(t, rh)
    simmer = summer_simmer_index(t, rh)
    thom = thoms_discomfort_index(t, rh)
    return {
        "dew_point": dew,
        "dew_point_perception": dew_point_perception(dew),
        "frost_point": frost_point(t, rh),
        "frost_risk": frost_risk(t, rh),
        "heat_index": heat_index(t, rh),
        "humidex": hx,
        "humidex_perception": humidex_perception(hx),
        "relative_strain_index": rsi,
        "relative_strain_perception": relative_strain_perception(t, rsi),
        "summer_scharlau_index": summer,
        "summer_scharlau_perception": summer_scharlau_perception(t, rh, summer),
        "winter_scharlau_index": winter,
        "winter_scharlau_perception": winter_scharlau_perception(t, rh, winter),
        "summer_simmer_index": simmer,
        "summer_simmer_perception": summer_simmer_perception(simmer),
        "wet_bulb_temperature": wet_bulb_temperature(t, rh),
        "thoms_discomfort_index": thom,
        "thoms_discomfort_perception": thoms_discomfort_perception(thom),
        "humidity_ratio": humidity_ratio(t, rh),
        "moist_air_enthalpy": moist_air_enthalpy(t, rh),
        "vapor_pressure_deficit": vapor_pressure_deficit(t, rh),
    }
