#!/usr/bin/env python3
"""
Example 03 — Qwiic dToF Imager TMF8820
========================================
Reads distance measurements from all 9 zones of the TMF8820 and
renders a live 3×3 heat-map on the 7-inch Touch Display 2.

Wiring (via Qwiic SHIM / cable):
  dToF Qwiic → SHIM connector (SDA/SCL/3.3 V/GND auto-routed)
  I2C address: 0x41 (default)
"""

import sys
import time

import pygame

sys.path.insert(0, str(__import__("pathlib").Path(__file__).parent.parent / "src"))

from test_hw.display_utils import (
    COLOUR_BG,
    COLOUR_ERROR,
    COLOUR_MUTED,
    COLOUR_SUCCESS,
    COLOUR_TEXT,
    COLOUR_WARNING,
    SensorDisplay,
)
from test_hw.sensors.dtof import DTOFReading, DTOFSensor

_MAX_DIST = 3000  # mm — maximum expected distance for colour scale


def _distance_colour(dist_mm: int) -> tuple[int, int, int]:
    """Map distance to a colour: red (near) → yellow → green (far) → blue (no target)."""
    if dist_mm < 0:
        return COLOUR_MUTED
    t = min(1.0, dist_mm / _MAX_DIST)
    if t < 0.5:
        # Red → Yellow
        r = 255
        g = int(510 * t)
        b = 0
    else:
        # Yellow → Green
        r = int(255 - 510 * (t - 0.5))
        g = 255
        b = 0
    return (r, g, b)


def draw_screen(display: SensorDisplay, reading: DTOFReading) -> pygame.Rect:
    display.clear()
    display.draw_header("TMF8820 — 3×3 dToF Distance Imager")

    W, H = display.width, display.height
    pad = 16

    # 3×3 grid positioned in the left half
    grid_size = min((H - 80) - pad, (W // 2) - pad * 2)
    cell = grid_size // 3
    grid_x = pad
    grid_y = display.header_h + (H - display.header_h - grid_size) // 2

    for row in range(3):
        for col in range(3):
            zone = row * 3 + col
            dist = reading.distances_mm[zone] if zone < len(reading.distances_mm) else -1
            conf = reading.confidences[zone] if zone < len(reading.confidences) else 0

            x = grid_x + col * cell
            y = grid_y + row * cell
            rect = pygame.Rect(x + 4, y + 4, cell - 8, cell - 8)
            colour = _distance_colour(dist)
            pygame.draw.rect(display.screen, colour, rect, border_radius=8)

            # Distance label
            label = f"{dist}" if dist >= 0 else "—"
            display.draw_text(
                label, rect.centerx, rect.centery - 10, COLOUR_BG, "medium", center=True
            )
            display.draw_text(
                "mm", rect.centerx, rect.centery + 12, COLOUR_BG, "small", center=True
            )

            # Confidence as tiny bar at bottom of cell
            if conf > 0:
                bar_w = int((rect.width - 8) * conf / 255)
                pygame.draw.rect(
                    display.screen,
                    COLOUR_BG,
                    pygame.Rect(rect.x + 4, rect.bottom - 8, rect.width - 8, 4),
                    border_radius=2,
                )
                if bar_w > 0:
                    pygame.draw.rect(
                        display.screen,
                        COLOUR_TEXT,
                        pygame.Rect(rect.x + 4, rect.bottom - 8, bar_w, 4),
                        border_radius=2,
                    )

    # Right panel — summary stats
    rx = grid_x + grid_size + pad * 2
    rw = W - rx - pad
    ry = display.header_h + pad
    card_h = int(90 * display.scale)

    display.draw_sensor_card(
        pygame.Rect(rx, ry, rw, card_h),
        title="Centre Zone",
        value=f"{reading.center_distance_mm}" if reading.center_distance_mm >= 0 else "—",
        unit="mm",
        colour=_distance_colour(reading.center_distance_mm),
    )
    display.draw_sensor_card(
        pygame.Rect(rx, ry + card_h + pad, rw, card_h),
        title="Nearest Object",
        value=f"{reading.min_distance_mm}" if reading.min_distance_mm >= 0 else "—",
        unit="mm",
        colour=COLOUR_WARNING if 0 < reading.min_distance_mm < 500 else COLOUR_SUCCESS,
    )

    # Colour legend
    legend_y = ry + (card_h + pad) * 2
    display.draw_text("Near", rx, legend_y, COLOUR_ERROR, "small")
    for i in range(rw - 20):
        t = i / (rw - 20)
        c = _distance_colour(int(t * _MAX_DIST))
        pygame.draw.line(display.screen, c, (rx + i, legend_y + 16), (rx + i, legend_y + 28))
    display.draw_text("Far", rx + rw - 25, legend_y, COLOUR_SUCCESS, "small")

    quit_btn = display.draw_quit_button()
    display.flip()
    return quit_btn


def main() -> None:
    print("Initialising TMF8820 dToF sensor…")
    try:
        sensor = DTOFSensor()
        sensor.open()
    except OSError as exc:
        print(f"ERROR: {exc}")
        sys.exit(1)

    with SensorDisplay("dToF Distance Sensor") as display, sensor:
        quit_btn = display.draw_quit_button()
        running = True
        last_read = 0.0

        while running:
            running = display.handle_events(quit_btn)
            now = time.monotonic()
            if now - last_read >= 0.1:
                reading = sensor.read()
                last_read = now
                quit_btn = draw_screen(display, reading)
                print(f"Centre={reading.center_distance_mm} mm  Min={reading.min_distance_mm} mm")


if __name__ == "__main__":
    main()
