"""Tests for metrics, experiment provenance, and optional model adapters."""

import json

import numpy as np
import pytest

from radarshield.experiments import create_experiment_manifest, write_experiment_manifest
from radarshield.metrics import evaluate_availability, evaluate_detection, evaluate_regression
from radarshield.model_adapters import PyODAdapter


def test_detection_metrics_and_auc():
    result = evaluate_detection([0, 0, 1, 1], [0, 1, 1, 1], [0.1, 0.8, 0.7, 0.9])
    assert (
        result.true_negative,
        result.false_positive,
        result.false_negative,
        result.true_positive,
    ) == (1, 1, 0, 2)
    assert result.precision == pytest.approx(2 / 3)
    assert result.recall == 1.0
    assert result.roc_auc == pytest.approx(0.75)


def test_detection_metrics_one_class():
    result = evaluate_detection([0, 1], [0, 0])
    assert result.precision == result.recall == result.f1 == 0.0
    assert result.roc_auc is None


@pytest.mark.parametrize(
    "truth,pred",
    [([0, 2], [0, 1]), ([0], [0, 1]), ([[0, 1]], [[0, 1]]), ([], [])],
)
def test_detection_rejects_invalid_labels(truth, pred):
    with pytest.raises(ValueError):
        evaluate_detection(truth, pred)


def test_regression_metrics():
    result = evaluate_regression([1, 2, 3], [2, 2, 1])
    assert result["mae"] == pytest.approx(1.0)
    assert result["rmse"] == pytest.approx(np.sqrt(5 / 3))
    assert result["bias"] == pytest.approx(-1 / 3)


def test_availability_metrics():
    result = evaluate_availability(np.array([True, False, True], dtype=bool))
    assert result["availability"] == pytest.approx(2 / 3)
    assert result["missing_samples"] == 1


def test_availability_rejects_non_boolean():
    with pytest.raises(ValueError):
        evaluate_availability([1, 0])


def test_manifest_hash_and_atomic_json(tmp_path):
    manifest = create_experiment_manifest(
        experiment_id="test",
        seed=4,
        configuration={"model": "baseline", "threshold": 0.2},
        dimensions={"samples": 20},
        metrics={"f1": 0.8},
    )
    path = write_experiment_manifest(manifest, tmp_path / "runs" / "manifest.json")
    data = json.loads(path.read_text())
    assert data["configuration_sha256"] == manifest.configuration_sha256
    assert data["seed"] == 4


def test_manifest_rejects_nonfinite_config_and_bad_dimensions():
    with pytest.raises(ValueError):
        create_experiment_manifest(
            experiment_id="x",
            seed=1,
            configuration={"x": float("nan")},
            dimensions={},
            metrics={},
        )
    with pytest.raises(ValueError):
        create_experiment_manifest(
            experiment_id="x", seed=1, configuration={}, dimensions={"n": -1}, metrics={}
        )


class FakeEstimator:
    def fit(self, values):
        return self

    def predict(self, values):
        return np.zeros(len(values), dtype=int)

    def decision_function(self, values):
        return np.arange(len(values), dtype=float)


def test_pyod_adapter_contract_without_optional_dependency():
    model = PyODAdapter(FakeEstimator())
    with pytest.raises(RuntimeError):
        model.predict([[1.0]])
    model.fit([[1.0], [2.0]])
    np.testing.assert_array_equal(model.predict([[3.0]]), [0])
    np.testing.assert_array_equal(model.anomaly_scores([[3.0], [4.0]]), [0.0, 1.0])


def test_pyod_adapter_rejects_nan_scores():
    class Bad(FakeEstimator):
        def decision_function(self, values):
            return np.full(len(values), np.nan)

    model = PyODAdapter(Bad()).fit([[1.0]])
    with pytest.raises(ValueError):
        model.anomaly_scores([[1.0]])
