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
The 16 MAKO checks, Switch module compilation and INI checks passed.
The new combined package still needs console testing.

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

Switch frame generation uses the base's `lsfg_present.cpp` and its separate
present thread. The menu and the shipped configuration use `fnv_lsfg_mode`.
The modes turn generation off, or target 60, 50 and 40 presentations per second
from 30, 25 and 20 source FPS respectively. Each active mode adds one frame
per real frame. The old adaptive controller and 3x mode remain in the v1.2
history for comparison.

The base reads a Deko3D cache generated from the player's own Lossless.dll.
Its default lookup is `sdmc:/config/lsfg/Cache/Deko3D/Performance` or
`Quality`, with the port's own `lsfg/Cache` as a fallback. This branch keeps
LSFG off by default. The public installer still serves the v1.2 release.

## Switch checks before shipping

Compare the new path against v1.2 on the same saves and clocks. Check frame
cadence and HUD stability with LSFG, hair and translucency, new save thumbnails,
the on-screen keyboard, transitions between controllers, and XMA during combat.
The base now handles FSR and the pre-HUD upscale. Keep Fallout's depth handoff
during this comparison and retest both resolutions and anti-aliasing settings.
Rebuild the GLSL and DKSH caches with this branch's translator and UAM before
measuring performance.
