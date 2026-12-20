#include "fft.h"
#include <cassert>
#include <cmath>

int main() {
  int16_t samples[FFT_SAMPLES];
  for (unsigned i = 0; i < FFT_SAMPLES; ++i) {
    const double phase = 6.283185307179586 * i / FFT_SAMPLES;
    samples[i] = std::lround(8192 * (0.9 + .2 * std::sin(20 * phase) +
                      .13 * std::sin(55 * phase) + .3 * std::sin(31 * phase)));
  }
  const auto measured = vibrationBands(samples);
  assert(std::abs(measured.p1x - .020) < 1e-6);
  assert(std::abs(measured.p2x - .00845) < 1e-6);
}
