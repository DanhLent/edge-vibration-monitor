#pragma once
#include <stdint.h>

struct SignalFeatures {
  float rms;
  float peak;
  float crestFactor;
};

class FeatureAccumulator {
 public:
  void reset();
  void add(float sample);
  SignalFeatures result() const;
  uint32_t count() const { return count_; }

 private:
  double mean_ = 0, squaredDeviation_ = 0;
  float minimum_ = 0, maximum_ = 0;
  uint32_t count_ = 0;
};
