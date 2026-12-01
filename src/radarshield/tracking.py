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
        if dt <= 0 or process_noise < 0:
            raise ValueError("dt must be positive and process_noise non-negative")
        self.dt = float(dt)
        self.transition = np.array(
            [[1, 0, dt, 0], [0, 1, 0, dt], [0, 0, 1, 0], [0, 0, 0, 1]],
            dtype=np.float64,
        )
        self.observation = np.array(
            [[1, 0, 0, 0], [0, 1, 0, 0]], dtype=np.float64
        )
        q = float(process_noise)
        self.process_covariance = q * np.eye(4, dtype=np.float64)

    def predict(self, state: KalmanState) -> KalmanState:
        mean = self.transition @ state.mean
        covariance = self.transition @ state.covariance @ self.transition.T
        covariance += self.process_covariance
        return KalmanState(mean, 0.5 * (covariance + covariance.T))

    def update(
        self, state: KalmanState, measurement: FloatArray, *, measurement_noise: float = 1.0
    ) -> KalmanState:
        z = np.asarray(measurement, dtype=np.float64)
        if z.shape != (2,) or not np.isfinite(z).all():
            raise ValueError("measurement must be a finite 2D vector")
        if measurement_noise <= 0:
            raise ValueError("measurement_noise must be positive")

        r = measurement_noise * np.eye(2, dtype=np.float64)
        innovation = z - self.observation @ state.mean
        innovation_cov = self.observation @ state.covariance @ self.observation.T + r
        gain = np.linalg.solve(innovation_cov, self.observation @ state.covariance).T
        mean = state.mean + gain @ innovation

        # Joseph form improves numerical symmetry and positive-semidefinite behaviour.
        identity = np.eye(4, dtype=np.float64)
        residual = identity - gain @ self.observation
        covariance = residual @ state.covariance @ residual.T + gain @ r @ gain.T
        covariance = 0.5 * (covariance + covariance.T)
        return KalmanState(mean, covariance)
