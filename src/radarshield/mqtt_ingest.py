"""Read-only MQTT ingestion for authorized civil/industrial telemetry.

The module subscribes to telemetry topics only. It never publishes commands.
"""

from __future__ import annotations

import json
import math
import re
import ssl
from collections.abc import Callable
from dataclasses import dataclass
from datetime import datetime

_ALLOWED_UNITS = {
    "temperature": {"C", "°C"},
    "humidity": {"%"},
    "vibration_rms": {"mm/s", "m/s2"},
    "pressure": {"Pa", "kPa", "bar"},
    "voltage": {"V"},
    "current": {"A"},
}
_IDENTIFIER = re.compile(r"^[A-Za-z0-9][A-Za-z0-9_.:-]{0,63}$")
DEFAULT_TOPIC_FILTER = "radarshield/telemetry/+/readings"
MAX_PAYLOAD_BYTES = 8192


@dataclass(frozen=True, slots=True)
class SensorReading:
    """Validated telemetry reading; site_id is a logical label, not a location."""

    sensor_id: str
    timestamp: datetime
    metric: str
    value: float
    unit: str
    site_id: str | None = None


def parse_sensor_payload(payload: bytes | str) -> SensorReading:
    """Parse and validate a bounded JSON telemetry message."""
    raw = payload.encode("utf-8") if isinstance(payload, str) else payload
    if not isinstance(raw, bytes) or not raw or len(raw) > MAX_PAYLOAD_BYTES:
        raise ValueError("payload must be non-empty bytes within the configured size limit")
    try:
        document = json.loads(raw.decode("utf-8"))
    except (UnicodeDecodeError, json.JSONDecodeError) as exc:
        raise ValueError("payload must be valid UTF-8 JSON") from exc
    if not isinstance(document, dict):
        raise ValueError("payload root must be a JSON object")

    required = {"sensor_id", "timestamp", "metric", "value", "unit"}
    if not required.issubset(document):
        raise ValueError(f"payload is missing fields: {sorted(required - document.keys())}")
    if set(document) - (required | {"site_id"}):
        raise ValueError("payload contains unsupported fields")

    sensor_id = document["sensor_id"]
    if not isinstance(sensor_id, str) or not _IDENTIFIER.fullmatch(sensor_id):
        raise ValueError("sensor_id must be a 1-64 character safe identifier")

    site_id = document.get("site_id")
    if site_id is not None and (
        not isinstance(site_id, str) or not _IDENTIFIER.fullmatch(site_id)
    ):
        raise ValueError("site_id must be a 1-64 character logical identifier")

    metric = document["metric"]
    if not isinstance(metric, str) or metric not in _ALLOWED_UNITS:
        raise ValueError(f"unsupported metric: {metric!r}")

    unit = document["unit"]
    if not isinstance(unit, str) or unit not in _ALLOWED_UNITS[metric]:
        raise ValueError(f"unit {unit!r} is not valid for metric {metric!r}")

    value = document["value"]
    if isinstance(value, bool) or not isinstance(value, (int, float)):
        raise ValueError("value must be a finite number")
    numeric_value = float(value)
    if not math.isfinite(numeric_value):
        raise ValueError("value must be a finite number")

    timestamp_value = document["timestamp"]
    if not isinstance(timestamp_value, str):
        raise ValueError("timestamp must be an ISO-8601 string")
    try:
        timestamp = datetime.fromisoformat(timestamp_value.replace("Z", "+00:00"))
    except ValueError as exc:
        raise ValueError("timestamp must be a valid ISO-8601 datetime") from exc
    if timestamp.tzinfo is None or timestamp.utcoffset() is None:
        raise ValueError("timestamp must include a timezone")

    return SensorReading(
        sensor_id=sensor_id,
        timestamp=timestamp,
        metric=metric,
        value=numeric_value,
        unit=unit,
        site_id=site_id,
    )


class MqttTelemetrySubscriber:
    """TLS-enabled, telemetry-only MQTT subscriber for a trusted broker."""

    def __init__(
        self,
        *,
        broker_host: str,
        on_reading: Callable[[SensorReading], None],
        port: int = 8883,
        topic_filter: str = DEFAULT_TOPIC_FILTER,
        username: str | None = None,
        password: str | None = None,
        client_id: str = "radarshield-telemetry-reader",
        tls_context: ssl.SSLContext | None = None,
    ) -> None:
        if not isinstance(broker_host, str) or not broker_host.strip():
            raise ValueError("broker_host must be a non-empty hostname")
        if not isinstance(port, int) or isinstance(port, bool) or not 1 <= port <= 65535:
            raise ValueError("port must be an integer in [1, 65535]")
        topic_parts = topic_filter.split("/") if isinstance(topic_filter, str) else []
        if (
            len(topic_parts) != 4
            or topic_parts[:2] != ["radarshield", "telemetry"]
            or topic_parts[3] != "readings"
            or (topic_parts[2] != "+" and not _IDENTIFIER.fullmatch(topic_parts[2]))
        ):
            raise ValueError(
                "topic_filter must target one sensor's readings under radarshield/telemetry/"
            )
        if (username is None) != (password is None):
            raise ValueError("username and password must be supplied together")
        if not callable(on_reading):
            raise ValueError("on_reading must be callable")
        self.broker_host = broker_host.strip()
        self.port = port
        self.topic_filter = topic_filter
        self.username = username
        self.password = password
        self.on_reading = on_reading
        self.client_id = client_id
        self.tls_context = tls_context or ssl.create_default_context()
        self._client = None

    def run_forever(self) -> None:
        """Connect with TLS and consume telemetry; requires the optional mqtt extra."""
        try:
            import paho.mqtt.client as mqtt
        except ImportError as exc:
            raise RuntimeError(
                'MQTT support is optional; install with: pip install "radarshield-ai[mqtt]"'
            ) from exc

        client = mqtt.Client(
            callback_api_version=mqtt.CallbackAPIVersion.VERSION2,
            client_id=self.client_id,
            protocol=mqtt.MQTTv311,
        )
        client.tls_set_context(self.tls_context)
        if self.username is not None:
            client.username_pw_set(self.username, self.password)

        def on_connect(client, _userdata, _flags, reason_code, _properties):
            if reason_code.is_failure:
                raise ConnectionError(f"MQTT broker rejected connection: {reason_code}")
            client.subscribe(self.topic_filter, qos=1)

        def on_message(_client, _userdata, message):
            reading = parse_sensor_payload(message.payload)
            self.on_reading(reading)

        client.on_connect = on_connect
        client.on_message = on_message
        self._client = client
        client.connect(self.broker_host, self.port, keepalive=60)
        client.loop_forever()

    def stop(self) -> None:
        """Disconnect the subscriber if it is running."""
        if self._client is not None:
            self._client.disconnect()
            self._client.loop_stop()
            self._client = None
