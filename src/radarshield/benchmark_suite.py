"""Composite synthetic anomaly and abstract resilience benchmark suite."""

from __future__ import annotations

from dataclasses import asdict, dataclass
from math import ceil
from pathlib import Path
from typing import Any

import numpy as np
from sklearn.model_selection import train_test_split
from sklearn.neighbors import LocalOutlierFactor

from radarshield.anomaly import SyntheticAnomalyDetector
from radarshield.experiments import (
    ExperimentManifest,
    create_experiment_manifest,
    write_experiment_manifest,
)
from radarshield.metrics import evaluate_detection
from radarshield.model_adapters import SklearnOutlierAdapter
from radarshield.resilience import run_resilience_stress_matrix
from radarshield.synthetic_data import make_feature_dataset

DEFAULT_LIMITATIONS: tuple[str, ...] = (
    "Synthetic and abstract data only; not evidence of real-world or operational performance.",
    "MQTT telemetry ingestion is read-only and tested with synthetic payloads unless authorized.",
    "Processing-time figures are descriptive and depend on runtime hardware and load.",
)


@dataclass(frozen=True, slots=True)
class SuiteSummary:
    """Aggregated summary of synthetic anomaly and tracking-resilience runs."""

    anomaly_metrics: dict[str, Any]
    candidate_anomaly_metrics: dict[str, Any]
    resilience_cases: list[dict[str, Any]]

    @property
    def anomaly_comparison(self) -> dict[str, dict[str, Any]]:
        """Return baseline and candidate metrics under stable model identifiers."""
        return {
            "synthetic_baseline_isolation_forest": self.anomaly_metrics,
            "sklearn_local_outlier_factor": self.candidate_anomaly_metrics,
        }

    def to_dict(self) -> dict[str, Any]:
        """Return a JSON-serializable dictionary with legacy comparison compatibility."""
        payload = asdict(self)
        payload["anomaly_comparison"] = self.anomaly_comparison
        return payload


def _validate_integer(name: str, value: int, *, minimum: int) -> None:
    if isinstance(value, bool) or not isinstance(value, (int, np.integer)) or value < minimum:
        raise ValueError(f"{name} must be an integer greater than or equal to {minimum}")


