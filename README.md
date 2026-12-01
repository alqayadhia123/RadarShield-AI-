# RadarShield-AI

**A reproducible, evidence-aware research platform for synthetic signal analysis, civil/industrial sensor telemetry ingestion, anomaly detection, and software-resilience evaluation.**

RadarShield-AI is an educational research codebase. Signal-processing and algorithm demonstrations use synthetic, non-operational data. An optional, read-only MQTT adapter accepts authorized civil/industrial telemetry from ESP32 / ESP32-S3 devices.

## Research scope

- Deterministic generic signal generation and DSP (FFT, spectrogram).
- Synthetic feature generation and Isolation Forest baseline.
- Abstract 2D constant-velocity Kalman filtering and synthetic measurement-dropout evaluation.
- TLS-enabled, telemetry-only MQTT ingestion for authorized civil/industrial sensors.
- Standardized detection, regression, and availability metrics.
- JSON experiment manifests with Git revision, environment, seed, dimensions, metrics, and configuration digest.
- Stable anomaly-model adapter contract with optional PyOD integration.
- Reproducible tests and CI quality checks.

## Safety boundary and non-goals

The MQTT adapter subscribes to telemetry only. It does not publish commands or control devices. This project does not implement electronic attack, jamming, spoofing, disruption, targeting, weapon guidance, geolocation, real-world target tracking, operational sensor tasking, or defence-system interfaces.

Use only devices and data you are authorized to access, in an isolated civil/industrial lab network. Do not connect this software to live RF systems or operational defence networks. See [Safety Scope](docs/safety_scope.md).

## Architecture

See [Research Platform Architecture](docs/research_platform_architecture.md).

Core modules include `synthetic_data.py`, `signal_processing.py`, `anomaly.py`,
`tracking.py`, `resilience.py`, and `mqtt_ingest.py`. Evaluation and provenance
are implemented in `metrics.py`, `experiments.py`, and `model_adapters.py`.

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
```

The research benchmark writes a provenance JSON file under
`artifacts/experiments/`. It uses deterministic synthetic data and a held-out split;
its scores are not evidence of field performance.

## ESP32 / ESP32-S3 via MQTT

Install the optional adapter:

```bash
python -m pip install -e ".[mqtt]"
```

See [MQTT Sensor Ingestion](docs/mqtt_sensor_ingestion.md) for the JSON contract,
supported measurements, TLS defaults, broker ACL recommendations, and a read-only
subscriber example. Core installation remains independent of Paho MQTT.

## Optional research integrations

- **PyOD / PyTorch:** optional anomaly-detection research dependencies (`.[ml]`).
  `PyODAdapter` provides a lazy adapter for PyOD estimators.
- **Stone Soup:** optional abstract-state estimation research (`.[tracking]`).
- **Matplotlib / Plotly:** optional visualization (`.[visualization]`).

Optional libraries are not downloaded dynamically, and no model-hub code execution is
performed. Validate each integration against the same benchmark split before drawing
comparative conclusions.

## Reproducibility

See [Experiment Tracking](docs/experiment_tracking.md), [Experimental Methodology](docs/methodology.md),
and [Reproducibility Guide](docs/reproducibility.md). MQTT parser tests use synthetic
payloads; no physical device or live broker connection is claimed.

## Development, security, citation, and license

See [CONTRIBUTING.md](CONTRIBUTING.md), [SECURITY.md](SECURITY.md),
[CITATION.cff](CITATION.cff), and [LICENSE](LICENSE).
