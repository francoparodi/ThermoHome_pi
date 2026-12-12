import pytest

from thermohome import create_app, gpio_stub
from thermohome.config import TestConfig
from thermohome.extensions import db, socketio


@pytest.fixture
def app():
    gpio_stub.cleanup()
    app = create_app(TestConfig)
    with app.app_context():
        yield app
        db.session.remove()
        db.drop_all()


@pytest.fixture
def client(app):
    return app.test_client()


@pytest.fixture
def socket_client(app, client):
    sio = socketio.test_client(app, flask_test_client=client)
    yield sio
    if sio.is_connected():
        sio.disconnect()


def schedule_form(target="20", slots="6.0,8.5,11.0,14.0,17.0,22.5"):
    data = {}
    for weekday in range(1, 8):
        data[f"target-{weekday}"] = target
        data[f"slots-{weekday}"] = slots
    return data
