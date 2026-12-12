"""Application configuration, overridable through environment variables."""

import os
import secrets


class Config:
    SECRET_KEY = os.environ.get("SECRET_KEY", secrets.token_hex(32))
    # Relative SQLite paths are resolved against the instance folder.
    SQLALCHEMY_DATABASE_URI = os.environ.get("DATABASE_URL", "sqlite:///thermohome.db")

    # board pin name of the DHT22 data line (GPIO 4 = physical pin 7).
    SENSOR_PIN = os.environ.get("SENSOR_PIN", "D4")
    # BCM number of the relay input (GPIO 17 = physical pin 11).
    RELAY_PIN = int(os.environ.get("RELAY_PIN", "17"))

    # Set to False to drive the thermostat manually (used by the tests).
    CONTROL_LOOP_ENABLED = True
    # Force the simulated sensor even when the DHT22 driver is installed.
    SIMULATE_SENSOR = os.environ.get("SIMULATE_SENSOR", "0") == "1"


class TestConfig(Config):
    TESTING = True
    SECRET_KEY = "test"
    SQLALCHEMY_DATABASE_URI = "sqlite:///:memory:"
    WTF_CSRF_ENABLED = False
    CONTROL_LOOP_ENABLED = False
    SIMULATE_SENSOR = True
