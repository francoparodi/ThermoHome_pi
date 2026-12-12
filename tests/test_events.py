from thermohome.events import ControlLoop, run_control_cycle


def _states(sio):
    return [e["args"][0] for e in sio.get_received() if e["name"] == "state"]


def test_no_state_is_sent_before_the_first_reading(socket_client):
    assert _states(socket_client) == []


def test_control_cycle_broadcasts_state(socket_client):
    run_control_cycle()
    (state,) = _states(socket_client)
    assert state["simulated"] is True
    assert state["temperatureUnit"] == "°C"
    assert {"temperature", "humidity", "heating", "timestamp"} <= set(state)


def test_new_client_receives_last_state(app, client):
    from thermohome.extensions import socketio

    run_control_cycle()
    sio = socketio.test_client(app, flask_test_client=client)
    assert len(_states(sio)) == 1
    sio.disconnect()


def test_saving_the_schedule_pushes_a_fresh_state(client, socket_client):
    from tests.conftest import schedule_form

    run_control_cycle()
    socket_client.get_received()
    client.post("/schedule", data=schedule_form())
    assert len(_states(socket_client)) == 1


def test_control_loop_runs_and_stops(app, socket_client):
    loop = ControlLoop(app)
    loop.start()
    loop.start()  # idempotent
    loop.stop()
    assert app.extensions["thermostat"].state is not None
