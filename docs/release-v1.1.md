# FNV-NX v1.1

## Gameplay and stability

- Pauses deko3d presentation while the Switch system keyboard is open and resumes it after the applet closes. This addresses the reported hard freeze when entering the player's name at Doc Mitchell's house.
- Restores thumbnails for newly created TU5 saves by reading the capture back from the GPU. Thumbnails already stored in older saves are unchanged.

## Graphics and controls

- Adds optional FSR 1 upscaling for the 3D scene before the HUD. Output stays at 1280 × 720 in handheld mode and 1920 × 1080 in docked mode.
- Updates dynamic resolution using the controller adapted from F3NX. The internal resolution adjusts to GPU load while the display resolution stays fixed.
- Adds in-game controls for gamma, the FPS cap, FSR 1, LSFG and its multiplier. The menu shortcut is configurable in `fnv.toml`. The cap supports 20, 30 and 60 FPS or Off.
- Fixes stale LSFG history across changes in presentation and gaps in frame cadence. Skips generating intermediate frames when command buffers needed to present the sequence are busy. The x2 test on Switch ran without the previously reported double image.
- Adds experimental LSFG x3. For 60 Hz output, pair x2 with a 30 FPS cap or x3 with a 20 FPS cap. For a 60 FPS cap on game-rendered frames, disable LSFG.

## Performance and packaging

- Reuses read-ahead windows for XMA music across file opens. The Switch test recorded 55 window-cache hits. This build also caches the last partial window when its bytes reach the known end of the file.
- Batches adjacent Switch save writes and reuses cached asset subranges. Uses the XMA worker's idle-only wake option.
- Builds with GCC PGO and LTO. The experimental BOLT pass uses Switch CPU samples to rewrite `memcpy` and checks that the rest of the NRO is preserved apart from the branch to that function.
- Uses the verified v1.0 deko3d shader caches and keeps read, save and thumbnail tracing and GPU profiling disabled in the release configuration. The runtime archive excludes `Lossless.dll`.

## Installation and compatibility

Use the [FNV-NX web installer](https://cyphernoodle.github.io/FNV-NX-installer/) with your Xbox 360 ISO or extracted game folder and the Title Update 5 that matches its Media ID. DLC packages are optional. The installer detects the edition and accepts the matching STFS update package or its extracted files. The Italian edition (`28D1E279`) remains experimental.

To update an existing installation, extract the runtime ZIP to the root of the SD card. Back up your `fnv.toml` first if you use custom settings.

For LSFG, place your own compatible `Lossless.dll` in `switch/fnv-nx/lsfg/`, enable LSFG and VSync, choose the matching frame cap and restart the game.

## Known issues and validation

- Frame-time spikes can still occur while loading or streaming assets. Victor's monitor can still appear blank in some sessions.
- The Switch-tested build uses CPU samples from the same GCC PGO and LTO build to guide an isolated BOLT rewrite of `memcpy`. In twelve matched 10-second windows, the base NRO averaged 25.05 FPS and the profiled build averaged 25.39 FPS.

## Credits

Port and maintenance by Cyphernoodle. Thanks to ChanseyIsTheBest for [reNut Ultimate and the porting guide](https://github.com/ChanseyIsTheBest/renut_nx_ultimate_base), YottaImoto for [the save-thumbnail diagnosis](https://github.com/CypherNoodle/FNV-NX/issues/3) and the [F3NX dynamic-resolution work](https://github.com/YottaImoto/F3NX), NebadasSwifty for the Mass Effect I/O cache work, Blur NX for the menu shortcut, and PalindromicBreadLoaf, Dolphin NX and NetherSX2 NX for their LSFG work. Fallout: New Vegas was developed by Obsidian Entertainment and published by Bethesda Softworks.



