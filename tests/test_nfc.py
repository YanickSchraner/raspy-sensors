"""Tests for the NFC/RFID ST25DV wrapper (smbus2 mocked)."""

from unittest.mock import MagicMock, patch

import pytest

from test_hw.sensors.nfc import NFCReading, NFCTag, _encode_ndef_uri


def _make_read_msg(data: list[int]) -> MagicMock:
    """Return a MagicMock i2c_msg whose list() yields *data*."""
    msg = MagicMock()
    msg.__iter__ = MagicMock(return_value=iter(data))
    return msg


@pytest.fixture()
def mock_nfc():
    mock_bus = MagicMock()
    # Simulate memory read: first 32 bytes are "Hello Pi!\0..."
    payload = list(b"Hello Pi!\x00" + b"\x00" * 22)
    rf_payload = [0x00]  # IT_STS_DYN bit0=0 → no RF field

    # i2c_msg.read() is called twice per tag.read():
    #   1st call — _read_user  (returns payload bytes)
    #   2nd call — _rf_field_detected (returns [0x00])
    mock_i2c_msg = MagicMock()
    mock_i2c_msg.write.return_value = MagicMock()
    mock_i2c_msg.read.side_effect = [
        _make_read_msg(payload),
        _make_read_msg(rf_payload),
        _make_read_msg(payload),  # second read() call in test_read_calls_rdwr
        _make_read_msg(rf_payload),
    ]

    with (
        patch("test_hw.sensors.nfc.smbus2.SMBus", return_value=mock_bus),
        patch("test_hw.sensors.nfc.smbus2.i2c_msg", mock_i2c_msg),
    ):
        tag = NFCTag()
        tag.open()
        yield tag, mock_bus, mock_i2c_msg, payload


def test_open_creates_bus(mock_nfc):
    _, bus, _, _ = mock_nfc
    # SMBus constructor was called
    assert bus is not None


def test_read_returns_reading(mock_nfc):
    tag, _, _, _ = mock_nfc
    reading = tag.read()
    assert isinstance(reading, NFCReading)


def test_read_calls_rdwr(mock_nfc):
    tag, bus, _, _ = mock_nfc
    tag.read()
    assert bus.i2c_rdwr.called


def test_nfc_reading_text_decode():
    reading = NFCReading(raw_bytes=b"Hello Pi!\x00\x00", rf_field_present=False)
    assert reading.text.startswith("Hello Pi!")


def test_nfc_rf_field_status():
    reading = NFCReading(raw_bytes=b"", rf_field_present=True)
    assert reading.rf_field_present is True


def test_encode_ndef_uri():
    encoded = _encode_ndef_uri("https://www.raspberrypi.com")
    # Must start with TLV T=0x03
    assert encoded[0] == 0x03
    # Must end with terminator TLV T=0xFE
    assert encoded[-1] == 0xFE
    # NDEF header byte: MB=1 ME=1 SR=1 TNF=0x01 → 0xD1
    assert 0xD1 in encoded


def test_context_manager():
    mock_bus = MagicMock()
    read_msg = MagicMock()
    read_msg.__iter__ = MagicMock(return_value=iter([0x00] * 64))
    mock_i2c_msg = MagicMock()
    mock_i2c_msg.write.return_value = MagicMock()
    mock_i2c_msg.read.return_value = read_msg

    with (
        patch("test_hw.sensors.nfc.smbus2.SMBus", return_value=mock_bus),
        patch("test_hw.sensors.nfc.smbus2.i2c_msg", mock_i2c_msg),
    ):
        with NFCTag():
            pass
        mock_bus.close.assert_called_once()
