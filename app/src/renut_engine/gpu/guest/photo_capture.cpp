/**
 * @file    gpu/guest/photo_capture.cpp
 * @brief   N&B's frame capture for photos, native.
 *
 * sub_82519F78 (BOOL (D3DTexture *photo)) copies the frame into a CPU
 * texture: photo mode's shot (sub_822692F0, state 3) and the pause menu's
 * backdrop (sub_82544444, sub_824F5948), all into stru_82DF06C4, the
 * screen-sized D3DFMT_LIN_X8R8G8B8 texture sub_822E8DA8 sets up. The game
 * then shows it and saves it to the album from guest memory (sub_8251A118).
 * The original waits for the GPU to be idle, resolves render target 0 (the
 * size of the device's automatic back buffer, +0x39F0) into an X8R8G8B8
 * header over scratch memory (sub_821B7FC0: dword_82DF070C), locks both and
 * untiles the resolve into the photo with XGRAPHICS::UntileSurface. The
 * renderer's resolves stay on the host GPU, so that untile copied memory
 * nothing wrote: a black photo.
 *
 * Here the render thread reads render target 0 back (ReadRenderTargetLocked,
 * after the work queued before the call) and the words go into the photo's
 * rows, which is what the untile leaves there. Left out: the scratch header
 * and its resolve's device work (fences on a header that lives for the call),
 * and the cache flushes of both ranges (sub_82646650).
 */
#include <algorithm>
#include <chrono>
#include <cstring>
#include <memory>
#include <vector>

#include <rex/cvar.h>
#include <rex/hook.h>

#include "renut_engine/gpu/banjo_renut_select.h"
#include <rex/types.h>

#include "renut_engine/gpu/backend/queued.h"
#include "renut_engine/gpu/backend/render_thread.h"
#include "renut_engine/gpu/backend/video.h"
#include "renut_engine/gpu/d3d/d3d.h"
#include "renut_engine/gpu/d3d/d3d_native.h"
#include "renut_engine/gpu/guest/callbacks.h"
#include "renut_engine/gpu/guest/command_buffers.h"
#include "renut_engine/gpu/guest/guest_memory.h"
#include "renut_engine/gpu/log.h"
#include "renut_engine/gpu/render/draw.h"
#include "renut_engine/gpu/render/texture_layout.h"
#include "renut_engine/gpu/render/textures.h"

using namespace renut::gpu;

namespace {

// dword_82E261E0: N&B's D3DDevice.
constexpr u32 kDevicePointer = 0x82E261E0;

u32 LoadU32(u32 va) {
  const auto *p = GuestPtr<const be_u32>(va);
  return p ? u32(*p) : 0;
}

// BOOL sub_82519F78(D3DTexture *photo) [0x82519F78]
u32 PhotoCapture_hook(u32 photo) {
  const u32 device = LoadU32(kDevicePointer);
  const u32 back_buffer = device ? LoadU32(device + native::off::AutoBackBuffer) : 0;
  if (!back_buffer)
    return 0;
  const auto *surface = GuestPtr<const d3d::Surface>(back_buffer);
  const auto *header = GuestPtr<const d3d::BaseTexture>(photo);
  const auto *device_bytes = GuestPtr<const u8>(device);
  auto &s = State();
  if (!surface || !header || !device_bytes || !s.host_ready ||
      s.shutting_down.load(std::memory_order_acquire) || IsRecordingCommandBuffer(device)) {
    return 0;
  }
  // GetTextureDesc of the back buffer: the resolve's size.
  const u32 size = surface->word[3];
  u32 width = d3d::SurfaceWidth(size);
  u32 height = d3d::SurfaceHeight(size);

  // The photo's base level: linear rows of pitch_texels words.
  const TextureFetch fetch = TextureFetch::FromHeader(header->Format);
  if (FormatBitsPerPixel(fetch.Format()) != 32)
    return 0;
  u32 photo_width = 0, photo_height = 0, photo_depth = 0;
  fetch.Size(photo_width, photo_height, photo_depth);
  const TextureLevelLayout layout = GetTextureLevelLayout(fetch, 0);
  auto *dest = GuestPhysicalPtr<u8>((layout.page << 12) + layout.offset);
  if (!dest)
    return 0;

  // After the draws queued before the call, as the resolve would be.
  FlushDeferredVertices(device);
  RunReadyCallbacks();
  struct Readback {
    std::vector<u8> state;
    u32 width = 0, height = 0;
    std::vector<u32> words;
    bool done = false;
  };
  auto readback = std::make_shared<Readback>();
  readback->state.assign(device_bytes, device_bytes + d3d::kDeviceSnapshotSize);
  readback->width = width;
  readback->height = height;
  render_thread::Queue([readback] {
    readback->done = ReadRenderTargetLocked(readback->state.data(), 0, readback->width,
                                            readback->height, readback->words);
  });
  render_thread::Drain();
  if (!readback->done) {
    RGPU_WARN("Photo capture: render target 0 of {:08X} was not read back", device);
    return 0;
  }

  width = std::min(readback->width, photo_width);
  height = std::min(readback->height, photo_height);
  const u32 pitch = layout.pitch_texels * 4;
  for (u32 y = 0; y < height; ++y) {
    std::memcpy(dest + size_t(y) * pitch, readback->words.data() + size_t(y) * readback->width,
                size_t(width) * 4);
  }
  // No D3D::UnlockResource, as in the original: the photo's content check
  // sees the new words. (An unlock would make it lock-driven, and the album's
  // XGCopySurface into it, sub_822EA0B8, writes without one.)
  return 1;
}

} // namespace

