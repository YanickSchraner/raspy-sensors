"""
Integration tests for the ST25DV16K NFC tag.

Requires the tag physically connected at I2C 0x53.
Tests fail if the tag is unreachable or returns invalid data.

Note: tag user-memory content is application-defined and not plausibility-
checked for room conditions — only connectivity and data-shape are verified.
"""

import pytest

from test_hw.sensors.nfc import NFCReading, NFCTag, _encode_ndef_uri


@pytest.fixture(scope="module")
def tag() -> NFCTag:
    t = NFCTag()
    t.open()
    yield t
    t.close()


@pytest.fixture(scope="module")
def reading(tag: NFCTag) -> NFCReading:
    return tag.read()


def test_tag_connects(tag: NFCTag) -> None:
    """NFCTag.open() must succeed — fails if device is missing at I2C 0x53."""
    assert tag is not None


def test_read_returns_nfc_reading(reading: NFCReading) -> None:
    assert isinstance(reading, NFCReading)


def test_raw_bytes_length(reading: NFCReading) -> None:
    """Default read() requests 64 bytes; the returned buffer must match."""
    assert len(reading.raw_bytes) == 64


def test_rf_field_is_bool(reading: NFCReading) -> None:
    assert isinstance(reading.rf_field_present, bool)


def test_text_property_decodes(reading: NFCReading) -> None:
    """text property must decode without raising even for binary content."""
    assert isinstance(reading.text, str)


def test_context_manager() -> None:
    """NFCTag context manager must open and close without error."""
    with NFCTag() as t:
        r = t.read()
    assert isinstance(r, NFCReading)


# ── Pure unit tests (no hardware) ─────────────────────────────────────────

def test_encode_ndef_uri_structure() -> None:
    encoded = _encode_ndef_uri("https://www.raspberrypi.com")
    assert encoded[0] == 0x03    # TLV type = NDEF message
    assert encoded[-1] == 0xFE   # TLV terminator
    assert 0xD1 in encoded       # NDEF header byte (MB=1, ME=1, SR=1, TNF=0x01)
