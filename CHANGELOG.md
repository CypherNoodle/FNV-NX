# FNV-NX v1.2 candidate

Draft for Switch testing. Changes since [v1.1](https://github.com/CypherNoodle/FNV-NX/releases/tag/v1.1). The final package and performance results are pending.

## Controls

- Joy-Con in handheld mode and connected controllers now share player one. Switching between handheld and docked mode should no longer require restarting the game. A disconnected controller sends neutral input during the reconnection grace period.
- Adjust right-stick sensitivity in the game menu or with `fnv_right_stick_sensitivity` (50–150%). The curve changes fine aiming and preserves full travel. At 100% input passes through unchanged.
- Adjust vibration strength with `fnv_rumble_strength` (0–100%). Both controls default to 100% and are saved in `fnv.toml`.

## Graphics and performance

- Fast Draw can keep multiple render states in the same cache location, reducing the need to recreate pipeline keys when materials change.
- Fast Draw rechecks guest vertex layouts by content, including layouts rebuilt at the same address. It can refresh texture bindings and reuse unchanged render targets when a nearby device write marks the entire block as changed. Changes to surface descriptors, EDRAM bindings or the surface generation still require the full path.
- Reuse sampler entries across compatible materials. Skip integer-scale lookups for fractional samples and avoid repeating the scale calculation after texture binding.
- Specialize plain color resolves without exponent bias. Simplify depth and FP10 conversions and check the most recent framebuffer binding before scanning other surfaces.
- Move FSR 1 EASU setup out of the pixel shader and record the source and destination resolutions when GPU profiling is enabled. Reduce work in the SMAA edge pass.
- During LSFG warmup, skip passes used only for presentation while retaining temporal history. Frame generation remains optional.

## Audio and storage

- Reuse audio data across consecutive XMA reads and group small BSA archive reads into shared pages.
- Process only active XMA context bits and publish pending worker tasks together for each register.
- Reuse adjacent and overlapping read-only cache ranges for music and archives. Short end-of-file reads use the actual byte count. A partially cached XMA window can answer a request when all requested bytes are present.
- DLC archive reads can span several cached windows. When only a prefix is cached, the next SD read starts at the first missing byte.
- Skip unnecessary read tracking for plans that only pre-open files and for completed preloads. An optional tool creates music pre-open plans from observed slow opens. Plans are specific to the game files and route used for testing.

## Updating from v1.1

1. Close the game and back up `sdmc:/switch/fnv-nx/fnv.toml`.
2. From the matching release package, copy `fnv.nro`, `fnv.toml`, `deko3d_glsl.bin`, `deko3d_shaders.bin`, `deko3d_shaders.bin.idx` and `pipeline_list.bin` into `sdmc:/switch/fnv-nx/`. Keep the shader binary and its index together.
3. Keep your game, matching TU5, DLC and saves. Reapply personal settings to the new TOML. For LSFG, keep your own compatible `lsfg/Lossless.dll`. The DLL is excluded from the package.

For a fresh installation use the [web installer](https://cyphernoodle.github.io/FNV-NX-installer/) once it lists this version. Existing v1.1 fixes for the system keyboard and thumbnails in newly created saves carry forward.

## Known issues

- Loading new areas or streaming assets from the SD card can cause brief stutters. At stock clock speeds, the game may drop below 30 FPS.
- Victor's face may occasionally be missing from his monitor.
- Support for the Italian edition (Media ID `28D1E279`) is experimental.

See the [v1.2 validation notes](docs/fnv-v1.2-validation.md) for Switch test results and pending checks.

## Credits

Port and maintenance by Cyphernoodle. Thanks to ChanseyIsTheBest for [reNut Ultimate and the porting guide](https://github.com/ChanseyIsTheBest/renut_nx_ultimate_base) and Banjo-NX, the SA2-NX and SASRT-NX contributors for renderer and input work, NebadasSwifty for Mass Effect NX caching, the RR6-NX and DS3-NX contributors for archive I/O, YottaImoto for [F3NX](https://github.com/YottaImoto/F3NX) and [the save-thumbnail diagnosis](https://github.com/CypherNoodle/FNV-NX/issues/3), Blur NX for the menu shortcut, AMD for FSR 1, and PalindromicBreadLoaf, Dolphin NX and NetherSX2 NX for LSFG work. Fallout: New Vegas was developed by Obsidian Entertainment and published by Bethesda Softworks.
