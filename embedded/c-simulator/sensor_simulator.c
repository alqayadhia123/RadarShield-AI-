#include "sensor_model.h"

#include <stdio.h>

int main(void)
{
    sensor_simulator_t simulator;
    sensor_simulator_init(&simulator, 20261209U);

    puts("sequence,temperature_c,humidity_pct,status");
    for (unsigned int index = 0U; index < 12U; ++index) {
        const sensor_reading_t reading = sensor_simulator_next(&simulator);
        if (!sensor_reading_is_valid(&reading)) {
            printf("%u,,,invalid\n", reading.sequence);
            continue;
        }

        printf("%u,%.2f,%.2f,valid\n",
               reading.sequence,
               reading.temperature_c,
               reading.humidity_pct);
    }

    return 0;
}
