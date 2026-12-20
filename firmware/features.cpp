#include "features.h"
#include <algorithm>
#include <cmath>

void FeatureAccumulator::reset() {
  mean_ = squaredDeviation_ = 0;
  minimum_ = maximum_ = 0;
  count_ = 0;
}

void FeatureAccumulator::add(float sample) {
  if (!count_) minimum_ = maximum_ = sample;
  minimum_ = std::min(minimum_, sample);
  maximum_ = std::max(maximum_, sample);
  const double delta = sample - mean_;
  mean_ += delta / ++count_;
  squaredDeviation_ += delta * (sample - mean_);
}

SignalFeatures FeatureAccumulator::result() const {
  if (!count_) return {};
  const float rms = std::sqrt(squaredDeviation_ / count_);
  const float peak = std::max(maximum_ - mean_, mean_ - minimum_);
  return {rms, peak, rms > 0 ? peak / rms : 0};
}
