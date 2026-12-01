"""Example read-only MQTT subscriber for authorized civil/industrial telemetry."""

from __future__ import annotations

import os

from radarshield.mqtt_ingest import MqttTelemetrySubscriber, SensorReading


def print_reading(reading: SensorReading) -> None:
    print(
        f"{reading.timestamp.isoformat()} "
        f"sensor={reading.sensor_id} site={reading.site_id or '-'} "
        f"{reading.metric}={reading.value:g} {reading.unit}"
    )


def main() -> None:
    broker_host = os.environ["RADARSHIELD_MQTT_HOST"]
    username = os.environ.get("RADARSHIELD_MQTT_USERNAME")
    password = os.environ.get("RADARSHIELD_MQTT_PASSWORD")
    subscriber = MqttTelemetrySubscriber(
        broker_host=broker_host,
        port=int(os.environ.get("RADARSHIELD_MQTT_PORT", "8883")),
        username=username,
        password=password,
        on_reading=print_reading,
    )
    try:
        subscriber.run_forever()
    except KeyboardInterrupt:
        subscriber.stop()


if __name__ == "__main__":
    main()
