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

- The PC build now completes (`renut.exe`, 88 MB). The first run reaches the game's own code and stops at a
  pointer-only function (`0x828F0358`), which has been registered; a rebuild is running to verify that fix.
- The run also reported VFS "no device" for the BSAs and for `update:\Data\Shaders\shaderpackage.sdp`. The game root
  is mounted at `\Device\Harddisk0\Partition1`, but the game's relative paths are not resolving yet.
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
