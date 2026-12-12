"""Hardware access layer: DHT22 temperature/humidity sensor and boiler relay.

When the hardware libraries are not available (any machine that is not a
Raspberry Pi) the application falls back to a simulated sensor and to the
in-memory GPIO stub, so it can be developed and tested anywhere.
"""

from __future__ import annotations

import logging
import random
from dataclasses import dataclass
from typing import Protocol

try:
    import RPi.GPIO as GPIO

    ON_RASPBERRY_PI = True
except (ImportError, RuntimeError):  # RuntimeError: imported on a non-Pi Linux box
    from thermohome import gpio_stub as GPIO

    ON_RASPBERRY_PI = False

logger = logging.getLogger(__name__)


@dataclass(frozen=True)
class Reading:
    temperature_celsius: float
    humidity: float


class Sensor(Protocol):
    simulated: bool

    def read(self) -> Reading | None:
        """Return a reading, or ``None`` if the sensor could not be read this time."""


class Dht22Sensor:
    """DHT22 read through the Adafruit CircuitPython driver."""

    simulated = False

    def __init__(self, pin_name: str = "D4") -> None:
        import adafruit_dht
        import board

        self._device = adafruit_dht.DHT22(getattr(board, pin_name), use_pulseio=False)

    def read(self) -> Reading | None:
        try:
            temperature, humidity = self._device.temperature, self._device.humidity
        except RuntimeError as error:
            # DHT sensors fail regularly because of timing; the next read usually works.
            logger.debug("DHT22 read failed: %s", error)
            return None
        if temperature is None or humidity is None:
            return None
        return Reading(temperature, humidity)


class SimulatedSensor:
    """Random walk around a plausible indoor climate, for demos and tests."""

    simulated = True

    def __init__(self, temperature: float = 19.0, humidity: float = 50.0, seed=None) -> None:
        self._temperature = temperature
        self._humidity = humidity
        self._random = random.Random(seed)

    def read(self) -> Reading:
        self._temperature = min(
            30.0, max(10.0, self._temperature + self._random.uniform(-0.3, 0.3))
        )
        self._humidity = min(90.0, max(20.0, self._humidity + self._random.uniform(-1.0, 1.0)))
        return Reading(round(self._temperature, 1), round(self._humidity, 1))


def create_sensor(pin_name: str) -> Sensor:
    """Return the real DHT22 if its driver is available, a simulated sensor otherwise."""
    try:
        return Dht22Sensor(pin_name)
    except (ImportError, NotImplementedError, RuntimeError, AttributeError) as error:
        logger.warning("DHT22 not available (%s): using simulated readings", error)
        return SimulatedSensor()


class Relay:
    """Boiler relay on a BCM pin.

    The Songle SRD-05VDC relay board is active-low: driving the pin LOW closes
    the contact and switches the boiler on.
    """

    def __init__(self, pin: int, active_low: bool = True) -> None:
        self.pin = pin
        self._on_level = GPIO.LOW if active_low else GPIO.HIGH
        self._off_level = GPIO.HIGH if active_low else GPIO.LOW
        self.is_on = False

    def setup(self) -> None:
        GPIO.setwarnings(False)
        GPIO.setmode(GPIO.BCM)
        GPIO.setup(self.pin, GPIO.OUT, initial=self._off_level)

    def set(self, on: bool) -> None:
        if on != self.is_on:
            logger.info("Boiler %s", "ON" if on else "OFF")
        GPIO.output(self.pin, self._on_level if on else self._off_level)
        self.is_on = on

    def cleanup(self) -> None:
        self.set(False)
        GPIO.cleanup(self.pin)
