"""Thermostat control loop: read the sensor, decide, drive the relay, notify listeners."""

from __future__ import annotations

import logging
import threading
from collections.abc import Callable
from dataclasses import dataclass
from datetime import datetime

from thermohome.hardware import Relay, Sensor
from thermohome.schedule import DaySchedule, should_heat

logger = logging.getLogger(__name__)


@dataclass(frozen=True)
class ThermostatState:
    timestamp: datetime
    temperature_celsius: float
    humidity: float
    heating: bool
    simulated: bool


@dataclass(frozen=True)
class ControlParameters:
    """The subset of the user settings the control logic depends on."""

    temperature_offset: float = 0.0
    humidity_offset: float = 0.0
    hysteresis_celsius: float = 0.0
    min_delta_celsius: float = 0.5


class Thermostat:
    """Stateful controller; one :meth:`step` per sensor reading.

    ``step`` is called both by the background loop and right after the user
    edits the schedule or the settings, so it is guarded by a lock.
    """

    def __init__(
        self, sensor: Sensor, relay: Relay, clock: Callable[[], datetime] = datetime.now
    ) -> None:
        self._sensor = sensor
        self._relay = relay
        self._clock = clock
        self._lock = threading.Lock()
        self.state: ThermostatState | None = None
        # Temperature of the last state returned for notification.
        self._notified_temperature: float | None = None

    def step(
        self, params: ControlParameters, week: list[DaySchedule], force_notify: bool = False
    ) -> ThermostatState | None:
        """Run one control cycle.

        Returns the new state when clients should be notified (first reading,
        heating switched, temperature moved by at least ``min_delta_celsius``
        since the last notification, or ``force_notify``), ``None`` otherwise.
        Comparing with the last *notified* value, not the previous reading,
        means a slow drift is still reported once it adds up.
        """
        with self._lock:
            reading = self._sensor.read()
            if reading is None:
                if self.state is None:
                    return None
                # Keep deciding on the last known temperature.
                temperature, humidity = self.state.temperature_celsius, self.state.humidity
            else:
                temperature = round(reading.temperature_celsius + params.temperature_offset, 1)
                humidity = round(reading.humidity + params.humidity_offset, 1)

            now = self._clock()
            today = week[now.isoweekday() - 1]
            heating = should_heat(
                temperature,
                today,
                now,
                currently_heating=self._relay.is_on,
                hysteresis=params.hysteresis_celsius,
            )
            self._relay.set(heating)

            previous = self.state
            self.state = ThermostatState(
                now, temperature, humidity, heating, self._sensor.simulated
            )

            notify = (
                force_notify
                or previous is None
                or self._notified_temperature is None
                or previous.heating != heating
                or abs(self._notified_temperature - temperature) >= params.min_delta_celsius
            )
            if not notify:
                return None
            self._notified_temperature = temperature
            return self.state
