"""End-to-end TLS integration test against an ephemeral local Mosquitto broker.

Set RADARSHIELD_MQTT_TLS_TEST=1 and RADARSHIELD_MQTT_CA_FILE to enable.
The broker must expose a TLS listener on localhost:8883 with anonymous access
enabled only for this isolated test instance.
"""

from __future__ import annotations

import json
import os
import ssl
import threading
import time
from datetime import UTC, datetime

import pytest

pytestmark = pytest.mark.skipif(
    os.getenv("RADARSHIELD_MQTT_TLS_TEST") != "1",
    reason="requires the isolated Mosquitto TLS test broker",
)


def test_subscriber_receives_telemetry_over_verified_tls():
    import paho.mqtt.client as mqtt

    from radarshield.mqtt_ingest import MqttTelemetrySubscriber

    ca_file = os.environ["RADARSHIELD_MQTT_CA_FILE"]
    host = os.getenv("RADARSHIELD_MQTT_HOST", "localhost")
    port = int(os.getenv("RADARSHIELD_MQTT_PORT", "8883"))
    received = []
    delivered = threading.Event()
    errors = []

    subscriber_tls = ssl.create_default_context(cafile=ca_file)
    subscriber = MqttTelemetrySubscriber(
        broker_host=host,
        port=port,
        topic_filter="radarshield/telemetry/ci-sensor/readings",
        client_id="radarshield-ci-subscriber",
        tls_context=subscriber_tls,
        on_reading=lambda reading: (received.append(reading), delivered.set()),
        on_error=errors.append,
    )
    subscriber_thread = threading.Thread(target=subscriber.run_forever, daemon=True)
    publisher = mqtt.Client(
        callback_api_version=mqtt.CallbackAPIVersion.VERSION2,
        client_id="radarshield-ci-publisher",
        protocol=mqtt.MQTTv311,
    )
    publisher.tls_set_context(ssl.create_default_context(cafile=ca_file))

    subscriber_thread.start()
    try:
        publisher.connect(host, port, keepalive=20)
        publisher.loop_start()
        deadline = time.monotonic() + 15
        payload = json.dumps(
            {
                "sensor_id": "ci-sensor",
                "site_id": "ci-lab",
                "timestamp": datetime.now(UTC).isoformat(),
                "metric": "temperature",
                "value": 21.75,
                "unit": "C",
            }
        )
        while time.monotonic() < deadline and not delivered.is_set():
            publisher.publish(
                "radarshield/telemetry/ci-sensor/readings",
                payload,
                qos=1,
            )
            delivered.wait(0.2)

        assert delivered.is_set(), (
            "subscriber did not receive telemetry through the TLS broker; "
            f"subscriber_error={subscriber.last_error!r}, callback_errors={errors!r}"
        )
        assert len(received) == 1
        assert received[0].sensor_id == "ci-sensor"
        assert received[0].metric == "temperature"
        assert received[0].value == pytest.approx(21.75)
        assert subscriber.last_error is None
    finally:
        publisher.disconnect()
        publisher.loop_stop()
        subscriber.stop()
        subscriber_thread.join(timeout=5)
