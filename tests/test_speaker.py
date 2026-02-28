"""Tests for the MAX98357A speaker wrapper (sounddevice mocked)."""

from unittest.mock import MagicMock, patch

import numpy as np
import pytest

from test_hw.audio.speaker import Speaker, _beep_sequence, _sine_wave


def test_sine_wave_length():
    wave = _sine_wave(440.0, 1.0, 0.5, 44100)
    assert len(wave) == 44100


def test_sine_wave_amplitude():
    wave = _sine_wave(440.0, 0.1, 0.5, 44100)
    assert float(np.max(np.abs(wave))) <= 0.51  # amplitude should not exceed 0.5 + float error


def test_sine_wave_dtype():
    wave = _sine_wave(440.0, 0.1, 0.5, 44100)
    assert wave.dtype == np.float32


def test_beep_sequence_concatenates():
    wave = _beep_sequence([440.0, 880.0], 0.1, 0.5, 44100)
    assert len(wave) == 2 * int(44100 * 0.1)


@pytest.fixture()
def mock_speaker():
    with patch("test_hw.audio.speaker.sd") as mock_sd:
        mock_sd.play = MagicMock()
        yield Speaker(device=None, sample_rate=44100, amplitude=0.4), mock_sd


def test_tone_calls_play(mock_speaker):
    speaker, mock_sd = mock_speaker
    speaker.tone(440.0, 0.1)
    mock_sd.play.assert_called_once()


def test_beep_ok_calls_play(mock_speaker):
    speaker, mock_sd = mock_speaker
    speaker.beep_ok()
    mock_sd.play.assert_called_once()


def test_beep_error_calls_play(mock_speaker):
    speaker, mock_sd = mock_speaker
    speaker.beep_error()
    mock_sd.play.assert_called_once()


def test_silence(mock_speaker):
    speaker, mock_sd = mock_speaker
    speaker.silence(0.1)
    mock_sd.play.assert_called_once()
    args = mock_sd.play.call_args[0]
    samples = args[0]
    assert np.all(samples == 0.0)
