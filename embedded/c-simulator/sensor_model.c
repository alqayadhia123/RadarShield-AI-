#include "sensor_model.h"

#include <math.h>
#include <stddef.h>

#define TEMPERATURE_MIN_C (-40.0)
#define TEMPERATURE_MAX_C (85.0)
#define HUMIDITY_MIN_PCT (0.0)
#define HUMIDITY_MAX_PCT (100.0)

static uint32_t next_random(sensor_simulator_t *simulator)
{
    uint32_t value = simulator->state;

    /* xorshift32: compact deterministic PRNG for simulation, not cryptography. */
    value ^= value << 13;
    value ^= value >> 17;
    value ^= value << 5;

    simulator->state = value;
    return value;
}

static double centered_unit_value(sensor_simulator_t *simulator)
{
    const double normalized = (double)next_random(simulator) / (double)UINT32_MAX;
    return normalized - 0.5;
}

void sensor_simulator_init(sensor_simulator_t *simulator, uint32_t seed)
{
    if (simulator == NULL) {
        return;
    }

    simulator->state = (seed == 0U) ? 0x6D2B79F5U : seed;
    simulator->next_sequence = 1U;
}

sensor_reading_t sensor_simulator_next(sensor_simulator_t *simulator)
{
    sensor_reading_t reading = {0U, 0.0, 0.0, false};

    if (simulator == NULL) {
        return reading;
    }

    reading.sequence = simulator->next_sequence++;
    reading.temperature_c = 22.0 + (centered_unit_value(simulator) * 8.0);
    reading.humidity_pct = 50.0 + (centered_unit_value(simulator) * 40.0);
    reading.valid = true;
    reading.valid = sensor_reading_is_valid(&reading);
    return reading;
}

bool sensor_reading_is_valid(const sensor_reading_t *reading)
{
    if (reading == NULL || !reading->valid) {
        return false;
    }

    return isfinite(reading->temperature_c) &&
           isfinite(reading->humidity_pct) &&
           reading->temperature_c >= TEMPERATURE_MIN_C &&
           reading->temperature_c <= TEMPERATURE_MAX_C &&
           reading->humidity_pct >= HUMIDITY_MIN_PCT &&
           reading->humidity_pct <= HUMIDITY_MAX_PCT;
}
