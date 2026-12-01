"""Deterministic generators for generic, non-operational synthetic data."""

from __future__ import annotations

import numpy as np
from numpy.typing import NDArray

FloatArray = NDArray[np.float64]


def make_toy_signal(
    *,
    samples: int = 2048,
    sample_rate_hz: float = 1024.0,
    tone_hz: float = 64.0,
    noise_std: float = 0.2,
    seed: int = 7,
) -> tuple[FloatArray, FloatArray]:
    """Return time and a generic tone-plus-noise signal.

    This is a basic DSP teaching signal, not a radar waveform or sensor model.
    """
    if not isinstance(samples, (int, np.integer)) or isinstance(samples, bool) or samples < 16:
        raise ValueError("samples must be an integer of at least 16")
    if not np.isfinite([sample_rate_hz, tone_hz, noise_std]).all():
        raise ValueError("signal parameters must be finite")
    if sample_rate_hz <= 0 or not 0 < tone_hz < sample_rate_hz / 2:
        raise ValueError("require sample_rate_hz > 0 and 0 < tone_hz < Nyquist")
    if noise_std < 0:
        raise ValueError("noise_std cannot be negative")

    rng = np.random.default_rng(seed)
    time = np.arange(samples, dtype=np.float64) / sample_rate_hz
    signal = np.sin(2.0 * np.pi * tone_hz * time)
    signal += rng.normal(0.0, noise_std, size=samples)
    return time, signal.astype(np.float64)


def make_feature_dataset(
    *, samples: int = 500, anomaly_fraction: float = 0.05, seed: int = 7
) -> tuple[FloatArray, NDArray[np.int64]]:
    """Create abstract Gaussian feature clusters with injected statistical outliers."""
    if not isinstance(samples, (int, np.integer)) or isinstance(samples, bool) or samples < 20:
        raise ValueError("samples must be an integer of at least 20")
    if not np.isfinite(anomaly_fraction) or not 0.0 < anomaly_fraction < 0.5:
        raise ValueError("anomaly_fraction must be finite and between 0 and 0.5")

    rng = np.random.default_rng(seed)
    labels = np.zeros(samples, dtype=np.int64)
    features = rng.normal(0.0, 1.0, size=(samples, 4))
    count = max(1, int(round(samples * anomaly_fraction)))
    indices = rng.choice(samples, size=count, replace=False)
    features[indices] += rng.normal(5.0, 0.5, size=(count, 4))
    labels[indices] = 1
    return features.astype(np.float64), labels
