# RadarShield-AI

**A reproducible, evidence-aware research platform for synthetic signal analysis, civil/industrial sensor telemetry ingestion, anomaly detection, and software-resilience evaluation.**

RadarShield-AI is an educational research codebase. Signal-processing and algorithm demonstrations use synthetic, non-operational data. An optional, read-only MQTT adapter accepts authorized civil/industrial telemetry from ESP32 / ESP32-S3 devices.

## Research scope

- Deterministic generic tone-plus-noise signal generation and basic DSP (FFT, spectrogram).
- Synthetic feature generation and Isolation Forest anomaly-detection baseline.
- Abstract 2D constant-velocity Kalman filtering and synthetic measurement-dropout evaluation.
- Optional TLS-enabled MQTT telemetry ingestion for authorized civil/industrial sensor readings.
- Input validation, reproducible tests, and CI quality checks.

## Safety boundary and non-goals

The MQTT adapter subscribes to telemetry only. It does not publish commands or control devices. This project does not implement electronic attack, jamming, spoofing, disruption, targeting, weapon guidance, geolocation, real-world target tracking, operational sensor tasking, or defence-system interfaces.

Use only devices and data you are authorized to access, in an isolated civil/industrial lab network. Do not connect this software to live RF systems or operational defence networks. See [Safety Scope](docs/safety_scope.md).

## Architecture

```text
src/radarshield/
  synthetic_data.py       # deterministic synthetic signals and feature data
  signal_processing.py    # FFT and spectrogram utilities
  anomaly.py              # Isolation Forest baseline
  tracking.py              # abstract 2D Kalman filter
  resilience.py            # synthetic measurement-dropout evaluation
  mqtt_ingest.py           # read-only, validated MQTT telemetry adapter
tests/
  test_core.py
  test_edge_cases.py
  test_mqtt_ingest.py
docs/
  mqtt_sensor_ingestion.md
  methodology.md
  safety_scope.md
  reproducibility.md
```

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
```

## ESP32 / ESP32-S3 via MQTT

Install the optional adapter:

```bash
python -m pip install -e ".[mqtt]"
```

See [MQTT Sensor Ingestion](docs/mqtt_sensor_ingestion.md) for the JSON contract, supported industrial measurements, TLS defaults, broker ACL recommendations, and a read-only subscriber example. Core installation remains independent of Paho MQTT.

## Optional research integrations

- **PyOD / PyTorch**: optional anomaly-detection comparisons.
- **Stone Soup**: optional abstract-state estimation research.
- **Matplotlib / Plotly**: optional visualization.

## Reproducibility

Record the commit SHA, dependency versions, configuration, seed, data dimensions, metrics, and limitations for every experiment. Synthetic benchmark performance does not establish real-world system performance. MQTT parser tests use synthetic payloads; no physical device or live broker connection is claimed.

See [Experimental Methodology](docs/methodology.md) and [Reproducibility Guide](docs/reproducibility.md).

## Development, security, citation, and license

See [CONTRIBUTING.md](CONTRIBUTING.md), [SECURITY.md](SECURITY.md), [CITATION.cff](CITATION.cff), and [LICENSE](LICENSE).
