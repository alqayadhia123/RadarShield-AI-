"""Baseline anomaly detection for abstract synthetic feature vectors."""

from __future__ import annotations

import numpy as np
from numpy.typing import NDArray
from sklearn.ensemble import IsolationForest

FloatArray = NDArray[np.float64]
IntArray = NDArray[np.int64]


class SyntheticAnomalyDetector:
    """Small wrapper around scikit-learn IsolationForest.

    Predictions use 1 for an outlier and 0 for an inlier.
    """

    def __init__(self, *, contamination: float = 0.05, random_state: int = 7) -> None:
        if not 0.0 < contamination <= 0.5:
            raise ValueError("contamination must be in (0, 0.5]")
        self.model = IsolationForest(
            contamination=contamination,
            random_state=random_state,
            n_estimators=200,
        )
        self._fitted = False

    def fit(self, features: FloatArray) -> SyntheticAnomalyDetector:
        values = np.asarray(features, dtype=np.float64)
        if values.ndim != 2 or values.shape[0] < 10:
            raise ValueError("features must be a 2D array with at least 10 rows")
        if not np.isfinite(values).all():
            raise ValueError("features must contain only finite values")
        self.model.fit(values)
        self._fitted = True
        return self

    def predict(self, features: FloatArray) -> IntArray:
        if not self._fitted:
            raise RuntimeError("fit must be called before predict")
        values = np.asarray(features, dtype=np.float64)
        if values.ndim != 2 or not np.isfinite(values).all():
            raise ValueError("features must be a finite 2D array")
        return (self.model.predict(values) == -1).astype(np.int64)

    def anomaly_scores(self, features: FloatArray) -> FloatArray:
        if not self._fitted:
            raise RuntimeError("fit must be called before anomaly_scores")
        values = np.asarray(features, dtype=np.float64)
        if values.ndim != 2 or not np.isfinite(values).all():
            raise ValueError("features must be a finite 2D array")
        return (-self.model.score_samples(values)).astype(np.float64)
