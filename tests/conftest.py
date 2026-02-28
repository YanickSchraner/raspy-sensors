"""
pytest configuration — stub out hardware-level modules so tests can run
without physical hardware or system packages (lgpio, PortAudio, etc.).

This conftest patches sys.modules *before* any test module is imported,
so module-level imports in our library code never touch real hardware.
"""

import sys
from unittest.mock import MagicMock


def _stub(name: str) -> MagicMock:
    """Create and register a plain MagicMock module for *name*.

    We intentionally avoid ``spec=ModuleType`` so that test fixtures can patch
    arbitrary attributes (e.g. ``qwiic_pir.QwiicPIR``) without hitting
    AttributeError from the spec guard.
    """
    mod = MagicMock()
    mod.__name__ = name
    sys.modules[name] = mod
    return mod


# ── Adafruit / CircuitPython hardware layer ────────────────────────────────
# adafruit-blinka tries to import lgpio at module level when it detects a Pi.
_stub("lgpio")
_stub("board")
_stub("busio")
_stub("adafruit_bme680")

# Ensure submodules that adafruit_bme680 might reference are also stubbed
_stub("adafruit_bus_device")
_stub("adafruit_bus_device.i2c_device")

# ── SparkFun Qwiic ─────────────────────────────────────────────────────────
_stub("qwiic_pir")

# ── PortAudio / sounddevice ────────────────────────────────────────────────
# sounddevice raises OSError at import if PortAudio shared library is absent.
# Stub it so tests that mock `sd.*` work on any machine.
sd_mock = _stub("sounddevice")
# Provide realistic constants tests may reference
sd_mock.CallbackFlags = MagicMock()

# ── pygame (headless) ──────────────────────────────────────────────────────
# Prevent pygame from trying to open a display during collection.
pg_mock = _stub("pygame")
_stub("pygame.display")
_stub("pygame.font")
_stub("pygame.event")
_stub("pygame.surfarray")
