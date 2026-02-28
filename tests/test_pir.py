"""Tests for the Qwiic PIR sensor wrapper (hardware mocked)."""

from unittest.mock import MagicMock, patch

import pytest

from test_hw.sensors.pir import PIRReading, PIRSensor


@pytest.fixture()
def mock_pir():
    mock_driver = MagicMock()
    mock_driver.begin.return_value = True
    mock_driver.get_object_detected.return_value = False
    mock_driver.get_object_moved.return_value = False

    with patch("test_hw.sensors.pir.qwiic_pir.QwiicPIR", return_value=mock_driver):
        yield PIRSensor(), mock_driver


def test_init_success(mock_pir):
    sensor, driver = mock_pir
    driver.begin.assert_called_once()


def test_init_failure():
    mock_driver = MagicMock()
    mock_driver.begin.return_value = False
    with (
        patch("test_hw.sensors.pir.qwiic_pir.QwiicPIR", return_value=mock_driver),
        pytest.raises(OSError),
    ):
        PIRSensor()


def test_read_no_motion(mock_pir):
    sensor, _ = mock_pir
    reading = sensor.read()
    assert isinstance(reading, PIRReading)
    assert reading.motion_detected is False
    assert reading.raw_object_moved is False


def test_read_motion_detected(mock_pir):
    sensor, driver = mock_pir
    driver.get_object_detected.return_value = True
    reading = sensor.read()
    assert reading.motion_detected is True


def test_read_object_moved(mock_pir):
    sensor, driver = mock_pir
    driver.get_object_moved.return_value = True
    reading = sensor.read()
    assert reading.raw_object_moved is True


def test_clear_events(mock_pir):
    sensor, driver = mock_pir
    sensor.clear_events()
    driver.clear_event_bits.assert_called_once()


def test_reading_is_frozen(mock_pir):
    sensor, _ = mock_pir
    reading = sensor.read()
    with pytest.raises(Exception):
        reading.motion_detected = True  # type: ignore[misc]
