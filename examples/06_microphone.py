#!/usr/bin/env python3
"""
Example 06 — INMP441 I2S MEMS Microphone
==========================================
Captures audio from the INMP441 I2S microphone and displays a live
VU-meter (dBFS bar) on the 7-inch Touch Display 2.

Wiring:
  INMP441 L/R → GND (selects left channel)
  INMP441 WS  → Pi GPIO 19 (I2S LRCK)
  INMP441 SCK → Pi GPIO 18 (I2S BCLK)
  INMP441 SD  → Pi GPIO 20 (I2S DATA IN)
  INMP441 VDD → 3.3 V
  INMP441 GND → GND

Required /boot/firmware/config.txt overlay:
  dtoverlay=i2s-mmap

ALSA device: typically "hw:1,0" after reboot with overlay active.
Run `arecord -l` to list capture devices.
"""

import sys
import threading
import time

import pygame

sys.path.insert(0, str(__import__("pathlib").Path(__file__).parent.parent / "src"))

from test_hw.audio.microphone import Microphone
from test_hw.display_utils import (
    COLOUR_ACCENT,
    COLOUR_CARD,
    COLOUR_ERROR,
    COLOUR_MUTED,
    COLOUR_SUCCESS,
    COLOUR_WARNING,
    SensorDisplay,
)

_DB_MIN = -60.0
_DB_MAX = 0.0

# I2S mic ALSA device — adjust if your system uses a different index
_MIC_DEVICE = "hw:1,0"


def _db_to_colour(db: float) -> tuple[int, int, int]:
    if db < -40:
        return COLOUR_SUCCESS
    if db < -12:
        return COLOUR_ACCENT
    if db < -3:
        return COLOUR_WARNING
    return COLOUR_ERROR


def draw_screen(
    display: SensorDisplay,
    db: float,
    peak_db: float,
    waveform: "list[float]",
) -> pygame.Rect:
    display.clear()
    display.draw_header("INMP441 — I2S Microphone")

    W, H = display.width, display.height

    # VU bar (vertical)
    bar_w = int(60 * display.scale)
    bar_x = W // 2 - bar_w // 2
    bar_y = display.header_h + 10
    bar_h = H - bar_y - int(90 * display.scale)

    # Background
    pygame.draw.rect(
        display.screen, COLOUR_CARD, pygame.Rect(bar_x, bar_y, bar_w, bar_h), border_radius=8
    )

    # Filled level
    t = max(0.0, (db - _DB_MIN) / (_DB_MAX - _DB_MIN))
    fill_h = int(bar_h * t)
    if fill_h > 0:
        fill_y = bar_y + bar_h - fill_h
        fill_colour = _db_to_colour(db)
        pygame.draw.rect(
            display.screen,
            fill_colour,
            pygame.Rect(bar_x + 4, fill_y, bar_w - 8, fill_h),
            border_radius=6,
        )

    # Peak marker
    peak_t = max(0.0, (peak_db - _DB_MIN) / (_DB_MAX - _DB_MIN))
    peak_y = bar_y + int(bar_h * (1 - peak_t))
    pygame.draw.line(display.screen, COLOUR_ERROR, (bar_x, peak_y), (bar_x + bar_w, peak_y), 3)

    # dB labels on left of bar
    for db_mark in range(0, -65, -10):
        t_mark = (db_mark - _DB_MIN) / (_DB_MAX - _DB_MIN)
        y_mark = bar_y + int(bar_h * (1 - t_mark))
        display.draw_text(f"{db_mark}", bar_x - int(40 * display.scale), y_mark - 8, COLOUR_MUTED, "small")
        pygame.draw.line(display.screen, COLOUR_MUTED, (bar_x - 6, y_mark), (bar_x, y_mark))

    # Numeric readout
    display.draw_text(f"{db:.1f} dBFS", W // 2, H - int(80 * display.scale), _db_to_colour(db), "medium", center=True)
    display.draw_text(f"Peak: {peak_db:.1f}", W // 2, H - int(52 * display.scale), COLOUR_MUTED, "small", center=True)

    # Waveform on right side
    if len(waveform) > 2:
        wave_rect = pygame.Rect(bar_x + bar_w + 30, bar_y, W - (bar_x + bar_w + 50), bar_h)
        pygame.draw.rect(display.screen, COLOUR_CARD, wave_rect, border_radius=6)
        cy = wave_rect.centery
        pts = []
        for i, v in enumerate(waveform):
            px = wave_rect.x + int(i * wave_rect.width / len(waveform))
            py = cy - int(v * wave_rect.height / 2)
            pts.append((px, py))
        if len(pts) > 1:
            pygame.draw.lines(display.screen, COLOUR_ACCENT, False, pts, 2)

    quit_btn = display.draw_quit_button()
    display.flip(fps=30)
    return quit_btn


def main() -> None:
    print("Initialising INMP441 microphone…")
    mic = Microphone(device=_MIC_DEVICE)

    current_db: list[float] = [-60.0]
    peak_db: list[float] = [-60.0]
    waveform: list[float] = []
    stop_flag = threading.Event()

    def _update_db(db: float) -> None:
        current_db[0] = db
        if db > peak_db[0]:
            peak_db[0] = db

    def _audio_thread() -> None:
        try:
            mic.stream_rms(_update_db, duration_s=3600)
        except Exception as exc:
            print(f"Audio error: {exc}")
        finally:
            stop_flag.set()

    t = threading.Thread(target=_audio_thread, daemon=True)
    t.start()

    peak_decay = time.monotonic()

    with SensorDisplay("INMP441 Microphone") as display:
        quit_btn = display.draw_quit_button()
        running = True

        while running and not stop_flag.is_set():
            running = display.handle_events(quit_btn)

            # Peak hold for 2 s then decay
            now = time.monotonic()
            if now - peak_decay > 2.0:
                peak_db[0] = max(peak_db[0] - 0.5, current_db[0])
                peak_decay = now

            quit_btn = draw_screen(display, current_db[0], peak_db[0], waveform)


if __name__ == "__main__":
    main()
