/* Generated from the official TH5 temporal training partition. */
#include "model.h"
#include <math.h>

bool model_is_ready(void) { return true; }

int8_t model_predict(float rms, float peak) {
  if (!isfinite(rms) || !isfinite(peak)) return -1;
  if ((double)rms <= 0.10661499947309494) {
    if ((double)rms <= 0.10379499942064285) {
      if ((double)rms <= 0.09275900200009346) {
        return 0;
      } else {
        return 0;
      }
    } else {
      if ((double)peak <= 0.29612499475479126) {
        return 0;
      } else {
        return 0;
      }
    }
  } else {
    if ((double)rms <= 0.14641000330448151) {
      if ((double)peak <= 0.31246499717235565) {
        return 0;
      } else {
        return 2;
      }
    } else {
      if ((double)rms <= 0.15693999826908112) {
        return 1;
      } else {
        return 1;
      }
    }
  }
}
