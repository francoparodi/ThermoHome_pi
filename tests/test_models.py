from thermohome.models import DEFAULT_TARGET_CELSIUS, Settings, load_week, save_week
from thermohome.schedule import DaySchedule
from thermohome.units import TemperatureUnit


def test_settings_are_created_with_defaults(app):
    settings = Settings.get()
    assert settings.id == 1
    assert settings.temperature_unit is TemperatureUnit.CELSIUS
    assert Settings.get() is settings


def test_week_is_created_with_defaults(app):
    week = load_week()
    assert [day.weekday for day in week] == list(range(1, 8))
    assert all(day.target_celsius == DEFAULT_TARGET_CELSIUS for day in week)


def test_save_and_reload_week(app):
    week = [DaySchedule.from_bounds(d, 18.0 + d, [5, 7, 12, 13, 18, 23]) for d in range(1, 8)]
    save_week(week)
    assert load_week() == week
