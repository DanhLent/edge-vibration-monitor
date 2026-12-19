#include <WiFi.h>
#include <Wire.h>
#include <PubSubClient.h>
#include <esp_timer.h>
#include <esp_system.h>
#include <initializer_list>
#include <array>
#include <math.h>
#include <time.h>
#include "config.h"
#include "fft_model.h"
#include "button.h"
#include "protocol.h"

WiFiClient network;
PubSubClient mqtt(network);
portMUX_TYPE dataMux = portMUX_INITIALIZER_UNLOCKED;
Window latestWindow;
ModeState requestedMode;
bool sensorOk = false, imuInitialized = false, samplingOk = false;
TaskHandle_t samplingTask = nullptr;
esp_timer_handle_t sampleTimer = nullptr;
char rawTopic[96], telemetryTopic[96], statusTopic[96], commandTopic[96], ackTopic[96], clientId[64], bootId[9];
uint32_t lastRetry = 0, lastPublishedWindow = 0, lastStatus = 0;
bool statusPending = true, ackPending = false;
uint32_t featureSentAt = 0;
int8_t publishedPrediction = DIAGNOSIS_UNAVAILABLE;
bool featureSent = false;
char pendingAck[256];
CommandCache commands;
int16_t frameSamples[2][FFT_SAMPLES];
Window queuedWindow;
uint8_t queuedIndex = 0;
bool framePending = false;

void applyBaselinePrediction(Window& window) {
  if (!model_is_ready()) return;
  const int8_t prediction = model_predict(window.features.rms, window.features.peak);
  if (prediction >= DIAGNOSIS_NORMAL && prediction <= DIAGNOSIS_LOOSE) {
    window.prediction = prediction;
    window.modelReady = true;
  }
}

void finishSpectrum(Window& window, const int16_t* samples) {
  const uint64_t before = esp_timer_get_time();
  window.bands = vibrationBands(samples);
  window.fftUs = esp_timer_get_time() - before;
  window.spectrumValid = true;
  if (Config::USE_FFT_MODEL && fft_model_is_ready()) {
    const int8_t prediction = fft_model_predict(window.features.rms, window.features.peak,
                                                 window.bands.p1x, window.bands.p2x);
    if (prediction >= DIAGNOSIS_NORMAL && prediction <= DIAGNOSIS_LOOSE) {
      window.prediction = prediction;
      window.modelReady = window.fftModel = true;
    }
  }
}


// Configure 1 kHz IMU output, +/-4 g, and a 184 Hz accelerometer bandwidth.
bool writeRegister(uint8_t reg, uint8_t value) {
  Wire.beginTransmission(Config::IMU_ADDRESS);
  Wire.write(reg);
  Wire.write(value);
  return Wire.endTransmission() == 0;
}
bool initializeImu() {
  Wire.begin(Config::SDA_PIN, Config::SCL_PIN);
  Wire.setClock(400000);
  Wire.setTimeOut(5);
  return writeRegister(0x6B, 0x01) && writeRegister(0x1A, 0x01) &&
         writeRegister(0x19, 0x00) && writeRegister(0x1C, 0x08);
}
bool readAcceleration(float& acceleration, int16_t* rawSample = nullptr) {
  if (!imuInitialized) return false;
  Wire.beginTransmission(Config::IMU_ADDRESS);
  Wire.write(0x3B);
  if (Wire.endTransmission(false) != 0) return false;
  if (Wire.requestFrom(Config::IMU_ADDRESS, static_cast<uint8_t>(2), true) != 2) return false;
  const uint8_t high = Wire.read(), low = Wire.read();
  const int16_t rawX = static_cast<int16_t>((static_cast<uint16_t>(high) << 8) | low);
  acceleration = rawX / 8192.0f;
  if (rawSample) *rawSample = rawX;
  return true;
}

// Use one quantized 25 Hz cycle plus sparse transients to match TH5 training feature scales.
int16_t syntheticCount(uint16_t index, Mode mode) {
  static_assert(Config::SAMPLE_HZ == 1000, "Synthetic phase table assumes 1 kHz");
  static const float amplitudes[] = {0.125f, 0.227f, 0.172f};
  static const float harmonics[] = {0.044f, 0.043f, 0.072f};
  static const float transients[] = {0.128f, 0.124f, 0.155f};
  static const auto sine = [] {
    std::array<float, 40> cycle{};
    for (unsigned i = 0; i < cycle.size(); ++i) cycle[i] = sinf(2 * PI * i / cycle.size());
    return cycle;
  }();
  const auto indexMode = static_cast<unsigned>(mode);
  const float transient = index % 200 == 10 ? transients[indexMode] : 0;
  return static_cast<int16_t>(lroundf((amplitudes[indexMode] * sine[index % 40] +
                                     harmonics[indexMode] * sine[2 * index % 40] + transient) * 8192));
}

