"""
pytest configuration — stub out non-sensor display modules only.

All hardware sensors (I2C, I2S audio) are accessed directly via their real
drivers. Tests will fail if the corresponding hardware is not connected.
"""

import sys
from unittest.mock import MagicMock


def _stub(name: str) -> MagicMock:
    mod = MagicMock()
    mod.__name__ = name
    sys.modules[name] = mod
    return mod


# ── pygame (headless) ──────────────────────────────────────────────────────
# Tests don't exercise the display, but any import of display_utils would
# attempt to open a framebuffer. Stub pygame so collection doesn't crash.
_stub("pygame")
_stub("pygame.display")
_stub("pygame.font")
_stub("pygame.event")
_stub("pygame.surfarray")
