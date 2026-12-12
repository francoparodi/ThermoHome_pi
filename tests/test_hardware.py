from thermohome import gpio_stub
from thermohome.hardware import Relay, SimulatedSensor, create_sensor


def test_simulated_sensor_stays_in_a_plausible_range():
    sensor = SimulatedSensor(seed=42)
    readings = [sensor.read() for _ in range(1000)]
    assert all(10 <= r.temperature_celsius <= 30 for r in readings)
    assert all(20 <= r.humidity <= 90 for r in readings)
    assert sensor.simulated


def test_create_sensor_falls_back_to_simulation():
    # The DHT22 driver is not installed in the test environment.
    assert create_sensor("D4").simulated


def test_relay_is_active_low():
    gpio_stub.cleanup()
    relay = Relay(17)
    relay.setup()
    assert gpio_stub.input(17) == gpio_stub.HIGH  # off at start-up

    relay.set(True)
    assert relay.is_on
    assert gpio_stub.input(17) == gpio_stub.LOW

    relay.cleanup()
    assert not relay.is_on
    assert 17 not in gpio_stub._pins
