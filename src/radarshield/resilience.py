"""Resilience metrics for abstract synthetic measurement streams."""

from __future__ import annotations

import numpy as np
from numpy.typing import NDArray

FloatArray = NDArray[np.float64]


def apply_random_dropouts(
    measurements: FloatArray, *, dropout_rate: float = 0.1, seed: int = 7
) -> tuple[FloatArray, NDArray[np.bool_]]:
    """Replace randomly dropped rows with NaN and return the observed-row mask."""
    values = np.asarray(measurements, dtype=np.float64)
    if values.ndim != 2 or values.shape[0] == 0:
        raise ValueError("measurements must be a non-empty 2D array")
    if not 0.0 <= dropout_rate < 1.0:
        raise ValueError("dropout_rate must be in [0, 1)")

    rng = np.random.default_rng(seed)
    observed = rng.random(values.shape[0]) >= dropout_rate
    result = values.copy()
    result[~observed] = np.nan
    return result, observed


def availability_ratio(observed_mask: NDArray[np.bool_]) -> float:
    """Fraction of time steps with an available measurement."""
    mask = np.asarray(observed_mask, dtype=bool)
    if mask.ndim != 1 or mask.size == 0:
        raise ValueError("observed_mask must be a non-empty 1D array")
    return float(np.mean(mask))