void samplingTick(void*) { xTaskNotifyGive(samplingTask); }
bool clockReady() { return time(nullptr) >= 1700000000; }

void acquireSamples(void*) {
  SamplingWindow windows;
  uint32_t missed = 0, firstMissed = 0;
  uint64_t previousSample = 0;
  bool tightGaps = true;
  uint8_t frame = 0;
  for (;;) {
    const uint32_t ticks = ulTaskNotifyTake(pdTRUE, portMAX_DELAY);
    if (ticks > 1) missed += ticks - 1;
    const uint64_t now = esp_timer_get_time();
    portENTER_CRITICAL(&dataMux);
    const ModeState mode = requestedMode;
    portEXIT_CRITICAL(&dataMux);
    float acceleration = 0;
    int16_t rawSample = 0;
    const bool ok = readAcceleration(acceleration, &rawSample);
    portENTER_CRITICAL(&dataMux);
    sensorOk = ok;
    const bool current = mode.matches(requestedMode);
    portEXIT_CRITICAL(&dataMux);
    // A mode can change and return while an I2C read is in flight.
    if (!current) { windows.reset(); continue; }
    if (!ok) { windows.reset(); continue; }
    if (windows.count() && now - previousSample > 1500) tightGaps = false;
    previousSample = now;
    Window completed;
    if (windows.add(now, mode, acceleration, ok, missed, completed)) {
      completed.ts = clockReady() ? static_cast<uint32_t>(time(nullptr)) : 0;
      applyBaselinePrediction(completed);
      const bool valid = Config::ENABLE_FFT && Config::SAMPLE_HZ == FFT_SAMPLES &&
                         completed.sampleCount == FFT_SAMPLES && completed.durationUs <= 1002000 &&
                         missed == firstMissed && tightGaps;
      portENTER_CRITICAL(&dataMux);
      if (mode.matches(requestedMode)) {
        if (valid && !framePending) {
          queuedWindow = completed;
          queuedIndex = frame;
          framePending = true;
          frame ^= 1;
        } else {
          storeWindowIfCurrent(completed, requestedMode, latestWindow);
        }
      }
      portEXIT_CRITICAL(&dataMux);
    }
    const unsigned count = windows.count();
    if (count == 1) { firstMissed = missed; tightGaps = true; }
    // Keep exact sensor counts so +4.0 g cannot overflow int16_t via float rescaling.
    if (Config::ENABLE_FFT && count && count <= FFT_SAMPLES)
      frameSamples[frame][count - 1] = rawSample;

  }
}
void servicePhysicalSpectrum() {
  portENTER_CRITICAL(&dataMux);
  const bool pending = framePending;
  Window window = queuedWindow;
  const auto index = queuedIndex;
  portEXIT_CRITICAL(&dataMux);
  if (!pending) return;
  finishSpectrum(window, frameSamples[index]);
  portENTER_CRITICAL(&dataMux);
  if (window.id > latestWindow.id) storeWindowIfCurrent(window, requestedMode, latestWindow);
  framePending = false;
  portEXIT_CRITICAL(&dataMux);
}

void serviceSynthetic() {
  static uint32_t generation = UINT32_MAX, started = 0;
  const uint32_t now = millis();
  if (generation != requestedMode.generation) {
    generation = requestedMode.generation;
    started = now;
  }
  if (now - started < 1000) return;
  started = now;
  float ignored = 0;
  sensorOk = readAcceleration(ignored);
  static uint32_t id = 0;
  FeatureAccumulator samples;
  for (uint16_t index = 0; index < Config::SAMPLE_HZ; ++index) {
    const int16_t sample = syntheticCount(index, requestedMode.mode);
    if (Config::ENABLE_FFT) frameSamples[0][index] = sample;
    samples.add(sample / 8192.0f);
  }
  const SignalFeatures features = samples.result();
  Window completed{};
  completed.features = features;
  completed.mode = requestedMode.mode;
  completed.modeGeneration = generation;
  completed.id = ++id;
  completed.sampleCount = Config::SAMPLE_HZ;
  completed.actualHz = Config::SAMPLE_HZ;
  completed.durationUs = Config::WINDOW_US;
  completed.uptimeMs = now;
  completed.ts = clockReady() ? static_cast<uint32_t>(time(nullptr)) : 0;
  completed.sensorOk = sensorOk;
  applyBaselinePrediction(completed);
  if (Config::ENABLE_FFT) finishSpectrum(completed, frameSamples[0]);
  latestWindow = completed;
  Serial.printf("E2_WINDOW,%lu,%lu,%s,%d,%.7f,%.7f,%u", (unsigned long)completed.id,
                (unsigned long)now, modeName(completed.mode), completed.prediction,
                features.rms, features.peak, sensorOk);
  if (completed.spectrumValid) {
    Serial.printf(",%.9f,%.9f,%lu,%u", completed.bands.p1x, completed.bands.p2x,
                  (unsigned long)completed.fftUs, completed.fftModel);
  }
  Serial.println();
}