def run_composite_synthetic_suite(
    *,
    seed: int = 20261202,
    anomaly_samples: int = 1200,
    anomaly_fraction: float = 0.08,
    test_size: float = 0.30,
    trajectory_samples: int = 400,
    dropout_rates: tuple[float, ...] = (0.0, 0.2, 0.4, 0.6),
    burst_length: int = 6,
) -> tuple[SuiteSummary, ExperimentManifest]:
    """Run deterministic anomaly and abstract 2D resilience benchmarks.

    Randomness is derived from seed. Wall-clock measurements in the resilience
    results are diagnostic and are not expected to be identical between runs
    or machines.
    """
    _validate_integer("seed", seed, minimum=0)
    _validate_integer("anomaly_samples", anomaly_samples, minimum=20)
    _validate_integer("trajectory_samples", trajectory_samples, minimum=2)
    _validate_integer("burst_length", burst_length, minimum=1)

    if isinstance(anomaly_fraction, bool) or not isinstance(
        anomaly_fraction, (int, float, np.integer, np.floating)
    ):
        raise ValueError("anomaly_fraction must be a finite number in (0, 0.5)")
    if not np.isfinite(anomaly_fraction) or not 0.0 < anomaly_fraction < 0.5:
        raise ValueError("anomaly_fraction must be a finite number in (0, 0.5)")
    if isinstance(test_size, bool) or not isinstance(
        test_size, (int, float, np.integer, np.floating)
    ):
        raise ValueError("test_size must be a finite number in [0.05, 0.9]")
    if not np.isfinite(test_size) or not 0.05 <= test_size <= 0.9:
        raise ValueError("test_size must be a finite number in [0.05, 0.9]")
    if not isinstance(dropout_rates, tuple) or not dropout_rates:
        raise ValueError("dropout_rates must be a non-empty tuple")
    for rate in dropout_rates:
        if (
            isinstance(rate, bool)
            or not isinstance(rate, (int, float, np.integer, np.floating))
            or not np.isfinite(rate)
            or not 0.0 <= rate < 1.0
        ):
            raise ValueError("dropout_rates must contain finite numeric values in [0, 1)")

    anomaly_count = max(1, int(round(anomaly_samples * float(anomaly_fraction))))
    normal_count = anomaly_samples - anomaly_count
    test_count = ceil(anomaly_samples * float(test_size))
    train_count = anomaly_samples - test_count
    if min(anomaly_count, normal_count) < 2 or min(test_count, train_count) < 2:
        raise ValueError(
            "stratified split requires at least two samples per class overall "
            "and at least two rows in each split"
        )

    features, labels = make_feature_dataset(
        samples=int(anomaly_samples),
        anomaly_fraction=float(anomaly_fraction),
        seed=int(seed),
    )
    x_train, x_test, _, y_test = train_test_split(
        features,
        labels,
        test_size=float(test_size),
        random_state=int(seed),
        stratify=labels,
    )
    detector = SyntheticAnomalyDetector(
        contamination=float(anomaly_fraction),
        random_state=int(seed),
    ).fit(x_train)
    predictions = detector.predict(x_test)
    scores = detector.anomaly_scores(x_test)
    anomaly_metrics = evaluate_detection(y_test, predictions, scores).to_dict()

    lof_neighbors = min(
        x_train.shape[0] - 1,
        20,
        max(5, x_train.shape[0] // 10),
    )
    lof_adapter = SklearnOutlierAdapter(
        LocalOutlierFactor(
            n_neighbors=lof_neighbors,
            contamination=float(anomaly_fraction),
            novelty=True,
        )
    ).fit(x_train)
    lof_metrics = evaluate_detection(
        y_test,
        lof_adapter.predict(x_test),
        lof_adapter.anomaly_scores(x_test),
    ).to_dict()
    steps = np.arange(trajectory_samples, dtype=np.float64)
    truth = np.column_stack(
        (
            1.2 * steps,
            -0.4 * steps + 2.0 * np.sin(steps / 25.0),
            np.full(steps.size, 1.2),
            -0.4 + (2.0 / 25.0) * np.cos(steps / 25.0),
        )
    )
    rng = np.random.default_rng(int(seed))
    measurements = truth[:, :2] + rng.normal(0.0, 0.5, size=(steps.size, 2))
    resilience_results = run_resilience_stress_matrix(
        truth,
        measurements,
        dropout_rates=dropout_rates,
        patterns=("bernoulli", "burst"),
        burst_length=int(burst_length),
        seed=int(seed),
    )
    resilience_cases = [item.to_dict() for item in resilience_results]

    summary = SuiteSummary(
        anomaly_metrics=anomaly_metrics,
        candidate_anomaly_metrics=lof_metrics,
        resilience_cases=resilience_cases,
    )
    configuration: dict[str, Any] = {
        "dataset": "composite_synthetic_benchmark_v1",
        "anomaly_dataset": "gaussian_feature_outliers_v1",
        "trajectory_dataset": "synthetic_abstract_2d_trajectory_v1",
        "anomaly_models": {
            "synthetic_baseline_isolation_forest": {
                "estimator": "sklearn.ensemble.IsolationForest",
                "role": "project_baseline",
            },
            "sklearn_local_outlier_factor": {
                "estimator": "sklearn.neighbors.LocalOutlierFactor",
                "novelty": True,
                "n_neighbors": int(lof_neighbors),
                "contamination": float(anomaly_fraction),
            },
        },
        "comparison_protocol": "same_deterministic_stratified_train_test_split",
        "anomaly_samples": int(anomaly_samples),
        "anomaly_fraction": float(anomaly_fraction),
        "test_size": float(test_size),
        "trajectory_samples": int(trajectory_samples),
        "dropout_rates": [float(rate) for rate in dropout_rates],
        "dropout_patterns": ["bernoulli", "burst"],
        "burst_length": int(burst_length),
        "seed": int(seed),
    }
    dimensions = {
        "anomaly_samples": int(features.shape[0]),
        "anomaly_features": int(features.shape[1]),
        "anomaly_train_samples": int(x_train.shape[0]),
        "anomaly_test_samples": int(x_test.shape[0]),
        "trajectory_samples": int(truth.shape[0]),
        "state_dimensions": int(truth.shape[1]),
        "measurement_dimensions": int(measurements.shape[1]),
        "resilience_cases": len(resilience_cases),
    }
    manifest = create_experiment_manifest(
        experiment_id="composite-synthetic-benchmark",
        seed=int(seed),
        configuration=configuration,
        dimensions=dimensions,
        metrics=summary.to_dict(),
        limitations=DEFAULT_LIMITATIONS,
    )
    return summary, manifest


def save_suite_manifest(manifest: ExperimentManifest, output_path: str | Path) -> Path:
    """Write the suite manifest to disk atomically."""
    return write_experiment_manifest(manifest, output_path)
