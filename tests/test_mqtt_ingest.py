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
        MqttTelemetrySubscriber(broker_host="localhost", username="reader", on_reading=callback)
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


def test_message_handler_delivers_valid_reading():
    received = []
    errors = []
    subscriber = MqttTelemetrySubscriber(
        broker_host="mqtt.example.test",
        on_reading=received.append,
        on_error=errors.append,
    )

    assert subscriber._handle_message(valid_payload()) is True
    assert len(received) == 1
    assert received[0].sensor_id == "esp32-line-01"
    assert errors == []
    assert subscriber.last_error is None


def test_message_handler_reports_invalid_payload_and_continues():
    received = []
    errors = []
    subscriber = MqttTelemetrySubscriber(
        broker_host="mqtt.example.test",
        on_reading=received.append,
        on_error=errors.append,
    )

    assert subscriber._handle_message(b"not-json") is False
    assert isinstance(subscriber.last_error, ValueError)
    assert errors == [subscriber.last_error]
    assert received == []
    assert subscriber._handle_message(valid_payload()) is True
    assert len(received) == 1
    assert subscriber.last_error is None


def test_message_handler_isolates_application_callback_failure():
    errors = []

    def broken_callback(_reading):
        raise RuntimeError("consumer unavailable")

    subscriber = MqttTelemetrySubscriber(
        broker_host="mqtt.example.test",
        on_reading=broken_callback,
        on_error=errors.append,
    )

    assert subscriber._handle_message(valid_payload()) is False
    assert isinstance(subscriber.last_error, RuntimeError)
    assert errors == [subscriber.last_error]


def test_error_observer_failure_does_not_escape_message_handler():
    def broken_error_observer(_error):
        raise RuntimeError("logger unavailable")

    subscriber = MqttTelemetrySubscriber(
        broker_host="mqtt.example.test",
        on_reading=lambda _reading: None,
        on_error=broken_error_observer,
    )

    assert subscriber._handle_message(b"invalid") is False
    assert isinstance(subscriber.last_error, ValueError)


def test_connect_handler_subscribes_only_after_successful_connection():
    class FakeClient:
        def __init__(self):
            self.calls = []

        def subscribe(self, topic, qos):
            self.calls.append((topic, qos))
            return 0, 7

    client = FakeClient()
    subscriber = MqttTelemetrySubscriber(
        broker_host="mqtt.example.test",
        on_reading=lambda _reading: None,
    )

    class SuccessfulReason:
        is_failure = False

    subscriber._handle_connect(client, SuccessfulReason())
    assert client.calls == [(DEFAULT_TOPIC_FILTER, 1)]
    assert subscriber.last_error is None


def test_connect_handler_reports_broker_rejection_without_subscribing():
    class FakeClient:
        def subscribe(self, *_args, **_kwargs):
            raise AssertionError("must not subscribe after rejected connection")

    errors = []
    subscriber = MqttTelemetrySubscriber(
        broker_host="mqtt.example.test",
        on_reading=lambda _reading: None,
        on_error=errors.append,
    )

    class RejectedReason:
        is_failure = True

        def __str__(self):
            return "not authorized"

    subscriber._handle_connect(FakeClient(), RejectedReason())
    assert isinstance(subscriber.last_error, ConnectionError)
    assert errors == [subscriber.last_error]


def test_connect_handler_reports_subscription_failure():
    class FakeClient:
        def subscribe(self, _topic, qos):
            assert qos == 1
            return 4, None

    subscriber = MqttTelemetrySubscriber(
        broker_host="mqtt.example.test",
        on_reading=lambda _reading: None,
    )

    class SuccessfulReason:
        is_failure = False

    subscriber._handle_connect(FakeClient(), SuccessfulReason())
    assert isinstance(subscriber.last_error, ConnectionError)
    assert "rc=4" in str(subscriber.last_error)


def test_connect_handler_reports_subscription_exception():
    class FakeClient:
        def subscribe(self, _topic, qos):
            assert qos == 1
            raise OSError("broker socket unavailable")

    subscriber = MqttTelemetrySubscriber(
        broker_host="mqtt.example.test",
        on_reading=lambda _reading: None,
    )

    class SuccessfulReason:
        is_failure = False

    subscriber._handle_connect(FakeClient(), SuccessfulReason())
    assert isinstance(subscriber.last_error, OSError)
