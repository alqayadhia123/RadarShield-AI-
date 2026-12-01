"""Run the non-operational synthetic DSP and anomaly-detection demonstration."""

from __future__ import annotations

import numpy as np

from radarshield.anomaly import SyntheticAnomalyDetector
from radarshield.signal_processing import power_spectrum
from radarshield.synthetic_data import make_feature_dataset, make_toy_signal


def main() -> None:
    time, signal = make_toy_signal(seed=11)
    frequencies, power = power_spectrum(signal, sample_rate_hz=1024.0)
    peak = int(np.argmax(power[1:]) + 1)

    features, labels = make_feature_dataset(seed=11)
    split = int(0.7 * len(features))
    detector = SyntheticAnomalyDetector(contamination=0.06).fit(features[:split])
    predictions = detector.predict(features[split:])
    expected = labels[split:]
    precision = float(
        np.sum((predictions == 1) & (expected == 1)) / max(1, np.sum(predictions == 1))
    )

    print("RadarShield-AI synthetic research demo")
    print(f"Signal samples: {len(time)}")
    print(f"Dominant generic tone: {frequencies[peak]:.2f} Hz")
    print(f"Anomaly precision on held-out synthetic features: {precision:.3f}")
    print("Reminder: synthetic metrics are not operational performance evidence.")


if __name__ == "__main__":
    main()
