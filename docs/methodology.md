# Experimental Methodology

## Baselines before complexity

Start with transparent baselines (FFT, Isolation Forest, and a linear Kalman filter) before considering more complex models. Record why a more complex method is justified and compare it against the baseline on identical synthetic splits.

## Reproducibility record

Every experiment should record:
- Git commit SHA and package versions.
- Configuration and random seed.
- Synthetic generator parameters and data dimensions.
- Train/validation/test split policy.
- Metrics, uncertainty, and known limitations.

## Evaluation

Use held-out synthetic samples. Report precision, recall, F1, false-positive rate, and calibration where relevant. For abstract tracking, report position error and covariance consistency only on generated trajectories. For resilience, vary missing-measurement rates and report availability and error separately.

## Interpretation

Synthetic benchmark performance measures behaviour under the chosen generator assumptions. It does not establish performance on real radar, electronic-warfare, air-defence, or other operational systems. Avoid claims of field readiness or superiority without independently validated, lawful, and appropriate evidence.

## Resilience stress matrix

The resilience benchmark evaluates the abstract 2D constant-velocity estimator under deterministic Bernoulli and contiguous-burst measurement dropouts. The default dropout grid is 0.0–0.7. Report actual availability, position RMSE, velocity RMSE, and descriptive processing time separately. Missing values remain unavailable (NaN) and are skipped by the estimator; they are never replaced by zero-valued measurements. State errors are scored from the first available observation onward after initialization from the first two available observations. These are synthetic algorithm tests, not physical sensor or operational-system evaluations.
