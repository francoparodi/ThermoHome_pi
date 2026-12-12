# Changelog

All notable changes to this project are documented in this file.
The format is based on [Keep a Changelog](https://keepachangelog.com/en/1.1.0/)
and the project adheres to [Semantic Versioning](https://semver.org/).

## [Unreleased]

### Changed
- Python 3.11 or newer is required: WTForms 3.3 no longer supports 3.10.
- String enums use `enum.StrEnum`.

## [1.0.0] - 2026-12-12

### Added
- `schedule` module: pure, fully tested domain logic (time slots, day
  schedules, heating decision) with validation of overlapping or
  out-of-range windows.
- Optional hysteresis to avoid rapid relay switching around the target.
- `Thermostat` controller decoupled from Flask, sensor and relay, with an
  injectable clock for deterministic tests.
- Control loop started by the application factory, so the thermostat works
  even when no browser is connected.
- Support for the maintained `adafruit-circuitpython-dht` driver; realistic
  random-walk simulation when the sensor is missing.
- CSRF protection and WTForms validation for the settings.
- Test suite (pytest) for units, schedule, hardware layer, controller,
  persistence, routes and Socket.IO events.
- Tooling: `pyproject.toml`, Ruff (lint and format), pre-commit hooks,
  EditorConfig, GitHub Actions CI and Dependabot.

### Changed
- Package renamed from `flaskr` to `thermohome` and split into modules with a
  single responsibility (`schedule`, `thermostat`, `hardware`, `models`,
  `events`, `views`, `forms`).
- Temperatures are stored in Celsius; Fahrenheit is a display preference.
- Clients are notified when the temperature moves by the configured delta
  since the last notification, or when the boiler switches.
- Database tables are created automatically; the default SQLite database
  lives in the Flask instance folder.
- Upgraded to Flask 3, Flask-SocketIO 5, Flask-SQLAlchemy 3 (typed models),
  Bootstrap 5 and Socket.IO 4; dropped eventlet, jQuery and DataTables.
- Schedule editor rendered with a loop instead of seven copied blocks.

### Fixed
- Route handlers `updateSettings` and `saveSchedule` were shadowed by helper
  functions with the same name.
- The target temperature (stored in Celsius) was compared with readings
  converted to Fahrenheit.
- The control thread started only after a browser connected and stopped when
  it was asked to by any client.
- GPIO was configured at import time.
- Saving the schedule redirected to a non-existent `/homepage` URL on error.

### Removed
- `init-db.py`, the custom file logger in `/var/tmp`, the deprecated
  `Adafruit_DHT` and `fake-rpi` packages and unused dependencies.

## [0.1.0] - 2020-05-13

### Added
- First version: DHT22 readings, relay control, weekly schedule with three
  heating windows per day, settings page and live updates over WebSocket.

[Unreleased]: https://github.com/francoparodi/ThermoHome_pi/compare/v1.0.0...develop
[1.0.0]: https://github.com/francoparodi/ThermoHome_pi/compare/v0.1.0...v1.0.0
[0.1.0]: https://github.com/francoparodi/ThermoHome_pi/releases/tag/v0.1.0
