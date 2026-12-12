from datetime import datetime

import pytest

from thermohome.schedule import DaySchedule, TimeSlot, hour_of_day, should_heat

BOUNDS = [6.0, 8.5, 11.0, 14.0, 17.0, 22.5]
MONDAY = DaySchedule.from_bounds(1, 20.0, BOUNDS)


def at(hour, minute=0):
    return datetime(2026, 12, 14, hour, minute)  # a Monday


def test_hour_of_day():
    assert hour_of_day(at(7, 45)) == 7.75


@pytest.mark.parametrize(
    ("hour", "minute", "expected"),
    [(5, 59, False), (6, 0, True), (8, 29, True), (8, 30, False), (12, 0, True), (23, 0, False)],
)
def test_heating_windows(hour, minute, expected):
    assert MONDAY.is_heating_time(hour_of_day(at(hour, minute))) is expected


def test_heats_only_below_target_inside_a_window():
    assert should_heat(19.0, MONDAY, at(7))
    assert not should_heat(20.5, MONDAY, at(7))
    assert not should_heat(15.0, MONDAY, at(3))


def test_hysteresis_keeps_heating_slightly_above_target():
    assert should_heat(20.2, MONDAY, at(7), currently_heating=True, hysteresis=0.3)
    assert not should_heat(20.2, MONDAY, at(7), currently_heating=False, hysteresis=0.3)
    assert not should_heat(20.4, MONDAY, at(7), currently_heating=True, hysteresis=0.3)


def test_label():
    assert MONDAY.label == "MON"


@pytest.mark.parametrize(("start", "end"), [(-1, 2), (5, 4), (20, 25), (6.25, 8)])
def test_invalid_time_slot(start, end):
    with pytest.raises(ValueError):
        TimeSlot(start, end)


def test_overlapping_slots_are_rejected():
    with pytest.raises(ValueError, match="overlap"):
        DaySchedule.from_bounds(1, 20, [6, 10, 9, 12, 17, 22])


def test_wrong_number_of_bounds():
    with pytest.raises(ValueError, match="expected 6"):
        DaySchedule.from_bounds(1, 20, [6, 10])


def test_invalid_weekday():
    with pytest.raises(ValueError, match="weekday"):
        DaySchedule.from_bounds(8, 20, BOUNDS)
