/*
 * RadarShield-AI ESP32 / ESP32-S3 civil telemetry example.
 *
 * Read-only telemetry publisher: DHT22 temperature/humidity -> MQTT over TLS.
 * This sketch publishes measurements only; it does not subscribe to commands.
 *
 * Arduino libraries:
 *   - PubSubClient
 *   - DHT sensor library (Adafruit)
 *   - Adafruit Unified Sensor
 *
 * Configure secrets in a local secrets.h file; never commit that file.
 */

#include <WiFi.h>
#include <WiFiClientSecure.h>
#include <PubSubClient.h>
#include <DHT.h>
#include <time.h>
#include <math.h>
#include <string.h>
#include "secrets.h"

#define DHT_PIN 4
#define DHT_TYPE DHT22
#define PUBLISH_INTERVAL_MS 10000UL
#define WIFI_CONNECT_TIMEOUT_MS 15000UL
#define MQTT_CONNECT_TIMEOUT_MS 10000UL
#define TIME_SYNC_TIMEOUT_MS 30000UL
#define RECONNECT_INTERVAL_MS 5000UL

#ifndef RADARSHIELD_SENSOR_ID
#define RADARSHIELD_SENSOR_ID "esp32-lab-01"
#endif

#ifndef RADARSHIELD_SITE_ID
#define RADARSHIELD_SITE_ID "civil-lab"
#endif

static const char MQTT_TOPIC[] =
    "radarshield/telemetry/" RADARSHIELD_SENSOR_ID "/readings";

WiFiClientSecure tlsClient;
PubSubClient mqttClient(tlsClient);
DHT dht(DHT_PIN, DHT_TYPE);

unsigned long lastPublish = 0;
unsigned long lastReconnectAttempt = 0;
bool configurationValid = false;

bool isSafeIdentifier(const char *value) {
  if (value == nullptr || value[0] == '\0') {
    return false;
  }
  for (const char *cursor = value; *cursor != '\0'; ++cursor) {
    const char c = *cursor;
    const bool allowed =
        (c >= 'a' && c <= 'z') || (c >= 'A' && c <= 'Z') ||
        (c >= '0' && c <= '9') || c == '_' || c == '.' || c == ':' || c == '-';
    if (!allowed) {
      return false;
    }
  }
  return true;
}

bool connectWiFi() {
  if (WiFi.status() == WL_CONNECTED) {
    return true;
  }

  WiFi.mode(WIFI_STA);
  WiFi.begin(WIFI_SSID, WIFI_PASSWORD);
  const unsigned long startedAt = millis();
  while (WiFi.status() != WL_CONNECTED &&
         millis() - startedAt < WIFI_CONNECT_TIMEOUT_MS) {
    delay(250);
  }

  if (WiFi.status() != WL_CONNECTED) {
    Serial.println("WiFi connection timed out; retry scheduled.");
    return false;
  }
  Serial.println("WiFi connected.");
  return true;
}

bool waitForTimeSync(unsigned long timeoutMs) {
  const unsigned long startedAt = millis();
  struct tm timeInfo;
  while (millis() - startedAt < timeoutMs) {
    if (getLocalTime(&timeInfo, 1000)) {
      Serial.println("UTC clock synchronized.");
      return true;
    }
    delay(100);
  }
  Serial.println("NTP synchronization timed out; TLS connection deferred.");
  return false;
}

String isoTimestampUtc() {
  struct tm timeInfo;
  if (!getLocalTime(&timeInfo, 1000)) {
    return String();
  }
  char timestamp[25];
  const size_t written =
      strftime(timestamp, sizeof(timestamp), "%Y-%m-%dT%H:%M:%SZ", &timeInfo);
  if (written != 20) {
    return String();
  }
  return String(timestamp);
}

