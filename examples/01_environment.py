#!/usr/bin/env python3
"""
Example 01 — BME688 Environmental Sensor
=========================================
Displays live temperature, humidity, pressure, and air-quality readings
from the Adafruit BME688 breakout on the 7-inch Touch Display 2.

Wiring (via Qwiic SHIM):
  BME688 SDA → Pi SDA (GPIO 2)
  BME688 SCL → Pi SCL (GPIO 3)
  BME688 VIN → 3.3 V
  BME688 GND → GND
  I2C address: 0x77 (SD0 high, default)
"""

import sys
import time

import pygame

sys.path.insert(0, str(__import__("pathlib").Path(__file__).parent.parent / "src"))

from test_hw.display_utils import (
    COLOUR_ACCENT,
    COLOUR_MUTED,
    COLOUR_SUCCESS,
    COLOUR_WARNING,
    SensorDisplay,
)
from test_hw.sensors.bme688 import BME688Reading, BME688Sensor


def _pressure_status(hpa: float) -> str:
    if hpa < 980:
        return "warn"
    if hpa > 1030:
        return "warn"
    return "ok"


def _humidity_status(rh: float) -> str:
    if rh < 20 or rh > 80:
        return "warn"
    return "ok"


def draw_screen(display: SensorDisplay, reading: BME688Reading) -> pygame.Rect:
    display.clear()
    display.draw_header("BME688 — Environmental Sensor")

    W, H = display.width, display.height
    pad = 12
    card_h = int(110 * display.scale)
    card_w = (W - pad * 3) // 2
    top = display.header_h + pad

    # Temperature card
    display.draw_sensor_card(
        pygame.Rect(pad, top, card_w, card_h),
        title="Temperature",
        value=f"{reading.temperature_c:.1f}",
        unit="°C",
        colour=COLOUR_WARNING,
    )
    # Humidity card
    display.draw_sensor_card(
        pygame.Rect(pad * 2 + card_w, top, card_w, card_h),
        title="Humidity",
        value=f"{reading.humidity_rh:.1f}",
        unit="%",
        colour=COLOUR_ACCENT,
        status=_humidity_status(reading.humidity_rh),
    )

    top2 = top + card_h + pad
    # Pressure card
    display.draw_sensor_card(
        pygame.Rect(pad, top2, card_w, card_h),
        title="Pressure",
        value=f"{reading.pressure_hpa:.0f}",
        unit="hPa",
        colour=COLOUR_SUCCESS,
        status=_pressure_status(reading.pressure_hpa),
    )
    # Altitude card
    display.draw_sensor_card(
        pygame.Rect(pad * 2 + card_w, top2, card_w, card_h),
        title="Altitude",
        value=f"{reading.altitude_m:.0f}",
        unit="m",
        colour=COLOUR_MUTED,
    )

    # Full-width air quality bar
    top3 = top2 + card_h + pad
    aq_rect = pygame.Rect(pad, top3, W - pad * 2, card_h)
    display.draw_sensor_card(
        aq_rect,
        title="Air Quality (gas resistance)",
        value=reading.air_quality_label,
        unit=f"{reading.gas_resistance_ohm / 1000:.0f} kΩ",
        colour=COLOUR_SUCCESS
        if reading.air_quality_label in ("Excellent", "Good")
        else COLOUR_WARNING,
    )
    # Progress bar inside the card
    display.draw_progress_bar(
        aq_rect.x + 10,
        aq_rect.bottom - 22,
        aq_rect.width - 20,
        10,
        min(reading.gas_resistance_ohm, 300_000),
        300_000,
        colour=COLOUR_SUCCESS,
    )

    # F° in bottom-right corner
    display.draw_text(
        f"{reading.temperature_f:.1f} °F",
        W - 120,
        H - 28,
        COLOUR_MUTED,
        "small",
    )

    quit_btn = display.draw_quit_button()
    display.flip()
    return quit_btn


def main() -> None:
    print("Initialising BME688…")
    try:
        sensor = BME688Sensor()
    except Exception as exc:
        print(f"ERROR: {exc}")
        sys.exit(1)

    with SensorDisplay("BME688 Environment") as display:
        quit_btn = display.draw_quit_button()
        running = True
        last_read = 0.0

        while running:
            running = display.handle_events(quit_btn)
            now = time.monotonic()
            if now - last_read >= 1.0:
                reading = sensor.read()
                last_read = now
                quit_btn = draw_screen(display, reading)
                print(
                    f"Temp={reading.temperature_c:.1f}°C  "
                    f"RH={reading.humidity_rh:.1f}%  "
                    f"P={reading.pressure_hpa:.0f} hPa  "
                    f"AQ={reading.air_quality_label}"
                )


if __name__ == "__main__":
    main()
