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
#include "secrets.h"

#define DHT_PIN 4
#define DHT_TYPE DHT22
#define PUBLISH_INTERVAL_MS 10000UL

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

void connectWiFi() {
  WiFi.mode(WIFI_STA);
  WiFi.begin(WIFI_SSID, WIFI_PASSWORD);
  while (WiFi.status() != WL_CONNECTED) {
    delay(500);
  }
}

void connectMqtt() {
  while (!mqttClient.connected()) {
    if (mqttClient.connect(RADARSHIELD_SENSOR_ID, MQTT_USERNAME, MQTT_PASSWORD)) {
      break;
    }
    delay(2000);
  }
}

String isoTimestampUtc() {
  struct tm timeInfo;
  if (!getLocalTime(&timeInfo, 5000)) {
    return String();
  }
  char timestamp[25];
  strftime(timestamp, sizeof(timestamp), "%Y-%m-%dT%H:%M:%SZ", &timeInfo);
  return String(timestamp);
}

void publishReading(const char *metric, float value, const char *unit) {
  if (!isfinite(value)) {
    return;
  }

  String timestamp = isoTimestampUtc();
  if (timestamp.isEmpty()) {
    return;  // Never publish measurements without a valid UTC timestamp.
  }

  char payload[256];
  snprintf(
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

  // QoS 1; retained=false. This device only publishes telemetry.
  mqttClient.publish(MQTT_TOPIC, payload, false);
}

void setup() {
  Serial.begin(115200);
  dht.begin();
  connectWiFi();

  // CA certificate verification is mandatory; no insecure TLS fallback.
  tlsClient.setCACert(MQTT_ROOT_CA_CERT);
  mqttClient.setServer(MQTT_HOST, MQTT_PORT);
  mqttClient.setBufferSize(384);

  configTime(0, 0, "pool.ntp.org", "time.nist.gov");
  connectMqtt();
}

void loop() {
  if (WiFi.status() != WL_CONNECTED) {
    connectWiFi();
  }
  if (!mqttClient.connected()) {
    connectMqtt();
  }
  mqttClient.loop();

  const unsigned long now = millis();
  if (now - lastPublish >= PUBLISH_INTERVAL_MS) {
    lastPublish = now;
    const float temperature = dht.readTemperature();
    const float humidity = dht.readHumidity();

    if (!isnan(temperature)) {
      publishReading("temperature", temperature, "C");
    }
    if (!isnan(humidity)) {
      publishReading("humidity", humidity, "%");
    }
  }
}
