"""Tests for the BME688 sensor wrapper (hardware mocked)."""

from unittest.mock import MagicMock, patch

import pytest

from test_hw.sensors.bme688 import BME688Reading, BME688Sensor


@pytest.fixture()
def mock_bme():
    """Patch board.I2C and adafruit_bme680 so no hardware is needed."""
    mock_sensor = MagicMock()
    mock_sensor.temperature = 22.5
    mock_sensor.relative_humidity = 48.0
    mock_sensor.pressure = 1013.5
    mock_sensor.gas = 125_000.0
    mock_sensor.altitude = 110.0

    with (
        patch("test_hw.sensors.bme688.board") as mock_board,
        patch(
            "test_hw.sensors.bme688.adafruit_bme680.Adafruit_BME680_I2C", return_value=mock_sensor
        ),
    ):
        mock_board.I2C.return_value = MagicMock()
        yield BME688Sensor(), mock_sensor


def test_read_returns_reading(mock_bme):
    sensor, _ = mock_bme
    reading = sensor.read()
    assert isinstance(reading, BME688Reading)


def test_temperature_values(mock_bme):
    sensor, mock = mock_bme
    reading = sensor.read()
    assert reading.temperature_c == pytest.approx(22.5, abs=0.1)
    assert reading.temperature_f == pytest.approx(72.5, abs=0.2)


def test_humidity(mock_bme):
    sensor, _ = mock_bme
    reading = sensor.read()
    assert reading.humidity_rh == pytest.approx(48.0, abs=0.1)


def test_pressure(mock_bme):
    sensor, _ = mock_bme
    reading = sensor.read()
    assert reading.pressure_hpa == pytest.approx(1013.5, abs=0.5)


def test_gas_resistance(mock_bme):
    sensor, _ = mock_bme
    reading = sensor.read()
    assert reading.gas_resistance_ohm == pytest.approx(125_000.0, abs=1)


def test_air_quality_label_good(mock_bme):
    sensor, mock = mock_bme
    mock.gas = 150_000.0
    reading = sensor.read()
    assert reading.air_quality_label == "Good"


def test_air_quality_label_excellent(mock_bme):
    sensor, mock = mock_bme
    mock.gas = 350_000.0
    reading = sensor.read()
    assert reading.air_quality_label == "Excellent"


def test_air_quality_label_poor(mock_bme):
    sensor, mock = mock_bme
    mock.gas = 10_000.0
    reading = sensor.read()
    assert reading.air_quality_label == "Poor"


def test_altitude(mock_bme):
    sensor, _ = mock_bme
    reading = sensor.read()
    assert reading.altitude_m == pytest.approx(110.0, abs=0.5)


def test_reading_is_frozen(mock_bme):
    sensor, _ = mock_bme
    reading = sensor.read()
    with pytest.raises(Exception):
        reading.temperature_c = 99.0  # type: ignore[misc]
