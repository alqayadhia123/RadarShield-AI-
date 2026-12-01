import numpy as np
import pytest

from radarshield.resilience import (
    apply_burst_dropouts,
    apply_random_dropouts,
    run_resilience_stress_matrix,
)


def _trajectory(samples: int = 160) -> tuple[np.ndarray, np.ndarray]:
    time = np.arange(samples, dtype=np.float64)
    truth = np.column_stack(
        (2.0 * time, -0.5 * time, np.full(samples, 2.0), np.full(samples, -0.5))
    )
    rng = np.random.default_rng(2026)
    measurements = truth[:, :2] + rng.normal(0.0, 0.2, size=(samples, 2))
    return truth, measurements


def test_burst_dropout_is_reproducible_and_exact_count() -> None:
    _, measurements = _trajectory()
    first, first_mask = apply_burst_dropouts(
        measurements, dropout_rate=0.25, burst_length=6, seed=12
    )
    second, second_mask = apply_burst_dropouts(
        measurements, dropout_rate=0.25, burst_length=6, seed=12
    )
    assert np.array_equal(first_mask, second_mask)
    assert np.array_equal(np.isnan(first), np.isnan(second))
    assert np.count_nonzero(~first_mask) == 40
    assert np.isnan(first[~first_mask]).all()
    assert np.isfinite(first[first_mask]).all()


@pytest.mark.parametrize("pattern", ["bernoulli", "burst"])
def test_stress_matrix_is_reproducible_and_reports_separate_patterns(pattern: str) -> None:
    truth, measurements = _trajectory()
    kwargs = {
        "dropout_rates": (0.0, 0.2, 0.5),
        "patterns": (pattern,),
        "seed": 41,
    }
    first = run_resilience_stress_matrix(truth, measurements, **kwargs)
    second = run_resilience_stress_matrix(truth, measurements, **kwargs)
    assert len(first) == 3
    for left, right in zip(first, second, strict=True):
        assert left.dropout_rate == right.dropout_rate
        assert left.pattern == right.pattern
        assert left.observed_samples == right.observed_samples
        assert left.position_rmse == pytest.approx(right.position_rmse)
        assert left.velocity_rmse == pytest.approx(right.velocity_rmse)
        assert left.processing_seconds >= 0
        assert left.processing_seconds_per_sample >= 0


def test_stress_matrix_returns_both_dropout_patterns() -> None:
    truth, measurements = _trajectory()
    results = run_resilience_stress_matrix(
        truth, measurements, dropout_rates=(0.1, 0.4), patterns=("bernoulli", "burst")
    )
    assert [(item.dropout_rate, item.pattern) for item in results] == [
        (0.1, "bernoulli"),
        (0.1, "burst"),
        (0.4, "bernoulli"),
        (0.4, "burst"),
    ]


@pytest.mark.parametrize(
    ("truth", "measurements"),
    [
        (np.zeros((10, 3)), np.zeros((10, 2))),
        (np.zeros((10, 4)), np.zeros((9, 2))),
        (np.zeros((10, 4)), np.full((10, 2), np.nan)),
    ],
)
def test_stress_matrix_rejects_invalid_shapes_and_non_finite_data(
    truth: np.ndarray, measurements: np.ndarray
) -> None:
    with pytest.raises(ValueError):
        run_resilience_stress_matrix(truth, measurements)


def test_stress_matrix_rejects_insufficient_observations() -> None:
    truth, measurements = _trajectory(samples=20)
    with pytest.raises(ValueError, match="fewer than two observations"):
        run_resilience_stress_matrix(
            truth, measurements, dropout_rates=(0.99,), patterns=("burst",)
        )


def test_dropout_functions_reject_non_finite_source_measurements() -> None:
    values = np.ones((20, 2))
    values[0, 0] = np.inf
    with pytest.raises(ValueError):
        apply_random_dropouts(values)
    with pytest.raises(ValueError):
        apply_burst_dropouts(values)
