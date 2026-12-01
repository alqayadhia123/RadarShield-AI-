"""Resilience stress tests for abstract synthetic measurement streams."""

from __future__ import annotations

from dataclasses import asdict, dataclass
from time import perf_counter
from typing import Literal

import numpy as np
from numpy.typing import ArrayLike, NDArray

FloatArray = NDArray[np.float64]
DropoutPattern = Literal["bernoulli", "burst"]


@dataclass(frozen=True, slots=True)
class ResilienceResult:
    """One tracking result for a dropout-rate / dropout-pattern pair."""

    dropout_rate: float
    pattern: str
    total_samples: int
    observed_samples: int
    missing_samples: int
    availability: float
    position_rmse: float
    velocity_rmse: float
    processing_seconds: float
    processing_seconds_per_sample: float

    def to_dict(self) -> dict[str, float | int | str]:
        """Return a JSON-compatible result."""
        return asdict(self)


def _validate_measurements(measurements: ArrayLike) -> FloatArray:
    values = np.asarray(measurements, dtype=np.float64)
    if values.ndim != 2 or values.shape[0] < 2 or values.shape[1] != 2:
        raise ValueError("measurements must have shape (n>=2, 2)")
    if not np.isfinite(values).all():
        raise ValueError("input measurements must contain only finite values")
    return values


def apply_random_dropouts(
    measurements: FloatArray, *, dropout_rate: float = 0.1, seed: int = 7
) -> tuple[FloatArray, NDArray[np.bool_]]:
    """Apply independent Bernoulli row dropouts; missing rows are represented by NaN."""
    values = np.asarray(measurements, dtype=np.float64)
    if values.ndim != 2 or values.shape[0] == 0:
        raise ValueError("measurements must be a non-empty 2D array")
    if not np.isfinite(values).all():
        raise ValueError("measurements must contain only finite values")
    if not np.isfinite(dropout_rate) or not 0.0 <= dropout_rate < 1.0:
        raise ValueError("dropout_rate must be finite and in [0, 1)")
    if isinstance(seed, bool) or not isinstance(seed, (int, np.integer)):
        raise ValueError("seed must be an integer")

    rng = np.random.default_rng(seed)
    observed = rng.random(values.shape[0]) >= dropout_rate
    result = values.copy()
    result[~observed] = np.nan
    return result, observed


def apply_burst_dropouts(
    measurements: ArrayLike,
    *,
    dropout_rate: float = 0.1,
    burst_length: int = 5,
    seed: int = 7,
) -> tuple[FloatArray, NDArray[np.bool_]]:
    """Apply deterministic contiguous missing bursts with an exact target row count."""
    values = np.asarray(measurements, dtype=np.float64)
    if values.ndim != 2 or values.shape[0] == 0:
        raise ValueError("measurements must be a non-empty 2D array")
    if not np.isfinite(values).all():
        raise ValueError("measurements must contain only finite values")
    if not np.isfinite(dropout_rate) or not 0.0 <= dropout_rate < 1.0:
        raise ValueError("dropout_rate must be finite and in [0, 1)")
    if isinstance(burst_length, bool) or not isinstance(burst_length, int) or burst_length < 1:
        raise ValueError("burst_length must be a positive integer")
    if isinstance(seed, bool) or not isinstance(seed, (int, np.integer)):
        raise ValueError("seed must be an integer")

    count = int(round(values.shape[0] * dropout_rate))
    missing = np.zeros(values.shape[0], dtype=bool)
    rng = np.random.default_rng(seed)
    starts = rng.permutation(values.shape[0])
    remaining = count
    for start in starts:
        if remaining == 0:
            break
        stop = min(int(start) + burst_length, values.shape[0])
        available = np.flatnonzero(~missing[int(start) : stop]) + int(start)
        if available.size == 0:
            continue
        selected = available[:remaining]
        missing[selected] = True
        remaining -= int(selected.size)

    observed = ~missing
    result = values.copy()
    result[missing] = np.nan
    return result, observed


def availability_ratio(observed_mask: NDArray[np.bool_]) -> float:
    """Fraction of time steps with an available measurement."""
    mask = np.asarray(observed_mask, dtype=bool)
    if mask.ndim != 1 or mask.size == 0:
        raise ValueError("observed_mask must be a non-empty 1D array")
    return float(np.mean(mask))


