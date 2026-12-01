# Reproducibility Guide

## Minimum experiment record

For every experiment, preserve:

- Repository URL and exact Git commit SHA.
- Python version, operating system, and installed dependency versions.
- Generator parameters, feature dimensions, and random seed.
- Dataset split policy and any preprocessing.
- Algorithm configuration and evaluation metrics.
- Known limitations, failed runs, and deviations from the planned method.

## Suggested commands

```bash
python --version
python -m pip freeze
git rev-parse HEAD
pytest
ruff check .
ruff format --check .
python examples/run_demo.py
```

Store outputs in a run-specific directory and do not overwrite prior experiment evidence. Include a machine-readable configuration file when a study has multiple parameters.

## Statistical reporting

Use held-out synthetic data and report the metric denominator and class balance. Where appropriate, report precision, recall, F1, false-positive rate, and uncertainty intervals. For state estimation, report position error and covariance consistency. For missing-data experiments, report availability and estimation error separately.

## Reproducibility limits

A fixed seed improves repeatability but does not guarantee bitwise-identical results across all hardware, numerical libraries, or dependency versions. Synthetic results only describe behaviour under the selected generator assumptions; they do not establish performance on real sensors or operational systems.

## Resilience benchmark

Run `python examples/run_resilience_benchmark.py` to generate the Bernoulli/burst stress matrix and a run manifest. The seed and per-case child seeds make dropout masks reproducible. Numerical RMSE values should reproduce for the same dependency stack; wall-clock processing times are environment-dependent and should not be compared as deterministic values. The manifest labels the data as synthetic and records the initialization and scoring limitations.
