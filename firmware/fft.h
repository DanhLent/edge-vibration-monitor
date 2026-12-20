#pragma once
#include <stdint.h>

constexpr unsigned FFT_SAMPLES = 1000;

struct BandPowers {
  float p1x = 0, p2x = 0;
};

// Single workspace, used by the window processing loop.
BandPowers vibrationBands(const int16_t samples[FFT_SAMPLES]);
uint32_t fftWorkspaceBytes();
