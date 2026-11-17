# FNV-NX status

Snapshot taken during session 1. This is the answer to the prompt's final report, updated as work happens.

## What works

- The port folder is a new git repo copied from the ultimate base (no base history), with no game data in it.
- Host tools build on this PC: `rexglue.exe` and `glslangValidator.exe`.
- Code generation for the supplied Fallout: New Vegas `default.xex` completes with 0 errors: 217 function headers,
  447 generated files, ~237 MB of generated C++. The XEX's title ID (`425307E0`) and media ID (`4AC955AA`) match the
  supplied values.
- The full `post_codegen.py` pass completes with exit 0. With no console profile, there are 0 machine copies and 0
  hand-written natives, as the method requires.
- All six supplied DLC packages were extracted outside the repo with `stfs_extract.py`.

## What does not work yet

- All pointer-only functions the analysis missed were found automatically: 3 by hand from boot FATALs, 61 by
  `pointer_fixpoint.py`, 1,167 by `gap_sweep.py` (9 passes). No more "unregistered function" FATALs. 68 split pieces
  were marked `share_registers`, and the r1 local mirror was disabled after it showed callee values differing from
  the caller's by exactly the guest-arena base.
- The PC build completes (`renut.exe`, 89 MB) and the game's code runs. Three boot runs were made:
  - `boot1`: FATAL at pointer-only function `0x828F0358` (registered, fixed).
  - `boot2`: FATAL at `0x00000000` with "no device" for every BSA. An SDK VFS fallback for bare relative paths was
    added (handed off to the ultimate base); after it, `boot3` read `Fallout.ini` and the BSAs without "no device".
  - `boot3`: still FATAL at `0x00000000`, before the GPU plugin was enabled.
  - `boot4`–`boot6`: with `--gpu_plugin=xenos` the process survives 40, 60 and 150 seconds with no FATAL, but no
    frames were captured and no picture was verified. The PC build is not using reNut's renderer (no FNV D3D hooks).
  - `boot11`/`boot12` (after the full function scan): the unregistered-function FATAL is gone. The boot now stops at
    an unhandled guest access violation, read of guest `0x80600000`, immediately after the GPU interrupt callback
    (`SetInterruptCallback(8279BE28, ...)`). `0x80600000` is in the SDK's `v80000000` XEX heap but is not mapped;
    twelve `BaseHeap::AllocFixed ... already reserved range` errors at startup precede it. This is a guest
    memory/kernel-emulation compatibility issue, not a renderer issue. Fixing it needs the failing fixed
    allocation's caller and the expected guest memory layout — deferred to a later work unit.
- No Switch NRO, no Ryujinx verification, no console run, no PGO and no web installer. The console address and the
  installer template were not supplied, and the prompt requires the user's word before any console action.
- There are no FNV-specific hooks, so even a successful PC build cannot yet draw the game with reNut's renderer. The
  prompt's step 1 (boot to gameplay on the PC) needs those addresses, which have to be found from the game's code.
- No Switch NRO, no Ryujinx verification, no console run, no PGO, no web installer. The inputs for the console and the
  installer template were not supplied, and the prompt requires the user's word before any console action.

## Measured

Nothing yet. There is no A/B and no console profile, so no performance claim is made. Every number in this repo is a
build/codegen count, not a frame rate.

## Next

1. Finish the PC build; fix whatever stops it (missing symbols from removed Katamari files are the likely class).
2. Find FNV's D3D/kernel hooks and bring the PC build to first gameplay with reNut.
3. Only then: native deko3d renderer, Ryujinx verification, enhancements, hot functions, PGO, package.

## Needs the user

- GitHub token or credentials for the final push (no `gh`, token or SSH key on this PC).
- Console address and the user's word for any console run.
- The web installer template, for the installer step.
