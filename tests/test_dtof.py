"""Tests for the dToF TMF8820 wrapper (smbus2 mocked)."""

from unittest.mock import MagicMock, patch

import pytest

from test_hw.sensors.dtof import DTOFSensor


def _make_result_block() -> list[int]:
    """Build a synthetic 132-byte result block: 9 zones at known distances."""
    distances = [500, 800, 1200, 300, 1000, 2000, 150, 750, 500]
    block = []
    for d in distances:
        confidence = 200
        dist_lo = d & 0xFF
        dist_hi = (d >> 8) & 0xFF
        block += [confidence, dist_lo, dist_hi, 0, 0, 0]  # 6 bytes per zone
    block += [0] * (132 - len(block))  # pad to 132 bytes
    return block


@pytest.fixture()
def mock_dtof():
    mock_bus = MagicMock()
    # Device ID register returns TMF882x ID
    mock_bus.read_byte_data.side_effect = lambda addr, reg: (
        0x08
        if reg == 0xE3
        # _REG_ID
        else 0x10
        if reg == 0x04
        # _REG_CONTENTS = measurement result
        else 0x00
    )
    mock_bus.read_i2c_block_data.return_value = _make_result_block()

    with patch("test_hw.sensors.dtof.smbus2.SMBus", return_value=mock_bus):
        sensor = DTOFSensor()
        sensor.open()
        yield sensor, mock_bus
    sensor.close()


def test_open_writes_enable(mock_dtof):
    _, bus = mock_dtof
    # Should have called write_byte_data at least for ENABLE and CMD_START
    assert bus.write_byte_data.call_count >= 2


def test_read_returns_nine_zones(mock_dtof):
    sensor, _ = mock_dtof
    reading = sensor.read()
    assert len(reading.distances_mm) == 9
    assert len(reading.confidences) == 9


def test_center_zone(mock_dtof):
    sensor, _ = mock_dtof
    reading = sensor.read()
    # Zone 4 (centre) should be 1000 mm per our synthetic block
    assert reading.center_distance_mm == 1000


def test_min_distance(mock_dtof):
    sensor, _ = mock_dtof
    reading = sensor.read()
    # Minimum valid distance in our synthetic block is 150 mm
    assert reading.min_distance_mm == 150


def test_reading_frozen(mock_dtof):
    sensor, _ = mock_dtof
    reading = sensor.read()
    with pytest.raises(Exception):
        reading.distances_mm = []  # type: ignore[misc]


def test_context_manager():
    mock_bus = MagicMock()
    mock_bus.read_byte_data.side_effect = lambda addr, reg: (
        0x08 if reg == 0xE3 else 0x10 if reg == 0x04 else 0x00
    )
    mock_bus.read_i2c_block_data.return_value = _make_result_block()

    with patch("test_hw.sensors.dtof.smbus2.SMBus", return_value=mock_bus):
        with DTOFSensor() as sensor:
            reading = sensor.read()
        assert len(reading.distances_mm) == 9
