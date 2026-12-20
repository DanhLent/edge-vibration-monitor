#include "fft_model.h"

bool fft_model_is_ready(void) { return false; }

int8_t fft_model_predict(float rms, float peak, float p1x, float p2x) {
  (void)rms;
  (void)peak;
  (void)p1x;
  (void)p2x;
  return DIAGNOSIS_UNAVAILABLE;
}
