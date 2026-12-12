import pytest

from thermohome.units import (
    TemperatureUnit,
    celsius_to_fahrenheit,
    fahrenheit_to_celsius,
    from_display,
    to_display,
)


@pytest.mark.parametrize(("celsius", "fahrenheit"), [(0, 32), (100, 212), (-40, -40), (20, 68)])
def test_conversions(celsius, fahrenheit):
    assert celsius_to_fahrenheit(celsius) == pytest.approx(fahrenheit)
    assert fahrenheit_to_celsius(fahrenheit) == pytest.approx(celsius)


def test_display_round_trip():
    assert to_display(19.5, TemperatureUnit.FAHRENHEIT) == 67.1
    assert to_display(19.55, TemperatureUnit.CELSIUS) == 19.6
    assert from_display(68, TemperatureUnit.FAHRENHEIT) == pytest.approx(20)
    assert from_display(20, TemperatureUnit.CELSIUS) == 20


def test_symbol():
    assert TemperatureUnit.CELSIUS.symbol == "°C"
