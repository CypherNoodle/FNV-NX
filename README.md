<div align=center>

# FNV-NX — Fallout: New Vegas for Nintendo Switch (work in progress)

</div>

A native Switch port of the Xbox 360 version of **Fallout: New Vegas** (Bethesda Softworks / Obsidian
Entertainment), built with [ReXGlue](https://github.com/rexglue/rexglue-sdk) and reNut's Direct3D-level renderer on
deko3d. It is not an emulator: the PowerPC code of `default.xex` is statically recompiled to C++ and the game's
Direct3D calls are drawn on the Switch's own GPU API.

> [!WARNING]
> **This repository is an early work-in-progress port skeleton.** It does not yet boot to gameplay. The method,
> inputs and every decision taken so far are recorded in [docs/fnv-port-prompt.md](docs/fnv-port-prompt.md),
> [docs/fnv-notes.md](docs/fnv-notes.md) and [docs/progress-log.md](docs/progress-log.md). No game files or
> game-derived data are stored here.

## Inputs

| | |
|---|---|
| Game | Fallout: New Vegas (Xbox 360) |
| Title-ID | `425307E0` |
| Media-ID | `4AC955AA` |
| Game files | Your own `default.xex`, `Data/*.bsa` and `FalloutNV.esm` (not included) |
| Title update / DLC | None supplied |

## Where things stand

1. The port folder was created as a new git repo from a copy of the ultimate base, without its history.
2. Katamari's addresses, hooks, hot-function lists, tomls, icon, DLC pack list and PGO profile were removed or emptied;
   the shared `banjo-*` infrastructure (the project's former internal name) stays.
3. The host tools build on this PC. Three generated FFmpeg headers missing from the base copy were added; see
   `out/handoff-ultimate-base.md` next to the work dir for the handoff note.
4. Code generation for the FNV `default.xex` is under way. The generator reads the title and media IDs correctly.

## Method and rules

Follow [docs/fnv-port-prompt.md](docs/fnv-port-prompt.md). In short: pixel-identical by default, the console decides
performance, remove work rather than move it, no game data in git, and publish commits with the GitHub noreply
address. Console runs, PGO and the web installer are deferred until the inputs for them exist.

## Build

See [docs/building.md](docs/building.md) for the base's build flow. Paths in that page are the base author's; the
per-machine paths for this port are adjusted in `tools/pc_env.bat`, `tools/cfg_host.bat` and `tools/build_host.bat`.

## Credits

This port is built on work by many people; the base's [THIRD_PARTY_NOTICES.md](THIRD_PARTY_NOTICES.md) names them.
In particular: reNut and masterspike52 (Direct3D-level renderer, reused with permission), reXGlue and Tom Clay,
plume, deko3d and uam, devkitPro and libnx, renut-nx, sa2-nx, NetherSX2_nx, battd_nx and the bejeweled3-nx / zuma
ports. GPL-3.0 where the sources are. No affiliation with Bethesda, ZeniMax, Microsoft or Nintendo.
