<!-- Concrete local paths are recorded in out/local-inputs.txt, which is gitignored and never published. -->

# Progress log — FNV-NX

New port of Fallout: New Vegas (Xbox 360) to PC and Switch. Method: `docs/fnv-port-prompt.md`.
Game-specific findings: `docs/fnv-notes.md`. This file is updated as work happens.

## Session 1

1. Read the three documents the user linked: the renut-nx docs index, the porting prompt and katamari-nx's
   `optimising-functions.md`. Resolved every placeholder with the supplied data; recorded sensible defaults and the
   inputs that were not supplied in `docs/fnv-port-prompt.md`.
2. Surveyed the PC: work dir empty; game folder holds `default.xex`, the five BSAs and `FalloutNV.esm`; devkitPro,
   BuildTools and Python 3.14 present; Ryujinx at the user's supplied path; local copies of the base and renut-nx
   method docs found in the Alice workspace. No GitHub credentials, no `gh`, no console address.
3. Created `fnv-nx` as a fresh git repo from a copy of the base's files (no base history). No game data copied in.
4. Took out the Katamari-specific files listed in the template's step 1. Kept the shared `banjo-*` infrastructure.
5. Wrote `docs/fnv-port-prompt.md` and `docs/fnv-notes.md`.

Next: code generation for FNV (build the host tools, point `app/assets` at the game folder, run codegen and the full
post-codegen pass), then the PC port to first gameplay. Console and PGO steps remain deferred.
