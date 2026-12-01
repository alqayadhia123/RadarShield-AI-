"""Optional anomaly-model adapters with a small stable contract."""
from __future__ import annotations

from typing import Protocol, runtime_checkable

import numpy as np
from numpy.typing import ArrayLike, NDArray


@runtime_checkable
class AnomalyModel(Protocol):
    """Common model API: fit, binary predict, and anomaly_scores."""

    def fit(self, features: ArrayLike) -> AnomalyModel: ...

    def predict(self, features: ArrayLike) -> NDArray[np.int64]: ...

    def anomaly_scores(self, features: ArrayLike) -> NDArray[np.float64]: ...


class PyODAdapter:
    """Lazy wrapper for PyOD-compatible estimators; performs no model downloads."""

    def __init__(self, estimator: object) -> None:
        for method in ("fit", "predict", "decision_function"):
            if not callable(getattr(estimator, method, None)):
                raise TypeError(f"estimator must provide callable {method}()")
        self.estimator = estimator
        self._fitted = False

    @classmethod
    def from_iforest(
        cls, *, contamination: float = 0.05, random_state: int = 7
    ) -> PyODAdapter:
        """Create PyOD IForest, requiring the optional ml extra."""
        try:
            from pyod.models.iforest import IForest
        except ImportError as exc:
            raise RuntimeError(
                'Install optional support with: pip install "radarshield-ai[pyod]"'
            ) from exc
        return cls(IForest(contamination=contamination, random_state=random_state))

    @staticmethod
    def _values(features: ArrayLike) -> NDArray[np.float64]:
        values = np.asarray(features, dtype=np.float64)
        if values.ndim != 2 or min(values.shape, default=0) < 1:
            raise ValueError("features must be a non-empty 2D array")
        if not np.isfinite(values).all():
            raise ValueError("features must contain only finite values")
        return values

    def fit(self, features: ArrayLike) -> PyODAdapter:
        self.estimator.fit(self._values(features))
        self._fitted = True
        return self

    def predict(self, features: ArrayLike) -> NDArray[np.int64]:
        if not self._fitted:
            raise RuntimeError("fit must be called before predict")
        labels = np.asarray(self.estimator.predict(self._values(features)))
        if labels.ndim != 1 or not np.isin(labels, [0, 1]).all():
            raise ValueError("estimator labels must be a 1D array containing only 0 and 1")
        return labels.astype(np.int64)

    def anomaly_scores(self, features: ArrayLike) -> NDArray[np.float64]:
        if not self._fitted:
            raise RuntimeError("fit must be called before anomaly_scores")
        values = self._values(features)
        scores = np.asarray(self.estimator.decision_function(values), dtype=np.float64)
        if scores.ndim != 1 or scores.size != values.shape[0] or not np.isfinite(scores).all():
            raise ValueError("estimator returned invalid anomaly scores")
        return scores
