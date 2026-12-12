"""Temperature unit handling. Temperatures are stored in Celsius; Fahrenheit is display only."""

from __future__ import annotations

import enum


class TemperatureUnit(str, enum.Enum):
    CELSIUS = "C"
    FAHRENHEIT = "F"

    @property
    def symbol(self) -> str:
        return f"°{self.value}"


def celsius_to_fahrenheit(celsius: float) -> float:
    return celsius * 9 / 5 + 32


def fahrenheit_to_celsius(fahrenheit: float) -> float:
    return (fahrenheit - 32) * 5 / 9


def to_display(celsius: float, unit: TemperatureUnit, decimals: int = 1) -> float:
    """Convert a Celsius value into ``unit`` for display."""
    value = celsius_to_fahrenheit(celsius) if unit is TemperatureUnit.FAHRENHEIT else celsius
    return round(value, decimals)


def from_display(value: float, unit: TemperatureUnit) -> float:
    """Convert a value entered in ``unit`` back to Celsius."""
    return fahrenheit_to_celsius(value) if unit is TemperatureUnit.FAHRENHEIT else value
