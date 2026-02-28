#!/usr/bin/env python3
"""
Example 08 — All-Sensor Dashboard
===================================
Combines all available sensors into a single full-screen dashboard on the
Raspberry Pi 7-inch Touch Display 2 (800×480).

Layout:
  ┌─────────────────── HEADER ───────────────────────┐
  │  BME688 cards (temp / humidity / pressure / AQ)  │
  │  PIR indicator │ dToF distance │ NFC field status │
  │  Audio VU meter                                  │
  └──────────────────────────────────────────────────┘

Each sensor is polled in a background thread so a slow/missing sensor
does not block the display.  Missing hardware is shown as greyed-out cards.
"""

from __future__ import annotations

import sys
import threading
import time
from dataclasses import dataclass, field

import pygame

sys.path.insert(0, str(__import__("pathlib").Path(__file__).parent.parent / "src"))

from test_hw.display_utils import (
    COLOUR_ACCENT,
    COLOUR_ERROR,
    COLOUR_MUTED,
    COLOUR_SUCCESS,
    COLOUR_WARNING,
    SensorDisplay,
)
from test_hw.sensors.bme688 import BME688Reading, BME688Sensor
from test_hw.sensors.dtof import DTOFReading, DTOFSensor
from test_hw.sensors.nfc import NFCReading, NFCTag
from test_hw.sensors.pir import PIRReading, PIRSensor

# ---------------------------------------------------------------------------
# Shared sensor state (updated by background threads)
# ---------------------------------------------------------------------------


@dataclass
class SensorState:
    bme: BME688Reading | None = None
    bme_error: str = ""
    pir: PIRReading | None = None
    pir_error: str = ""
    pir_events: int = 0
    dtof: DTOFReading | None = None
    dtof_error: str = ""
    nfc: NFCReading | None = None
    nfc_error: str = ""
    audio_db: float = -60.0
    audio_peak: float = -60.0
    lock: threading.Lock = field(default_factory=threading.Lock)


_state = SensorState()


# ---------------------------------------------------------------------------
# Background sensor threads
# ---------------------------------------------------------------------------


def _bme_thread(stop: threading.Event) -> None:
    try:
        sensor = BME688Sensor()
    except Exception as exc:
        with _state.lock:
            _state.bme_error = str(exc)
        return
    while not stop.is_set():
        try:
            reading = sensor.read()
            with _state.lock:
                _state.bme = reading
                _state.bme_error = ""
        except Exception as exc:
            with _state.lock:
                _state.bme_error = str(exc)
        stop.wait(2.0)


def _pir_thread(stop: threading.Event) -> None:
    try:
        sensor = PIRSensor()
    except Exception as exc:
        with _state.lock:
            _state.pir_error = str(exc)
        return
    while not stop.is_set():
        try:
            reading = sensor.read()
            with _state.lock:
                _state.pir = reading
                if reading.motion_detected:
                    _state.pir_events += 1
                _state.pir_error = ""
        except Exception as exc:
            with _state.lock:
                _state.pir_error = str(exc)
        stop.wait(0.1)


def _dtof_thread(stop: threading.Event) -> None:
    try:
        sensor = DTOFSensor()
        sensor.open()
    except Exception as exc:
        with _state.lock:
            _state.dtof_error = str(exc)
        return
    while not stop.is_set():
        try:
            reading = sensor.read()
            with _state.lock:
                _state.dtof = reading
                _state.dtof_error = ""
        except Exception as exc:
            with _state.lock:
                _state.dtof_error = str(exc)
        stop.wait(0.1)
    sensor.close()


def _nfc_thread(stop: threading.Event) -> None:
    try:
        tag = NFCTag()
        tag.open()
    except Exception as exc:
        with _state.lock:
            _state.nfc_error = str(exc)
        return
    while not stop.is_set():
        try:
            reading = tag.read(32)
            with _state.lock:
                _state.nfc = reading
                _state.nfc_error = ""
        except Exception as exc:
            with _state.lock:
                _state.nfc_error = str(exc)
        stop.wait(0.5)
    tag.close()


