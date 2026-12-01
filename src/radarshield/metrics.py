"""Task metrics for synthetic civil/industrial research benchmarks."""

from __future__ import annotations

from dataclasses import asdict, dataclass
from typing import Any

import numpy as np
from numpy.typing import ArrayLike
from sklearn.metrics import (
    confusion_matrix,
    f1_score,
    precision_score,
    recall_score,
    roc_auc_score,
)


@dataclass(frozen=True, slots=True)
class DetectionMetrics:
    """Binary anomaly metrics; label 1 is anomaly and 0 is nominal."""

    true_negative: int
    false_positive: int
    false_negative: int
    true_positive: int
    precision: float
    recall: float
    f1: float
    false_positive_rate: float
    roc_auc: float | None

    def to_dict(self) -> dict[str, int | float | None]:
        """Return a JSON-compatible representation."""
        return asdict(self)


def evaluate_detection(
    y_true: ArrayLike, y_pred: ArrayLike, scores: ArrayLike | None = None
) -> DetectionMetrics:
    """Evaluate binary labels; undefined precision/recall/F1 are zero."""
    truth = np.asarray(y_true)
    pred = np.asarray(y_pred)
    if truth.ndim != 1 or pred.ndim != 1 or truth.shape != pred.shape or truth.size == 0:
        raise ValueError("y_true and y_pred must be non-empty, same-length 1D arrays")
    if not np.isin(truth, [0, 1]).all() or not np.isin(pred, [0, 1]).all():
        raise ValueError("labels must contain only 0 and 1")

    tn, fp, fn, tp = confusion_matrix(truth, pred, labels=[0, 1]).ravel()
    auc = None
    if scores is not None and np.unique(truth).size == 2:
        score_values = np.asarray(scores, dtype=np.float64)
        if score_values.shape != truth.shape or not np.isfinite(score_values).all():
            raise ValueError("scores must be finite and match y_true shape")
        auc = float(roc_auc_score(truth, score_values))

    return DetectionMetrics(
        true_negative=int(tn),
        false_positive=int(fp),
        false_negative=int(fn),
        true_positive=int(tp),
        precision=float(precision_score(truth, pred, zero_division=0)),
        recall=float(recall_score(truth, pred, zero_division=0)),
        f1=float(f1_score(truth, pred, zero_division=0)),
        false_positive_rate=float(fp / (fp + tn)) if fp + tn else 0.0,
        roc_auc=auc,
    )


def evaluate_regression(y_true: ArrayLike, y_pred: ArrayLike) -> dict[str, float]:
    """Return MAE, RMSE, and signed bias."""
    truth = np.asarray(y_true, dtype=np.float64)
    pred = np.asarray(y_pred, dtype=np.float64)
    if truth.ndim != 1 or pred.shape != truth.shape or truth.size == 0:
        raise ValueError("arrays must be non-empty, same-shape 1D arrays")
    if not np.isfinite(truth).all() or not np.isfinite(pred).all():
        raise ValueError("arrays must contain only finite values")

    error = pred - truth
    return {
        "mae": float(np.mean(np.abs(error))),
        "rmse": float(np.sqrt(np.mean(error**2))),
        "bias": float(np.mean(error)),
    }


def evaluate_availability(observed_mask: ArrayLike) -> dict[str, Any]:
    """Summarize boolean availability without converting missing data to zero."""
    mask = np.asarray(observed_mask)
    if mask.ndim != 1 or mask.size == 0 or mask.dtype.kind != "b":
        raise ValueError("observed_mask must be a non-empty 1D boolean array")

    observed = int(np.count_nonzero(mask))
    total = int(mask.size)
    missing = total - observed
    return {
        "total_samples": total,
        "observed_samples": observed,
        "missing_samples": missing,
        "availability": observed / total,
        "missing_rate": missing / total,
    }
