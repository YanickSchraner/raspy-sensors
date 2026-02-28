"""
INMP441 MEMS microphone wrapper.

Hardware: Generic INMP441 I2S omnidirectional digital microphone
Interface: I2S (Pi hardware I2S, exposed via ALSA sound card)
Library:   sounddevice (wraps PortAudio / ALSA)

Before use, add to /boot/firmware/config.txt:
    dtoverlay=googlevoicehat-soundcard
or for a bare I2S mic:
    dtoverlay=i2s-mmap
and reboot.

The INMP441 appears as an ALSA capture device (usually hw:1,0 or hw:2,0).
"""

from __future__ import annotations

from collections.abc import Callable
from dataclasses import dataclass

import numpy as np
import numpy.typing as npt
import sounddevice as sd


@dataclass
class AudioCapture:
    """A captured audio buffer."""

    samples: npt.NDArray[np.float32]
    """Mono audio samples in the range [-1.0, 1.0]."""

    sample_rate: int
    """Sample rate in Hz."""

    @property
    def duration_s(self) -> float:
        """Duration of the capture in seconds."""
        return len(self.samples) / self.sample_rate

    @property
    def rms_db(self) -> float:
        """Root-mean-square level in dBFS (-inf … 0)."""
        rms = float(np.sqrt(np.mean(self.samples**2)))
        if rms == 0:
            return -float("inf")
        import math

        return 20 * math.log10(rms)

    @property
    def peak_db(self) -> float:
        """Peak level in dBFS."""
        peak = float(np.max(np.abs(self.samples)))
        if peak == 0:
            return -float("inf")
        import math

        return 20 * math.log10(peak)


class Microphone:
    """
    Records audio from the INMP441 I2S microphone via sounddevice / ALSA.

    Parameters
    ----------
    device:
        ALSA device string or integer index.  ``None`` uses the default
        input device.  On a Pi with only the I2S mic this is usually ``"hw:1,0"``.
    sample_rate:
        Capture rate in Hz. The INMP441 supports up to 96 kHz; 44100 Hz is standard.
    channels:
        Number of channels to record (1 = mono).
    """

    def __init__(
        self,
        device: str | int | None = None,
        sample_rate: int = 44100,
        channels: int = 1,
    ) -> None:
        self._device = device
        self._sample_rate = sample_rate
        self._channels = channels

    def capture(self, duration_s: float = 1.0) -> AudioCapture:
        """Record *duration_s* seconds of audio and return the buffer."""
        frames = int(self._sample_rate * duration_s)
        raw = sd.rec(
            frames,
            samplerate=self._sample_rate,
            channels=self._channels,
            dtype="float32",
            device=self._device,
            blocking=True,
        )
        samples: npt.NDArray[np.float32] = raw[:, 0] if self._channels == 1 else raw
        return AudioCapture(samples=samples, sample_rate=self._sample_rate)

    def stream_rms(
        self,
        callback: Callable[[float], None],
        duration_s: float = 10.0,
        block_size: int = 1024,
    ) -> None:
        """
        Stream RMS levels (in dBFS) to *callback* for *duration_s* seconds.

        Useful for a live VU-meter on the display.
        """
        import math

        def _cb(
            indata: npt.NDArray[np.float32],
            frames: int,  # noqa: ARG001
            _time: object,
            status: sd.CallbackFlags,  # noqa: ARG001
        ) -> None:
            rms = float(np.sqrt(np.mean(indata**2)))
            db = 20 * math.log10(rms) if rms > 0 else -float("inf")
            callback(db)

        with sd.InputStream(
            samplerate=self._sample_rate,
            channels=self._channels,
            dtype="float32",
            device=self._device,
            blocksize=block_size,
            callback=_cb,
        ):
            sd.sleep(int(duration_s * 1000))

    def list_devices(self) -> str:
        """Return a formatted string listing all available audio devices."""
        return str(sd.query_devices())