def _audio_thread(stop: threading.Event) -> None:
    try:
        import math

        import numpy as np
        import sounddevice as sd  # type: ignore[import-untyped]
    except ImportError:
        return

    def _cb(
        indata: np.ndarray,
        frames: int,
        _time: object,
        status: object,
    ) -> None:
        rms = float(np.sqrt(np.mean(indata**2)))
        db = 20 * math.log10(rms) if rms > 0 else -60.0
        with _state.lock:
            _state.audio_db = db
            if db > _state.audio_peak:
                _state.audio_peak = db

    try:
        with sd.InputStream(samplerate=44100, channels=1, dtype="float32", callback=_cb):
            while not stop.is_set():
                stop.wait(0.1)
    except Exception:
        pass


# ---------------------------------------------------------------------------
# Drawing
# ---------------------------------------------------------------------------

_DB_MIN = -60.0


def draw_dashboard(display: SensorDisplay) -> pygame.Rect:
    display.clear()
    display.draw_header("Raspberry Pi 5 — Sensor Dashboard")

    W, H = display.width, display.height
    pad = 10

    with _state.lock:
        bme = _state.bme
        bme_err = _state.bme_error
        pir = _state.pir
        pir_events = _state.pir_events
        pir_err = _state.pir_error
        dtof = _state.dtof
        dtof_err = _state.dtof_error
        nfc = _state.nfc
        nfc_err = _state.nfc_error
        audio_db = _state.audio_db
        audio_peak = _state.audio_peak

    # ── Row 1: BME688 (4 small cards) ─────────────────────────────────────
    card_w = (W - pad * 5) // 4
    card_h = int(90 * display.scale)
    row1_y = display.header_h + pad

    def bme_card(idx: int, title: str, value: str, unit: str, colour: tuple[int, int, int]) -> None:
        rx = pad + idx * (card_w + pad)
        if bme_err:
            display.draw_sensor_card(
                pygame.Rect(rx, row1_y, card_w, card_h), title, "N/A", "", COLOUR_MUTED, "off"
            )
        else:
            display.draw_sensor_card(
                pygame.Rect(rx, row1_y, card_w, card_h), title, value, unit, colour
            )

    if bme is not None:
        bme_card(0, "Temp", f"{bme.temperature_c:.1f}", "°C", COLOUR_WARNING)
        bme_card(1, "Humidity", f"{bme.humidity_rh:.0f}", "%", COLOUR_ACCENT)
        bme_card(2, "Pressure", f"{bme.pressure_hpa:.0f}", "hPa", COLOUR_SUCCESS)
        bme_card(3, "Air Quality", bme.air_quality_label, "", COLOUR_SUCCESS)
    else:
        for i, title in enumerate(["Temp", "Humidity", "Pressure", "Air Quality"]):
            display.draw_sensor_card(
                pygame.Rect(pad + i * (card_w + pad), row1_y, card_w, card_h),
                title,
                "N/A" if not bme_err else "ERR",
                "",
                COLOUR_MUTED,
                "off",
            )

    # ── Row 2: PIR | dToF | NFC ────────────────────────────────────────────
    row2_y = row1_y + card_h + pad
    three_w = (W - pad * 4) // 3
    row2_h = int(90 * display.scale)

    # PIR card
    pir_motion = pir.motion_detected if pir else False
    pir_colour = COLOUR_ERROR if pir_motion else (COLOUR_SUCCESS if not pir_err else COLOUR_MUTED)
    pir_value = "MOTION" if pir_motion else ("OK" if not pir_err else "ERR")
    display.draw_sensor_card(
        pygame.Rect(pad, row2_y, three_w, row2_h),
        f"PIR Motion  (×{pir_events})",
        pir_value,
        "",
        pir_colour,
        "error" if pir_motion else ("ok" if not pir_err else "off"),
    )

    # dToF card
    if dtof is not None:
        d = dtof.center_distance_mm
        dtof_val = f"{d}" if d >= 0 else "—"
        dtof_unit = "mm"
        dtof_status = "warn" if 0 < d < 300 else "ok"
    else:
        dtof_val = "ERR" if dtof_err else "N/A"
        dtof_unit = ""
        dtof_status = "off"

    display.draw_sensor_card(
        pygame.Rect(pad * 2 + three_w, row2_y, three_w, row2_h),
        "dToF Distance (centre)",
        dtof_val,
        dtof_unit,
        COLOUR_ACCENT,
        dtof_status,
    )

    # NFC card
    if nfc is not None:
        nfc_val = "RF ON" if nfc.rf_field_present else "IDLE"
        nfc_colour = COLOUR_SUCCESS if nfc.rf_field_present else COLOUR_MUTED
        nfc_status = "ok" if nfc.rf_field_present else "off"
        nfc_unit = nfc.text[:12] if nfc.text.strip("\x00") else ""
    else:
        nfc_val = "ERR" if nfc_err else "N/A"
        nfc_colour = COLOUR_MUTED
        nfc_status = "off"
        nfc_unit = ""

    display.draw_sensor_card(
        pygame.Rect(pad * 3 + three_w * 2, row2_y, three_w, row2_h),
        "NFC/RFID Tag",
        nfc_val,
        nfc_unit,
        nfc_colour,
        nfc_status,
    )

    # ── Row 3: Audio VU meter (full width) ────────────────────────────────
    row3_y = row2_y + row2_h + pad
    vu_h = H - row3_y - pad
    vu_rect = pygame.Rect(pad, row3_y, W - pad * 2, vu_h)
    display.draw_sensor_card(vu_rect, "Microphone Level", "", "", COLOUR_ACCENT)

    t_now = max(0.0, (audio_db - _DB_MIN) / (0.0 - _DB_MIN))
    bar_x = vu_rect.x + 10
    bar_y = vu_rect.y + 28
    bar_w = vu_rect.width - 130
    bar_h = vu_rect.height - 38

    vu_colour = (
        COLOUR_SUCCESS if audio_db < -12 else (COLOUR_WARNING if audio_db < -3 else COLOUR_ERROR)
    )
    display.draw_progress_bar(bar_x, bar_y + bar_h // 4, bar_w, bar_h // 2, t_now, 1.0, vu_colour)

    peak_t = max(0.0, (audio_peak - _DB_MIN) / (0.0 - _DB_MIN))
    peak_x = bar_x + int(peak_t * bar_w)
    pygame.draw.line(display.screen, COLOUR_ERROR, (peak_x, bar_y), (peak_x, bar_y + bar_h), 3)

    display.draw_text(f"{audio_db:.1f} dBFS", vu_rect.right - 115, bar_y + 4, vu_colour, "medium")
    display.draw_text(
        f"peak {audio_peak:.1f}", vu_rect.right - 115, bar_y + 30, COLOUR_MUTED, "small"
    )

    quit_btn = display.draw_quit_button()
    display.flip()
    return quit_btn


# ---------------------------------------------------------------------------
# Entry point
# ---------------------------------------------------------------------------


def main() -> None:
    stop_event = threading.Event()
    threads = [
        threading.Thread(target=_bme_thread, args=(stop_event,), daemon=True, name="bme"),
        threading.Thread(target=_pir_thread, args=(stop_event,), daemon=True, name="pir"),
        threading.Thread(target=_dtof_thread, args=(stop_event,), daemon=True, name="dtof"),
        threading.Thread(target=_nfc_thread, args=(stop_event,), daemon=True, name="nfc"),
        threading.Thread(target=_audio_thread, args=(stop_event,), daemon=True, name="audio"),
    ]

    print("Starting sensor threads…")
    for t in threads:
        t.start()

    time.sleep(0.5)  # Let sensors initialise before first draw

    with SensorDisplay("Sensor Dashboard") as display:
        quit_btn = display.draw_quit_button()
        running = True

        while running:
            running = display.handle_events(quit_btn)
            quit_btn = draw_dashboard(display)

    stop_event.set()
    for t in threads:
        t.join(timeout=2.0)
    print("Dashboard closed.")


if __name__ == "__main__":
    main()
