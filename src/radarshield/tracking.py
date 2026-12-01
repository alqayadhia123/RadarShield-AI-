"""Educational 2D constant-velocity Kalman filter for abstract point states."""

from __future__ import annotations

from dataclasses import dataclass

import numpy as np
from numpy.typing import NDArray

FloatArray = NDArray[np.float64]


@dataclass
class KalmanState:
    """State vector [x, y, vx, vy] and its covariance."""

    mean: FloatArray
    covariance: FloatArray


class ConstantVelocityKalman:
    """Linear Kalman filter; not connected to any physical sensor or platform."""

    def __init__(self, *, dt: float = 1.0, process_noise: float = 0.1) -> None:
        if not np.isfinite([dt, process_noise]).all() or dt <= 0 or process_noise < 0:
            raise ValueError(
                "dt must be finite and positive; process_noise finite and non-negative"
            )
        self.dt = float(dt)
        self.transition = np.array(
            [[1, 0, dt, 0], [0, 1, 0, dt], [0, 0, 1, 0], [0, 0, 0, 1]],
            dtype=np.float64,
        )
        self.observation = np.array([[1, 0, 0, 0], [0, 1, 0, 0]], dtype=np.float64)
        q = float(process_noise)
        self.process_covariance = q * np.eye(4, dtype=np.float64)

    @staticmethod
    def _validate_state(state: KalmanState) -> tuple[FloatArray, FloatArray]:
        mean = np.asarray(state.mean, dtype=np.float64)
        covariance = np.asarray(state.covariance, dtype=np.float64)
        if mean.shape != (4,) or covariance.shape != (4, 4):
            raise ValueError("state mean and covariance must have shapes (4,) and (4, 4)")
        if not np.isfinite(mean).all() or not np.isfinite(covariance).all():
            raise ValueError("state mean and covariance must contain only finite values")
        if not np.allclose(covariance, covariance.T, atol=1e-10):
            raise ValueError("state covariance must be symmetric")
        return mean, covariance

    def predict(self, state: KalmanState) -> KalmanState:
        mean_in, covariance_in = self._validate_state(state)
        mean = self.transition @ mean_in
        covariance = self.transition @ covariance_in @ self.transition.T
        covariance += self.process_covariance
        return KalmanState(mean, 0.5 * (covariance + covariance.T))

    def update(
        self, state: KalmanState, measurement: FloatArray, *, measurement_noise: float = 1.0
    ) -> KalmanState:
        mean_in, covariance_in = self._validate_state(state)
        z = np.asarray(measurement, dtype=np.float64)
        if z.shape != (2,) or not np.isfinite(z).all():
            raise ValueError("measurement must be a finite 2D vector")
        if not np.isfinite(measurement_noise) or measurement_noise <= 0:
            raise ValueError("measurement_noise must be finite and positive")

        r = measurement_noise * np.eye(2, dtype=np.float64)
        innovation = z - self.observation @ mean_in
        innovation_cov = self.observation @ covariance_in @ self.observation.T + r
        gain = np.linalg.solve(innovation_cov, self.observation @ covariance_in).T
        mean = mean_in + gain @ innovation

        # Joseph form improves numerical symmetry and positive-semidefinite behaviour.
        identity = np.eye(4, dtype=np.float64)
        residual = identity - gain @ self.observation
        covariance = residual @ covariance_in @ residual.T + gain @ r @ gain.T
        covariance = 0.5 * (covariance + covariance.T)
        return KalmanState(mean, covariance)
