"""Tests for the composite synthetic benchmark suite."""

import json

import pytest

from radarshield.benchmark_suite import (
    DEFAULT_LIMITATIONS,
    run_composite_synthetic_suite,
    save_suite_manifest,
)


def test_composite_suite_is_reproducible_and_records_provenance(tmp_path):
    first, first_manifest = run_composite_synthetic_suite(
        seed=17,
        anomaly_samples=240,
        trajectory_samples=80,
        dropout_rates=(0.0, 0.25),
        burst_length=5,
    )
    second, second_manifest = run_composite_synthetic_suite(
        seed=17,
        anomaly_samples=240,
        trajectory_samples=80,
        dropout_rates=(0.0, 0.25),
        burst_length=5,
    )

    assert first.anomaly_metrics == second.anomaly_metrics
    assert first.candidate_anomaly_metrics == second.candidate_anomaly_metrics
    assert first.anomaly_comparison == second.anomaly_comparison
    assert set(first.anomaly_comparison) == {
        "synthetic_baseline_isolation_forest",
        "sklearn_local_outlier_factor",
    }
    baseline_metrics = first.anomaly_comparison["synthetic_baseline_isolation_forest"]
    candidate_metrics = first.anomaly_comparison["sklearn_local_outlier_factor"]
    assert baseline_metrics == first.anomaly_metrics
    assert candidate_metrics == first.candidate_anomaly_metrics
    for model_metrics in first.anomaly_comparison.values():
        assert model_metrics["roc_auc"] is not None
        assert 0.0 <= model_metrics["f1"] <= 1.0
    assert len(first.resilience_cases) == len(second.resilience_cases) == 4
    for left, right in zip(first.resilience_cases, second.resilience_cases, strict=True):
        assert left["dropout_rate"] == right["dropout_rate"]
        assert left["pattern"] == right["pattern"]
        assert left["observed_samples"] == right["observed_samples"]
        assert left["position_rmse"] == pytest.approx(right["position_rmse"])
        assert left["velocity_rmse"] == pytest.approx(right["velocity_rmse"])
        assert left["processing_seconds"] >= 0
        assert right["processing_seconds"] >= 0

    assert first_manifest.experiment_id == "composite-synthetic-benchmark"
    assert first_manifest.seed == 17
    assert first_manifest.configuration_sha256 == second_manifest.configuration_sha256
    assert first_manifest.dimensions["anomaly_train_samples"] == 168
    assert first_manifest.dimensions["anomaly_test_samples"] == 72
    assert first_manifest.dimensions["resilience_cases"] == 4
    assert first_manifest.limitations == DEFAULT_LIMITATIONS

    path = save_suite_manifest(first_manifest, tmp_path / "nested" / "manifest.json")
    payload = json.loads(path.read_text(encoding="utf-8"))
    assert payload["experiment_id"] == "composite-synthetic-benchmark"
    assert payload["metrics"]["anomaly_metrics"] == first.anomaly_metrics
    assert payload["metrics"]["candidate_anomaly_metrics"] == first.candidate_anomaly_metrics
    assert payload["metrics"]["anomaly_comparison"] == first.anomaly_comparison
    assert len(payload["metrics"]["resilience_cases"]) == 4


@pytest.mark.parametrize(
    ("kwargs", "message"),
    [
        ({"seed": -1}, "seed"),
        ({"seed": True}, "seed"),
        ({"anomaly_samples": 19}, "anomaly_samples"),
        ({"trajectory_samples": 1}, "trajectory_samples"),
        ({"burst_length": 0}, "burst_length"),
        ({"anomaly_fraction": 0.0}, "anomaly_fraction"),
        ({"anomaly_fraction": 0.5}, "anomaly_fraction"),
        ({"anomaly_fraction": float("nan")}, "anomaly_fraction"),
        ({"test_size": 0.0}, "test_size"),
        ({"test_size": 1.0}, "test_size"),
        ({"test_size": float("inf")}, "test_size"),
        ({"test_size": True}, "test_size"),
        ({"dropout_rates": ()}, "dropout_rates"),
        ({"dropout_rates": [0.1, 0.2]}, "dropout_rates"),
        ({"dropout_rates": (0.1, True)}, "dropout_rates"),
        ({"dropout_rates": (0.1, float("nan"))}, "dropout_rates"),
        ({"dropout_rates": (0.1, "invalid")}, "dropout_rates"),
    ],
)
def test_composite_suite_rejects_invalid_configuration(kwargs, message):
    with pytest.raises(ValueError, match=message):
        run_composite_synthetic_suite(**kwargs)


def test_composite_suite_rejects_unstratifiable_small_dataset():
    with pytest.raises(ValueError, match="stratified split"):
        run_composite_synthetic_suite(anomaly_samples=20, anomaly_fraction=0.01)


def test_composite_suite_rejects_invalid_dropout_rates():
    with pytest.raises(ValueError, match="dropout_rates"):
        run_composite_synthetic_suite(dropout_rates=(0.0, 1.0))
