# FNV-NX

**Fallout: New Vegas on Nintendo Switch.** FNV-NX brings the Xbox 360 version to Switch through static recompilation with ReXGlue and a native deko3d renderer. The Windows Vulkan build is used to verify gameplay and renderer changes during development.

FNV-NX uses **Title Update 5** for Title ID `425307E0`. The Spanish disc (`4AC955AA`, TU5 `0.0.5.3`), English disc (`6470401C`, TU5 `0.0.5.1`), and French disc (`78FF7252`, TU5 `0.0.5.5`) produce the same patched executable image and share the v1.0 build. The six Xbox 360 DLC packages are optional. Performance and compatibility are still being tested on physical hardware.

The [v1.0 validation record](docs/fnv-v1.0-validation.md) documents the tested Switch build, Ryujinx installer build, archive checks, and remaining validation.

## Known issues

- Victor's monitor renders, but his face is missing.
- Save thumbnails can appear black or corrupted in the load menu.

## Installation

The [FNV-NX web installer](https://cyphernoodle.github.io/FNV-NX-installer/) detects the disc's Media ID from the ISO or extracted folder and verifies its TU5. Use `tu00000003_00000000` for `4AC955AA`, `tu00000001_00000000` with version `0.0.5.1` for `6470401C`, or `tu00000005_00000000` for `78FF7252`. The installer also accepts extracted TU5 files and optional Xbox 360 DLC packages. Use localized DLC packages for expansion dialogue and text in that language. Choose the `switch/fnv-nx` folder from the [v1.0 release kit](https://github.com/CypherNoodle/FNV-NX/releases/tag/v1.0) to use the optimized shader cache.

Use files from your own Xbox 360 copy of the game, the matching title update, and any DLC you own. The source repository contains the port and its tooling. A local test package puts the SD card files under `SD/`.

Copy the contents of `SD/` to the SD card root. Launch the Homebrew Menu in application mode, then open `switch/fnv-nx/fnv.nro`. Keep these files together:

| Path relative to `switch/fnv-nx/` | Contents |
| --- | --- |
| `fnv.nro` | Switch gameplay build, including builds optimized with PGO |
| `fnv.toml` | Runtime settings |
| `game_root/` | Xbox 360 `default.xex`, extracted `default.xexp`, and `Data/` files |
| `update/` | Extracted `Update.esm` and `Update.bsa` from TU5 |
| `dlc/` | Optional DLC packages |
| `deko3d_glsl.bin` | Shader library required by builds with external shaders |
| `deko3d_shaders.bin` and `deko3d_shaders.bin.idx` | Precompiled shaders and their startup index |
| `pipeline_list.bin` and `cache/vfs_index_game_root.bin` | Optional pipeline warmup list and game-file index |

### Extracting Title Update 5

For a manual install, extract the TU5 package for the disc's Media ID with an STFS extractor, such as [the tool in this repository](tools/stfs_extract.py). Put `default.xexp` beside `default.xex` in `game_root/`, and put `Update.esm` and `Update.bsa` in `update/`.

The current build reads those extracted files when it starts and cannot load TU5 directly from the STFS package. Optional DLC packages can stay intact in `dlc/`. If you are using a prepared local test package and those three files are already in place, skip the extraction step.

The TU5 executable patch must match the build.

### Runtime settings in `fnv.toml`

Edit `switch/fnv-nx/fnv.toml` beside `fnv.nro`, then restart the game. These values are from the v1.0 Switch release.

| Setting | What it does |
| --- | --- |
| `banjo_renut_render_height_handheld` / `banjo_renut_render_height_docked` | Set the 3D render height in each mode. The release uses `720` handheld and `1080` docked. Lower values can reduce GPU load. |
| `banjo_renut_display_height_docked` | Sets the docked output and HUD height. Use `720` or `1080`. The release uses `1080`. |
| `banjo_renut_dynamic_resolution_handheld` / `banjo_renut_dynamic_resolution_docked` | Let the renderer adjust the 3D resolution with GPU load. Both are `false` in v1.0, so the fixed render heights apply. |
| `banjo_renut_anisotropy_cap` | Caps anisotropic texture filtering at `1`, `2`, `4`, `8`, or `16`. The release uses `0` to follow the game's original filtering. |
| `banjo_renut_smaa` / `banjo_renut_smaa_quality` | Smooths jagged edges in the 3D scene. The release uses `true` and quality `1` (medium). Quality `2` smooths more edges and costs more GPU time. |
| `banjo_deko3d_depth_compression` | Uses hardware compression for depth and stencil buffers to reduce GPU memory traffic. Enabled in v1.0. |
| `audio_switch_frames_in_queue` | Sets the Switch audio buffer. The release uses `16`. A longer queue can reduce dropouts during stalls and adds latency. |
| `input_xbox_layout` | `false` maps face buttons by letter. `true` maps by position, so the Switch's bottom `B` button acts as Xbox `A`. |
| `four_core_mode` | Enables access to all four CPU cores on the next launch of the forwarder identified by `banjo_forwarder_program_id`. The release enables it. |
| `banjo_show_fps` | Shows the FPS and frame timing overlay when set to `true`. Off in v1.0. |

## Building

1. Prepare the Xbox 360 game data and matching TU5. Use the Fallout manifest and the documented TU5 code generation workflow.
2. Build and validate the Windows version with Vulkan. Use Visual Studio Build Tools, CMake, Ninja and Python.
3. Prepare the external GLSL library and deko3d shader cache. Build the Switch NRO with devkitA64, libnx and deko3d from devkitPro.
4. For a PGO build, train an instrumented `fnv_pgo.nro`, merge streams from the same instrumented binary with `tools/pgo_merge.py`, and build `fnv.nro` with `BANJO_PGO=use`, LTO and the external shader library. Re-train after changing hot code when evaluating performance.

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
- **Recompilation and graphics** — Tom Clay and the ReXGlue SDK contributors, the Xenia contributors, hedge-dev and the XenosRecomp contributors, and the Plume and devkitPro contributors. [Third-party notices](THIRD_PARTY_NOTICES.md)

See the [project license](LICENSE) for the port code. Fallout: New Vegas and its assets belong to their respective rights holders.
