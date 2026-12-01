# Resilience Stress Matrix

The resilience benchmark evaluates abstract 2D state estimation using deterministic synthetic
trajectories only. It does not model a radar waveform, real-world object, or physical sensor.

## Dropout dimensions

- **Bernoulli:** independent row-level measurement loss.
- **Burst:** contiguous missing intervals, with an exact target number of missing rows.
- **Rates:** default grid from 0.0 through 0.7 in increments of 0.1.
- **Seed:** each rate/pattern case receives a deterministic child seed.

Missing measurements are represented by NaN in the dropout helpers and are never interpreted as
zero-valued observations. The estimator skips missing updates. It initializes from the first two
available measurements; consequently, every case requires at least two observed samples.

## Reported metrics

Each matrix row records the requested dropout rate and pattern, actual availability, observed and
missing counts, position RMSE, velocity RMSE, total processing time, and processing time per
input sample. RMSE is computed from the first available observation onward. The initial state is
estimated from the first two available measurements, so the initialization interval is excluded.

Processing time measures the state-estimation loop only; generation of dropout masks and experiment-manifest serialization are excluded. It is descriptive wall-clock telemetry, not a real-time performance guarantee. The benchmark reuses the package's shared `ConstantVelocityKalman` implementation rather than maintaining a second filter implementation.
Results depend on the synthetic trajectory, noise, filter parameters, and software environment.

## Run

```bash
python examples/run_resilience_benchmark.py
```

The example writes a provenance manifest to
`artifacts/experiments/tracking-resilience-stress-matrix.json`. It records the commit, package
versions, seed, configuration, dimensions, results, and synthetic-data limitations.
