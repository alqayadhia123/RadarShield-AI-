# MQTT Sensor Ingestion (ESP32 / ESP32-S3)

## Scope

This adapter receives telemetry from authorized ESP32-class devices in a civil laboratory or industrial test environment. It is deliberately read-only: it subscribes to a telemetry topic and contains no publish method, device-control path, RF-control interface, targeting, or asset-tracking functionality.

## Install

```bash
python -m pip install -e ".[mqtt]"
```

The core package and its existing tests do not require an MQTT broker or the optional Paho dependency.

## Message contract

Publish UTF-8 JSON to a topic such as `radarshield/telemetry/esp32-line-01/readings`:

```json
{
  "sensor_id": "esp32-line-01",
  "site_id": "lab-west",
  "timestamp": "2026-12-02T10:30:00Z",
  "metric": "temperature",
  "value": 23.5,
  "unit": "C"
}
```

Supported metrics and units:

| Metric | Units |
|---|---|
| temperature | C, °C |
| humidity | % |
| vibration_rms | mm/s, m/s2 |
| pressure | Pa, kPa, bar |
| voltage | V |
| current | A |

Timestamps must be timezone-aware ISO-8601. Values must be finite numbers. Payloads are limited to 8 KiB. Unknown fields, unsupported metrics, and mismatched units are rejected. `site_id` is a logical label, not a geographic coordinate.

## Example

```python
from radarshield.mqtt_ingest import MqttTelemetrySubscriber


def handle_reading(reading):
    print(reading.sensor_id, reading.metric, reading.value, reading.unit)


subscriber = MqttTelemetrySubscriber(
    broker_host="mqtt.lab.example",
    port=8883,
    on_reading=handle_reading,
    username="telemetry-reader",
    password="load-from-a-secret-manager",
)
try:
    subscriber.run_forever()
except KeyboardInterrupt:
    subscriber.stop()
```

Use a broker account restricted to read-only subscription on the telemetry namespace. Keep credentials outside source control, use a trusted CA certificate, rotate credentials, and isolate the broker on the lab/industrial network. The adapter uses certificate verification and hostname validation by default. Do not disable TLS verification in production.

## Topic and data governance

The default subscription filter is `radarshield/telemetry/+/readings`. Use a dedicated broker namespace and ACLs so devices can publish only their own telemetry topic and the reader can subscribe only to the required telemetry namespace. Do not send personal, classified, or sensitive operational data.

## Validation status

Unit tests use synthetic MQTT payloads. The dedicated `mqtt-firmware-integration` workflow is configured to start an isolated Mosquitto broker with a short-lived test CA, verify certificate-validated TLS ingestion end to end, and compile the reference sketch for both ESP32 and ESP32-S3 using a pinned Arduino-ESP32 platform. These CI checks validate software integration and firmware compilation only; they do not prove connectivity to a production broker, correctness of deployment credentials, sensor wiring, RF conditions, or operation on physical hardware. Hardware commissioning must be performed separately by an authorized operator in an isolated test environment.

## ESP32 / ESP32-S3 firmware example (DHT22)

A reference Arduino sketch is provided at `firmware/esp32_dht22_mqtt/esp32_dht22_mqtt.ino`. It publishes temperature and humidity readings every 10 seconds over MQTT/TLS and never subscribes to command topics.

Required Arduino libraries: PubSubClient, Adafruit DHT sensor library, and Adafruit Unified Sensor. Copy `secrets.example.h` to `secrets.h`, replace every placeholder locally, and ensure `secrets.h` is ignored by Git before compiling. Install the broker CA certificate and use a unique device account restricted by broker ACLs to publish only to `radarshield/telemetry/esp32-lab-01/readings` (or the configured sensor ID). Configure the broker to require TLS and authentication.

The example starts SNTP before attempting TLS and defers the broker connection until the UTC clock is synchronized, because certificate validity checks depend on a correct clock. WiFi and MQTT connection attempts are bounded and retried from the main loop, with a finite MQTT socket timeout; publish results and payload truncation are checked. The Python subscriber uses Paho's asynchronous initial connection and retry-enabled network loop so a broker outage during startup does not prevent later reconnection. PubSubClient supports QoS 0 publishing only, so this firmware does not provide QoS 1 delivery guarantees. The Python subscriber requests QoS 1, but the effective delivery QoS is limited by the publisher's QoS. The sketch skips publishing when time synchronization or sensor readings are unavailable. It is a reference sketch, not evidence of a physical-device test; pin assignments, sensor wiring, broker certificate, and credentials must be confirmed in the lab.