// katamari-nx (2026-10-30): N&B's photo function; another function in Beautiful Katamari. Compiled, not registered.
BANJO_RENUT_UNHOOKED_HOOK(sub_82519F78, PhotoCapture_hook);  // sub_82519F78

#if defined(FNV_RENUT_RENDERER)
REXCVAR_DEFINE_BOOL(fnv_save_thumbnail_readback, true, "FNV/Graphics",
                    "Read the resolved screenshot into guest memory when TU5 saves");
REXCVAR_DEFINE_BOOL(fnv_save_thumbnail_trace, false, "FNV/Debug",
                    "Log the source and staging locks of the TU5 save screenshot");

namespace {

// YottaImoto's F3NX fix reads the resolve back before the guest copies its pixels.
// The two TU5 call sites let us identify the screenshot source directly.
const char *ReadSaveThumbnail(u32 texture, u32 locked_address, u32 locked_pitch) {
  const auto *header = GuestPtr<const d3d::BaseTexture>(texture);
  const u32 device = native::GlobalDevice();
  if (!header || !locked_address || !locked_pitch)
    return "missing lock address or texture header";
  if (device && IsRecordingCommandBuffer(device))
    return "device is recording a command buffer";
  auto &state = State();
  if (!state.host_ready || state.shutting_down.load(std::memory_order_acquire))
    return "renderer not ready";

  const TextureFetch fetch = TextureFetch::FromHeader(header->Format);
  u32 block_width = 0, block_height = 0;
  FormatBlockSize(fetch.Format(), block_width, block_height);
  if (fetch.Dimension() != TextureDimension::Tex2D || fetch.Stacked() ||
      FormatBitsPerPixel(fetch.Format()) != 32 || block_width != 1 || block_height != 1)
    return "unsupported guest texture layout";
  u32 width = 0, height = 0, depth = 0;
  fetch.Size(width, height, depth);
  const TextureLevelLayout layout = GetTextureLevelLayout(fetch, 0);
  const u64 physical = (u64(layout.page) << 12) + layout.offset;
  const u32 locked_physical = d3d::CpuToGpuAddress(locked_address);
  if (!width || !height || width > 2048 || height > 2048 || layout.in_tail ||
      !layout.page || height > layout.height || locked_pitch != layout.pitch_texels * sizeof(u32) ||
      locked_pitch < width * sizeof(u32) || layout.slice_bytes < sizeof(u32) ||
      physical + layout.slice_bytes > 0x20000000ull ||
      locked_physical != physical) {
    RGPU_INFO("[fnv] save thumbnail: lock {:08X} maps to {:08X}, expected {:08X}, "
              "size {}x{}, pitch {} (expected {})",
              locked_address, locked_physical, physical, width, height, locked_pitch,
              layout.pitch_texels * sizeof(u32));
    return "locked extent does not match the guest texture";
  }

  if (device)
    FlushDeferredVertices(device);
  RunReadyCallbacks();
  struct Readback {
    u32 width, height;
    std::vector<u32> words;
    const char *failure = "render work did not run";
  };
  auto readback = std::make_shared<Readback>(Readback{width, height, {}});
  render_thread::Queue([texture, readback] {
    readback->failure = ReadResolvedTextureLocked(texture, readback->width, readback->height, readback->words)
                            ? nullptr : "resolved texture readback failed";
  });
  render_thread::Drain();
  if (readback->failure)
    return readback->failure;

  auto *dest = GuestPtr<u8>(locked_address);
  const u32 endian = fetch.Endian();
  const bool tiled = fetch.Tiled();
  for (u32 y = 0; y < readback->height; ++y) {
    for (u32 x = 0; x < readback->width; ++x) {
      const u32 offset = tiled ? TiledOffset2D(x, y, layout.pitch_texels, 2)
                               : (y * layout.pitch_texels + x) * sizeof(u32);
      if (offset > layout.slice_bytes - sizeof(u32))
        return "pixel exceeds the locked extent";
      u32 word = readback->words[size_t(y) * readback->width + x];
      if (endian != 2) {
        word = __builtin_bswap32(word);
        if (endian == 1)
          word = ((word & 0x00FF00FFu) << 8) | ((word >> 8) & 0x00FF00FFu);
        else if (endian == 3)
          word = (word << 16) | (word >> 16);
      }
      std::memcpy(dest + offset, &word, sizeof(word));
    }
  }
  return nullptr;
}

} // namespace