def _estimate_states(
    truth_states: FloatArray,
    measurements: FloatArray,
    observed: NDArray[np.bool_],
    *,
    dt: float,
    process_noise: float,
    measurement_noise: float,
) -> tuple[float, float]:
    observed_indices = np.flatnonzero(observed)
    if observed_indices.size < 2:
        raise ValueError("each stress case requires at least two observed measurements")

    first, second = int(observed_indices[0]), int(observed_indices[1])
    elapsed = (second - first) * dt
    velocity = (measurements[second] - measurements[first]) / elapsed
    state = np.array(
        [
            measurements[first, 0],
            measurements[first, 1],
            velocity[0],
            velocity[1],
        ],
        dtype=np.float64,
    )
    covariance = np.diag([measurement_noise, measurement_noise, 10.0, 10.0])
    transition = np.array(
        [
            [1.0, 0.0, dt, 0.0],
            [0.0, 1.0, 0.0, dt],
            [0.0, 0.0, 1.0, 0.0],
            [0.0, 0.0, 0.0, 1.0],
        ],
        dtype=np.float64,
    )
    observation = np.array([[1.0, 0.0, 0.0, 0.0], [0.0, 1.0, 0.0, 0.0]])
    q = process_noise * np.eye(4)
    r = measurement_noise * np.eye(2)
    identity = np.eye(4)
    estimates: list[FloatArray] = []

    for index in range(first, truth_states.shape[0]):
        if index > first:
            state = transition @ state
            covariance = transition @ covariance @ transition.T + q
            covariance = 0.5 * (covariance + covariance.T)
        if observed[index]:
            innovation = measurements[index] - observation @ state
            innovation_covariance = observation @ covariance @ observation.T + r
            gain = np.linalg.solve(
                innovation_covariance, observation @ covariance
            ).T
            state = state + gain @ innovation
            residual = identity - gain @ observation
            covariance = residual @ covariance @ residual.T + gain @ r @ gain.T
            covariance = 0.5 * (covariance + covariance.T)
        estimates.append(state.copy())

    estimate_array = np.asarray(estimates)
    truth = truth_states[first:]
    position_rmse = float(np.sqrt(np.mean((estimate_array[:, :2] - truth[:, :2]) ** 2)))
    velocity_rmse = float(np.sqrt(np.mean((estimate_array[:, 2:] - truth[:, 2:]) ** 2)))
    return position_rmse, velocity_rmse


def run_resilience_stress_matrix(
    truth_states: ArrayLike,
    measurements: ArrayLike,
    *,
    dropout_rates: tuple[float, ...] = (0.0, 0.1, 0.2, 0.3, 0.4, 0.5, 0.6, 0.7),
    patterns: tuple[DropoutPattern, ...] = ("bernoulli", "burst"),
    burst_length: int = 5,
    seed: int = 7,
    dt: float = 1.0,
    process_noise: float = 0.1,
    measurement_noise: float = 1.0,
) -> list[ResilienceResult]:
    """Evaluate abstract 2D state estimation across dropout rates and patterns.

    Truth rows are [x, y, vx, vy]; measurements contain only [x, y].
    The first available measurement initializes the filter and the second
    initializes velocity. Errors are reported from the first observed sample
    onward; unavailable measurements are never replaced by zeros.
    """
    truth = np.asarray(truth_states, dtype=np.float64)
    observed_values = _validate_measurements(measurements)
    if truth.ndim != 2 or truth.shape != (observed_values.shape[0], 4):
        raise ValueError("truth_states must have shape (n, 4) matching measurements")
    if not np.isfinite(truth).all():
        raise ValueError("truth_states must contain only finite values")
    if not np.isfinite([dt, process_noise, measurement_noise]).all():
        raise ValueError("filter parameters must be finite")
    if dt <= 0 or process_noise < 0 or measurement_noise <= 0:
        raise ValueError("dt and measurement_noise must be positive; process_noise non-negative")
    if isinstance(seed, bool) or not isinstance(seed, (int, np.integer)) or seed < 0:
        raise ValueError("seed must be a non-negative integer")
    if not dropout_rates or any(
        not np.isfinite(rate) or not 0.0 <= rate < 1.0 for rate in dropout_rates
    ):
        raise ValueError("dropout_rates must be non-empty and each in [0, 1)")
    if not patterns or any(pattern not in ("bernoulli", "burst") for pattern in patterns):
        raise ValueError("patterns may contain only 'bernoulli' and 'burst'")

    results: list[ResilienceResult] = []
    for rate_index, rate in enumerate(dropout_rates):
        for pattern_index, pattern in enumerate(patterns):
            seed_sequence = np.random.SeedSequence([seed, rate_index, pattern_index])
            case_seed = int(seed_sequence.generate_state(1)[0])
            if pattern == "bernoulli":
                dropped, mask = apply_random_dropouts(
                    observed_values, dropout_rate=rate, seed=case_seed
                )
            else:
                dropped, mask = apply_burst_dropouts(
                    observed_values,
                    dropout_rate=rate,
                    burst_length=burst_length,
                    seed=case_seed,
                )
            if np.count_nonzero(mask) < 2:
                raise ValueError(
                    f"stress case rate={rate}, pattern={pattern} has fewer than two observations"
                )
            started = perf_counter()
            position_rmse, velocity_rmse = _estimate_states(
                truth,
                dropped,
                mask,
                dt=dt,
                process_noise=process_noise,
                measurement_noise=measurement_noise,
            )
            elapsed = perf_counter() - started
            observed_count = int(np.count_nonzero(mask))
            total = int(mask.size)
            results.append(
                ResilienceResult(
                    dropout_rate=float(rate),
                    pattern=pattern,
                    total_samples=total,
                    observed_samples=observed_count,
                    missing_samples=total - observed_count,
                    availability=observed_count / total,
                    position_rmse=position_rmse,
                    velocity_rmse=velocity_rmse,
                    processing_seconds=elapsed,
                    processing_seconds_per_sample=elapsed / total,
                )
            )
    return results
