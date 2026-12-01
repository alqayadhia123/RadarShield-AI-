# Changelog

All notable project changes will be documented here.

## [0.1.0] - 2026-12-02

### Added
- Standardized binary detection, regression, and availability metrics.
- Portable experiment manifests with Git revision, runtime environment, seed, dimensions, dependency versions, configuration digest, metrics, and limitations.
- A stable anomaly-model protocol and lazy optional PyOD Isolation Forest adapter.
- A deterministic synthetic anomaly benchmark and manifest output.
- Bernoulli and burst dropout stress testing for abstract 2D constant-velocity state estimation.
- Position and velocity RMSE, measurement availability, missing-sample counts, and descriptive processing-time reporting.
- Python 3.11/3.12 CI coverage reporting, research benchmarks, resilience benchmark, and wheel package-data validation.
- Architecture, experiment-tracking, and resilience methodology documentation.

### Changed
- Separated optional PyOD, PyTorch, Stone Soup, visualization, and MQTT dependencies so optional research packages are not installed with the core development extra.
- Clarified that PyTorch, Stone Soup, and plotting libraries are optional dependencies, not completed first-party adapters or dashboards.

### Fixed
- Added pytest source-path configuration so tests can import the package consistently from the repository's `src/` layout.
- Hardened MQTT ingestion so malformed or invalid payloads are reported through the error callback and ignored without terminating the network loop.
- Made the ESP32 firmware wait for NTP time synchronization before initiating TLS broker connections.
- Addressed spectrogram-generation warnings in the signal-processing path.
- Accepted NumPy integer scalar inputs in burst-dropout validation while retaining strict parameter checks.

### Safety and limitations
- Benchmarks remain synthetic and abstract; no physical radar or field-performance claims are made.
- MQTT remains a read-only telemetry ingestion path for authorized civil/industrial sensor data.
- No RF transmission, jamming, spoofing, targeting, device command, or operational control functionality is included.
- Processing-time measurements are descriptive and are not real-time guarantees.

## Unreleased

