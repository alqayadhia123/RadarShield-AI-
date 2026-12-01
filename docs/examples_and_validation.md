# Examples and Validation Guide

All offline benchmark examples use deterministic synthetic, non-operational data. This guide records their actual entry points, parameters, outputs, and validation limits.

## Example inventory

| Script | Function | External dependency |
|---|---|---|
| `run_demo.py` | Generic DSP and synthetic anomaly demonstration | None |
| `run_research_benchmark.py` | Held-out anomaly benchmark and provenance manifest | None |
| `run_resilience_benchmark.py` | Abstract 2D state-estimation dropout matrix and manifest | None |
| `mqtt_telemetry_subscriber.py` | Read-only civil/industrial telemetry ingestion | Authorized TLS MQTT broker |

## DSP demonstration

Run `python examples/run_demo.py`. It generates a toy signal with seed 11, computes the power spectrum at 1024 Hz, and reports the largest non-DC frequency bin. It then generates synthetic feature rows with seed 11, fits on the first 70%, and reports precision on the remaining 30%. This is a simple demonstration split, not a stratified benchmark. The script explicitly warns that synthetic metrics are not operational performance evidence.

## Synthetic anomaly benchmark

Run `python examples/run_research_benchmark.py`. It creates 1,200 synthetic feature rows with anomaly fraction 0.08 and seed 20261202. It uses a stratified 70/30 train/test split, fits the scikit-learn Isolation Forest baseline with contamination 0.08, and evaluates predictions and anomaly scores through `evaluate_detection`. It writes `artifacts/experiments/synthetic-anomaly-baseline.json` with configuration, seed, dimensions, metrics, environment, dependency versions, Git revision when available, and limitations.

## Abstract resilience benchmark

Run `python examples/run_resilience_benchmark.py`. It creates a 500-row synthetic 2D trajectory with a four-dimensional constant-velocity state and noisy two-dimensional measurements, using seed 20261202. The matrix evaluates Bernoulli and contiguous-burst dropout at rates 0.0–0.7 in 0.1 increments, with burst length 8 and deterministic child seeds. It writes `artifacts/experiments/tracking-resilience-stress-matrix.json`. Results include availability, observed/missing counts, position/velocity RMSE, and descriptive processing times. Missing values remain NaN; timings are not real-time guarantees.

## Read-only MQTT subscriber

Install with `python -m pip install -e ".[mqtt]"`. Set `RADARSHIELD_MQTT_HOST` (required), optionally `RADARSHIELD_MQTT_USERNAME` and `RADARSHIELD_MQTT_PASSWORD`, and `RADARSHIELD_MQTT_PORT` (default 8883). Run `python examples/mqtt_telemetry_subscriber.py`. It prints validated readings and calls `stop()` after Ctrl-C. It subscribes only to the telemetry namespace. Keep credentials in local environment/secret storage, never in source control or experiment manifests. Retain TLS certificate and hostname verification and configure broker ACLs for subscribe-only access.

CI does not connect to a live broker or physical ESP32/ESP32-S3. Parser and subscriber tests use local test doubles; hardware commissioning is a separate authorized lab activity.

## CI validation

The GitHub Actions workflow runs pytest, `run_demo.py`, `run_research_benchmark.py`, and `run_resilience_benchmark.py` on Python 3.11 and 3.12. It also builds a wheel, verifies inclusion of `py.typed`, and runs Ruff lint and format checks. The MQTT example is not launched because it requires an external broker.

## Interpretation and safety

These examples validate software behavior under synthetic assumptions or the read-only telemetry contract. They do not establish physical sensor compatibility, live-broker connectivity, field performance, real-time guarantees, radar capability, or operational readiness. Follow [Safety Scope](safety_scope.md).
