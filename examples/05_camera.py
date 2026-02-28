#!/usr/bin/env python3
"""
Example 05 — Raspberry Pi AI Camera
=====================================
Streams a live camera preview on the 7-inch Touch Display 2 using picamera2.
The AI Camera uses the Sony IMX500 sensor with an onboard NPU.

Controls:
  [Capture] — save a JPEG snapshot to ./captures/
  [Q / ESC] — quit

Wiring:
  AI Camera → Pi 5 camera port 0 (CAM0) via the supplied 300 mm ribbon cable.
  Use the "Camera Cable Standard to Mini 300 mm" adapter included in the kit.

Note: The standard Raspberry Pi camera cable must be inserted with the
blue reinforced edge facing the latch lever on the Pi 5 board.
"""

import sys
import time
from pathlib import Path

import pygame

sys.path.insert(0, str(__import__("pathlib").Path(__file__).parent.parent / "src"))

from test_hw.display_utils import (
    COLOUR_BG,
    COLOUR_MUTED,
    COLOUR_SUCCESS,
    DISPLAY_HEIGHT,
    DISPLAY_WIDTH,
    SensorDisplay,
)

try:
    import numpy as np
    from picamera2 import Picamera2  # type: ignore[import-untyped]
except ImportError:
    print("ERROR: picamera2 not installed. Run: pip install picamera2")
    sys.exit(1)

CAPTURE_DIR = Path("captures")


def _array_to_surface(array: "np.ndarray") -> pygame.Surface:
    """Convert a picamera2 numpy RGB array to a pygame Surface."""
    # picamera2 gives (height, width, 3) uint8
    return pygame.surfarray.make_surface(array.swapaxes(0, 1))


def main() -> None:
    CAPTURE_DIR.mkdir(exist_ok=True)

    print("Initialising AI Camera…")
    picam = Picamera2()
    config = picam.create_preview_configuration(
        main={"size": (DISPLAY_WIDTH, DISPLAY_HEIGHT - 60), "format": "RGB888"}
    )
    picam.configure(config)
    picam.start()

    frame_count = 0
    capture_count = 0

    with SensorDisplay("Raspberry Pi AI Camera") as display:
        running = True
        capture_btn: pygame.Rect | None = None
        quit_btn: pygame.Rect | None = None

        while running:
            for event in pygame.event.get():
                if event.type == pygame.QUIT:
                    running = False
                elif event.type == pygame.KEYDOWN:
                    if event.key in (pygame.K_q, pygame.K_ESCAPE):
                        running = False
                    elif event.key == pygame.K_SPACE:
                        # Capture on spacebar
                        if capture_btn is not None:
                            ts = time.strftime("%Y%m%d_%H%M%S")
                            path = CAPTURE_DIR / f"capture_{ts}.jpg"
                            picam.capture_file(str(path))
                            capture_count += 1
                            print(f"Saved {path}")
                elif event.type == pygame.MOUSEBUTTONUP:
                    pos = event.pos
                    if quit_btn and quit_btn.collidepoint(pos):
                        running = False
                    elif capture_btn and capture_btn.collidepoint(pos):
                        ts = time.strftime("%Y%m%d_%H%M%S")
                        path = CAPTURE_DIR / f"capture_{ts}.jpg"
                        picam.capture_file(str(path))
                        capture_count += 1
                        print(f"Saved {path}")

            # Grab frame
            frame = picam.capture_array()
            frame_count += 1

            display.screen.fill(COLOUR_BG)

            # Blit camera frame
            surf = _array_to_surface(frame)
            display.screen.blit(surf, (0, 60))

            # Header
            display.draw_header(f"frame #{frame_count}  captures: {capture_count}")

            # Capture button (bottom-left overlay)
            capture_btn = pygame.Rect(10, DISPLAY_HEIGHT - 54, 140, 44)
            pygame.draw.rect(display.screen, COLOUR_SUCCESS, capture_btn, border_radius=8)
            display.draw_text("CAPTURE", 80, DISPLAY_HEIGHT - 38, COLOUR_BG, "medium", center=True)

            # Hint text
            display.draw_text(
                "Space=capture  Q=quit",
                DISPLAY_WIDTH // 2,
                DISPLAY_HEIGHT - 38,
                COLOUR_MUTED,
                "small",
                center=True,
            )

            quit_btn = display.draw_quit_button()
            display.flip(fps=30)

    picam.stop()
    print("Camera stopped.")


if __name__ == "__main__":
    main()
