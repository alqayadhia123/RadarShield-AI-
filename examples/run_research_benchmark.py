"""Run a deterministic synthetic anomaly benchmark and save its provenance."""

from __future__ import annotations

import json
from pathlib import Path

from sklearn.model_selection import train_test_split

from radarshield.anomaly import SyntheticAnomalyDetector
from radarshield.experiments import create_experiment_manifest, write_experiment_manifest
from radarshield.metrics import evaluate_detection
from radarshield.synthetic_data import make_feature_dataset

SEED = 20261202


def main() -> None:
    features, labels = make_feature_dataset(samples=1200, anomaly_fraction=0.08, seed=SEED)
    x_train, x_test, y_train, y_test = train_test_split(
        features,
        labels,
        test_size=0.30,
        random_state=SEED,
        stratify=labels,
    )
    detector = SyntheticAnomalyDetector(contamination=0.08, random_state=SEED).fit(x_train)
    predictions = detector.predict(x_test)
    scores = detector.anomaly_scores(x_test)
    metrics = evaluate_detection(y_test, predictions, scores).to_dict()
    configuration = {
        "dataset": "gaussian_feature_outliers_v1",
        "model": "sklearn.IsolationForest",
        "contamination": 0.08,
        "test_size": 0.30,
        "seed": SEED,
    }
    manifest = create_experiment_manifest(
        experiment_id="synthetic-anomaly-baseline",
        seed=SEED,
        configuration=configuration,
        dimensions={"samples": int(features.shape[0]), "features": int(features.shape[1])},
        metrics=metrics,
    )
    output = write_experiment_manifest(
        manifest,
        Path("artifacts/experiments/synthetic-anomaly-baseline.json"),
    )
    print(json.dumps({"metrics": metrics, "manifest": str(output)}, indent=2))


if __name__ == "__main__":
    main()
