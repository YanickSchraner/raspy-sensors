"""
Tests for the INMP441 microphone.

AudioCapture math tests are pure (no hardware required).
Microphone capture tests require the INMP441 connected via I2S.

Plausibility bounds for a standard apartment room:
  - RMS > -80 dBFS  — some ambient noise must be present
  - RMS <   0 dBFS  — audio must not be clipping
  - Duration must match the requested seconds (±5%)
"""

import numpy as np
import pytest

from test_hw.audio.microphone import AudioCapture, Microphone


# ── Pure unit tests (no hardware) ─────────────────────────────────────────

def test_audio_capture_duration() -> None:
    samples = np.zeros(44100, dtype=np.float32)
    cap = AudioCapture(samples=samples, sample_rate=44100)
    assert cap.duration_s == pytest.approx(1.0, abs=0.001)


def test_audio_capture_rms_silence() -> None:
    samples = np.zeros(1000, dtype=np.float32)
    cap = AudioCapture(samples=samples, sample_rate=44100)
    assert cap.rms_db == -float("inf")


def test_audio_capture_rms_sine() -> None:
    t = np.linspace(0, 0.1, 4410, dtype=np.float32)
    samples = 0.5 * np.sin(2 * np.pi * 440 * t)
    cap = AudioCapture(samples=samples, sample_rate=44100)
    # RMS of 0.5-amplitude sine ≈ 0.354 → ~-9 dBFS
    assert -12.0 < cap.rms_db < -6.0


def test_audio_capture_peak() -> None:
    samples = np.array([0.0, 0.8, -0.9, 0.3], dtype=np.float32)
    cap = AudioCapture(samples=samples, sample_rate=44100)
    assert cap.peak_db == pytest.approx(20 * np.log10(0.9), abs=0.5)


# ── Hardware integration tests ─────────────────────────────────────────────

@pytest.fixture(scope="module")
def mic() -> Microphone:
    return Microphone()


def test_capture_returns_audio_capture(mic: Microphone) -> None:
    cap = mic.capture(0.5)
    assert isinstance(cap, AudioCapture)


def test_capture_sample_rate(mic: Microphone) -> None:
    cap = mic.capture(0.5)
    assert cap.sample_rate == 44100


def test_capture_duration_correct(mic: Microphone) -> None:
    cap = mic.capture(0.5)
    assert cap.duration_s == pytest.approx(0.5, abs=0.05)


def test_capture_not_clipping(mic: Microphone) -> None:
    """Apartment ambient audio must not clip (RMS < 0 dBFS)."""
    cap = mic.capture(0.5)
    assert cap.rms_db < 0.0, (
        f"Audio is clipping at {cap.rms_db:.1f} dBFS — check microphone gain"
    )


def test_capture_has_ambient_noise(mic: Microphone) -> None:
    """A room must have some ambient noise (RMS > -80 dBFS for 1 second)."""
    cap = mic.capture(1.0)
    assert cap.rms_db > -80.0, (
        f"Captured audio near-silent ({cap.rms_db:.1f} dBFS) — "
        "microphone may not be connected or I2S overlay not loaded"
    )
