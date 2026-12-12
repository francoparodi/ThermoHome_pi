# ThermoHome Pi

[![CI](https://github.com/francoparodi/ThermoHome_pi/actions/workflows/ci.yml/badge.svg)](https://github.com/francoparodi/ThermoHome_pi/actions/workflows/ci.yml)
[![Python](https://img.shields.io/badge/python-3.10%20%7C%203.11%20%7C%203.12%20%7C%203.13-blue)](pyproject.toml)
[![License: MIT](https://img.shields.io/badge/license-MIT-green)](LICENSE)

A home thermostat with weekly scheduling, running on a
[Raspberry Pi](https://www.raspberrypi.com/). A DHT22 sensor measures
temperature and humidity, a relay switches the boiler, and a web dashboard
shows live readings and lets you edit the schedule from any device on the
network.

![Home](docs/ThermoHome_pi_home.png)

## Features

- Weekly schedule: a target temperature and three heating windows per day,
  edited with vertical sliders in half-hour steps.
- Live temperature, humidity and boiler state pushed over Socket.IO.
- Configurable read interval, notification threshold, hysteresis and sensor
  calibration offsets; Celsius or Fahrenheit display.
- Runs without hardware: when the sensor driver is missing a simulated sensor
  and an in-memory GPIO stub are used automatically.

![Demo](docs/ThermoHome_pi_demo.gif)

## Architecture

```
                      ┌──────────── thermohome ─────────────┐
 DHT22 ─► hardware.Sensor ─►                                │
                      │   thermostat.Thermostat.step() ─► hardware.Relay ─► boiler
 SQLite ◄─► models ──►│        ▲ uses schedule.should_heat()│
                      │        │                            │
                      │   events.ControlLoop (background)   │
                      │        │ state changed              │
                      │        ▼                            │
 browser ◄── Socket.IO ── events.STATE_EVENT                │
 browser ── HTTP ──► views (schedule, settings) ────────────┘
```

| Module          | Responsibility                                                      |
| --------------- | ------------------------------------------------------------------- |
| `schedule.py`   | Pure domain logic: time slots, day schedules, heating decision.     |
| `thermostat.py` | One control cycle: read, decide, switch the relay, decide whether to notify. |
| `hardware.py`   | DHT22 driver, simulated sensor and active-low relay.                |
| `models.py`     | SQLAlchemy models for settings and schedule, mapped to domain objects. |
| `events.py`     | Background control loop and Socket.IO events.                       |
| `views.py`, `forms.py` | Dashboard, schedule editor and settings.                     |
| `units.py`      | Celsius/Fahrenheit conversion (data is always stored in Celsius).   |

### Heating logic

The boiler is on only inside one of the day's time slots and while the
temperature is below the target. Once on, it stays on until the temperature
exceeds the target by the configured hysteresis, which avoids switching the
relay on and off around the target.

## Hardware

| Component                     | Raspberry Pi                         |
| ----------------------------- | ------------------------------------ |
| DHT22 data                    | GPIO 4 (physical pin 7)              |
| DHT22 VCC / GND               | 3V3 / GND                            |
| Relay (Songle SRD-05VDC) IN   | GPIO 17 (physical pin 11)            |
| Relay VCC / GND               | 5 V / GND                            |

![Wiring diagram](docs/ThermoHome_pi_schema.png)

The Fritzing source is in [`docs/ThermoHome_pi.fzz`](docs/ThermoHome_pi.fzz).

## Getting started

Requires Python 3.10 or later.

```sh
git clone https://github.com/francoparodi/ThermoHome_pi.git
cd ThermoHome_pi
python3 -m venv .venv
source .venv/bin/activate
pip install -e ".[pi]"      # on the Raspberry Pi
# pip install -e ".[dev]"   # on a development machine (simulated sensor)
python wsgi.py              # http://raspberrypi.local:5000
```

The database and its default settings and schedule are created on first run.

### Production

Use a single worker: the relay and the control loop must be owned by one
process.

```sh
SECRET_KEY=change-me gunicorn -k gthread --threads 50 -w 1 -b 0.0.0.0:8080 wsgi:app
```

### Configuration

| Variable          | Default                   | Description                                  |
| ----------------- | ------------------------- | -------------------------------------------- |
| `SECRET_KEY`      | random                    | Flask secret key.                            |
| `DATABASE_URL`    | `sqlite:///thermohome.db` | SQLAlchemy URL (relative to `instance/`).    |
| `SENSOR_PIN`      | `D4`                      | `board` pin name of the DHT22 data line.     |
| `RELAY_PIN`       | `17`                      | BCM number of the relay input.               |
| `SIMULATE_SENSOR` | `0`                       | Set to `1` to force simulated readings.      |

Thermostat settings (units, intervals, offsets) are edited from the
**Settings** page:

![Settings](docs/ThermoHome_pi_settings.png)

## Development

```sh
pip install -e ".[dev]"
pre-commit install
pytest --cov
```

## License

Released under the [MIT License](LICENSE).
