#include "sensor_model.h"

#include <assert.h>
#include <math.h>
#include <stdio.h>

static void test_same_seed_is_reproducible(void)
{
    sensor_simulator_t first;
    sensor_simulator_t second;
    sensor_simulator_init(&first, 20261209U);
    sensor_simulator_init(&second, 20261209U);

    for (unsigned int index = 0U; index < 100U; ++index) {
        const sensor_reading_t a = sensor_simulator_next(&first);
        const sensor_reading_t b = sensor_simulator_next(&second);
        assert(a.sequence == b.sequence);
        assert(a.temperature_c == b.temperature_c);
        assert(a.humidity_pct == b.humidity_pct);
        assert(a.valid == b.valid);
    }
}

static void test_sequence_and_ranges(void)
{
    sensor_simulator_t simulator;
    sensor_simulator_init(&simulator, 7U);

    for (uint32_t expected = 1U; expected <= 1000U; ++expected) {
        const sensor_reading_t reading = sensor_simulator_next(&simulator);
        assert(reading.sequence == expected);
        assert(sensor_reading_is_valid(&reading));
        assert(reading.temperature_c >= -40.0);
        assert(reading.temperature_c <= 85.0);
        assert(reading.humidity_pct >= 0.0);
        assert(reading.humidity_pct <= 100.0);
    }
}

static void test_invalid_values_are_rejected(void)
{
    sensor_reading_t reading = {1U, 22.0, 50.0, true};
    assert(sensor_reading_is_valid(&reading));

    reading.temperature_c = NAN;
    assert(!sensor_reading_is_valid(&reading));

    reading.temperature_c = 22.0;
    reading.humidity_pct = 100.1;
    assert(!sensor_reading_is_valid(&reading));

    reading.humidity_pct = -0.1;
    assert(!sensor_reading_is_valid(&reading));

    reading.valid = false;
    reading.humidity_pct = 50.0;
    assert(!sensor_reading_is_valid(&reading));
    assert(!sensor_reading_is_valid(NULL));
}

static void test_zero_seed_is_safe(void)
{
    sensor_simulator_t simulator;
    sensor_simulator_init(&simulator, 0U);
    const sensor_reading_t reading = sensor_simulator_next(&simulator);
    assert(reading.sequence == 1U);
    assert(sensor_reading_is_valid(&reading));
}

int main(void)
{
    test_same_seed_is_reproducible();
    test_sequence_and_ranges();
    test_invalid_values_are_rejected();
    test_zero_seed_is_safe();
    puts("C sensor model tests: PASS");
    return 0;
}
