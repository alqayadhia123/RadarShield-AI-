# Phase 01 — Portable C Sensor Simulator

This is the first hardware-free Embedded Systems exercise for RadarShield-AI.
It establishes a small C11 sensor-data contract before any physical board is
required.

## Scope

- Deterministic synthetic temperature and humidity readings.
- Explicit sequence numbers and validity status.
- Finite-number and range validation.
- A small CSV demonstration executable.
- Unit tests for repeatability, ranges, invalid values, and zero-seed handling.

The xorshift32 generator is for reproducible simulation only. It is not
cryptographically secure and must never be used for secrets, authentication,
or security-sensitive randomness.

## Build and test (Linux, macOS, or Termux with Clang/GCC)

From the repository root:

```sh
cc -std=c11 -Wall -Wextra -Werror -pedantic -O2 \
  embedded/c-simulator/sensor_model.c \
  embedded/c-simulator/test_sensor_model.c \
  -lm -o /tmp/radarshield-c-tests
/tmp/radarshield-c-tests

cc -std=c11 -Wall -Wextra -Werror -pedantic -O2 \
  embedded/c-simulator/sensor_model.c \
  embedded/c-simulator/sensor_simulator.c \
  -lm -o /tmp/radarshield-c-simulator
/tmp/radarshield-c-simulator
```

Expected test output:

```text
C sensor model tests: PASS
```

The simulator emits a CSV header followed by 12 deterministic synthetic
readings. Re-running with the same source and seed produces the same output.

## Data contract

| Field | Type | Meaning |
|---|---|---|
| sequence | uint32 | Monotonically increasing sample number |
| temperature_c | double | Synthetic temperature in Celsius |
| humidity_pct | double | Synthetic relative humidity percentage |
| valid | bool | Result of range and finite-number validation |

The demonstration bounds are -40 to 85 °C and 0 to 100% RH. These are software
validation bounds for the exercise, not a claim about a specific sensor's
accuracy or calibration.

## Next steps

1. Add a transport-neutral serialization contract and tests.
2. Add a host-side bridge into the existing Python telemetry validator.
3. Study ADC/GPIO and datasheets before selecting physical sensors.
4. Port the data model to an ESP32 board only after the host-side contract passes.

No physical hardware, network transport, device control, or database is used
in this phase. No hardware test is claimed.
