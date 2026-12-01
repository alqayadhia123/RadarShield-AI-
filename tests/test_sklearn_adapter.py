"""Tests for the scikit-learn outlier adapter."""

import numpy as np
import pytest
from sklearn.neighbors import LocalOutlierFactor

from radarshield.model_adapters import AnomalyModel, SklearnOutlierAdapter
from radarshield.synthetic_data import make_feature_dataset


def test_sklearn_adapter_satisfies_protocol_and_predicts() -> None:
    features, _ = make_feature_dataset(samples=120, anomaly_fraction=0.08, seed=17)
    estimator = LocalOutlierFactor(n_neighbors=20, contamination=0.08, novelty=True)
    adapter = SklearnOutlierAdapter(estimator)

    assert isinstance(adapter, AnomalyModel)
    with pytest.raises(RuntimeError):
        adapter.predict(features[:10])
    with pytest.raises(RuntimeError):
        adapter.anomaly_scores(features[:10])

    assert adapter.fit(features[:80]) is adapter
    predictions = adapter.predict(features[80:])
    scores = adapter.anomaly_scores(features[80:])

    assert predictions.shape == (40,)
    assert set(np.unique(predictions)).issubset({0, 1})
    assert scores.shape == (40,)
    assert np.isfinite(scores).all()


def test_sklearn_adapter_rejects_non_finite_and_short_training() -> None:
    adapter = SklearnOutlierAdapter(LocalOutlierFactor(novelty=True))

    with pytest.raises(ValueError, match="at least 10 rows"):
        adapter.fit(np.ones((5, 3)))

    bad = np.ones((15, 3))
    bad[2, 1] = np.nan
    with pytest.raises(ValueError, match="finite"):
        adapter.fit(bad)


def test_sklearn_adapter_rejects_invalid_estimator_outputs() -> None:
    class InvalidEstimator:
        def fit(self, values):
            return self

        def predict(self, values):
            return np.zeros(values.shape[0], dtype=np.int64)

        def decision_function(self, values):
            return np.zeros(values.shape[0], dtype=np.float64)

    adapter = SklearnOutlierAdapter(InvalidEstimator()).fit(np.ones((12, 2)))
    with pytest.raises(ValueError, match=r"-1/\\+1"):
        adapter.predict(np.ones((3, 2)))


def test_sklearn_adapter_rejects_invalid_scores() -> None:
    class InvalidScores:
        def fit(self, values):
            return self

        def predict(self, values):
            return np.ones(values.shape[0], dtype=np.int64)

        def decision_function(self, values):
            return np.full(values.shape[0], np.nan)

    adapter = SklearnOutlierAdapter(InvalidScores()).fit(np.ones((12, 2)))
    with pytest.raises(ValueError, match="invalid scores"):
        adapter.anomaly_scores(np.ones((3, 2)))


def test_sklearn_adapter_rejects_estimator_without_required_method() -> None:
    class MissingDecisionFunction:
        def fit(self, values):
            return self

        def predict(self, values):
            return np.ones(values.shape[0], dtype=np.int64)

    with pytest.raises(TypeError, match="decision_function"):
        SklearnOutlierAdapter(MissingDecisionFunction())
