#pragma once
#include "features.h"
#include "model.h"
#include "fft.h"

enum class Mode : uint8_t { Normal, Imbalance, Loose };

struct ModeState {
  Mode mode = Mode::Normal;
  uint32_t generation = 0;

  void set(Mode next) {
    if (next != mode) { mode = next; ++generation; }
  }
  bool matches(const ModeState& other) const {
    return mode == other.mode && generation == other.generation;
  }
};

struct Window {
  SignalFeatures features{};
  Mode mode = Mode::Normal;
  uint32_t id = 0, sampleCount = 0, missedSamples = 0, uptimeMs = 0, ts = 0;
  uint32_t modeGeneration = 0;
  uint64_t durationUs = 0;
  float actualHz = 0;
  bool sensorOk = false, modelReady = false;
  BandPowers bands{};
  uint32_t fftUs = 0;
  bool spectrumValid = false, fftModel = false;
  int8_t prediction = DIAGNOSIS_UNAVAILABLE;
};

bool storeWindowIfCurrent(const Window& completed, const ModeState& current, Window& latest);

class SamplingWindow {
 public:
  void reset();
  uint32_t count() const { return values_.count(); }
  bool add(uint64_t nowUs, const ModeState& mode, float sample, bool sensorOk,
           uint32_t missedSamples, Window& completed);

 private:
  FeatureAccumulator values_;
  ModeState mode_;
  uint64_t started_ = 0;
  uint32_t nextId_ = 0;
  bool sensorOk_ = true;
};