REX_EXTERN(__imp__sub_827A3398);
REX_HOOK_RAW(sub_827A3398) {
  // The save screenshot copies the rendered source into a staging texture
  // before packing the rows as RGB in Savegame.dat.
  constexpr u32 kSourceLockReturn = 0x82621FCC;
  constexpr u32 kStagingLockReturn = 0x82621FE0;
  const u32 caller = ctx.lr;
  const bool source = caller == kSourceLockReturn;
  const bool trace = REXCVAR_GET(fnv_save_thumbnail_trace) &&
                     (source || caller == kStagingLockReturn);
  const bool readback = source && REXCVAR_GET(fnv_save_thumbnail_readback);
  if (!trace && !readback) {
    __imp__sub_827A3398(ctx, base);
    return;
  }

  const u32 surface = ctx.r3.u32;
  const u32 locked_rect = ctx.r4.u32;
  const u32 texture = surface ? LoadU32(surface + 0x18) : 0;
  const auto lock_start = std::chrono::steady_clock::now();
  __imp__sub_827A3398(ctx, base);
  const auto locked = std::chrono::steady_clock::now();
  const u32 pitch = locked_rect ? LoadU32(locked_rect) : 0;
  const u32 address = locked_rect ? LoadU32(locked_rect + 4) : 0;
  if (readback) {
    const char *failure = ReadSaveThumbnail(texture, address, pitch);
    if (failure || trace) {
      const auto elapsed = std::chrono::duration<double, std::milli>(std::chrono::steady_clock::now() - locked);
      RGPU_INFO("[fnv] save thumbnail: source {:08X} readback {} in {:.3f} ms",
                texture, failure ? failure : "complete", elapsed.count());
    }
  }
  if (!trace)
    return;
  const double lock_ms = std::chrono::duration<double, std::milli>(locked - lock_start).count();
  const char *role = caller == kSourceLockReturn ? "source" : "staging";
  RGPU_INFO("[save timing] {} thumbnail lock took {:.3f} ms", role, lock_ms);
  render_thread::Queue([=] {
    const HostTexture *host = texture ? FindHostTextureLocked(texture) : nullptr;
    RGPU_INFO("[fnv] save thumbnail {}: surface {:08X}, texture {:08X}, pixels {:08X}, pitch {}, "
              "host {}x{}, host format {}, guest format {}, GPU-written {}",
              role, surface, texture, address, pitch, host ? host->width : 0, host ? host->height : 0,
              host ? u32(host->host_format) : 0, host ? u32(host->guest_format) : 0, host && host->gpu_written);
  });
}
#endif
