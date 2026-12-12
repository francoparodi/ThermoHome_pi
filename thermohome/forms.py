"""Forms and parsing of the schedule editor."""

from __future__ import annotations

from collections.abc import Mapping

from flask_wtf import FlaskForm
from wtforms import DecimalField, IntegerField, SelectChoice, SelectField, SubmitField
from wtforms.validators import InputRequired, NumberRange

from thermohome.schedule import DaySchedule
from thermohome.units import TemperatureUnit, from_display

UNIT_CHOICES = [
    SelectChoice(TemperatureUnit.CELSIUS.value, "Celsius (°C)"),
    SelectChoice(TemperatureUnit.FAHRENHEIT.value, "Fahrenheit (°F)"),
]


class SettingsForm(FlaskForm):
    temperature_unit = SelectField("Temperature unit", choices=UNIT_CHOICES)
    read_interval_seconds = IntegerField(
        "Read the sensor every (seconds)", validators=[InputRequired(), NumberRange(5, 3600)]
    )
    min_delta_celsius = DecimalField(
        "Notify clients when the temperature changes by at least (°C)",
        places=1,
        validators=[InputRequired(), NumberRange(0.1, 10)],
    )
    hysteresis_celsius = DecimalField(
        "Hysteresis (°C)", places=1, validators=[InputRequired(), NumberRange(0, 3)]
    )
    temperature_offset = DecimalField(
        "Temperature correction (°C)", places=1, validators=[InputRequired(), NumberRange(-10, 10)]
    )
    humidity_offset = DecimalField(
        "Humidity correction (%)", places=0, validators=[InputRequired(), NumberRange(-30, 30)]
    )
    submit = SubmitField("Save")


def parse_week(form: Mapping[str, str], unit: TemperatureUnit) -> list[DaySchedule]:
    """Build the weekly schedule from the editor fields.

    Each day ``n`` (1-7) sends ``target-n`` (in the display unit) and
    ``slots-n``, a comma-separated list of six times in hours. Raises
    ``ValueError`` with a user-facing message on invalid input.
    """
    week = []
    for weekday in range(1, 8):
        try:
            target = from_display(float(form[f"target-{weekday}"]), unit)
            bounds = [float(value) for value in form[f"slots-{weekday}"].split(",")]
            day = DaySchedule.from_bounds(weekday, round(target, 2), bounds)
        except (KeyError, ValueError) as error:
            raise ValueError(f"Invalid schedule for day {weekday}: {error}") from error
        if not 5 <= day.target_celsius <= 30:
            raise ValueError(f"Target temperature for {day.label} must be between 5 and 30 °C")
        week.append(day)
    return week
