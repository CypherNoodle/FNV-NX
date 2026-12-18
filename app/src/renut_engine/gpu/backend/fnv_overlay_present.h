#pragma once

#include <cstdint>

namespace renut::gpu {

// Fallout creates the device in guest code. Swaps are authoritative even
// when the host CreateDevice hook never registered a device.
constexpr bool GuestPresentRecent(int64_t now_ms, int64_t last_ms) {
  return last_ms != 0 && now_ms - last_ms < 100;
}

constexpr bool AllowOverlayPresent(int64_t now_ms, int64_t last_ms, bool device_ready,
                                   bool has_front, bool has_dialog, bool replay_stalls) {
  if (GuestPresentRecent(now_ms, last_ms))
    return false;
  if (has_dialog || (has_front && replay_stalls))
    return true;
  // Before the first frame, the window may need a startup clear.
  return !device_ready && !has_front && last_ms == 0;
}

}  // namespace renut::gpu
