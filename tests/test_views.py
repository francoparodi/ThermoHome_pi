from tests.conftest import schedule_form
from thermohome.models import Settings, load_week
from thermohome.units import TemperatureUnit


def test_dashboard_renders_the_week(client):
    response = client.get("/")
    assert response.status_code == 200
    for label in (b"MON", b"SUN"):
        assert label in response.data
    assert b'name="slots-7"' in response.data


def test_save_schedule(client):
    response = client.post("/schedule", data=schedule_form(target="21.5"))
    assert response.status_code == 302
    assert all(day.target_celsius == 21.5 for day in load_week())


def test_schedule_targets_are_converted_from_fahrenheit(client):
    Settings.get().temperature_unit = TemperatureUnit.FAHRENHEIT
    client.post("/schedule", data=schedule_form(target="68"))
    assert load_week()[0].target_celsius == 20.0


def test_invalid_schedule_is_rejected(client):
    response = client.post(
        "/schedule", data=schedule_form(slots="10,9,11,14,17,22"), follow_redirects=True
    )
    assert b"Invalid schedule" in response.data


def test_out_of_range_target_is_rejected(client):
    response = client.post("/schedule", data=schedule_form(target="45"), follow_redirects=True)
    assert b"must be between 5 and 30" in response.data


def test_settings_page(client):
    assert client.get("/settings").status_code == 200


def test_update_settings(client):
    response = client.post(
        "/settings",
        data={
            "temperature_unit": "F",
            "read_interval_seconds": "30",
            "min_delta_celsius": "0.2",
            "hysteresis_celsius": "0.5",
            "temperature_offset": "-1.0",
            "humidity_offset": "3",
        },
    )
    assert response.status_code == 302
    settings = Settings.get()
    assert settings.temperature_unit is TemperatureUnit.FAHRENHEIT
    assert settings.read_interval_seconds == 30
    assert settings.temperature_offset == -1.0


def test_invalid_settings_are_rejected(client):
    response = client.post(
        "/settings", data={"temperature_unit": "C", "read_interval_seconds": "1"}
    )
    assert response.status_code == 200
    assert Settings.get().read_interval_seconds == 10


def test_schedule_requires_csrf_token_when_enabled(app, client):
    app.config["WTF_CSRF_ENABLED"] = True
    assert client.post("/schedule", data=schedule_form()).status_code == 400
