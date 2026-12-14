"""Tests of the psychrometric helpers."""

import pytest

from custom_components.airing import calc


def test_absolute_humidity() -> None:
    assert calc.absolute_humidity(20, 50) == pytest.approx(8.63, abs=0.05)
    assert calc.absolute_humidity(0, 100) == pytest.approx(4.85, abs=0.05)


def test_dew_point() -> None:
    assert calc.dew_point(20, 50) == pytest.approx(9.3, abs=0.1)
    assert calc.dew_point(20, 0) < -40


def test_mean_with_fallback() -> None:
    assert calc.mean([20, 22]) == 21
    assert calc.mean([None, 22]) == 22
    assert calc.mean([None, None]) is None
    assert calc.mean([]) is None


def test_fahrenheit() -> None:
    assert calc.fahrenheit_to_celsius(68) == pytest.approx(20)
