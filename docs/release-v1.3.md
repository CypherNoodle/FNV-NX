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