Window windowSnapshot() {
  portENTER_CRITICAL(&dataMux);
  const Window value = latestWindow;
  portEXIT_CRITICAL(&dataMux);
  return value;
}
void setMode(Mode mode) {
  portENTER_CRITICAL(&dataMux);
  requestedMode.set(mode);
  portEXIT_CRITICAL(&dataMux);
  statusPending = true;
}
void reportStatus() {
  portENTER_CRITICAL(&dataMux);
  const Mode mode = requestedMode.mode;
  const bool imuOk = sensorOk;
  portEXIT_CRITICAL(&dataMux);
  char payload[384];
  if (statusJson(bootId, mode, imuOk, clockReady(), samplingOk, false, payload, sizeof payload) &&
      mqtt.publish(statusTopic, payload, true)) {
    statusPending = false;
    lastStatus = millis();
  }
}
void receiveCommand(char* topic, byte* payload, unsigned int length) {
  if (strcmp(topic, commandTopic) != 0) return;
  CommandResult result;
  if (!commands.handle(payload, length, Config::USE_SYNTHETIC, clockReady(),
                       static_cast<uint32_t>(time(nullptr)), result)) return;
  if (result.apply) setMode(result.mode);
  // Status events cannot overwrite this buffer. Backend retries recover a lost QoS 0 ACK.
  ackPending = ackJson(result, bootId, pendingAck, sizeof pendingAck) != 0;
}
bool connectMqtt() {
  char will[128];
  if (!statusJson(bootId, Mode::Normal, false, false, false, true, will, sizeof will)) return false;
  if (!mqtt.connect(clientId, statusTopic, 1, true, will)) return false;
  if (!mqtt.subscribe(commandTopic, 1)) { mqtt.disconnect(); return false; }
  statusPending = true;
  lastPublishedWindow = 0;
  featureSent = false;
  return true;
}
void publishWindow(const Window& value) {
  const bool event = !featureSent || value.prediction != publishedPrediction ||
                     value.uptimeMs - featureSentAt >= Config::FEATURE_HEARTBEAT_MS;
  if (Config::PUBLISH_MODE == Config::Event && !event) return;
  char payload[768];
  if (telemetryJson(value, bootId, payload, sizeof payload) && mqtt.publish(telemetryTopic, payload, false)) {
    lastPublishedWindow = value.id;
    publishedPrediction = value.prediction;
    featureSentAt = value.uptimeMs;
    featureSent = true;
  }
}

void writeLE(uint8_t* target, uint32_t value, unsigned count) {
  for (unsigned byte = 0; byte < count; ++byte) target[byte] = value >> (8 * byte);
}

