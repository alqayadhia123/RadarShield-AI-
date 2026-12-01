# Composite Synthetic Benchmark Suite

The composite benchmark compares the existing Isolation Forest anomaly baseline with
a scikit-learn Local Outlier Factor adapter, then runs the abstract 2D resilience stress
matrix. Both anomaly models receive the exact same deterministic stratified training
and test rows. It does not introduce a new sensor model, operational tracking capability,
or live MQTT dependency.

## Run

```bash
python examples/run_composite_benchmark.py
```

The default run uses seed `20261202`, 1,200 synthetic feature rows with anomaly
fraction 0.08, a stratified 70/30 split, a 400-sample abstract 2D trajectory,
Bernoulli and burst dropout patterns, rates 0.0/0.2/0.4/0.6, and burst length 6.

The script writes
`artifacts/experiments/composite-synthetic-benchmark.json`. The manifest captures
the complete configuration, dataset dimensions, anomaly metrics, resilience-case
metrics, runtime/dependency provenance, and explicit limitations.

## Python API

```python
from radarshield.benchmark_suite import (
    run_composite_synthetic_suite,
    save_suite_manifest,
)

summary, manifest = run_composite_synthetic_suite(seed=20261202)
path = save_suite_manifest(
    manifest,
    "artifacts/experiments/composite-synthetic-benchmark.json",
)
```

The suite returns a `SuiteSummary` and an `ExperimentManifest`. The summary
contains baseline `anomaly_metrics`, candidate `candidate_anomaly_metrics`, and one
record per dropout-rate/pattern combination. The `anomaly_comparison` property and
serialized manifest key remain available as a combined mapping for compatibility.
The manifest records estimator identities, LOF settings, and the shared-split
comparison protocol.
Processing-time fields are diagnostic and naturally vary between executions;
deterministic comparisons should focus on configuration, counts, and error metrics.

## Validation and limitations

Input validation rejects invalid seeds, sample counts, anomaly fractions, split
fractions, empty dropout-rate sets, and unstratifiable datasets. The suite uses
synthetic Gaussian feature outliers and an abstract constant-velocity 2D trajectory.
It does not prove real-world detection quality, physical sensor compatibility,
field tracking performance, or real-time behavior. MQTT ingestion remains a
separate read-only integration.
