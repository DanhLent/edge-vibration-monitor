#include "button.h"
#include <cassert>

int main() {
  ButtonDebounce button;
  assert(!button.update(false, 0));
  assert(!button.update(true, 10));
  assert(!button.update(false, 15));
  assert(!button.update(true, 20));
  assert(!button.update(true, 49));
  assert(button.update(true, 50));
  assert(!button.update(true, 100));
  assert(!button.update(false, 110));
  assert(!button.update(true, 120));
  assert(!button.update(false, 130));
  assert(!button.update(false, 159));
  assert(!button.update(false, 160));
  assert(!button.update(true, 170));
  assert(!button.update(true, 199));
  assert(button.update(true, 200));
  assert(!button.update(true, 10000));

  ButtonDebounce shortPress;
  assert(!shortPress.update(true, 10));
  assert(!shortPress.update(false, 39));
  assert(!shortPress.update(false, 100));

  ButtonDebounce rollover;
  assert(!rollover.update(true, UINT32_MAX - 10));
  assert(!rollover.update(true, 18));
  assert(rollover.update(true, 19));
  assert(!rollover.update(true, 20));
}
