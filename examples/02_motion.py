#!/usr/bin/env python3
"""
Example 02 — Qwiic PIR Motion Sensor
======================================
Visualises motion detection events from the SparkFun Qwiic PIR sensor
on the 7-inch Touch Display 2.  A large indicator changes colour and
pulses when motion is detected.  An event counter and timestamp are shown.

Wiring (via Qwiic SHIM / cable):
  PIR Qwiic → SHIM connector (SDA/SCL/3.3 V/GND auto-routed)
  I2C address: 0x12 (default)
"""

import sys
import time

import pygame

sys.path.insert(0, str(__import__("pathlib").Path(__file__).parent.parent / "src"))

from test_hw.display_utils import (
    COLOUR_ACCENT,
    COLOUR_CARD,
    COLOUR_ERROR,
    COLOUR_MUTED,
    COLOUR_SUCCESS,
    COLOUR_TEXT,
    COLOUR_WARNING,
    SensorDisplay,
)
from test_hw.sensors.pir import PIRReading, PIRSensor


def draw_screen(
    display: SensorDisplay,
    reading: PIRReading,
    event_count: int,
    last_event: str,
    pulse: float,
) -> pygame.Rect:
    display.clear()
    display.draw_header("Qwiic PIR — Motion Sensor")

    W, H = display.width, display.height
    cx, cy = W // 2, H // 2 + 20

    # Animated circle radius (pulses when motion detected)
    base_r = int(100 * display.scale)
    radius = int(base_r + 30 * display.scale * pulse) if reading.motion_detected else base_r

    colour = COLOUR_WARNING if reading.motion_detected else COLOUR_CARD
    border = COLOUR_ERROR if reading.motion_detected else COLOUR_MUTED
    pygame.draw.circle(display.screen, colour, (cx, cy), radius)
    pygame.draw.circle(display.screen, border, (cx, cy), radius, 3)

    # Outer pulse ring
    if reading.motion_detected and pulse > 0.1:
        ring_r = int(radius + 20 * display.scale * pulse)
        alpha_surf = pygame.Surface((W, H), pygame.SRCALPHA)
        ring_colour = (*COLOUR_WARNING, int(180 * (1 - pulse)))
        pygame.draw.circle(alpha_surf, ring_colour, (cx, cy), ring_r, 4)
        display.screen.blit(alpha_surf, (0, 0))

    label = "MOTION!" if reading.motion_detected else "CLEAR"
    label_colour = COLOUR_ERROR if reading.motion_detected else COLOUR_SUCCESS
    display.draw_text(label, cx, cy - 12, label_colour, "large", center=True)

    # Stats row
    stat_y = H - int(60 * display.scale)
    display.draw_text(f"Events: {event_count}", 40, stat_y, COLOUR_TEXT, "medium")
    if last_event:
        display.draw_text(f"Last: {last_event}", 40, stat_y + int(26 * display.scale), COLOUR_MUTED, "small")

    # Moving indicator dot
    moving_text = "Moving" if reading.raw_object_moved else "Still"
    moving_colour = COLOUR_ACCENT if reading.raw_object_moved else COLOUR_MUTED
    display.draw_text(moving_text, W - int(130 * display.scale), stat_y, moving_colour, "medium")

    quit_btn = display.draw_quit_button()
    display.flip(fps=30)
    return quit_btn


def main() -> None:
    print("Initialising PIR sensor…")
    try:
        sensor = PIRSensor()
    except OSError as exc:
        print(f"ERROR: {exc}")
        sys.exit(1)

    event_count = 0
    last_event = ""
    pulse = 0.0
    pulse_dir = 1

    with SensorDisplay("PIR Motion Sensor") as display:
        quit_btn = display.draw_quit_button()
        running = True
        last_read = 0.0

        while running:
            running = display.handle_events(quit_btn)
            now = time.monotonic()
            if now - last_read >= 0.1:
                reading = sensor.read()
                last_read = now

                if reading.motion_detected:
                    event_count += 1
                    last_event = time.strftime("%H:%M:%S")
                    print(f"[{last_event}] Motion detected! (total: {event_count})")

                # Animate pulse
                if reading.motion_detected:
                    pulse = min(1.0, pulse + 0.12 * pulse_dir)
                    if pulse >= 1.0:
                        pulse_dir = -1
                    elif pulse <= 0.0:
                        pulse_dir = 1
                else:
                    pulse = max(0.0, pulse - 0.05)
                    pulse_dir = 1

                quit_btn = draw_screen(display, reading, event_count, last_event, pulse)


if __name__ == "__main__":
    main()
