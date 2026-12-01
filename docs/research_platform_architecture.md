# Research Platform Architecture

## Purpose and safety boundary

RadarShield-AI is a reproducible research and civil/industrial telemetry analytics
codebase. Benchmarks use synthetic data by default. External inputs must be authorized
telemetry from isolated laboratory or industrial systems. MQTT remains telemetry-only.

The platform does not implement RF transmission, electronic attack, jamming, spoofing,
targeting, weapon guidance, geolocation, operational asset tracking, or defence-system
interfaces.

## Layers

1. **Ingestion:** deterministic synthetic generators and optional TLS MQTT subscriber.
2. **Contracts:** bounded JSON, metric/unit allowlists, timezone-aware timestamps,
   finite values, and an explicit telemetry topic namespace.
3. **Analysis:** DSP, Isolation Forest baseline, and abstract state estimation.
4. **Evaluation:** detection, regression, and availability metrics.
5. **Provenance:** JSON manifest with Git revision, environment, seed, dimensions,
   configuration digest, metrics, and limitations.
6. **Extensions:** PyOD adapter is implemented. PyTorch, Stone Soup, and plotting
   libraries are optional dependencies only; they are not presented as completed
   adapters or dashboard integrations.

## Reproducible run

Run `python -m pip install -e ".[dev]"`, then `pytest`, then
`python examples/run_research_benchmark.py`. The example writes a JSON manifest under
`artifacts/experiments/`.

## Metric semantics

For anomaly-positive classification, precision = TP/(TP+FP), recall = TP/(TP+FN),
F1 is their harmonic mean, and false-positive rate = FP/(FP+TN). Undefined precision,
recall, and F1 are zero. ROC-AUC is null when scores are absent or the test set has
only one class. Regression reports MAE, RMSE, and signed bias. Availability is the
observed fraction; missing values are never silently converted to zero.

## Model and library integration

Scikit-learn remains the core baseline. `AnomalyModel` defines a small adapter
contract. `PyODAdapter` loads PyOD lazily and does not download models or execute
remote code. Install with `pip install "radarshield-ai[pyod]"`.

PyTorch and Stone Soup are optional research dependencies, not runtime requirements.
They are not yet connected through first-party adapters. Any future adapters must be
isolated, tested, and compared on identical synthetic splits.

## Sensors

ESP32 / ESP32-S3 devices may publish allowlisted civil/industrial readings over MQTT
with TLS. The Python client subscribes only to telemetry readings. Broker ACLs should
grant this client subscribe-only access. Keep credentials out of source control.
Unit tests do not imply physical-device or live-broker validation.
