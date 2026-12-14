# FNV-NX v1.2 — Switch release

This update improves audio during combat, adds camera controls and introduces optional adaptive frame generation. It also reduces repeated work when drawing scenes and reading music, textures and DLC from the SD card. Changes are relative to [v1.1](https://github.com/CypherNoodle/FNV-NX/releases/tag/v1.1).

## Updating from v1.1

> [!IMPORTANT]
> **v1.2 includes new shaders.** Copy all seven files from `switch/fnv-nx/` in the v1.2 ZIP into `sdmc:/switch/fnv-nx/`, keeping the `cache/` subfolder. Updating only `fnv.nro` and `fnv.toml` leaves the old shaders in place. Always replace `deko3d_shaders.bin` and `deko3d_shaders.bin.idx` together.

1. Close the game and back up `sdmc:/switch/fnv-nx/fnv.toml`.
2. Copy these seven files from the same v1.2 package into `sdmc:/switch/fnv-nx/`, replacing the previous versions.

   - `fnv.nro` and `fnv.toml`
   - `deko3d_glsl.bin` and `pipeline_list.bin`
   - `deko3d_shaders.bin` and `deko3d_shaders.bin.idx` (keep this pair together)
   - `cache/startup_reads.bin` (create the `cache` directory if necessary)

3. Keep your game files, matching TU5, DLC and saves. Reapply personal settings to the new TOML. If you use LSFG, keep your own compatible `lsfg/Lossless.dll`. The package excludes this DLL.

For a fresh installation, use the [web installer](https://cyphernoodle.github.io/FNV-NX-installer/) once it lists v1.2. The system keyboard and new-save thumbnail fixes from v1.1 carry forward.

## Switch build

The package includes the PGO and LTO build with profiled BOLT changes to three functions and the UAM-04 shader cache. The bundled TOML groups settings by purpose. It caps the game at 30 FPS and disables logging, profiling and frame generation by default.

## Controls

- Joy-Con and connected controllers share player one when docking or undocking. The game sends neutral input while waiting for a disconnected controller to reconnect.
- Open the in-game menu with **A + B + X + Y + L + R** by default. Closing the menu saves changes to `fnv.toml`.
- **Right-stick sensitivity** (`fnv_right_stick_sensitivity`, 50–150%) adjusts movement near the center while preserving full stick travel. The supplied profile uses 75% for finer aiming.
- **Vibration strength** (`fnv_rumble_strength`, 0–100%) adjusts rumble when vibration is enabled. The default is 100%.

## Camera

- Set the world, first-person model, Pip-Boy and terminal fields of view independently. Closing the menu saves the settings in `fnv.toml` for the next launch. Choose `Fallout.ini` to restore any original value without editing the game files.

## Graphics and performance

- The public profile uses 2x MSAA, 4x anisotropic filtering and SMAA. Dynamic resolution ranges from 540p to 720p in handheld mode and 720p to 900p docked. Output remains 720p and 1080p respectively. FSR 1 is optional.
- SMAA can reuse the previous resolution’s textures when memory allows. The renderer batches compatible color and depth transitions and reduces redundant work on shader constants and draw diagnostics.

- Fast Draw rechecks vertex layouts and texture bindings so more draws can reuse unchanged render targets. Changes to the underlying surfaces still trigger full validation.
- The renderer checks up to four cache slots for a matching pipeline and retains multiple render states when their keys collide. Compatible materials also share samplers.
- Simplified color, depth and FP10 HDR processing. Added diagnostics to distinguish the last EDRAM view bound from the last surface written.
- FSR 1 now calculates scaling constants outside the pixel shader. The SMAA edge pass also does less work.
- Added experimental adaptive LSFG with a 30 or 60 FPS goal and a 2x or 3x ceiling. The Game Menu now exposes pacing mode, target and performance shaders. The supplied profile selects adaptive 2x at 60 FPS when you enable LSFG.
- LSFG skips presentation passes during warmup while preserving the frame history needed for interpolation. Frame generation remains optional.
- For a 30 FPS source cap and a 60 FPS goal, use `frame_cap = "30"`, `fnv_lsfg = true`, `fnv_lsfg_mode = "adaptive"`, `fnv_lsfg_target_fps = 60` and `fnv_lsfg_multiplier = 2`. Restart after changing LSFG settings. At 2x the game can add one frame per pair. At 3x it can add two. The FPS overlay counts source frames.

## Audio and storage

- The SD cache now evicts old ranges in batches. The included startup plan opens eight music files in advance. It contains paths and read metadata only.

- Switch audio rebuilds the queue after a stall and fades short gaps per client. The default audio configuration requests two blocks per tick with a 24-block target.
- The Switch scheduler gives the TU5 mixer priority over normal game threads. Set `fnv_audio_mixer_priority = false` to keep the previous scheduling. In a Switch combat test, the player heard no interruptions. The mixer missed four requests during the session.
- XMA decoding processes only active contexts and groups worker notifications. Overlapping music reads reuse buffered data, including the final partial window.
- With stream reuse enabled, small BSA reads share aligned cache pages. DLC archive reads can span multiple cached windows and fetch only the missing tail when the beginning is already cached.
- The loader skips unnecessary tracking after preloading finishes and when a plan only opens files.

## Italian web installer fix

The [installer](https://cyphernoodle.github.io/FNV-NX-installer/) now accepts the original 19,928-byte `Fallout.ini` for Italian Media ID `28D1E279`. No editing is needed. Previously padded 19,929-byte copies still work. This fix is already live and does not require updating the NRO. Thanks to the community member who reported the size difference and tested on Switch.

## Known issues

- Adaptive LSFG can miss its output target. With a 3x ceiling, moving the camera can distort the HUD. Try 2x or disable frame generation.
- Short audio gaps may still occur under heavy load.
- Streaming new areas from the SD card can cause frame-time spikes. Sustained 30 FPS at stock clocks is not guaranteed.
- Victor's monitor may occasionally appear blank.

See the [Switch test results and pending checks](docs/fnv-v1.2-validation.md) for details.

## Developer tools

- Added tools to audit GCC profile coverage, compare UAM shader variants and prepare optional music pre-open plans from local recordings.
- Added regression tests for cache boundaries and render-target reuse.

## Credits

Port and maintenance by Cyphernoodle. Thanks to ChanseyIsTheBest for [reNut Ultimate and the porting guide](https://github.com/ChanseyIsTheBest/renut_nx_ultimate_base) and Banjo-NX, the SA2-NX and SASRT-NX contributors for renderer and input work, NebadasSwifty for Mass Effect NX caching, the RR6-NX and DS3-NX contributors for archive I/O, YottaImoto for [F3NX](https://github.com/YottaImoto/F3NX) and [the save-thumbnail diagnosis](https://github.com/CypherNoodle/FNV-NX/issues/3), Blur NX for the menu shortcut, AMD for FSR 1, and PalindromicBreadLoaf, Dolphin NX and NetherSX2 NX for LSFG work. Fallout: New Vegas was developed by Obsidian Entertainment and published by Bethesda Softworks.
