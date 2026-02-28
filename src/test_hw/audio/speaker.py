"""
MAX98357A I2S Class-D amplifier / speaker wrapper.

Hardware: Adafruit I2S 3W Class D Amplifier Breakout — MAX98357A
Interface: I2S (same bus as INMP441, but output direction)
Library:   sounddevice (wraps PortAudio / ALSA)

Before use add to /boot/firmware/config.txt:
    dtoverlay=hifiberry-dac
and reboot.

The amplifier appears as an ALSA playback device (usually hw:1,0).
"""

from __future__ import annotations

import math

import numpy as np
import numpy.typing as npt
import sounddevice as sd


def _sine_wave(
    frequency_hz: float,
    duration_s: float,
    amplitude: float,
    sample_rate: int,
) -> npt.NDArray[np.float32]:
    """Generate a mono sine wave as float32 samples."""
    t = np.linspace(0, duration_s, int(sample_rate * duration_s), endpoint=False)
    return (amplitude * np.sin(2 * math.pi * frequency_hz * t)).astype(np.float32)


def _beep_sequence(
    frequencies: list[float],
    duration_s: float,
    amplitude: float,
    sample_rate: int,
) -> npt.NDArray[np.float32]:
    """Concatenate multiple sine tones into one array."""
    parts = [_sine_wave(f, duration_s, amplitude, sample_rate) for f in frequencies]
    return np.concatenate(parts)


class Speaker:
    """
    Plays audio through the MAX98357A I2S amplifier via sounddevice / ALSA.

    Parameters
    ----------
    device:
        ALSA device string or integer index.  ``None`` uses the default output.
        On a Pi with only the I2S DAC this is usually ``"hw:1,0"``.
    sample_rate:
        Playback rate in Hz. 44100 Hz is a safe default.
    amplitude:
        Volume scalar in the range (0.0, 1.0].
    """

    def __init__(
        self,
        device: str | int | None = None,
        sample_rate: int = 44100,
        amplitude: float = 0.4,
    ) -> None:
        self._device = device
        self._sample_rate = sample_rate
        self._amplitude = amplitude

    def play(self, samples: npt.NDArray[np.float32]) -> None:
        """Play a mono float32 sample array and block until done."""
        sd.play(samples, samplerate=self._sample_rate, device=self._device, blocking=True)

    def tone(self, frequency_hz: float = 440.0, duration_s: float = 0.5) -> None:
        """Play a pure sine tone of *frequency_hz* Hz for *duration_s* seconds."""
        wave = _sine_wave(frequency_hz, duration_s, self._amplitude, self._sample_rate)
        self.play(wave)

    def beep_ok(self) -> None:
        """Play a short ascending two-tone 'OK' chime (C5 → E5)."""
        wave = _beep_sequence([523.25, 659.25], 0.15, self._amplitude, self._sample_rate)
        self.play(wave)

    def beep_error(self) -> None:
        """Play a low descending two-tone 'error' beep (G4 → D4)."""
        wave = _beep_sequence([392.0, 293.66], 0.2, self._amplitude, self._sample_rate)
        self.play(wave)

    def beep_motion(self) -> None:
        """Play a short blip to signal motion detection."""
        wave = _sine_wave(880.0, 0.08, self._amplitude * 0.6, self._sample_rate)
        self.play(wave)

    def silence(self, duration_s: float = 0.1) -> None:
        """Output silence for *duration_s* seconds (flushes playback buffer)."""
        samples = np.zeros(int(self._sample_rate * duration_s), dtype=np.float32)
        self.play(samples)

    def list_devices(self) -> str:
        """Return a formatted string listing all available audio devices."""
        return str(sd.query_devices())
