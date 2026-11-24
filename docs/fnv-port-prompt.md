<!-- Concrete local paths are recorded in out/local-inputs.txt, which is gitignored and never published. -->

# Prompt: port an Xbox 360 game to the Switch — filled in for Fallout: New Vegas

This is the `porting-a-360-game-prompt.md` template with every placeholder resolved from the
inputs supplied for this session, plus the decisions taken where an input was not supplied.
It is kept in the repo so the method and its provenance stay auditable.

Source: <https://github.com/ChanseyIsTheBest/renut-nx/blob/master/docs/porting-a-360-game-prompt.md>

## Resolved placeholders

| Placeholder | Value | Source / decision |
|---|---|---|
| `<GAME>` | Fallout: New Vegas (Xbox 360) | Supplied: the folder `<GAME_FILES>` holds `default.xex`, `FalloutNV.esm` and the `Fallout - *.bsa` archives |
| `<SHORT>` | `fnv` | Sensible short name for the port's folder, notes and Ryujinx data |
| `<TITLE_ID>` | `425307E0` | Supplied |
| Media-ID | `4AC955AA` | Supplied; recorded here (the template has no placeholder for it) |
| `<STOP_TIME>` | End of this session; report when the current work unit reaches a safe stopping point | Not supplied. Recorded as a decision rather than invented as a clock time |
| `<GAME_FILES>` | (concrete value in `out/local-inputs.txt`) | Supplied. Already an extracted game folder, not a LIVE/PIRS/CON package, so no `stfs_extract.py` step is needed |
| `<UPDATE_AND_DLC>` | Title Update 5 and six Xbox 360 DLC packages | Supplied in the DLC and mods collection. Use the official DLC packages for the first PC validation. |
| `<WORK_DIR>` | (concrete value in `out/local-inputs.txt`) | Supplied |
| `<BASE_DIR>` | (concrete value in `out/local-inputs.txt`) | Not supplied. Found locally: a copy of the ultimate base (Katamari with the universal fixes). It is missing `docs/ultimate-fixes.md` and `docs/off-by-default.md`, which the template's step 1 expects; that gap is recorded in `docs/fnv-notes.md` |
| `<INSTALLER_DIR>` | Not available | Not supplied and not found locally. The web installer step is deferred, with no work done on it |
| `<RENUT_DIR>` | (concrete value in `out/local-inputs.txt`) | Not supplied. Found locally: a copy of renut-nx's `docs/` |
| `<RYU_DATA>` | (concrete value in `out/local-inputs.txt`) | Not supplied. Found locally (see `ryu-data` in the Alice workspace) |
| `<SD_FOLDER>` | `sdmc:/switch/fnv-nx` | Sensible value following `<SHORT>`; no console work is planned without the user's word |
| `<CONSOLE_IP>` | Not available | Not supplied, and no console sysmodules were confirmed. Every console step in the prompt stays deferred |
| `<RENDERDOC_DIR>` | (concrete value in `out/local-inputs.txt`) | Not supplied. RenderDoc 1.47 was found locally; the template asks for portable 64-bit 1.46, so version drift is recorded |

## The prompt as applied

```text
Port the Xbox 360 game Fallout: New Vegas (Xbox 360) to PC and the Nintendo Switch with ReXGlue, starting from the
ultimate base (renut_nx_ultimate_base). Our primary objective is the Switch port; the PC port is only an intermediary step.
Work uninterrupted until the end of this session's work unit without stopping to ask anything about method decisions:
make sensible decisions, write them down, and keep going. Do the work in this main session (no subagents).

Inputs
- Game files (title ID 425307E0, media ID 4AC955AA): <GAME_FILES>
  (an already-extracted folder, not a package; nothing from it is committed, uploaded or distributed)
- Title update: Fallout New Vegas Title Update #5 (`tu00000003_00000000`, content type `000B0000`). Extract it into
  <WORK_DIR>\update. The current FNV build is generated from the base XEX. Applying `default.xexp` requires code
  generation and a hook audit against the patched image. The update's data can be mounted separately with `update_data_root`.
- DLC: the supplied 00000002 folder with six packages (Courier's Stash, Gun Runner's Arsenal, Old World Blues,
  Lonesome Road, Honest Hearts, Dead Money). Extract them with tools/stfs_extract.py into <WORK_DIR>\dlc, outside
  the repo. Game data is never committed, uploaded or distributed.
- New port folder: <PORT_DIR> (a new git repo from a copy of the base's files, not
  its history; commit locally as we go, with the GitHub noreply address CypherNoodle@users.noreply.github.com)
- Base, read-only (do not modify it): <BASE_DIR>
- Web installer template, read-only: not available (step deferred)
- Method docs, read-only: <RENUT_DIR>\docs
- Ryujinx data folder for this port: <RYU_DATA>\fnv (make it from the local
  ryujinx data's system folders, keys and firmware, not its sdcard)
- Console: no address supplied. Every console action needs the user's word first and is deferred.
- RenderDoc: <RENDERDOC_DIR> (1.47, not the template's 1.46)
- Emulator binary supplied by the user: <RYUJINX_EXE>
```

## Rules carried into this port

- Pixel-identical by default. Anything that changes the picture is a separate config and the user's decision.
- The console decides performance; PC and emulator are proxies. Judge on the A57 at 1020 MHz.
- A console A/B uses the same NRO both ways with a same-session control.
- Remove work, do not move it to another thread or core.
- Touch only `sdmc:/switch/fnv-nx` on the console's SD card and delete nothing there. No console action without the word.
- One Ryujinx run at a time; stop only this port's process; restore the emulator SD's toml after each run.
- Never run two builds, never build during an emulator run, never edit sources while a build compiles.
- Check disk space before code generation, builds and packages.
- No downloads, no system or firewall changes, no git push without the user's explicit ask. Before publishing, check for
  personal details (names, email addresses, home or user paths, home-network addresses).
- Commit with `CypherNoodle@users.noreply.github.com`.
- Keep `docs/fnv-notes.md` and `docs/progress-log.md` current.

## Deviations from the template, in one place

1. No `<STOP_TIME>` was supplied; the stopping point is the end of the current work unit, not a wall-clock time.
2. The local base is a copy of the ultimate base but lacks two of the docs the template names. The reading list was
   followed with the docs that exist; the missing ones are called out in `docs/fnv-notes.md`.
3. No installer template, no console address and no RenderDoc 1.46 were supplied; those steps are deferred or use the
   local 1.47 build, as recorded above. The DLC folder was supplied after the initial placeholders were resolved.
4. The game files are already extracted, so step 1's `stfs_extract.py` extraction is a no-op.
5. The user explicitly asked, at the end of their message, to create `FNV-NX` on GitHub and push the commits. That is
   the user's "say" for the push, and it overrides the template's default of never pushing unasked.
