"""Socket.IO events and the background control loop."""

from __future__ import annotations

import logging
import threading

from flask import Flask, current_app
from flask_socketio import emit

from thermohome.extensions import socketio
from thermohome.models import Settings, load_week
from thermohome.thermostat import ControlParameters, Thermostat, ThermostatState
from thermohome.units import to_display

logger = logging.getLogger(__name__)

STATE_EVENT = "state"


def control_parameters(settings: Settings) -> ControlParameters:
    return ControlParameters(
        temperature_offset=settings.temperature_offset,
        humidity_offset=settings.humidity_offset,
        hysteresis_celsius=settings.hysteresis_celsius,
        min_delta_celsius=settings.min_delta_celsius,
    )


def state_payload(state: ThermostatState, settings: Settings) -> dict:
    unit = settings.temperature_unit
    return {
        "timestamp": state.timestamp.isoformat(timespec="seconds"),
        "temperature": to_display(state.temperature_celsius, unit),
        "temperatureUnit": unit.symbol,
        "humidity": state.humidity,
        "heating": state.heating,
        "simulated": state.simulated,
    }


def run_control_cycle(force_notify: bool = False) -> None:
    """Run one thermostat step and broadcast the state if it changed. Needs an app context."""
    thermostat: Thermostat = current_app.extensions["thermostat"]
    settings = Settings.get()
    state = thermostat.step(control_parameters(settings), load_week(), force_notify)
    if state is not None:
        socketio.emit(STATE_EVENT, state_payload(state, settings))


class ControlLoop:
    """Periodically run the control cycle in a Socket.IO background task."""

    def __init__(self, app: Flask) -> None:
        self._app = app
        self._stop = threading.Event()
        self._task = None

    def start(self) -> None:
        if self._task is None:
            self._task = socketio.start_background_task(self._run)

    def stop(self) -> None:
        self._stop.set()
        if self._task is not None:
            self._task.join()
            self._task = None

    def _run(self) -> None:
        while not self._stop.is_set():
            with self._app.app_context():
                try:
                    run_control_cycle()
                except Exception:
                    # Never let one failed cycle kill the thermostat.
                    logger.exception("Control cycle failed")
                interval = Settings.get().read_interval_seconds
            self._stop.wait(interval)


@socketio.on("connect")
def on_connect() -> None:
    """Send the latest known state to a newly connected client."""
    state = current_app.extensions["thermostat"].state
    if state is not None:
        emit(STATE_EVENT, state_payload(state, Settings.get()))
