# FNV-NX

[![Sponsor FNV-NX on GitHub Sponsors](docs/images/fnv-nx-sponsor.png)](https://github.com/sponsors/CypherNoodle)

**Fallout: New Vegas on Nintendo Switch.** FNV-NX brings the Xbox 360 version to Switch through static recompilation with ReXGlue and a native deko3d renderer. The Windows Vulkan build is used to verify gameplay and renderer changes during development.

FNV-NX uses **Title Update 5** for Title ID `425307E0`. The Spanish disc (`4AC955AA`, TU5 `0.0.5.3`), English disc (`6470401C`, TU5 `0.0.5.1`), and French disc (`78FF7252`, TU5 `0.0.5.5`) produce the same patched executable image and share the same runtime. The six Xbox 360 DLC packages are optional. Performance and compatibility are still being tested on physical hardware.

The [v1.0 validation record](docs/fnv-v1.0-validation.md) documents the tested Switch build, Ryujinx installer build, archive checks, and remaining validation.

See the [v1.3 release notes](docs/release-v1.3.md) and [changelog](CHANGELOG.md).

> [!IMPORTANT]
> **v1.3 includes new shaders.** Merge the complete `switch/` folder from the ZIP into the SD card root. Keep the `cache/` and `mako-fg/` subfolders. Back up your settings, then reapply them to the new TOML.

## Known issues

- Victor's monitor can occasionally appear blank.
- Generated frames may distort the HUD during camera movement. Try x2 or turn frame generation off.

## Installation

The [FNV-NX web installer](https://cyphernoodle.github.io/FNV-NX-installer/) detects the disc's Media ID from the ISO or extracted folder and verifies its TU5. Use `tu00000003_00000000` for `4AC955AA`, `tu00000001_00000000` with version `0.0.5.1` for `6470401C`, `tu00000005_00000000` for `78FF7252`, or `tu00000006_00000000` for Italian `28D1E279`. The Italian edition was tested on Switch. Keep the original 19,928-byte `Fallout.ini` unchanged. The installer also accepts extracted TU5 files and optional Xbox 360 DLC packages. Use localized DLC packages for expansion dialogue and text in that language. If the installer still lists v1.2, apply the [v1.3 update](docs/release-v1.3.md) after installation.

Use files from your own Xbox 360 copy of the game, the matching title update, and any DLC you own. The source repository contains the port and its tooling. A local test package puts the SD card files under `SD/`.

Copy the contents of `SD/` to the SD card root. Launch the Homebrew Menu in application mode, then open `switch/fnv-nx/fnv.nro`. Keep these files together:

| Path relative to `switch/fnv-nx/` | Contents |
| --- | --- |
| `fnv.nro` | Switch gameplay build, including builds optimized with PGO |
| `fnv.toml` | Runtime settings |
| `mako-fg/` | MAKO FG motion and transport shaders and mixture parameters |
| `game_root/` | Xbox 360 `default.xex`, extracted `default.xexp`, and `Data/` files |
| `update/` | Extracted `Update.esm` and `Update.bsa` from TU5 |
| `dlc/` | Optional DLC packages |
| `deko3d_glsl.bin` | Shader library required by builds with external shaders |
| `deko3d_shaders.bin` and `deko3d_shaders.bin.idx` | Precompiled shaders and their startup index |
| `cache/startup_reads.bin` | Startup plan for music files |
| `pipeline_list.bin` and `cache/vfs_index_game_root.bin` | Optional pipeline warmup list and game-file index |

### Extracting Title Update 5

For a manual install, extract the TU5 package for the disc's Media ID with an STFS extractor, such as [the tool in this repository](tools/stfs_extract.py). Put `default.xexp` beside `default.xex` in `game_root/`, and put `Update.esm` and `Update.bsa` in `update/`.

The current build reads those extracted files when it starts and cannot load TU5 directly from the STFS package. Optional DLC packages can stay intact in `dlc/`. If you are using a prepared local test package and those three files are already in place, skip the extraction step.

The TU5 executable patch must match the build.

### Runtime settings in `fnv.toml`

Edit `switch/fnv-nx/fnv.toml` beside `fnv.nro`, then restart the game. The values below describe the v1.3 profile. New builds accept the `fnv_` names shown here and keep reading the older Banjo, Need for Speed and Mass Effect keys. If both names appear, the `fnv_` value takes precedence. The original projects are credited in [Third-party notices](THIRD_PARTY_NOTICES.md).

| Setting | What it does |
| --- | --- |
| `frame_cap` | Set to `"20"`, `"30"` or `"60"` for a frame rate limit. `"Off"` disables the cap. The supplied TOML uses `"30"`. Keep the quotes in TOML. Actual FPS can be lower than the limit. |
| `fnv_gamma` | Output gamma from `0.5` to `2.0`. The default `1.0` keeps the original tone. Lower values brighten the image. Higher values darken it. |
| `fnv_world_fov` | World camera, 60–110. The supplied TOML uses 85. |
| `fnv_first_person_fov` | First-person model, 45–100. The supplied TOML uses 65. |
| `fnv_pipboy_fov` | Pip-Boy view, 35–80. The supplied TOML uses 50. |
| `fnv_terminal_fov` | Terminal framing, 0.10–0.25. The supplied TOML uses 0.15. |
| `fnv_right_stick_sensitivity` | Adjust aim near the center from 50% to 150%. The release uses 75% for finer movement. Full stick travel is preserved. |
| `fnv_rumble_strength` | Vibration strength from 0% to 100%. The default is 100%. |
| `fnv_fast_target_recheck` | Let Fast Draw check whether the render targets really changed. Turn this off to isolate a new rendering issue. |
| `input_menu_combo` | Switch game menu shortcut, default `"A+B+X+Y+L+R"`. For example, use `"L+R+MINUS"`. Thanks to Blur NX for the menu and shortcut. |
| `fnv_renut_render_height_handheld` / `fnv_renut_render_height_docked` | Set the 3D render height in each mode. The release uses `720` handheld and `1080` docked. Lower values can reduce GPU load. |
| `fnv_renut_display_height_docked` | Sets the docked output and HUD height. Use `720` or `1080`. The release uses `1080`. |
| `fnv_renut_dynamic_resolution_handheld` / `fnv_renut_dynamic_resolution_docked` | Let the renderer adjust the 3D resolution with GPU load. Both are enabled by default in v1.2 (540–720p handheld, 720–900p docked). |
| `fnv_renut_anisotropy_cap` | Caps anisotropic texture filtering at `1`, `2`, `4`, `8`, or `16`. The supplied TOML uses `4`. Use `0` to follow the game's original filtering. |
| `fnv_render_distance_percent` | Game Menu render distance, 50 to 125% in 5% steps. Restart to apply. Scales LOD and grass distances on a private INI copy. 100% preserves the original values. |
| `fnv_memory_runahead` | Experimental CPU prefetch helper. Restart after switching it on or off. Its effect on frame times needs a console comparison. |
| `fnv_renut_aa_handheld` / `fnv_renut_aa_docked` | Select `"Off"`, `"SMAA"` or `"FXAA"` independently in the Game Menu. Empty values use the older SMAA setting. |
| `fnv_renut_smaa` / `fnv_renut_smaa_quality` | Smooths jagged edges in the 3D scene. The release uses `true` and quality `1` (medium). Quality `2` smooths more edges and costs more GPU time. |
| `fnv_deko3d_depth_compression` | Uses hardware compression for depth and stencil buffers to reduce GPU memory traffic. Enabled in v1.0. |
| `audio_switch_frames_in_queue` | The new Switch profile targets 24 blocks (128 ms) and requests two per tick with `audio_switch_pump_frames = 2`. A longer queue can absorb stalls but adds latency. |
| `fnv_audio_mixer_priority` | On Switch, give the TU5 mixer one priority step over normal game threads. Keeps its CPU affinity and works with the CPU profiler off. Set to `false` and restart to compare with the original scheduling. |
| `fnv_io_batch_save_writes` / `fnv_io_batch_save_writes_mb` | Experimental Switch save I/O batching. Enable the boolean to stage adjacent save writes in RAM; the size is `4` MiB by default (`1`–`8`). Flush and close still wait for SD writes to finish, so this reduces write calls but does not eliminate stalls on a slow card. |
| `fnv_io_trace_reads` | Diagnostic read tracing. Off by default; when enabled, logs read path, offset, requested/returned bytes, and cache source. |
| `fnv_io_trace_reads_max_entries` / `fnv_io_trace_reads_min_bytes` | Trace capacity defaults to `65536` entries (0 means no configured cap); minimum requested size defaults to `0` bytes (include every read). Raise the minimum to avoid tiny-read noise. |
| `fnv_save_thumbnail_readback` | Reads the screenshot from the GPU when a new TU5 save is created. Enabled by default in builds that include the fix. |
| `input_xbox_layout` | `false` maps face buttons by letter. `true` maps by position, so the Switch's bottom `B` button acts as Xbox `A`. |
| `four_core_mode` | Enables access to all four CPU cores on the next launch of the forwarder identified by `fnv_forwarder_program_id`. The release enables it. |
| `fnv_show_fps` | Shows the FPS and frame timing overlay when set to `true`. Off in v1.0. |

## Experimental Switch rendering settings

FOV settings are saved when you close the menu and apply on the next launch. Choose `Fallout.ini` in any FOV row or use `-1.0` in the TOML to read that setting from the game. Older TOMLs without these keys use the game values. The port modifies a private copy in memory and leaves the original file intact.

Open the in-game menu with the configured shortcut on Switch or F8 on PC. Gamma and the FPS cap apply immediately. The menu saves changes to `fnv.toml` when it closes. FSR 1 and Switch frame generation take effect after a restart.

Choose **Upscaling** in the Game Menu. It scales the scene before the HUD when the internal resolution is lower than the output. Try 540p handheld or 900p docked to compare the filters. At native resolution there is no enlargement.

| `fnv_renut_upscale_filter` | Filter |
| --- | --- |
| 3 | Nearest |
| 0 | Bilinear |
| 2 | [AMD FSR 1](https://gpuopen.com/fidelityfx-superresolution/) Full with EASU and RCAS sharpening |
| 5 | FSR Lite with EASU only |
| 6 | MAKO (default) with adjustable sharpness (`fnv_renut_mako_sharpness`, 0.0 to 1.0, default 0.8) |

Older files with `fnv_fsr1 = true` select FSR Full until you choose a filter. The menu saves the new selection in `fnv.toml`.

Enable `fnv_renut_dynamic_resolution_handheld` or `fnv_renut_dynamic_resolution_docked` to use the faster resolution controller adapted from [F3NX 1.0.1](https://github.com/YottaImoto/F3NX/releases/tag/v1.0.1). `fnv_dynamic_down_s` defaults to 0.5 seconds, `fnv_dynamic_average_weight` to 0.10, and `fnv_dynamic_down_to_room` selects a lower height with GPU headroom. The swapchain output size stays fixed.

### Frame generation

Choose Off, LSFG or MAKO FG in the Game Menu. Frame generation starts off.

```toml
fnv_frame_generation = 0  # 0 Off, 1 LSFG, 2 MAKO FG
fnv_lsfg_mode = 1         # 1 30->60, 2 25->50, 3 20->40
fnv_fg_multiplier = 2     # 2 x2, 3 x3, 0 Adaptive, 4 Partitioned (MAKO)
fnv_mako_fg_mode = 2      # 0 Quality, 1 Balanced, 2 Performance, 3 Extra Performance
fnv_lsfg_height_handheld = 540
fnv_lsfg_height_docked = 540
fnv_mako_fg_flow = 60     # 25 to 100 percent
fnv_mako_fg_real_fps = 0  # Partitioned source budget, 0 for half the target
fnv_mako_fg_motion_boost = 1  # 0 Off, 1 Medium, 2 Strong, 3 Extreme
fnv_mako_fg_spectral_edge = true
fnv_mako_fg_anti_lag = false
```

At x2 the target pairs show real and displayed FPS. Fixed x3 uses three
presentation slots per source frame, so a 60 Hz target leaves room for 20
real frames. Adaptive schedules one or two intermediate frames per pair.
Partitioned uses a real FPS budget and fills the remainder up to x3.
For example, with a 60 FPS target and 24 real FPS, it alternates one and
two intermediate frames per pair. LSFG uses Adaptive if Partitioned is
selected. The CPU frame cap still limits real FPS. Queued frames can miss a refresh.

LSFG reads your prepared Deko3D cache. Experimental MAKO FG reads the included `mako-fg/` folder. It uses the MAKO FG 1.33 transport shader and
learned weights by Eugenio Segala with a Switch-specific motion estimator.
MAKO upscaling is independent. See [setup and limitations](docs/ultimate-sync.md#frame-generation).

## Building

1. Prepare the Xbox 360 game data and matching TU5. Use the Fallout manifest and the documented TU5 code generation workflow.
2. Build and validate the Windows version with Vulkan. Use Visual Studio Build Tools, CMake, Ninja and Python.
3. Prepare the external GLSL library and deko3d shader cache. Build the Switch NRO with devkitA64, libnx and deko3d from devkitPro.
4. For a PGO build, train an instrumented `fnv_pgo.nro`, merge streams from the same instrumented binary with `tools/pgo_merge.py`, and build `fnv.nro` with `BANJO_PGO=use`, LTO and the external shader library. Re-train after changing hot code when evaluating performance.
5. The separate `tools/build_switch_bolt_prepare.bat` path preserves an unstripped AArch64 ELF after GCC PGO+LTO. This is only BOLT preparation: BOLT also needs a compatible Linux `llvm-bolt` tool and a branch profile collected from that exact binary; the GCC `.gcda` PGO files are not a BOLT profile. See [the BOLT notes](docs/bolt-switch.md).

The [build guide](docs/building.md) covers the toolchain and PGO. The [Fallout notes](docs/fnv-notes.md) and [TU5 install notes](docs/fnv-ultimate-notes.md) document the game-specific setup.

## Repository layout

| Folder | Contents |
| --- | --- |
| `app/` | Fallout manifest, overrides, hook implementations and renderer |
| `sdk/` | ReXGlue SDK, code generator and platform runtime |
| `tools/` | Build, profiling, shader and packaging tools |
| `docs/` | Porting guides, renderer notes and test history |
| `dist/switch/` | Reference configuration from the shared base |

## Credits and license

- **FNV-NX port and maintenance** — Cyphernoodle.
- **Original game** — Obsidian Entertainment developed Fallout: New Vegas and Bethesda Softworks published it. [Official game page](https://www.obsidian.net/games/fallout-new-vegas)
- **Porting base and guide** — ChanseyIsTheBest for publishing Renut Ultimate and its guide to porting Xbox 360 games to Switch. [Renut Ultimate](https://github.com/ChanseyIsTheBest/renut_nx_ultimate_base) · [Porting guide](https://github.com/ChanseyIsTheBest/renut_nx_ultimate_base/blob/main/docs/porting-a-360-game-prompt.md)
- **Direct3D renderer** — masterspike52 and the reNut contributors. [reNut](https://github.com/masterspike52/reNut)
- **Save thumbnails and dynamic resolution** — Thanks to YottaImoto for diagnosing the corrupt thumbnails and sharing the F3NX GPU readback fix that we adapted for New Vegas TU5. FNV-NX also uses the faster dynamic resolution controller adapted from YottaImoto's Fallout 3 port. [FNV-NX issue #3](https://github.com/CypherNoodle/FNV-NX/issues/3) · [F3NX 1.0.1](https://github.com/YottaImoto/F3NX/releases/tag/v1.0.1)
- **Recompilation and graphics** — Tom Clay and the ReXGlue SDK contributors, the Xenia contributors, hedge-dev and the XenosRecomp contributors, and the Plume and devkitPro contributors. [Third-party notices](THIRD_PARTY_NOTICES.md)
- **MAKO Scaler** — [Eugenio Segala](https://github.com/eugeniosegala/MAKO) and the reNut Ultimate contributors for the Switch implementation.
- **MAKO FG by Eugenio Segala** — [MAKO FG v1.33](https://huggingface.co/eugeniosegala/MAKO-FG/tree/5756c98390729436fd9a0b2fbb0930b9f1accdeb), © 2026 Eugenio Segala. The model weights and shaders are licensed under [CC BY-NC 4.0](https://creativecommons.org/licenses/by-nc/4.0/) for non-commercial use. FNV-NX converts the transport shader to Deko3D, specializes the model weights and uses a Switch motion estimator, shared motion data, hardware filtering, edge controls and Motion Boost. The desktop runtime is not included.

See the [project license](LICENSE) for the port code. Fallout: New Vegas and its assets belong to their respective rights holders.
