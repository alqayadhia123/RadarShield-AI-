// Local-only configuration. Add secrets.h to .gitignore before use.
#pragma once

#define WIFI_SSID "replace-with-lab-wifi"
#define WIFI_PASSWORD "replace-with-wifi-password"
#define MQTT_HOST "mqtt.lab.example"
#define MQTT_PORT 8883
#define MQTT_USERNAME "esp32-telemetry-publisher"
#define MQTT_PASSWORD "load-a-unique-device-password"
#define MQTT_ROOT_CA_CERT \
"-----BEGIN CERTIFICATE-----\n" \
"REPLACE_WITH_YOUR_BROKER_CA_CERTIFICATE\n" \
"-----END CERTIFICATE-----\n"
