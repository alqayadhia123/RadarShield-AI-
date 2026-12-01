# RadarShield-AI

**A reproducible, evidence-aware research platform for synthetic signal analysis, anomaly detection, abstract state estimation, and software-resilience evaluation.**

RadarShield-AI is an educational research codebase. The initial release uses **synthetic, non-operational data only**. It provides transparent baselines, deterministic experiments, explicit input validation, and reproducible tests.

## Research scope

- Deterministic generic tone-plus-noise signal generation.
- Basic digital signal processing: FFT power spectrum and spectrogram.
- Synthetic feature generation and Isolation Forest anomaly-detection baseline.
- Abstract 2D constant-velocity Kalman filtering.
- Synthetic measurement-dropout experiments and availability metrics.
- Numerical-invariant, edge-case, lint, and CI checks.

## Safety boundary and non-goals

This repository does not implement or provide instructions for electronic attack, jamming, spoofing, disruption, countermeasure optimization, real-world target detection or tracking, geolocation, weapon guidance, fire-control, operational sensor tasking, or bypass of deployed defence systems.

All examples use abstract synthetic signals and simulated point states. Do not connect this software to live RF hardware, real sensors, or operational networks. See [Safety Scope](docs/safety_scope.md).

## Architecture

```text
src/radarshield/
  synthetic_data.py       # deterministic generic signals and feature data
  signal_processing.py    # FFT and spectrogram utilities
  anomaly.py              # Isolation Forest baseline
  tracking.py             # abstract 2D constant-velocity Kalman filter
  resilience.py           # synthetic measurement-dropout evaluation
examples/
  run_demo.py
tests/
  test_core.py
  test_edge_cases.py
docs/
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

On Windows, activate the environment with `.venv\\Scripts\\activate`.

## Optional research integrations

Install only when needed:

```bash
python -m pip install -e ".[ml,tracking,visualization]"
```

- **PyOD**: optional anomaly-detection comparisons.
- **PyTorch**: optional deep-learning experiments; no pretrained operational model is bundled.
- **Stone Soup**: optional abstract tracking research framework.
- **Matplotlib / Plotly**: optional visualization.

RadarSimPy is not a core dependency. Review its current licensing, distribution terms, supported platforms, and feature requirements independently before considering integration.

## Reproducibility and interpretation

- Synthetic generators accept fixed random seeds.
- Tests assert software and numerical invariants, not operational performance.
- Record the commit SHA, dependency versions, configuration, seed, data dimensions, split policy, metrics, and limitations for every experiment.
- Synthetic benchmark performance is not evidence of real-world radar or defence-system capability.

See [Experimental Methodology](docs/methodology.md) and [Reproducibility Guide](docs/reproducibility.md).

## Development

Contribution requirements and the review process are documented in [CONTRIBUTING.md](CONTRIBUTING.md). Security and responsible-disclosure guidance is in [SECURITY.md](SECURITY.md).

GitHub Actions runs pytest on Python 3.11 and 3.12 and runs Ruff lint/format checks on pushes and pull requests.

## Citation

See [CITATION.cff](CITATION.cff). Cite the exact commit used in any research output.

## License

MIT. See [LICENSE](LICENSE). Third-party dependencies retain their own licenses.
