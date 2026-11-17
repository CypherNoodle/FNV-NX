// fnv-nx: keys and small stubs that the shared infrastructure needs but that belong to no game-specific file.
// The base kept them in katamari_keys.cpp because the files that defined them were written for N&B's addresses. For
// FNV there are no hooks yet, so all of them stay off / no-op until a game-specific file is written for this game.
// The names are kept: banjo_enhancements.cpp, the renderer and the capture code read them by name.

#include <rex/cvar.h>

#include <atomic>
#include <chrono>
#include <cstdint>
#include <cstdlib>
#include <string>
#include <thread>

#include "profiler/profiler.h"
#include "renut_engine/display_sync.h"

// Native XAudio reverb / sample-rate converter (written for another game's addresses).
REXCVAR_DEFINE_BOOL(banjo_native_reverb, false, "fnv/Not built", "Native XAudio reverb (not in this port)")
    .lifecycle(rex::cvar::Lifecycle::kInitOnly);
REXCVAR_DEFINE_BOOL(banjo_native_reverb_verify, false, "fnv/Not built", "Verify mode of the above (not in this port)")
    .lifecycle(rex::cvar::Lifecycle::kInitOnly);
REXCVAR_DEFINE_BOOL(banjo_native_xaudio_src, false, "fnv/Not built", "Native XAudio SRC (not in this port)")
    .lifecycle(rex::cvar::Lifecycle::kInitOnly);
REXCVAR_DEFINE_BOOL(banjo_native_xaudio_src_verify, false, "fnv/Not built", "Verify mode of the above (not in this port)")
    .lifecycle(rex::cvar::Lifecycle::kInitOnly);

// MSAA and the frame cap. Both are off by default: MSAA changes the picture (the user decides) and the frame cap
// follows the game's own uncapped presentation until it is measured.
REXCVAR_DEFINE_BOOL(disable_msaa, false, "fnv/Graphics", "Draw the game's MSAA targets with one sample (not exact)");
REXCVAR_DEFINE_STRING(frame_cap, "Off", "fnv/Performance",
                      "Frame rate cap: Off (the game's own, uncapped as on the Xbox 360) or a number of frames a second")
    .lifecycle(rex::cvar::Lifecycle::kInitOnly);

// The frame limiter is shared infrastructure: it needs no game-specific address. Off when frame_cap = Off.
void renutFrameLimit() {
  using clock = std::chrono::steady_clock;
  static const int fps = [] {
    const std::string &v = REXCVAR_GET(frame_cap);
    return v.empty() || v == "Off" ? 0 : std::atoi(v.c_str());
  }();
  if (fps <= 0)
    return;
  banjo::display_sync::Start();
  static clock::time_point next = clock::now();
  static uint64_t previous_release = 0;
  const clock::time_point wait_start = clock::now();
  clock::time_point now = wait_start;
  const auto frame = std::chrono::duration_cast<clock::duration>(std::chrono::duration<double>(1.0 / fps));
  constexpr auto kTail = std::chrono::microseconds(400);
  const auto wait_until = [&](clock::time_point target) {
    for (;;) {
      now = clock::now();
      if (now >= target)
        break;
      if (target - now > kTail)
        std::this_thread::sleep_for(target - now - kTail);
      else
        std::this_thread::yield();
    }
  };
  bool anchored = false;
  const uint64_t release = banjo::display_sync::NextRelease(
      uint64_t(std::chrono::duration_cast<std::chrono::nanoseconds>(now.time_since_epoch()).count()), previous_release,
      uint64_t(std::chrono::duration_cast<std::chrono::nanoseconds>(frame).count()), &anchored);
  if (release) {
    previous_release = release;
    next = clock::time_point(std::chrono::duration_cast<clock::duration>(std::chrono::nanoseconds(release)));
    wait_until(next);
    banjo::display_sync::NoteRelease(release, anchored);
  } else {
    previous_release = 0;
    next += frame;
    if (next <= now)
      next = now;
    else
      wait_until(next);
  }
  banjo::profiler::RecordLimiterWait(std::chrono::duration<double, std::milli>(clock::now() - wait_start).count());
}

// Stubs for the display-sync helpers that the base kept in frameHooks.cpp / display_sync.cpp, neither of which this
// port builds (they need reNut's plume headers and N&B's hooks). frame_cap is Off by default, so renutFrameLimit()
// returns before reaching them; the stubs only have to link.
namespace banjo::display_sync {
void Start() {}
uint64_t NextRelease(uint64_t, uint64_t, uint64_t, bool *anchored) {
  if (anchored)
    *anchored = false;
  return 0;
}
void NoteRelease(uint64_t, bool) {}
}  // namespace banjo::display_sync

// The PM4 renderer's D3D-level fast paths belong to another game's hooks; off until FNV's are written.
REXCVAR_DEFINE_BOOL(banjo_d3d_api_clear, false, "fnv/Not built", "PM4 renderer: Clear markers (not in this port)")
    .lifecycle(rex::cvar::Lifecycle::kInitOnly);
REXCVAR_DEFINE_BOOL(banjo_d3d_api_resolve, false, "fnv/Not built", "PM4 renderer: Resolve markers (not in this port)")
    .lifecycle(rex::cvar::Lifecycle::kInitOnly);
REXCVAR_DEFINE_BOOL(banjo_d3d_native_draw_indexed, false, "fnv/Not built", "PM4 renderer: native DrawIndexed (not in this port)")
    .lifecycle(rex::cvar::Lifecycle::kInitOnly);
REXCVAR_DEFINE_BOOL(banjo_d3d_native_draw_vertices, false, "fnv/Not built", "PM4 renderer: native DrawVertices (not in this port)")
    .lifecycle(rex::cvar::Lifecycle::kInitOnly);

// Game frames presented, counted by the renderer's Present hook.
std::atomic<uint64_t> g_banjo_game_frames{0};

// The in-game settings menu is not built: leave the test/user toml as it is.
void RenutSaveConfig() {}
