#!/usr/bin/env python3
"""
Example 07 — MAX98357A I2S Class-D Amplifier / Speaker
========================================================
Interactive tone generator using the Adafruit MAX98357A I2S amplifier
and 3 W speaker.  Tap frequency buttons on the 7-inch Touch Display 2
to play notes.

Wiring:
  MAX98357A BCLK → Pi GPIO 18
  MAX98357A LRC  → Pi GPIO 19
  MAX98357A DIN  → Pi GPIO 21
  MAX98357A GND  → GND
  MAX98357A Vin  → 5 V
  Speaker +/- → MAX98357A output terminals

Required /boot/firmware/config.txt:
  dtoverlay=hifiberry-dac

ALSA device: typically "hw:1,0" after reboot.
Run `aplay -l` to list playback devices.
"""

import sys
import threading

import pygame

sys.path.insert(0, str(__import__("pathlib").Path(__file__).parent.parent / "src"))

from test_hw.audio.speaker import Speaker
from test_hw.display_utils import (
    COLOUR_ACCENT,
    COLOUR_BG,
    COLOUR_CARD,
    COLOUR_MUTED,
    COLOUR_SUCCESS,
    COLOUR_TEXT,
    COLOUR_WARNING,
    SensorDisplay,
)

# Musical note frequencies (Hz) — C4 … C5 major scale + chromatic extras
_NOTES: list[tuple[str, float, tuple[int, int, int]]] = [
    ("C4", 261.63, COLOUR_ACCENT),
    ("D4", 293.66, COLOUR_ACCENT),
    ("E4", 329.63, COLOUR_ACCENT),
    ("F4", 349.23, COLOUR_SUCCESS),
    ("G4", 392.00, COLOUR_SUCCESS),
    ("A4", 440.00, COLOUR_WARNING),
    ("B4", 493.88, COLOUR_WARNING),
    ("C5", 523.25, COLOUR_ACCENT),
    ("Beep OK", 0.0, COLOUR_SUCCESS),  # 0 Hz → use beep_ok()
    ("Beep Err", -1.0, (200, 60, 60)),  # -1 Hz → use beep_error()
]

_SPEAKER_DEVICE = "hw:1,0"


def draw_screen(
    display: SensorDisplay,
    active_note: str,
    volume: float,
    vol_buttons: dict[str, pygame.Rect],
) -> tuple[list[pygame.Rect], dict[str, pygame.Rect]]:
    display.clear()
    display.draw_header("MAX98357A — I2S Speaker")

    W, H = display.width, display.height
    pad = 10

    # Piano-style buttons in two rows of 5
    btn_w = (W - pad * 6) // 5
    btn_h = int(80 * display.scale)
    note_rects: list[pygame.Rect] = []

    for i, (name, _freq, colour) in enumerate(_NOTES):
        row = i // 5
        col = i % 5
        bx = pad + col * (btn_w + pad)
        by = display.header_h + pad + row * (btn_h + pad)
        rect = pygame.Rect(bx, by, btn_w, btn_h)
        note_rects.append(rect)

        is_active = name == active_note
        bg = colour if is_active else COLOUR_CARD
        pygame.draw.rect(display.screen, bg, rect, border_radius=8)
        pygame.draw.rect(display.screen, colour, rect, width=2, border_radius=8)
        display.draw_text(
            name,
            rect.centerx,
            rect.centery - 10,
            COLOUR_BG if is_active else colour,
            "small",
            center=True,
        )

    # Volume slider area
    vol_y = H - int(80 * display.scale)
    display.draw_text(f"Volume: {int(volume * 100)}%", pad, vol_y, COLOUR_TEXT, "medium")
    vbtns: dict[str, pygame.Rect] = {}
    vbtns["vol_down"] = pygame.Rect(pad + int(180 * display.scale), vol_y - 4, int(50 * display.scale), int(36 * display.scale))
    vbtns["vol_up"] = pygame.Rect(pad + int(240 * display.scale), vol_y - 4, int(50 * display.scale), int(36 * display.scale))
    pygame.draw.rect(display.screen, COLOUR_MUTED, vbtns["vol_down"], border_radius=6)
    pygame.draw.rect(display.screen, COLOUR_ACCENT, vbtns["vol_up"], border_radius=6)
    display.draw_text("−", vbtns["vol_down"].centerx - 6, vol_y - 2, COLOUR_BG, "medium")
    display.draw_text("+", vbtns["vol_up"].centerx - 6, vol_y - 2, COLOUR_BG, "medium")

    display.draw_progress_bar(pad, vol_y + int(40 * display.scale), W - pad * 2, int(12 * display.scale), volume, 1.0, colour=COLOUR_ACCENT)
    display.draw_text(
        "Tap a key to play • Q=quit", W // 2, H - int(20 * display.scale), COLOUR_MUTED, "small", center=True
    )

    quit_btn = display.draw_quit_button()
    vbtns["quit"] = quit_btn
    display.flip()
    return note_rects, vbtns


def main() -> None:
    speaker = Speaker(device=_SPEAKER_DEVICE, amplitude=0.4)
    active_note = ""
    volume = 0.4
    play_lock = threading.Lock()

    def _play(name: str, freq: float) -> None:
        nonlocal active_note
        if not play_lock.acquire(blocking=False):
            return
        active_note = name
        try:
            if freq == 0.0:
                speaker.beep_ok()
            elif freq < 0:
                speaker.beep_error()
            else:
                speaker.tone(freq, 0.4)
        finally:
            active_note = ""
            play_lock.release()

    note_rects: list[pygame.Rect] = []
    vol_buttons: dict[str, pygame.Rect] = {}

    with SensorDisplay("MAX98357A Speaker") as display:
        note_rects, vol_buttons = draw_screen(display, active_note, volume, vol_buttons)
        running = True

        while running:
            for event in pygame.event.get():
                if (
                    event.type == pygame.QUIT
                    or event.type == pygame.KEYDOWN
                    and event.key in (pygame.K_q, pygame.K_ESCAPE)
                ):
                    running = False
                elif event.type == pygame.MOUSEBUTTONUP:
                    pos = event.pos
                    if vol_buttons.get("quit") and vol_buttons["quit"].collidepoint(pos):
                        running = False
                    elif vol_buttons.get("vol_down") and vol_buttons["vol_down"].collidepoint(pos):
                        volume = max(0.05, volume - 0.1)
                        speaker._amplitude = volume  # noqa: SLF001
                    elif vol_buttons.get("vol_up") and vol_buttons["vol_up"].collidepoint(pos):
                        volume = min(1.0, volume + 0.1)
                        speaker._amplitude = volume  # noqa: SLF001
                    else:
                        for i, rect in enumerate(note_rects):
                            if rect.collidepoint(pos) and i < len(_NOTES):
                                name, freq, _ = _NOTES[i]
                                threading.Thread(
                                    target=_play, args=(name, freq), daemon=True
                                ).start()
                                break

            note_rects, vol_buttons = draw_screen(display, active_note, volume, vol_buttons)


if __name__ == "__main__":
    main()
