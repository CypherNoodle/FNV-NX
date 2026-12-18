# FNV-NX v1.3 — Switch

This release adds MAKO frame generation, more control over image quality and independent stick dead zones. It also fixes the black flicker seen during the reNut Ultimate migration.

## Updating from v1.2

> [!IMPORTANT]
> **Replace the entire set of runtime files together.** This release includes new shaders. Copying only `fnv.nro` and `fnv.toml` leaves incompatible files on the SD card.

1. Close the game and back up your current `fnv.toml` and saves.
2. Extract the runtime ZIP and merge its `switch/` folder into the root of the SD card. Overwrite the included files. Keep your existing game data, matching TU5, DLC and saves.
3. Check that `sdmc:/switch/fnv-nx/` contains the new NRO and TOML, `deko3d_glsl.bin`, `deko3d_shaders.bin` and its `.idx`, `pipeline_list.bin`, `cache/startup_reads.bin` and all three files under `mako-fg/`.
4. Reapply personal settings to the new TOML. Launch in application mode. For a fresh installation, use the [web installer](https://cyphernoodle.github.io/FNV-NX-installer/) for game and TU5 preparation. If it still lists v1.2, apply this update afterward.

## Graphics and controls

- Choose Nearest, Bilinear, FSR Full, FSR Lite or MAKO in the Game Menu. Scaling happens before the HUD. MAKO Scaler is the release default and works independently of frame generation.
- Select Off, SMAA or FXAA separately for handheld and docked play. Dynamic 3D resolution stays enabled with a fixed display output.
- Set render distance from 50% to 125% in 5% steps. Restart to apply. The original Fallout.ini stays intact.
- Adjust left and right stick dead zones independently in one-percent steps. The right-stick accelerator is hidden from the Fallout menu.

## Frame generation

Press **A+B+X+Y+L+R** to open the Game Menu. Frame generation starts **Off**. Choose **MAKO FG** to try the experimental Switch implementation. The supplied preset uses Performance, x2, a 30 FPS source cap, a 60 FPS target, 540p interpolation, 60% flow, Medium Motion Boost and Spectral Edge v2.

- Fixed x2, x3 and Adaptive are available. MAKO also offers Partitioned mode, which allocates generated frames around a real-frame budget. Anti-Lag limits queued presentation work.
- The FG-03 shaders share motion samples across neighboring pixels and skip a redundant mask pass. Real frames retain the configured display resolution.
- LSFG uses a prepared Deko3D cache from your own compatible Lossless Scaling installation. The DLL is excluded. Without a usable cache, the game falls back to real frames.

## Performance and fixes

- Integrated reNut Ultimate through `14672d47`, including UAM patch 19 and Xenos shader control-flow, gradient and loop fixes.
- Preserved the displayed frame between swaps to eliminate intermittent black flashes. Interpolation history resets after long gaps.
- Added optional RunAhead memory prediction with 16 TU5 rules. Low-yield rules pause and retry instead of staying disabled for the entire session. The predictor is off by default.
- Built with GCC PGO and LTO. The existing profile covers only part of the updated renderer. The verified BOLT pass rewrote `memcpy` and `sub_82683E90`. No separate BOLT gameplay profile was used.
- CPU profiling, frame counters and file traces are disabled in the release configuration.

## Known issues

- Frame generation can introduce HUD artifacts during camera motion. Try x2 or turn it off. A 60 FPS target is not guaranteed. Streaming can still cause frame-time spikes.
- Victor's monitor can occasionally appear blank.

## Credits

Port by Cyphernoodle. Thanks to ChanseyIsTheBest and the reNut Ultimate contributors, Eugenio Segala for MAKO, and the LSFG and F3NX contributors. See the [README credits, licenses and MAKO adaptation notes](https://github.com/CypherNoodle/FNV-NX/blob/v1.3/README.md#credits-and-license).

---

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
