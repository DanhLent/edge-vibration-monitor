#include "fft.h"
#include <esp_timer.h>

namespace {
constexpr unsigned Seconds = 12;
uint32_t acquired = 0, missed = 0;
TaskHandle_t sampler;
esp_timer_handle_t ticker;
portMUX_TYPE lock = portMUX_INITIALIZER_UNLOCKED;
int16_t frame[FFT_SAMPLES];
volatile float observedPower = 0;

void ticks(void*) { xTaskNotifyGive(sampler); }

void acquire(void*) {
  for (;;) {
    const uint32_t notifications = ulTaskNotifyTake(pdTRUE, portMAX_DELAY);
    portENTER_CRITICAL(&lock);
    ++acquired;
    missed += notifications - 1;
    portEXIT_CRITICAL(&lock);
  }
}

void phase(bool withFft) {
  portENTER_CRITICAL(&lock);
  const uint32_t initialAcquired = acquired, initialMissed = missed;
  portEXIT_CRITICAL(&lock);
  const uint64_t start = esp_timer_get_time();
  uint32_t totalUs = 0, maximumUs = 0;
  for (unsigned index = 1; index <= Seconds; ++index) {
    while (esp_timer_get_time() < start + index * 1000000ULL) delay(1);
    if (withFft) {
      const uint64_t before = esp_timer_get_time();
      observedPower = vibrationBands(frame).p1x;
      const uint32_t elapsed = esp_timer_get_time() - before;
      totalUs += elapsed;
      if (elapsed > maximumUs) maximumUs = elapsed;
    }
  }
  portENTER_CRITICAL(&lock);
  const uint32_t acquiredDelta = acquired - initialAcquired, missedDelta = missed - initialMissed;
  portEXIT_CRITICAL(&lock);
  Serial.printf("E2_BENCH,%u,%lu,%lu,%lu,%lu,%lu,%lu\n", withFft, (unsigned long)acquiredDelta,
                (unsigned long)missedDelta, (unsigned long)totalUs, (unsigned long)maximumUs,
                (unsigned long)fftWorkspaceBytes(), (unsigned long)sizeof frame);
}
}

void setup() {
  Serial.begin(115200);
  for (unsigned i = 0; i < FFT_SAMPLES; ++i)
    frame[i] = lroundf(8192 * (.172f * sinf(2*PI*i/40) + .072f * sinf(2*PI*i/20)));
  observedPower = vibrationBands(frame).p1x;
  const esp_timer_create_args_t params = {.callback=ticks,.name="fft-bench"};
  if (xTaskCreatePinnedToCore(acquire, "bench", 2048, nullptr, 2, &sampler, xPortGetCoreID()) != pdPASS ||
      esp_timer_create(&params, &ticker) != ESP_OK || esp_timer_start_periodic(ticker, 1000) != ESP_OK) {
    Serial.println("E2_BENCH_ERROR");
    return;
  }
  delay(250);
  phase(false);
  phase(true);
  esp_timer_stop(ticker);
  Serial.println("E2_BENCH_DONE");
}
void loop() { delay(1000); }
