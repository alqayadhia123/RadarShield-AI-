# RadarShield-AI

**A reproducible, evidence-aware research platform for synthetic signal analysis, anomaly detection, abstract tracking, and resilience evaluation.**

RadarShield-AI is an educational and research codebase. Its initial release focuses on **synthetic, non-operational data** and transparent evaluation. It is designed to compare signal-processing and machine-learning methods, document uncertainty, and test software reliability.

## Research scope

- Reproducible synthetic waveform generation (generic tones and noise; not operational radar waveforms).
- Basic signal analysis: FFT power spectrum and spectrogram.
- Anomaly detection on synthetic statistical features.
- Abstract 2D constant-velocity tracking for algorithm education.
- Measurement-dropout resilience experiments.
- Unit tests, linting, deterministic seeds, and CI.

## Explicit non-goals

This project does not implement or provide instructions for:
- Electronic attack, jamming, spoofing, interference generation intended to disrupt systems, or countermeasure optimization.
- Target acquisition, engagement, weapon guidance, fire-control, or operational sensor tasking.
- Detection, identification, tracking, or geolocation of real aircraft, missiles, drones, people, or military assets.
- Reverse engineering or bypassing real-world air-defence or electronic-warfare systems.

All examples use abstract synthetic signals and simulated point states. Do not connect this software to live sensors or operational systems.

## Architecture

```text
src/radarshield/
  synthetic_data.py       # deterministic toy signals and feature data
  signal_processing.py    # FFT and spectrogram utilities
  anomaly.py              # Isolation Forest baseline
  tracking.py             # generic 2D constant-velocity Kalman filter
  resilience.py           # synthetic measurement-dropout evaluation
examples/
  run_demo.py
tests/
  test_core.py
docs/
  methodology.md
  safety_scope.md
```

## Quick start

Python 3.11 or newer is recommended.

```bash
python -m venv .venv
source .venv/bin/activate
python -m pip install -e ".[dev]"
pytest
python examples/run_demo.py
```

On Windows, activate the environment with `.venv\\Scripts\\activate`.

## Optional research integrations

Install only when needed:

```bash
pip install -e ".[ml,tracking,visualization]"
```

- **PyOD**: optional additional anomaly-detection algorithms.
- **PyTorch**: optional deep-learning experiments; no pretrained operational model is bundled.
- **Stone Soup**: optional tracking research framework. Its components are not required by the core package.
- **Plotly**: optional visualizations.

RadarSimPy is deliberately **not a core dependency**. Review its current licensing, distribution terms, supported platforms, and feature requirements independently before considering integration. The core project remains runnable without it.

## Reproducibility

- Every synthetic generator accepts a seed.
- Tests use fixed seeds and assert numerical invariants rather than claiming real-world performance.
- Results from synthetic experiments are not evidence of operational detection or tracking capability.
- Record package versions, configuration, and random seeds with every reported experiment.

## Development

```bash
ruff check .
ruff format --check .
pytest
```

GitHub Actions runs lint and tests on pushes and pull requests.

## Responsible use

Read [Safety Scope](docs/safety_scope.md) and [Methodology](docs/methodology.md) before extending the project.

## License

MIT. See [LICENSE](LICENSE). Third-party dependencies retain their own licenses.
