#pragma once
#include "model.h"

#ifdef __cplusplus
extern "C" {
#endif
bool fft_model_is_ready(void);
int8_t fft_model_predict(float rms, float peak, float p1x, float p2x);
#ifdef __cplusplus
}
#endif
