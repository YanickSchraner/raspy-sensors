"""
Tests for the MAX98357A speaker wrapper.

Wave-generation tests are pure (no hardware required).
Speaker playback tests require the MAX98357A connected via I2S.
"""

import numpy as np
import pytest

from test_hw.audio.speaker import Speaker, _beep_sequence, _sine_wave


# ── Pure unit tests (no hardware) ─────────────────────────────────────────

def test_sine_wave_length() -> None:
    wave = _sine_wave(440.0, 1.0, 0.5, 44100)
    assert len(wave) == 44100


def test_sine_wave_amplitude() -> None:
    wave = _sine_wave(440.0, 0.1, 0.5, 44100)
    assert float(np.max(np.abs(wave))) <= 0.51


def test_sine_wave_dtype() -> None:
    wave = _sine_wave(440.0, 0.1, 0.5, 44100)
    assert wave.dtype == np.float32


def test_beep_sequence_concatenates() -> None:
    wave = _beep_sequence([440.0, 880.0], 0.1, 0.5, 44100)
    assert len(wave) == 2 * int(44100 * 0.1)


# ── Hardware integration tests ─────────────────────────────────────────────

@pytest.fixture(scope="module")
def speaker() -> Speaker:
    return Speaker(amplitude=0.3)


def test_tone_plays_without_error(speaker: Speaker) -> None:
    """Play a short tone — fails if the audio output device is unavailable."""
    speaker.tone(440.0, 0.1)


def test_beep_ok_plays_without_error(speaker: Speaker) -> None:
    speaker.beep_ok()


def test_beep_error_plays_without_error(speaker: Speaker) -> None:
    speaker.beep_error()


def test_silence_plays_without_error(speaker: Speaker) -> None:
    speaker.silence(0.05)
