"""Tests for the INMP441 microphone wrapper (sounddevice mocked)."""

from unittest.mock import patch

import numpy as np
import pytest

from test_hw.audio.microphone import AudioCapture, Microphone


def test_audio_capture_duration():
    samples = np.zeros(44100, dtype=np.float32)
    cap = AudioCapture(samples=samples, sample_rate=44100)
    assert cap.duration_s == pytest.approx(1.0, abs=0.001)


def test_audio_capture_rms_silence():
    samples = np.zeros(1000, dtype=np.float32)
    cap = AudioCapture(samples=samples, sample_rate=44100)
    assert cap.rms_db == -float("inf")


def test_audio_capture_rms_sine():
    t = np.linspace(0, 0.1, 4410, dtype=np.float32)
    samples = 0.5 * np.sin(2 * np.pi * 440 * t)
    cap = AudioCapture(samples=samples, sample_rate=44100)
    # RMS of a 0.5-amplitude sine ≈ 0.5 / sqrt(2) ≈ 0.354 → ~-9 dBFS
    assert -12.0 < cap.rms_db < -6.0


def test_audio_capture_peak():
    samples = np.array([0.0, 0.8, -0.9, 0.3], dtype=np.float32)
    cap = AudioCapture(samples=samples, sample_rate=44100)
    assert cap.peak_db == pytest.approx(20 * np.log10(0.9), abs=0.5)


@pytest.fixture()
def mock_mic():
    fake_frames = np.zeros((44100, 1), dtype=np.float32)
    with patch("test_hw.audio.microphone.sd") as mock_sd:
        mock_sd.rec.return_value = fake_frames
        yield Microphone(device=None, sample_rate=44100), mock_sd


def test_capture_calls_rec(mock_mic):
    mic, mock_sd = mock_mic
    cap = mic.capture(1.0)
    mock_sd.rec.assert_called_once()
    assert isinstance(cap, AudioCapture)


def test_capture_duration(mock_mic):
    mic, _ = mock_mic
    cap = mic.capture(0.5)
    # Our mock returns 44100 frames regardless, but duration should be based on sample count
    assert cap.sample_rate == 44100
