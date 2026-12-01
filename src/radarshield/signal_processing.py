"""Basic DSP helpers for generic synthetic signals."""

from __future__ import annotations

import numpy as np
from numpy.typing import NDArray
from scipy.signal import spectrogram

FloatArray = NDArray[np.float64]


def power_spectrum(signal: FloatArray, sample_rate_hz: float) -> tuple[FloatArray, FloatArray]:
    """Return one-sided frequency bins and normalized power for a real-valued signal."""
    values = np.asarray(signal, dtype=np.float64)
    if values.ndim != 1 or values.size < 2:
        raise ValueError("signal must be a 1D array with at least two samples")
    if sample_rate_hz <= 0:
        raise ValueError("sample_rate_hz must be positive")

    windowed = values - np.mean(values)
    spectrum = np.fft.rfft(windowed)
    frequencies = np.fft.rfftfreq(values.size, d=1.0 / sample_rate_hz)
    power = (np.abs(spectrum) ** 2) / values.size**2
    return frequencies.astype(np.float64), power.astype(np.float64)


def make_spectrogram(
    signal: FloatArray, sample_rate_hz: float
) -> tuple[FloatArray, FloatArray, FloatArray]:
    """Return time bins, frequency bins, and power density for a generic signal."""
    values = np.asarray(signal, dtype=np.float64)
    if values.ndim != 1 or values.size < 8:
        raise ValueError("signal must be 1D with at least eight samples")
    if sample_rate_hz <= 0:
        raise ValueError("sample_rate_hz must be positive")

    frequencies, times, power = spectrogram(values, fs=sample_rate_hz)
    return (
        times.astype(np.float64),
        frequencies.astype(np.float64),
        power.astype(np.float64),
    )
