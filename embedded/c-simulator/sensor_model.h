#ifndef RADARSHIELD_SENSOR_MODEL_H
#define RADARSHIELD_SENSOR_MODEL_H

#include <stdbool.h>
#include <stdint.h>

typedef struct {
    uint32_t sequence;
    double temperature_c;
    double humidity_pct;
    bool valid;
} sensor_reading_t;

typedef struct {
    uint32_t state;
    uint32_t next_sequence;
} sensor_simulator_t;

/* Initialize a deterministic simulator. A zero seed is replaced safely. */
void sensor_simulator_init(sensor_simulator_t *simulator, uint32_t seed);

/* Generate one deterministic, synthetic temperature/humidity reading. */
sensor_reading_t sensor_simulator_next(sensor_simulator_t *simulator);

/* Validate finite values and the supported DHT22-like demonstration ranges. */
bool sensor_reading_is_valid(const sensor_reading_t *reading);

#endif
