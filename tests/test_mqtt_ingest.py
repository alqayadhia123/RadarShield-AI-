import json
from datetime import UTC

import pytest

from radarshield.mqtt_ingest import (
    DEFAULT_TOPIC_FILTER,
    MqttTelemetrySubscriber,
    parse_sensor_payload,
)


def valid_payload(**overrides):
    payload = {
        "sensor_id": "esp32-line-01",
        "site_id": "lab-west",
        "timestamp": "2026-12-02T10:30:00Z",
        "metric": "temperature",
        "value": 23.5,
        "unit": "C",
    }
    payload.update(overrides)
    return json.dumps(payload).encode()


def test_parse_valid_esp32_telemetry():
    reading = parse_sensor_payload(valid_payload())
    assert reading.sensor_id == "esp32-line-01"
    assert reading.site_id == "lab-west"
    assert reading.metric == "temperature"
    assert reading.value == 23.5
    assert reading.timestamp.tzinfo is UTC


@pytest.mark.parametrize(
    "overrides",
    [
        {"sensor_id": "../device"},
        {"site_id": "plant/line/secret"},
        {"metric": "target_location"},
        {"metric": ["temperature"]},
        {"unit": ["C"]},
        {"metric": "temperature", "unit": "m"},
        {"value": True},
        {"value": float("inf")},
        {"timestamp": "2026-12-02T10:30:00"},
        {"timestamp": "not-a-date"},
        {"extra": "unexpected"},
    ],
)
def test_rejects_invalid_payload_fields(overrides):
    with pytest.raises(ValueError):
        parse_sensor_payload(valid_payload(**overrides))


@pytest.mark.parametrize("payload", [b"", b"not-json", b"[]", b'{"sensor_id": "x"}'])
def test_rejects_invalid_json_or_incomplete_payload(payload):
    with pytest.raises(ValueError):
        parse_sensor_payload(payload)


def test_rejects_oversized_payload():
    with pytest.raises(ValueError):
        parse_sensor_payload(b" " * 8193)


def test_subscriber_requires_valid_configuration():
    def callback(_reading):
        return None
    with pytest.raises(ValueError):
        MqttTelemetrySubscriber(broker_host="", on_reading=callback)
    with pytest.raises(ValueError):
        MqttTelemetrySubscriber(broker_host="localhost", port=0, on_reading=callback)
    with pytest.raises(ValueError):
        MqttTelemetrySubscriber(
            broker_host="localhost", username="reader", on_reading=callback
        )
    with pytest.raises(ValueError):
        MqttTelemetrySubscriber(
            broker_host="localhost",
            topic_filter="factory/commands/#",
            on_reading=callback,
        )
    with pytest.raises(ValueError):
        MqttTelemetrySubscriber(
            broker_host="localhost",
            topic_filter="radarshield/telemetry/+/commands",
            on_reading=callback,
        )
    with pytest.raises(ValueError):
        MqttTelemetrySubscriber(
            broker_host="localhost",
            topic_filter="radarshield/telemetry/#",
            on_reading=callback,
        )


def test_subscriber_defaults_to_telemetry_only_topic_and_tls_context():
    subscriber = MqttTelemetrySubscriber(
        broker_host="mqtt.example.test", on_reading=lambda _reading: None
    )
    assert subscriber.topic_filter == DEFAULT_TOPIC_FILTER
    assert subscriber.tls_context.verify_mode == 2
    assert subscriber.tls_context.check_hostname is True
