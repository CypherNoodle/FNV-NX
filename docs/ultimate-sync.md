# FNV-NX on reNut Ultimate 14672d47

Last upstream commit `14672d476db11053325eb9e36fa16c37fe98e01c` (2026-12-18).

Merged both commits after 906d6a25. The renderer now includes MAKO, UAM patch 19,
the composite guards and the Xenos gradient and loop fixes from d800cb15.
14672d47 updates the sync tooling and documentation. The Git merge preserves
upstream ancestry. New upstream defaults specific to Katamari stay out of fnv.toml.

Resolved the menu, shader list and Fast Draw guards together with Fallout settings.
The toolchain selects the configured libnx script before preparing BOLT.
Combined the audio, controller and XAM changes with the local SDK after normalizing
line endings. Kept Fallout's README and added MAKO attribution.
The original overlay fix was confirmed on Switch with LSFG on and off.
The earlier MAKO Scaler build passed 16 scaling checks, Switch module compilation and INI checks. These do not cover MAKO FG.
FG-03 was tested on Switch at 960×540 with MAKO Performance x2 and 60% flow. In the last 21 ten-second windows, real FPS averaged 25.6 and presentation averaged 51.1 FPS. The public preset disables generation and RunAhead at startup.

## Earlier integration at 67a15767

This integration merges reNut Ultimate through `67a157676304f12ddbd9c90f8eb3380a40c0d081`.
The original FNV-NX snapshot has a separate Git history. The bridge commit
records its documented source base at `680dee40e2743782f9384b53e0bc052a137c43cc`
without changing its tree. The merge includes the 78 commits after that base.

Fallout keeps its TU5 addresses, hook tables, runtime paths, save format, and
its own GCC profile data. Katamari's new address lists and profiles are not
used for Fallout. Old Fallout profiles are retained for comparison. A new
release needs a profile collected for the new tree and shader cache.

## Frame generation

The two engines share the history, presentation and FPS targets. A missing
model or cache leaves only real frames. Look for `[fg]` in the log. The rate
reported there counts frames queued for presentation. The menu pauses
interpolation. Gaps of 250 ms or more clear interpolation history.

[MAKO FG by Eugenio Segala](https://huggingface.co/eugeniosegala/MAKO-FG/tree/5756c98390729436fd9a0b2fbb0930b9f1accdeb)
provides the 1.33 transport shader, including the learned mixture, and the
211 parameters. This experimental port replaces desktop motion estimation
with a symmetric block search. Its quality presets tune the search grid,
sample count and search radius. The scale controls grid density. The mask
protects stationary pixels. The desktop camera transform stays off.

- Spectral Edge v2 switches the final 1.33 moving-edge refinement stage.
  The two bit masks for desktop camera hints are zero. The original runtime
  is private, so this integration cannot guarantee identical output.
- Motion Boost uses two extra samples on moving regions of generated frames.
  Its native strength settings are Off, Medium, Strong and Extreme.
- Anti-Lag limits the Switch worker to one queued presentation job.
  It can reduce throughput. It does not configure DXVK or VKD3D.
- Partitioned caps real FPS at the lower of the game cap and the requested
  split, with a maximum of two intermediate images per real frame. Auto
  reserves half of the selected output target. At a split of 40 and a target
  of 60 it alternates zero and one extra image if the game cap permits 40.
  See [MAKO settings](https://github.com/eugeniosegala/MAKO/blob/main/engine/docs/CONFIGURATION-REFERENCE.md)
  for the desktop features that informed these Switch controls.

Desktop parity and sustained 60 FPS remain unverified.

For a personal non-commercial research test, download the linked revision's
`model/weights.bin` and `model/transport.spv` to a local directory.
Use the port's SPIRV-Cross and UAM tools. First check the files, then prepare
the optional folder alongside the NRO when building your test kit.

```powershell
python tools/fnv_mako_fg.py .\model-source --check-only
python tools/fnv_mako_fg.py .\model-source --out .\test-kit\SD\switch\fnv-nx\mako-fg
```

Copy `mako-fg/` beside `fnv.nro`.
The shader directory holds only `motion.dksh`, `transport-v2.dksh` and
`mixture.f32`. Keep the shaders together because the motion pass now skips
the mask that the transport pass computes directly from the two frames.
See the [README](../README.md#credits-and-license) for attribution, license and
adaptation notes. The v1.3 kit includes the converted model assets and excludes the desktop runtime.

The base reads a Deko3D cache generated from the player's own Lossless.dll.
Its default lookup is `sdmc:/config/lsfg/Cache/Deko3D/Performance` or
`Quality`, with the port's own `lsfg/Cache` as a fallback. This branch keeps
LSFG off by default. The public installer still serves the v1.2 release.

## RunAhead diagnostics

The first Switch trace registered 16 rules. Eight posted work. Their
first 20,000 pointer samples yielded 0 to 1 percent aligned candidates,
below the 10 percent threshold. All eight were dropped for the rest of
the session. The new logic pauses low-yield sites for 15, 30 and then 60
seconds and samples up to 2,048 entries per retry. Explicit exclusions
stay disabled. The log separates received posts, cooldown skips and active
work. A prefetch request alone cannot establish a cache hit or FPS gain.

## Switch checks before shipping

Compare the new path against v1.2 on the same saves and clocks. Check frame
cadence and HUD stability with LSFG, hair and translucency, new save thumbnails,
the on-screen keyboard, transitions between controllers, and XMA during combat.
The base now handles FSR and the pre-HUD upscale. Keep Fallout's depth handoff
during this comparison and retest both resolutions and anti-aliasing settings.
Rebuild the GLSL and DKSH caches with this branch's translator and UAM before
measuring performance.
