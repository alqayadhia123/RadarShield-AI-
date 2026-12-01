# RadarShield-AI

**A reproducible, evidence-aware research platform for synthetic signal analysis, civil/industrial sensor telemetry ingestion, anomaly detection, and software-resilience evaluation.**

RadarShield-AI is an educational research codebase. Signal-processing and algorithm demonstrations use synthetic, non-operational data. An optional, read-only MQTT adapter accepts authorized civil/industrial telemetry from ESP32 / ESP32-S3 devices.

**Current version:** [v0.2.0](https://github.com/alqayadhia123/RadarShield-AI-/releases/tag/v0.2.0) (pre-release).

## Research scope

- Deterministic generic signal generation and DSP (FFT, spectrogram).
- Synthetic feature generation and Isolation Forest baseline.
- Abstract 2D constant-velocity Kalman filtering and a Bernoulli/burst dropout stress matrix with position/velocity RMSE and processing-time metrics.
- TLS-enabled, telemetry-only MQTT ingestion for authorized civil/industrial sensors.
- Standardized detection, regression, and availability metrics.
- JSON experiment manifests with Git revision, environment, seed, dimensions, metrics, and configuration digest.
- Composite synthetic benchmark comparing the Isolation Forest project baseline with a scikit-learn Local Outlier Factor adapter on the same deterministic stratified split, alongside resilience stress cases.
- Stable anomaly-model adapter contract with optional PyOD integration.
- Reproducible tests and CI quality checks.

## Safety boundary and non-goals

The MQTT adapter subscribes to telemetry only. It does not publish commands or control devices. This project does not implement electronic attack, jamming, spoofing, disruption, targeting, weapon guidance, geolocation, real-world target tracking, operational sensor tasking, or defence-system interfaces.

Use only devices and data you are authorized to access, in an isolated civil/industrial lab network. Do not connect this software to live RF systems or operational defence networks. See [Safety Scope](docs/safety_scope.md).

## Architecture

See [Research Platform Architecture](docs/research_platform_architecture.md).

Core modules include `synthetic_data.py`, `signal_processing.py`, `anomaly.py`,
`tracking.py`, `resilience.py`, `mqtt_ingest.py`, and `benchmark_suite.py`.
Evaluation and provenance are implemented in `metrics.py`, `experiments.py`,
and `model_adapters.py`.

## Quick start

Python 3.11 or newer is required.

```bash
python -m venv .venv
source .venv/bin/activate
python -m pip install --upgrade pip
python -m pip install -e ".[dev]"
pytest
ruff check .
ruff format --check .
python examples/run_demo.py
python examples/run_research_benchmark.py
python examples/run_resilience_benchmark.py
python examples/run_composite_benchmark.py
python examples/run_full_suite.py
```

The benchmark examples write provenance JSON files under `artifacts/experiments/`.
They use deterministic synthetic data and abstract models; scores are not evidence of
field performance. See [Composite Synthetic Benchmark](docs/composite_synthetic_benchmark.md)
for the combined API, configuration, outputs, and validation boundaries.

## ESP32 / ESP32-S3 via MQTT

Install the optional adapter:

```bash
python -m pip install -e ".[mqtt]"
```

The reference Arduino sketch is at
`firmware/esp32_dht22_mqtt/esp32_dht22_mqtt.ino`. It publishes DHT22 temperature
and humidity telemetry over TLS; it does not subscribe to commands. Copy
`secrets.example.h` to a local `secrets.h`, replace placeholders locally, and
never commit the local secrets file.

See [MQTT Sensor Ingestion](docs/mqtt_sensor_ingestion.md) for the JSON contract,
supported measurements, TLS defaults, broker ACL recommendations, subscriber example,
and CI integration-test boundaries. The CI integration test uses a local ephemeral
Mosquitto broker and generated test certificates; firmware CI compiles ESP32 and
ESP32-S3 targets. These checks do not prove physical hardware operation or production
broker connectivity.

## Optional libraries

Install only the integration you need:

| Extra | Libraries | Current capability |
|---|---|---|
| `.[pyod]` | PyOD | Implemented lazy `PyODAdapter` |
| `.[torch]` | PyTorch | Optional dependency only; no built-in adapter yet |
| `.[tracking]` | Stone Soup | Optional dependency only; existing tracker remains the native implementation |
| `.[visualization]` | Matplotlib, Plotly | Optional plotting dependencies; no dashboard shipped |
| `.[mqtt]` | Paho MQTT | Implemented telemetry-only MQTT subscriber |

The PyOD adapter imports its estimator lazily and requires the `pyod` extra at runtime.
The scikit-learn outlier adapter uses the existing core scikit-learn dependency and does
not download models or add a new dependency. The composite benchmark compares it with
the project baseline using identical deterministic train/test rows.

Optional libraries are not downloaded dynamically, and no model-hub code execution is
performed. The dependency extras are intentionally separate to avoid installing large
ML frameworks when they are not needed. Do not treat an installed dependency as a
completed integration: each adapter must pass its own contract tests and benchmark.

## Reproducibility

See [Experiment Tracking](docs/experiment_tracking.md), [Experimental Methodology](docs/methodology.md),
[Reproducibility Guide](docs/reproducibility.md), and
[Examples and Validation Guide](docs/examples_and_validation.md).
Tests use synthetic inputs and the isolated CI broker; no physical device or production
broker connection is claimed.

## Development, security, citation, and license

See [CONTRIBUTING.md](CONTRIBUTING.md), [SECURITY.md](SECURITY.md),
`CITATION.cff`, and [LICENSE](LICENSE).
