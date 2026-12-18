#include "../app/src/renut_engine/gpu/backend/fnv_overlay_present.h"
#include <cassert>

int main() {
  using renut::gpu::AllowOverlayPresent;
  using renut::gpu::GuestPresentRecent;
  assert(AllowOverlayPresent(1000, 0, false, false, false, false));
  assert(!AllowOverlayPresent(1000, 0, false, true, false, false));
  assert(!AllowOverlayPresent(1000, 0, true, false, false, false));
  // 300 guest frames and 600 UI ticks, without the host CreateDevice hook.
  for (int tick = 0; tick < 600; ++tick) {
    const auto last = 1000 + (tick / 2) * 1000 / 30;
    const auto now = 1000 + tick * 1000 / 60;
    assert(!AllowOverlayPresent(now, last, false, true, false, false));
    assert(!AllowOverlayPresent(now, last, false, true, true, true));
  }
  // Long load, a real SDK dialog, and a swap racing with the UI tick.
  assert(!AllowOverlayPresent(1500, 1000, false, true, false, false));
  assert(!AllowOverlayPresent(1500, 1000, false, false, false, false));
  assert(AllowOverlayPresent(1100, 1000, false, true, true, false));
  assert(AllowOverlayPresent(1100, 1000, false, true, false, true));
  assert(!GuestPresentRecent(1500, 1000));
  assert(!AllowOverlayPresent(1501, 1500, false, true, true, false));
}
