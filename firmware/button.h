#pragma once
#include <stdint.h>

class ButtonDebounce {
 public:
  bool update(bool pressed, uint32_t nowMs) {
    if (pressed != previous_) { previous_ = pressed; changedAt_ = nowMs; }
    if (pressed == stable_ || nowMs - changedAt_ < 30) return false;
    stable_ = pressed;
    return stable_;
  }

 private:
  bool previous_ = false, stable_ = false;
  uint32_t changedAt_ = 0;
};
