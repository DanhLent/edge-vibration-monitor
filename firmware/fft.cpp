#include "fft.h"
#include <cmath>

namespace {
struct Complex { float real, imag; };
Complex bins[FFT_SAMPLES];
Complex roots[FFT_SAMPLES];

void transform(const int16_t* samples, Complex* output, unsigned size, unsigned stride, float mean) {
  if (size == 1) {
    output[0] = {samples[0] / 8192.0f - mean, 0};
    return;
  }
  const unsigned radix = size % 2 ? 5 : 2;
  const unsigned width = size / radix;
  for (unsigned arm = 0; arm < radix; ++arm)
    transform(samples + arm * stride, output + arm * width, width, stride * radix, mean);

  // Each output column depends only on its matching column in the radix arms.
  for (unsigned k = 0; k < width; ++k) {
    Complex input[5];
    for (unsigned arm = 0; arm < radix; ++arm) input[arm] = output[arm * width + k];
    for (unsigned branch = 0; branch < radix; ++branch) {
      const unsigned index = k + branch * width;
      Complex sum = input[0];
      unsigned root = 0;
      const unsigned step = index * stride;
      for (unsigned arm = 1; arm < radix; ++arm) {
        root += step;
        if (root >= FFT_SAMPLES) root -= FFT_SAMPLES;
        const auto w = roots[root];
        sum.real += input[arm].real * w.real - input[arm].imag * w.imag;
        sum.imag += input[arm].real * w.imag + input[arm].imag * w.real;
      }
      output[index] = sum;
    }
  }
}

float band(unsigned low, unsigned high) {
  float energy = 0;
  for (unsigned i = low; i <= high; ++i)
    energy += bins[i].real * bins[i].real + bins[i].imag * bins[i].imag;
  return energy * (2.0f / (FFT_SAMPLES * FFT_SAMPLES));
}
}

BandPowers vibrationBands(const int16_t samples[FFT_SAMPLES]) {
  static const bool initialized = [] {
    for (unsigned i = 0; i < FFT_SAMPLES; ++i) {
      const float phase = -6.2831853071795864769f * i / FFT_SAMPLES;
      roots[i] = {std::cos(phase), std::sin(phase)};
    }
    return true;
  }();
  (void)initialized;
  int32_t sum = 0;
  for (unsigned i = 0; i < FFT_SAMPLES; ++i) sum += samples[i];
  transform(samples, bins, FFT_SAMPLES, 1, float(sum) / (8192 * FFT_SAMPLES));
  return {band(20, 30), band(45, 55)};
}

uint32_t fftWorkspaceBytes() { return sizeof bins + sizeof roots; }
