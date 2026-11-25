# Handoff to `renut_nx_ultimate_base`

Target base tree: `556de1bf555abcd49e64437ab598e8a0ab8fb97d` (upstream commit
`680dee40e2743782f9384b53e0bc052a137c43cc`). These are game-neutral fixes or
setup defects found while rebasing Fallout: New Vegas. They are separated from
the FNV-specific graft so the base maintainer can take only what is useful.
None changes the rendered picture, so no pixel A/B is attached to them.

Patches are under `docs/patches/`; each patch is a diff from the target base
tree to the working tree at `a45d14d18b700557443886246428a3212a180b36`.

| Item | What | Why | Test | Key / default |
|---|---|---|---|---|
| VFS bare relative fallback | `sdk/src/system/runtime.cpp` registers a final `HostPathDevice` with an empty mount prefix pointing at `game_data_root_` (`docs/patches/vfs-relative-fallback.patch`). | FNV opens its BSAs as bare names (`Fallout - Textures.bsa`, …). Without a device matching every relative path, `ResolvePath` reported `no device`, game data was absent and the guest later called address 0. Other games using only absolute device names never exposed this. | Fresh PC boot after the change read the BSAs instead of failing; the complete `rebase-vulkan-verify-v0` and `rebase-nearexact-census-v0` runs mount 236 entries and open all six official DLC packages. | No CVar. Registered last, after all named devices, so named prefixes keep priority. Writes stay read-only unless `allow_game_relative_writes` is set. |
| Named VFS mounts after startup | `sdk/src/filesystem/virtual_file_system.cpp` inserts named devices before the first empty-prefix fallback (`docs/patches/vfs-named-mount-priority.patch`; full note in the separate `handoff-vfs-mount-order.md`). | Once the fallback existed, a DLC device mounted later matched first and the fallback directory was searched for its synthetic path; `Downloads0:` returned `STATUS_NO_SUCH_FILE`. | `git apply --check` against the base tree; before: DLC ESMs not found; after: nine ESMs and 14 BSAs opened from six DLC packages on PC Vulkan and D3D12, and the menu was reached. | No CVar. Named devices keep their original relative order. |
| PC guest crash context | `sdk/src/system/xmemory.cpp` makes `DumpGuestCrashContext()` cross-platform: `VirtualQuery` page-state check before guest reads on Win32, and a Windows `CaptureStackBackTrace` with module-relative offsets (`docs/patches/guest-crash-context.patch`). | The dump was Switch-only. On PC an access violation gave only a host PC that could not be symbolized without the image base, which made the original boot blocker slow to find. | Triggered during FNV boot diagnosis; `llvm-symbolizer --obj=renut.exe 0x140<RVA>` resolved frames to generated `sub_<addr>` functions and source lines. | No CVar. Diagnostic only. Keep `0x140000000` image base in the note; Switch behavior is unchanged. |

## Setup issues that were fixed locally but need no base patch

- **Generated FFmpeg headers.** The earlier source copy lacked
  `libavutil/avconfig.h`, `config.h` and `ffversion.h`; the checked-in target
  base tree used for the rebase already has `avconfig.h` and `ffversion.h`.
  The durable base fix is still to `configure_file()` the platform header and
  generate `avconfig.h`/`ffversion.h` into the binary include directory
  instead of relying on local untracked files.
- **Machine-local script paths.** `tools/pc_env.bat`, `tools/cfg_host.bat` and
  `tools/build_host.bat` hard-coded one developer's VS, Python and checkout
  paths. This work used local edits only; a base fix should discover VS with
  `vswhere`, Python via CMake and use script-relative roots.
- **glslang prerequisite.** The app generates SPIR-V with
  `out/glslang/StandAlone/glslangValidator.exe`, which is gitignored. Build it
  first with `tools/build_glslang.bat`, or make it an ordered CMake dependency
  and fail configure with a clear message when it is missing.
- **Duplicate TOML keys from gap sweeps.** `pointer_fixpoint.py` / `gap_sweep.py`
  can append `"0xADDR" = { }` while `read_before_write.py --toml` adds
  `"0xADDR" = { share_registers = true }`; TOML rejects the redefinition. The
  FNV tree uses `tools/fnv_merge_overrides.py` to keep the richer definition.
  The base fix belongs in the scanners' insertion helpers or in a final merge
  pass, not in a game-specific script.
- **Katamari codegen config.** `app/renut_config.toml` carried Katamari's
  `non_volatile_as_local_keep` list and an `overrides.toml` include. Keep the
  universal keys in the base and ship per-game lists/overrides with the example
  port instead.

## Verification status

All three patched files are in the rebased PC and Switch builds. The VFS fixes
are exercised by every FNV run that reaches the DLC notices; the crash-context
change is diagnostic only. A fresh `git archive` export of target base tree
`556de1bf555abcd49e64437ab598e8a0ab8fb97d` was committed in a temporary
repository and `git apply --check` was run for all three patches:
`guest-crash-context.patch`, `vfs-named-mount-priority.patch` and
`vfs-relative-fallback.patch` all apply cleanly. No picture change and no
performance claim is made for any item in this note.
