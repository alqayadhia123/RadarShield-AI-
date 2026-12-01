import numpy as np
import pytest

from radarshield.anomaly import SyntheticAnomalyDetector
from radarshield.resilience import apply_random_dropouts, availability_ratio
from radarshield.signal_processing import make_spectrogram, power_spectrum
from radarshield.synthetic_data import make_feature_dataset, make_toy_signal
from radarshield.tracking import ConstantVelocityKalman, KalmanState


def test_toy_signal_is_deterministic_and_valid():
    t1, x1 = make_toy_signal(seed=21)
    t2, x2 = make_toy_signal(seed=21)
    assert np.array_equal(t1, t2)
    assert np.array_equal(x1, x2)
    assert x1.shape == (2048,)


def test_toy_signal_rejects_invalid_frequency():
    with pytest.raises(ValueError):
        make_toy_signal(sample_rate_hz=100.0, tone_hz=50.0)


def test_power_spectrum_peak_near_tone():
    _, signal = make_toy_signal(noise_std=0.0, tone_hz=64.0)
    frequencies, power = power_spectrum(signal, 1024.0)
    peak = frequencies[int(np.argmax(power[1:]) + 1)]
    assert peak == pytest.approx(64.0, abs=1.0)


def test_spectrogram_shapes():
    _, signal = make_toy_signal()
    times, frequencies, power = make_spectrogram(signal, 1024.0)
    assert power.shape == (len(frequencies), len(times))
    assert np.isfinite(power).all()


def test_anomaly_detector_fit_predict():
    features, _ = make_feature_dataset(seed=9)
    detector = SyntheticAnomalyDetector().fit(features[:350])
    predictions = detector.predict(features[350:])
    assert predictions.shape == (150,)
    assert set(np.unique(predictions)).issubset({0, 1})


def test_anomaly_detector_requires_fit():
    detector = SyntheticAnomalyDetector()
    with pytest.raises(RuntimeError):
        detector.predict(np.zeros((3, 4)))


def test_kalman_predict_and_update():
    model = ConstantVelocityKalman(dt=1.0)
    state = KalmanState(np.array([0.0, 0.0, 1.0, 1.0]), np.eye(4))
    predicted = model.predict(state)
    assert predicted.mean[:2] == pytest.approx([1.0, 1.0])
    updated = model.update(predicted, np.array([1.1, 0.9]))
    assert np.isfinite(updated.mean).all()
    assert np.allclose(updated.covariance, updated.covariance.T)


def test_dropout_is_reproducible():
    values = np.ones((100, 2))
    a, mask_a = apply_random_dropouts(values, dropout_rate=0.2, seed=3)
    b, mask_b = apply_random_dropouts(values, dropout_rate=0.2, seed=3)
    assert np.array_equal(mask_a, mask_b)
    assert np.array_equal(np.isnan(a), np.isnan(b))
    assert availability_ratio(mask_a) == pytest.approx(np.mean(mask_a))


def test_package_versions_match_project_and_citation_metadata():
    import tomllib
    from pathlib import Path

    from radarshield import __version__

    root = Path(__file__).resolve().parents[1]
    project_version = tomllib.loads((root / "pyproject.toml").read_text())["project"]["version"]
    citation_text = (root / "CITATION.cff").read_text()

    assert __version__ == project_version
    assert f"version: {project_version}" in citation_text
