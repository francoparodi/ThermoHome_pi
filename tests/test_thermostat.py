from datetime import datetime

from thermohome import gpio_stub
from thermohome.hardware import Reading, Relay
from thermohome.schedule import DaySchedule
from thermohome.thermostat import ControlParameters, Thermostat

WEEK = [DaySchedule.from_bounds(d, 20.0, [6, 9, 12, 14, 17, 22]) for d in range(1, 8)]
MONDAY_7AM = datetime(2026, 12, 14, 7, 0)


class FakeSensor:
    simulated = False

    def __init__(self, *readings):
        self.readings = list(readings)

    def read(self):
        return self.readings.pop(0)


def make(*readings, now=MONDAY_7AM):
    gpio_stub.cleanup()
    relay = Relay(17)
    relay.setup()
    return Thermostat(FakeSensor(*readings), relay, clock=lambda: now), relay


def test_first_reading_is_always_notified_and_switches_heating_on():
    thermostat, relay = make(Reading(18.0, 40))
    state = thermostat.step(ControlParameters(), WEEK)
    assert state.heating
    assert relay.is_on
    assert state.temperature_celsius == 18.0


def test_offsets_are_applied():
    thermostat, _ = make(Reading(18.0, 40))
    state = thermostat.step(ControlParameters(temperature_offset=-0.5, humidity_offset=5), WEEK)
    assert state.temperature_celsius == 17.5
    assert state.humidity == 45


def test_small_changes_are_not_notified():
    thermostat, _ = make(Reading(18.0, 40), Reading(18.2, 41), Reading(18.6, 41))
    params = ControlParameters(min_delta_celsius=0.5)
    assert thermostat.step(params, WEEK) is not None
    assert thermostat.step(params, WEEK) is None
    assert thermostat.step(params, WEEK) is not None


def test_heating_switch_is_always_notified():
    thermostat, relay = make(Reading(19.9, 40), Reading(20.1, 40))
    params = ControlParameters(min_delta_celsius=5)
    thermostat.step(params, WEEK)
    state = thermostat.step(params, WEEK)
    assert state is not None
    assert not state.heating
    assert not relay.is_on


def test_failed_read_reuses_last_temperature():
    thermostat, _ = make(Reading(18.0, 40), None)
    thermostat.step(ControlParameters(), WEEK)
    assert thermostat.step(ControlParameters(), WEEK, force_notify=True).temperature_celsius == 18.0


def test_failed_first_read_does_nothing():
    thermostat, relay = make(None)
    assert thermostat.step(ControlParameters(), WEEK) is None
    assert not relay.is_on


def test_no_heating_outside_time_slots():
    thermostat, relay = make(Reading(10.0, 40), now=datetime(2026, 12, 14, 3, 0))
    assert not thermostat.step(ControlParameters(), WEEK).heating
    assert not relay.is_on
