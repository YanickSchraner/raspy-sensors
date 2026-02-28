#!/usr/bin/env python3
"""
Example 04 — Qwiic Dynamic NFC/RFID Tag (ST25DV16K)
=====================================================
Demonstrates reading from and writing to the SparkFun Qwiic Dynamic NFC/RFID
Tag over I2C.  Shows the current memory content and RF field status on the
7-inch Touch Display 2.

Controls (touchscreen):
  [Read]     — refresh memory display
  [Write URI]— write an NDEF URI record that a phone can open
  [Write Text]— write plain-text to memory
  [Clear]    — zero the first 64 bytes of user memory

Wiring (via Qwiic SHIM / cable):
  NFC Qwiic → SHIM connector
  I2C address: 0x53 (user memory)
"""

import sys
import time

import pygame

sys.path.insert(0, str(__import__("pathlib").Path(__file__).parent.parent / "src"))

from test_hw.display_utils import (
    COLOUR_ACCENT,
    COLOUR_BG,
    COLOUR_CARD,
    COLOUR_ERROR,
    COLOUR_MUTED,
    COLOUR_SUCCESS,
    COLOUR_TEXT,
    COLOUR_WARNING,
    SensorDisplay,
)
from test_hw.sensors.nfc import NFCReading, NFCTag

_DEMO_URI = "https://www.raspberrypi.com"
_DEMO_TEXT = "Hello from Raspberry Pi 5!"


def _make_button(
    display: SensorDisplay, x: int, y: int, w: int, h: int, label: str, colour: tuple[int, int, int]
) -> pygame.Rect:
    rect = pygame.Rect(x, y, w, h)
    pygame.draw.rect(display.screen, colour, rect, border_radius=8)
    display.draw_text(label, rect.centerx, rect.centery - 10, COLOUR_BG, "small", center=True)
    return rect


def draw_screen(
    display: SensorDisplay,
    reading: NFCReading | None,
    status: str,
    buttons: dict[str, pygame.Rect],
) -> dict[str, pygame.Rect]:
    display.clear()
    display.draw_header("ST25DV — NFC/RFID Tag")

    W, H = display.width, display.height
    pad = 14

    # RF field indicator
    if reading is not None:
        rf_colour = COLOUR_SUCCESS if reading.rf_field_present else COLOUR_MUTED
        rf_label = "RF FIELD DETECTED" if reading.rf_field_present else "No RF field"
        pygame.draw.circle(display.screen, rf_colour, (W - 80, 25), 10)
        display.draw_text(rf_label, W - 60, 14, rf_colour, "small")

    # Memory content box
    content_y = display.header_h + pad
    content_h = int(200 * display.scale)
    line_h = int(22 * display.scale)
    content_rect = pygame.Rect(pad, content_y, W - pad * 2, content_h)
    pygame.draw.rect(display.screen, COLOUR_CARD, content_rect, border_radius=8)
    pygame.draw.rect(display.screen, COLOUR_ACCENT, content_rect, width=1, border_radius=8)
    display.draw_text("Memory Content", pad + 8, content_y + 8, COLOUR_MUTED, "small")

    if reading is not None:
        lines = []
        # Hex dump — 16 bytes per line, 3 lines max
        data = reading.raw_bytes
        for i in range(0, min(len(data), 48), 16):
            chunk = data[i : i + 16]
            hex_part = " ".join(f"{b:02X}" for b in chunk)
            asc_part = "".join(chr(b) if 32 <= b < 127 else "." for b in chunk)
            lines.append(f"{i:04X}: {hex_part:<48}  {asc_part}")

        for j, line in enumerate(lines):
            display.draw_text(line, pad + 8, content_y + int(28 * display.scale) + j * line_h, COLOUR_TEXT, "small")

        # Decoded text
        decoded = reading.text[:80]
        display.draw_text(f'Text: "{decoded}"', pad + 8, content_y + int(98 * display.scale) + line_h, COLOUR_ACCENT, "small")

    # Status bar
    display.draw_text(status, pad, content_y + content_h + pad, COLOUR_WARNING, "small")

    # Buttons row
    btn_h = int(50 * display.scale)
    btn_y = H - btn_h - pad
    btn_w = (W - pad * 5) // 4
    btns: dict[str, pygame.Rect] = {}
    for idx, (key, label, colour) in enumerate(
        [
            ("read", "Read", COLOUR_ACCENT),
            ("write_uri", "Write URI", COLOUR_SUCCESS),
            ("write_text", "Write Text", COLOUR_WARNING),
            ("clear", "Clear", COLOUR_ERROR),
        ]
    ):
        bx = pad + idx * (btn_w + pad)
        btns[key] = _make_button(display, bx, btn_y, btn_w, btn_h, label, colour)

    quit_btn = display.draw_quit_button()
    btns["quit"] = quit_btn
    display.flip()
    return btns


def main() -> None:
    print("Initialising NFC tag…")
    try:
        tag = NFCTag()
        tag.open()
    except OSError as exc:
        print(f"ERROR: {exc}")
        sys.exit(1)

    reading: NFCReading | None = None
    status = "Ready — tap a button to interact"
    buttons: dict[str, pygame.Rect] = {}

    with SensorDisplay("NFC/RFID Tag") as display, tag:
        running = True
        last_rf_check = 0.0

        # Initial read
        try:
            reading = tag.read()
            status = "Memory read OK"
        except OSError as exc:
            status = f"Read error: {exc}"

        while running:
            for event in pygame.event.get():
                if (
                    event.type == pygame.QUIT
                    or event.type == pygame.KEYDOWN
                    and event.key
                    in (
                        pygame.K_q,
                        pygame.K_ESCAPE,
                    )
                ):
                    running = False
                elif event.type == pygame.MOUSEBUTTONUP:
                    pos = event.pos
                    if buttons.get("quit") and buttons["quit"].collidepoint(pos):
                        running = False
                    elif buttons.get("read") and buttons["read"].collidepoint(pos):
                        try:
                            reading = tag.read()
                            status = f"Read OK — {len(reading.raw_bytes)} bytes"
                            print(f"Text: {reading.text}")
                        except OSError as exc:
                            status = f"Read error: {exc}"
                    elif buttons.get("write_uri") and buttons["write_uri"].collidepoint(pos):
                        try:
                            tag.write_ndef_uri(_DEMO_URI)
                            reading = tag.read()
                            status = f"Wrote NDEF URI: {_DEMO_URI}"
                            print(status)
                        except OSError as exc:
                            status = f"Write error: {exc}"
                    elif buttons.get("write_text") and buttons["write_text"].collidepoint(pos):
                        try:
                            tag.write_text(_DEMO_TEXT)
                            reading = tag.read()
                            status = f"Wrote text: {_DEMO_TEXT}"
                            print(status)
                        except OSError as exc:
                            status = f"Write error: {exc}"
                    elif buttons.get("clear") and buttons["clear"].collidepoint(pos):
                        try:
                            tag.write_text("\x00" * 64)
                            reading = tag.read()
                            status = "Memory cleared"
                        except OSError as exc:
                            status = f"Clear error: {exc}"

            now = time.monotonic()
            if now - last_rf_check >= 0.5:
                last_rf_check = now
                if reading is not None:
                    import contextlib

                    with contextlib.suppress(OSError):
                        reading = tag.read()

            buttons = draw_screen(display, reading, status, buttons)


if __name__ == "__main__":
    main()
