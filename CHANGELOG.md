# FNV-NX v1.2 candidate

Draft for Switch testing. Changes since [v1.1](https://github.com/CypherNoodle/FNV-NX/releases/tag/v1.1). The final package and performance results are pending.

## RC2 changes awaiting hardware testing

- Fast Draw can retain four render states per hash and probe four pipeline slots on a miss. The pipeline table still holds 4,096 entries. Each hit checks the full inputs, generation and provisional status. Set `fnv_pipeline_four_way = false` to compare with the earlier lookup policy.
- The EDRAM diagnostic now distinguishes a recent binding from a newer write for RGBA16F and R32F views. It reports dimensions, addresses and write order when the RGBA16F view is newer. Cross-format reinterpretation remains unsupported.
- Reuse overlapping XMA bytes when sliding the read window. Small read-only host archive requests can share aligned pages of up to 32 KiB for Fallout - Sound.bsa and 64 KiB for other BSA files. Set `fnv_io_stream_reuse = false` to compare with the RC1 read policy.

## Controls

- Joy-Con in handheld mode and connected controllers now share player one. Switching between handheld and docked mode should no longer require restarting the game. A disconnected controller sends neutral input during the reconnection grace period.
- Adjust right-stick sensitivity in the game menu or with `fnv_right_stick_sensitivity` (50–150%). The curve changes fine aiming and preserves full travel. At 100% input passes through unchanged.
- Adjust vibration strength with `fnv_rumble_strength` (0–100%). Both controls default to 100% and are saved in `fnv.toml`.

## Graphics and performance

- Fast Draw rechecks guest vertex layouts by content, including layouts rebuilt at the same address. It can refresh texture bindings and reuse unchanged render targets when a nearby device write marks the entire block as changed. Changes to surface descriptors, EDRAM bindings or the surface generation still require the full path.
- Reuse sampler entries across compatible materials. Skip integer-scale lookups for fractional samples and avoid repeating the scale calculation after texture binding.
- Specialize plain color resolves without exponent bias. Simplify depth and FP10 conversions and check the most recent framebuffer binding before scanning other surfaces.
- Move FSR 1 EASU setup out of the pixel shader and record the source and destination resolutions when GPU profiling is enabled. Reduce work in the SMAA edge pass.
- During LSFG warmup, skip passes used only for presentation while retaining temporal history. Frame generation remains optional.
- The UAM-04 test cache includes 64 further shader variants with improved static metrics over UAM-03. The cache check covered 8,243 entries. Measured FPS varied between runs. Final shader selection is pending.

## Audio and storage

- Process only active XMA context bits and publish pending worker tasks together for each register.
- Reuse adjacent and overlapping read-only cache ranges for music and archives. Short end-of-file reads use the actual byte count. A partially cached XMA window can answer a request when all requested bytes are present.
- DLC archive reads can span several cached windows. When only a prefix is cached, the next SD read starts at the first missing byte.
- Skip unnecessary read tracking for plans that only pre-open files and for completed preloads. An optional tool creates music pre-open plans from observed slow opens. Plans are specific to the game files and route used for testing.

## Updating from v1.1

1. Close the game and back up `sdmc:/switch/fnv-nx/fnv.toml`.
2. From the matching release package, copy `fnv.nro`, `fnv.toml`, `deko3d_glsl.bin`, `deko3d_shaders.bin`, `deko3d_shaders.bin.idx` and `pipeline_list.bin` into `sdmc:/switch/fnv-nx/`. Keep the shader binary and its index together.
3. Keep your game, matching TU5, DLC and saves. Reapply personal settings to the new TOML. For LSFG, keep your own compatible `lsfg/Lossless.dll`. The DLL is excluded from the package.

For a fresh installation use the [web installer](https://cyphernoodle.github.io/FNV-NX-installer/) once it lists this version. Existing v1.1 fixes for the system keyboard and thumbnails in newly created saves carry forward.

## Known issues and validation

- Streaming can still cause frame-time spikes. Sustained 30 FPS on stock hardware is not guaranteed.
- Victor's monitor can appear blank in some sessions. Italian media support remains experimental.
- Switch testing of RC1 confirmed that VATS, hair and the HUD looked correct. Controller transitions, audio and DLC interiors still need explicit confirmation.
- In the control run with target rechecks disabled, the renderer logged an unsupported EDRAM view pair (0x20 to 0x24). No visual defect was reported. A newer binding alone does not establish which surface contains the last write.
- RC1 used Fast Draw for 75.59% of draws versus 4.75% in the control run. Pipeline cache conflicts increased. The routes differed, so these results do not establish an FPS gain.
- RC1 applied BOLT to `memcpy`, `sub_82D3C7A8` and `sub_82683E90`. Verify the final build log before reporting coverage. The existing GCC profile predates some renderer changes.

## Credits

Port and maintenance by Cyphernoodle. Thanks to ChanseyIsTheBest for [reNut Ultimate and the porting guide](https://github.com/ChanseyIsTheBest/renut_nx_ultimate_base) and Banjo-NX, the SA2-NX and SASRT-NX contributors for renderer and input work, NebadasSwifty for Mass Effect NX caching, the RR6-NX and DS3-NX contributors for archive I/O, YottaImoto for [F3NX](https://github.com/YottaImoto/F3NX) and [the save-thumbnail diagnosis](https://github.com/CypherNoodle/FNV-NX/issues/3), Blur NX for the menu shortcut, AMD for FSR 1, and PalindromicBreadLoaf, Dolphin NX and NetherSX2 NX for LSFG work. Fallout: New Vegas was developed by Obsidian Entertainment and published by Bethesda Softworks.
