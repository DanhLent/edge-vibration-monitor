/* Generated from the official TH5 temporal training partition. */
#include "fft_model.h"
#include <math.h>

bool fft_model_is_ready(void) { return true; }

int8_t fft_model_predict(float rms, float peak, float p1x, float p2x) {
  if (!isfinite(rms) || !isfinite(peak) || !isfinite(p1x) || !isfinite(p2x)) return -1;
  if ((double)p2x <= 0.0015391999622806907) {
    if ((double)rms <= 0.14323000609874725) {
      if ((double)p1x <= 0.0098982998169958591) {
        return 0;
      } else {
        return 0;
      }
    } else {
      if ((double)rms <= 0.15693999826908112) {
        return 1;
      } else {
        return 1;
      }
    }
  } else {
    if ((double)p1x <= 0.0053206500597298145) {
      return 0;
    } else {
      if ((double)p2x <= 0.0015759000089019537) {
        return 2;
      } else {
        return 2;
      }
    }
  }
}