void publishRaw(const Window& value) {
  constexpr unsigned batchSize = 250;
  uint8_t payload[17 + 2 * batchSize];
  memcpy(payload, bootId, 8);
  writeLE(payload + 8, value.id, 4);
  writeLE(payload + 12, value.uptimeMs, 4);
  for (unsigned offset = 0; offset < Config::SAMPLE_HZ; offset += batchSize) {
    payload[16] = offset / batchSize;
    for (unsigned index = 0; index < batchSize; ++index)
      writeLE(payload + 17 + 2 * index, static_cast<uint16_t>(syntheticCount(offset + index, value.mode)), 2);
    if (!mqtt.publish(rawTopic, payload, sizeof payload, false)) {
      Serial.printf("raw publish failed: window=%lu batch=%u\n",
                    (unsigned long)value.id, static_cast<unsigned>(offset / batchSize));
      break;
    }
  }
  lastPublishedWindow = value.id;
}
void serviceButton() {
  static ButtonDebounce button;
  if (button.update(digitalRead(Config::BUTTON_PIN) == LOW, millis()) && Config::USE_SYNTHETIC) {
    portENTER_CRITICAL(&dataMux);
    const Mode next = static_cast<Mode>((static_cast<uint8_t>(requestedMode.mode) + 1) % 3);
    portEXIT_CRITICAL(&dataMux);
    setMode(next);
  }
}
void updateLeds(const Window& value) {
  const bool ready = samplingOk && value.modelReady;
  digitalWrite(Config::GREEN_LED, ready && value.prediction == DIAGNOSIS_NORMAL);
  digitalWrite(Config::YELLOW_LED, ready && value.prediction == DIAGNOSIS_IMBALANCE);
  digitalWrite(Config::RED_LED, ready && value.prediction == DIAGNOSIS_LOOSE);
}
void setup() {
  Serial.begin(115200);
  pinMode(Config::BUTTON_PIN, INPUT_PULLUP);
  for (const int led : {Config::GREEN_LED, Config::YELLOW_LED, Config::RED_LED}) {
    pinMode(led, OUTPUT);
    digitalWrite(led, LOW);
  }
  imuInitialized = initializeImu();
  sensorOk = imuInitialized;
  snprintf(bootId, sizeof bootId, "%08lx", (unsigned long)esp_random());
  snprintf(rawTopic, sizeof rawTopic, "ce339/%s/e2/%s/raw", Config::GROUP_ID, Config::DEVICE_ID);
  snprintf(telemetryTopic, sizeof telemetryTopic, "ce339/%s/e2/%s/telemetry", Config::GROUP_ID, Config::DEVICE_ID);
  snprintf(statusTopic, sizeof statusTopic, "ce339/%s/e2/%s/status", Config::GROUP_ID, Config::DEVICE_ID);
  snprintf(commandTopic, sizeof commandTopic, "ce339/%s/e2/%s/cmd", Config::GROUP_ID, Config::DEVICE_ID);
  snprintf(ackTopic, sizeof ackTopic, "ce339/%s/e2/%s/ack", Config::GROUP_ID, Config::DEVICE_ID);
  snprintf(clientId, sizeof clientId, "ce339-%s-%s-%06lx", Config::GROUP_ID, Config::DEVICE_ID,
           (unsigned long)(ESP.getEfuseMac() & 0xFFFFFF));
  WiFi.setAutoReconnect(true);
  WiFi.begin(Config::WIFI_SSID, Config::WIFI_PASSWORD);
  mqtt.setServer(Config::MQTT_HOST, Config::MQTT_PORT);
  mqtt.setCallback(receiveCommand);
  mqtt.setKeepAlive(20);
  mqtt.setSocketTimeout(2);
  mqtt.setBufferSize(1024);
  if (Config::USE_SYNTHETIC) { samplingOk = true; return; }
  // Do not accrue sampling notifications during synchronous network initialization.
  const BaseType_t taskCreated = xTaskCreatePinnedToCore(acquireSamples, "sampling", 4096, nullptr, 2, &samplingTask, 1);
  esp_timer_create_args_t timerArgs{};
  timerArgs.callback = samplingTick;
  timerArgs.name = "e2-sampling";
  samplingOk = taskCreated == pdPASS && esp_timer_create(&timerArgs, &sampleTimer) == ESP_OK &&
               esp_timer_start_periodic(sampleTimer, 1000000 / Config::SAMPLE_HZ) == ESP_OK;
  if (!samplingOk) Serial.println("Sampling initialization failed");
}
void loop() {
  serviceButton();
  if (Config::USE_SYNTHETIC) serviceSynthetic();
  else if (Config::ENABLE_FFT) servicePhysicalSpectrum();
  const Window value = windowSnapshot();
  updateLeds(value);
  const uint32_t now = millis();
  if (WiFi.status() != WL_CONNECTED) {
    if (now - lastRetry >= 5000) { lastRetry = now; WiFi.reconnect(); }
    delay(1);
    return;
  }
  static bool timeClientStarted = false;
  if (!timeClientStarted) {
    configTime(0, 0, "time.google.com", "time.cloudflare.com", "pool.ntp.org");
    timeClientStarted = true;
  }
  if (!mqtt.connected() && now - lastRetry >= 2000) { lastRetry = now; connectMqtt(); }
  mqtt.loop();
  portENTER_CRITICAL(&dataMux);
  const bool currentSensorOk = sensorOk;
  portEXIT_CRITICAL(&dataMux);
  static bool previousSensorOk = false, previousClockReady = false;
  const bool currentClockReady = clockReady();
  if (currentSensorOk != previousSensorOk || currentClockReady != previousClockReady ||
      now - lastStatus >= Config::STATUS_HEARTBEAT_MS) statusPending = true;
  previousSensorOk = currentSensorOk;
  previousClockReady = currentClockReady;
  if (mqtt.connected()) {
    if (ackPending) ackPending = !mqtt.publish(ackTopic, pendingAck, false);
    if (statusPending) reportStatus();
    if (value.id && value.id != lastPublishedWindow && value.modeGeneration == requestedMode.generation) {
      if (Config::PUBLISH_MODE == Config::Raw) publishRaw(value);
      else publishWindow(value);
    }
  }
  delay(1);
}