bool connectMqtt() {
  if (mqttClient.connected()) {
    return true;
  }
  if (WiFi.status() != WL_CONNECTED) {
    return false;
  }

  // TLS certificate validation depends on a synchronized system clock.
  struct tm timeInfo;
  if (!getLocalTime(&timeInfo, 1000)) {
    Serial.println("MQTT connection deferred until NTP synchronization.");
    return false;
  }

  const unsigned long startedAt = millis();
  while (!mqttClient.connected() &&
         millis() - startedAt < MQTT_CONNECT_TIMEOUT_MS) {
    if (mqttClient.connect(RADARSHIELD_SENSOR_ID, MQTT_USERNAME, MQTT_PASSWORD)) {
      Serial.println("MQTT connected.");
      return true;
    }
    Serial.printf("MQTT connection failed, state=%d; retrying.\n",
                  mqttClient.state());
    delay(500);
  }

  Serial.println("MQTT connection timed out; retry scheduled.");
  return mqttClient.connected();
}

void publishReading(const char *metric, float value, const char *unit) {
  if (!isfinite(value) || !mqttClient.connected()) {
    return;
  }

  String timestamp = isoTimestampUtc();
  if (timestamp.isEmpty()) {
    Serial.println("Reading skipped: UTC timestamp unavailable.");
    return;
  }

  char payload[256];
  const int payloadLength = snprintf(
      payload,
      sizeof(payload),
      "{\"sensor_id\":\"%s\",\"site_id\":\"%s\","
      "\"timestamp\":\"%s\",\"metric\":\"%s\","
      "\"value\":%.2f,\"unit\":\"%s\"}",
      RADARSHIELD_SENSOR_ID,
      RADARSHIELD_SITE_ID,
      timestamp.c_str(),
      metric,
      value,
      unit);

  if (payloadLength < 0 || static_cast<size_t>(payloadLength) >= sizeof(payload)) {
    Serial.println("Reading skipped: JSON payload formatting failed or was truncated.");
    return;
  }

  // PubSubClient publishes QoS 0 only; retained=false. No QoS 1 is claimed.
  if (!mqttClient.publish(MQTT_TOPIC, payload, false)) {
    Serial.printf("Telemetry publish failed, MQTT state=%d.\n", mqttClient.state());
  }
}

void setup() {
  Serial.begin(115200);
  dht.begin();

  if (!isSafeIdentifier(RADARSHIELD_SENSOR_ID) ||
      !isSafeIdentifier(RADARSHIELD_SITE_ID)) {
    Serial.println("Invalid sensor/site identifier; firmware halted.");
    return;
  }

  // Start SNTP before WiFi is available; synchronization completes after association.
  configTime(0, 0, "pool.ntp.org", "time.nist.gov");

  // CA certificate verification is mandatory; no insecure TLS fallback.
  tlsClient.setCACert(MQTT_ROOT_CA_CERT);
  mqttClient.setServer(MQTT_HOST, MQTT_PORT);
  mqttClient.setSocketTimeout(5);
  if (!mqttClient.setBufferSize(384)) {
    Serial.println("Unable to configure MQTT packet buffer; firmware halted.");
    return;
  }
  configurationValid = true;

  if (!connectWiFi()) {
    return;  // loop() retries with a bounded interval.
  }
  if (waitForTimeSync(TIME_SYNC_TIMEOUT_MS)) {
    connectMqtt();
  }
}

void loop() {
  if (!configurationValid) {
    delay(1000);
    return;
  }
  const unsigned long now = millis();

  if (WiFi.status() != WL_CONNECTED || !mqttClient.connected()) {
    if (now - lastReconnectAttempt >= RECONNECT_INTERVAL_MS) {
      lastReconnectAttempt = now;
      if (connectWiFi()) {
        connectMqtt();
      }
    }
  }

  if (mqttClient.connected()) {
    mqttClient.loop();
  }

  if (now - lastPublish >= PUBLISH_INTERVAL_MS) {
    lastPublish = now;
    if (!mqttClient.connected()) {
      return;
    }

    const float temperature = dht.readTemperature();
    const float humidity = dht.readHumidity();

    if (!isnan(temperature)) {
      publishReading("temperature", temperature, "C");
    } else {
      Serial.println("Temperature sensor read failed.");
    }
    if (!isnan(humidity)) {
      publishReading("humidity", humidity, "%");
    } else {
      Serial.println("Humidity sensor read failed.");
    }
  }
}
