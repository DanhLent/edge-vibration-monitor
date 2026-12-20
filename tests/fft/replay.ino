#include "fft.h"
#include "frames.h"
#include <esp_timer.h>

void setup() {
  Serial.begin(115200);
  unsigned window = 0;
  for (const auto& frame : frames) {
    const uint64_t start = esp_timer_get_time();
    const auto spectrum = vibrationBands(frame);
    const auto elapsed = esp_timer_get_time() - start;
    Serial.printf("E2_REPLAY,%u,%.9g,%.9g,%lu\n", window++,
                  spectrum.p1x, spectrum.p2x, (unsigned long)elapsed);
  }
}
void loop() { delay(1000); }
