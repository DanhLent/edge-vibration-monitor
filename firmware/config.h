#pragma once
#include <stdint.h>

#if __has_include("config.local.h")
#include "config.local.h"
#endif
#ifndef EVM_WIFI_SSID
#define EVM_WIFI_SSID "Wokwi-GUEST"
#endif
#ifndef EVM_WIFI_PASSWORD
#define EVM_WIFI_PASSWORD ""
#endif
#ifndef EVM_MQTT_HOST
#define EVM_MQTT_HOST "test.mosquitto.org"
#endif
#ifndef EVM_USE_SYNTHETIC
#define EVM_USE_SYNTHETIC true
#endif

#ifndef EVM_DEVICE_ID
#define EVM_DEVICE_ID "esp32-01"
#endif
#ifndef EVM_PUBLISH_MODE
#define EVM_PUBLISH_MODE 0
#endif

#ifndef EVM_ENABLE_FFT
#define EVM_ENABLE_FFT true
#endif
#ifndef EVM_USE_FFT_MODEL
#define EVM_USE_FFT_MODEL true
#endif

namespace Config {
constexpr char GROUP_ID[] = "N06";
constexpr char DEVICE_ID[] = EVM_DEVICE_ID;
constexpr char MQTT_HOST[] = EVM_MQTT_HOST;
constexpr uint16_t MQTT_PORT = 1883;
constexpr char WIFI_SSID[] = EVM_WIFI_SSID;
constexpr char WIFI_PASSWORD[] = EVM_WIFI_PASSWORD;
constexpr int SDA_PIN = 21, SCL_PIN = 22, BUTTON_PIN = 18;
constexpr int GREEN_LED = 25, YELLOW_LED = 26, RED_LED = 27;
constexpr uint8_t IMU_ADDRESS = 0x68;
constexpr uint32_t SAMPLE_HZ = 1000;
constexpr uint32_t WINDOW_US = 1000000;
constexpr bool USE_SYNTHETIC = EVM_USE_SYNTHETIC;
constexpr bool ENABLE_FFT = EVM_ENABLE_FFT;
constexpr bool USE_FFT_MODEL = EVM_USE_FFT_MODEL;
constexpr uint32_t STATUS_HEARTBEAT_MS = 5000;

constexpr uint32_t FEATURE_HEARTBEAT_MS = 60000;
enum PublishMode { Event, Periodic, Raw };
constexpr auto PUBLISH_MODE = static_cast<PublishMode>(EVM_PUBLISH_MODE);
static_assert(PUBLISH_MODE >= Event && PUBLISH_MODE <= Raw, "Invalid publish mode");
}
static_assert(Config::SAMPLE_HZ >= 200 && Config::SAMPLE_HZ <= 1000, "E2 sampling range");
static_assert(Config::PUBLISH_MODE != Config::Raw || Config::USE_SYNTHETIC,
              "Raw capture is limited to synthetic experiments");
