import numpy as np
import pytest

from radarshield.anomaly import SyntheticAnomalyDetector
from radarshield.resilience import apply_random_dropouts, availability_ratio
from radarshield.signal_processing import make_spectrogram, power_spectrum
from radarshield.synthetic_data import make_feature_dataset, make_toy_signal
from radarshield.tracking import ConstantVelocityKalman, KalmanState


@pytest.mark.parametrize(
    "kwargs",
    [
        {"samples": 8},
        {"samples": 16.5},
        {"sample_rate_hz": 0.0},
        {"sample_rate_hz": float("nan")},
        {"sample_rate_hz": 100.0, "tone_hz": 50.0},
        {"tone_hz": float("inf")},
        {"noise_std": -0.1},
        {"noise_std": float("nan")},
    ],
)
def test_signal_generator_rejects_invalid_parameters(kwargs):
    with pytest.raises(ValueError):
        make_toy_signal(**kwargs)


@pytest.mark.parametrize("fraction", [float("nan"), float("inf"), 0.5])
def test_feature_generator_rejects_invalid_anomaly_fraction(fraction):
    with pytest.raises(ValueError):
        make_feature_dataset(anomaly_fraction=fraction)


@pytest.mark.parametrize("function", [power_spectrum, make_spectrogram])
def test_dsp_rejects_non_finite_signal_and_sampling_rate(function):
    signal = np.ones(32)
    signal[0] = np.nan
    with pytest.raises(ValueError):
        function(signal, 100.0)
    with pytest.raises(ValueError):
        function(np.ones(32), float("inf"))


def test_feature_generator_is_reproducible():
    x1, y1 = make_feature_dataset(samples=120, seed=31)
    x2, y2 = make_feature_dataset(samples=120, seed=31)
    assert np.array_equal(x1, x2)
    assert np.array_equal(y1, y2)


def test_anomaly_detector_rejects_non_finite_training_data():
    detector = SyntheticAnomalyDetector()
    data = np.ones((20, 3))
    data[0, 0] = np.nan
    with pytest.raises(ValueError):
        detector.fit(data)


def test_anomaly_detector_rejects_non_finite_inference_data():
    detector = SyntheticAnomalyDetector().fit(np.ones((20, 3)))
    data = np.ones((2, 3))
    data[0, 0] = np.inf
    with pytest.raises(ValueError):
        detector.predict(data)


def test_dropout_boundaries():
    values = np.ones((12, 2))
    unchanged, all_observed = apply_random_dropouts(values, dropout_rate=0.0, seed=2)
    assert np.array_equal(unchanged, values)
    assert all_observed.all()


@pytest.mark.parametrize("rate", [-0.01, 1.0])
def test_dropout_rejects_invalid_rate(rate):
    with pytest.raises(ValueError):
        apply_random_dropouts(np.ones((10, 2)), dropout_rate=rate)


def test_availability_rejects_empty_mask():
    with pytest.raises(ValueError):
        availability_ratio(np.array([], dtype=bool))


@pytest.mark.parametrize(
    "kwargs",
    [
        {"dt": float("nan")},
        {"dt": float("inf")},
        {"process_noise": float("nan")},
        {"process_noise": float("inf")},
    ],
)
def test_kalman_rejects_non_finite_configuration(kwargs):
    with pytest.raises(ValueError):
        ConstantVelocityKalman(**kwargs)


def test_kalman_rejects_invalid_measurements_noise_and_state():
    model = ConstantVelocityKalman()
    state = KalmanState(np.zeros(4), np.eye(4))
    with pytest.raises(ValueError):
        model.update(state, np.array([1.0, np.nan]))
    with pytest.raises(ValueError):
        model.update(state, np.array([1.0, 2.0]), measurement_noise=0.0)
    with pytest.raises(ValueError):
        model.update(state, np.array([1.0, 2.0]), measurement_noise=float("nan"))
    with pytest.raises(ValueError):
        model.predict(KalmanState(np.zeros(3), np.eye(4)))
    with pytest.raises(ValueError):
        model.predict(KalmanState(np.array([0.0, 0.0, np.nan, 0.0]), np.eye(4)))
    asymmetric = np.eye(4)
    asymmetric[0, 1] = 0.5
    with pytest.raises(ValueError):
        model.predict(KalmanState(np.zeros(4), asymmetric))


def test_kalman_covariance_remains_symmetric_after_updates():
    model = ConstantVelocityKalman(dt=0.5, process_noise=0.01)
    state = KalmanState(np.zeros(4), np.eye(4))
    for point in ([0.1, 0.2], [0.3, 0.4], [0.5, 0.6]):
        state = model.update(model.predict(state), np.asarray(point))
    assert np.allclose(state.covariance, state.covariance.T, atol=1e-12)
    assert np.linalg.eigvalsh(state.covariance).min() >= -1e-10
