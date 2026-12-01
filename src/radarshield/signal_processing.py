"""Basic DSP helpers for generic synthetic signals."""

from __future__ import annotations

import numpy as np
from numpy.typing import NDArray
from scipy.signal import spectrogram

FloatArray = NDArray[np.float64]


def _validated_signal(signal: FloatArray, sample_rate_hz: float, minimum: int) -> FloatArray:
    values = np.asarray(signal, dtype=np.float64)
    if values.ndim != 1 or values.size < minimum:
        raise ValueError(f"signal must be a 1D array with at least {minimum} samples")
    if not np.isfinite(values).all():
        raise ValueError("signal must contain only finite values")
    if not np.isfinite(sample_rate_hz) or sample_rate_hz <= 0:
        raise ValueError("sample_rate_hz must be finite and positive")
    return values


def power_spectrum(signal: FloatArray, sample_rate_hz: float) -> tuple[FloatArray, FloatArray]:
    """Return one-sided frequency bins and normalized power for a real-valued signal."""
    values = _validated_signal(signal, sample_rate_hz, 2)
    windowed = values - np.mean(values)
    spectrum = np.fft.rfft(windowed)
    frequencies = np.fft.rfftfreq(values.size, d=1.0 / sample_rate_hz)
    power = (np.abs(spectrum) ** 2) / values.size**2
    return frequencies.astype(np.float64), power.astype(np.float64)


def make_spectrogram(
    signal: FloatArray, sample_rate_hz: float
) -> tuple[FloatArray, FloatArray, FloatArray]:
    """Return time bins, frequency bins, and power density for a generic signal."""
    values = _validated_signal(signal, sample_rate_hz, 8)
    frequencies, times, power = spectrogram(values, fs=sample_rate_hz)
    return (
        times.astype(np.float64),
        frequencies.astype(np.float64),
        power.astype(np.float64),
    )
