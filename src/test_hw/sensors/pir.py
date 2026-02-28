"""
Qwiic PIR motion sensor wrapper.

Hardware: SparkFun Qwiic PIR (EKMB1107112) — 1 µA standby, I2C
Address:  0x12 (default)
Library:  sparkfun-qwiic-pir
"""

from __future__ import annotations

from dataclasses import dataclass

import qwiic_pir


@dataclass(frozen=True)
class PIRReading:
    """A single snapshot from the PIR sensor."""

    motion_detected: bool
    """True if an object was detected since the last read."""

    raw_object_moved: bool
    """True while the object is actively moving."""


class PIRSensor:
    """
    Wrapper around the SparkFun Qwiic PIR library.

    The sensor uses an ultra-low-power EKMB1107112 PIR element and
    communicates via I2C at 0x12 by default.
    """

    def __init__(self, address: int = 0x12) -> None:
        self._pir = qwiic_pir.QwiicPIR(address=address)
        if not self._pir.begin():
            msg = f"PIR sensor not found at I2C address 0x{address:02X}"
            raise OSError(msg)

    def read(self) -> PIRReading:
        """Return a fresh reading. The detected flag auto-clears after being read."""
        detected = bool(self._pir.get_object_detected())  # type: ignore[union-attr]
        moved = bool(self._pir.get_object_moved())  # type: ignore[union-attr]
        return PIRReading(motion_detected=detected, raw_object_moved=moved)

    def clear_events(self) -> None:
        """Explicitly clear any queued detection events."""
        self._pir.clear_event_bits()
