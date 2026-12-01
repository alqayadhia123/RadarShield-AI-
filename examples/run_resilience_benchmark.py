"""Run an abstract tracking resilience matrix on deterministic synthetic data."""

from __future__ import annotations

import json
from pathlib import Path

import numpy as np

from radarshield.experiments import create_experiment_manifest, write_experiment_manifest
from radarshield.resilience import run_resilience_stress_matrix


def main() -> None:
    seed = 20261202
    rng = np.random.default_rng(seed)
    time = np.arange(500, dtype=np.float64)
    truth = np.column_stack(
        (
            0.8 * time,
            0.35 * time + 5.0 * np.sin(time / 35.0),
            np.full(time.size, 0.8),
            0.35 + (5.0 / 35.0) * np.cos(time / 35.0),
        )
    )
    measurements = truth[:, :2] + rng.normal(0.0, 1.0, size=(time.size, 2))
    results = run_resilience_stress_matrix(
        truth,
        measurements,
        dropout_rates=(0.0, 0.1, 0.2, 0.3, 0.4, 0.5, 0.6, 0.7),
        patterns=("bernoulli", "burst"),
        burst_length=8,
        seed=seed,
    )
    rows = [result.to_dict() for result in results]
    configuration = {
        "dataset": "synthetic_abstract_2d_trajectory_v1",
        "dropout_rates": [0.0, 0.1, 0.2, 0.3, 0.4, 0.5, 0.6, 0.7],
        "patterns": ["bernoulli", "burst"],
        "burst_length": 8,
        "seed": seed,
        "timing_note": "Wall-clock timings vary by runtime environment.",
    }
    manifest = create_experiment_manifest(
        experiment_id="tracking-resilience-stress-matrix",
        seed=seed,
        configuration=configuration,
        dimensions={"samples": int(time.size), "state_dimensions": 4, "measurement_dimensions": 2},
        metrics={"cases": rows},
        limitations=(
            "Synthetic abstract 2D trajectories only; no physical sensor data.",
            "Initial state uses the first two available measurements.",
            "Errors are evaluated from the first available measurement onward.",
            "Processing time is environment-dependent and is not a hard real-time guarantee.",
        ),
    )
    path = write_experiment_manifest(
        manifest, Path("artifacts/experiments/tracking-resilience-stress-matrix.json")
    )
    print(json.dumps({"manifest": str(path), "cases": len(rows)}, indent=2))


if __name__ == "__main__":
    main()
