#include "sampling.h"
#include <cassert>
#include <cmath>

int main() {
  SamplingWindow windows;
  Window completed;
  const ModeState normal{Mode::Normal}, loose{Mode::Loose};
  for (uint64_t t = 0; t < 1000000; t += 1000)
    assert(!windows.add(t, normal, 1, true, 0, completed));
  assert(windows.add(1000000, normal, 9, false, 3, completed));
  assert(completed.sampleCount == 1000 && completed.durationUs == 1000000);
  assert(completed.actualHz == 1000 && completed.features.rms == 0 && completed.sensorOk);
  assert(completed.uptimeMs == 1000 && completed.missedSamples == 3);
  assert(completed.modelReady == model_is_ready());
  assert(completed.prediction == model_predict(0, 0));
  const Window snapshot = completed;
  for (uint64_t t = 1001000; t <= 2000000; t += 1000)
    windows.add(t, normal, 9, true, 3, completed);
  assert(completed.sampleCount == 1000 && completed.features.rms == 0 && !completed.sensorOk);
  assert(snapshot.features.rms == 0 && snapshot.uptimeMs == 1000);

  windows.reset();
  for (uint64_t t = 3000000; t < 3500000; t += 1000)
    assert(!windows.add(t, normal, 1, true, 3, completed));
  for (uint64_t t = 3500000; t < 4500000; t += 1000)
    assert(!windows.add(t, loose, 2, true, 3, completed));
  assert(windows.add(4500000, loose, 2, true, 3, completed));
  assert(completed.sampleCount == 1000 && completed.features.rms == 0 && completed.mode == Mode::Loose);

  windows.reset();
  for (uint64_t t = 5000000; t < 6000000; t += 1000)
    assert(!windows.add(t, normal, 1, true, 3, completed));
  assert(windows.add(7000000, normal, 1, true, 1003, completed));
  assert(completed.sampleCount == 1000 && completed.durationUs == 2000000 && completed.actualHz == 500);
  assert(!windows.add(7001000, normal, NAN, false, 1003, completed));

  windows.reset();
  ModeState mode;
  for (uint64_t t = 8000000; t < 8500000; t += 1000)
    assert(!windows.add(t, mode, 1, true, 1003, completed));
  const ModeState inFlight = mode;
  mode.set(Mode::Normal);
  assert(mode.generation == 0 && inFlight.matches(mode));
  mode.set(Mode::Imbalance);
  mode.set(Mode::Normal);
  assert(mode.generation == 2 && !inFlight.matches(mode));
  for (uint64_t t = 8500000; t < 9000000; t += 1000)
    assert(!windows.add(t, mode, 2, true, 1003, completed));
  mode.set(Mode::Normal);
  assert(mode.generation == 2);
  for (uint64_t t = 9000000; t < 9500000; t += 1000)
    assert(!windows.add(t, mode, 2, true, 1003, completed));
  assert(windows.add(9500000, mode, 9, false, 1003, completed));
  assert(completed.sampleCount == 1000 && completed.features.rms == 0 && completed.sensorOk);
  assert(completed.mode == Mode::Normal && completed.modeGeneration == 2);

  Window latest = completed;
  latest.ts = 1795300000;
  const Window oldSnapshot = latest;
  mode.set(Mode::Loose);
  mode.set(Mode::Normal);
  assert(!storeWindowIfCurrent(completed, mode, latest));
  assert(latest.id == oldSnapshot.id && latest.ts == oldSnapshot.ts);
  assert(latest.modeGeneration == oldSnapshot.modeGeneration && latest.features.rms == oldSnapshot.features.rms);
  assert(!windows.add(9501000, mode, 3, true, 1003, completed));
  for (uint64_t t = 9502000; t < 10501000; t += 1000)
    assert(!windows.add(t, mode, 3, true, 1003, completed));
  assert(windows.add(10501000, mode, 3, true, 1003, completed));
  assert(completed.features.rms == 0 && completed.sensorOk && completed.modeGeneration == 4);
  mode.set(Mode::Normal);
  assert(mode.generation == 4 && storeWindowIfCurrent(completed, mode, latest));
  assert(latest.id == completed.id && latest.features.rms == 0);

  mode.generation = UINT32_MAX;
  const ModeState beforeWrap = mode;
  mode.set(Mode::Loose);
  assert(mode.generation == 0 && !beforeWrap.matches(mode));
}
