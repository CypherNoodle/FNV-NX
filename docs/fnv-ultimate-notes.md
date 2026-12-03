# FNV-NX on the ultimate base — install and configuration notes

This page is part of the inventory phase of `docs/ultimate-rebase-plan.md`. It records the player install contract and
the configuration keys that must keep working when the port moves from the old base copy to
`renut_nx_ultimate_base` at `680dee40`. No build or run was performed for these notes.

## Install contract

There is no shipped FNV-NX release. The reference is the validated TU5 test install used with the PC Vulkan build and
the Ryujinx profile:

| Path | Meaning | Rebased build |
|---|---|---|
| `sdmc:/switch/fnv-nx/fnv.nro` | gameplay build, including PGO-optimized builds | Use this name for releases. |
| `sdmc:/switch/fnv-nx/fnv_pgo.nro` | instrumented training build | This build writes streams in `pgo/`. |
| `sdmc:/switch/fnv-nx/fnv.toml` | config for both NROs | To activate an alternate profile, save it under this name. |
| `sdmc:/switch/fnv-nx/deko3d_shaders.bin` | optional DKSH cache beside the NRO | Keep the name and the cache format produced by the base's current `tools/deko3d_variant_cache.py`. |
| `sdmc:/switch/fnv-nx/game_root/` | `default.xex` and the patched `default.xexp` | Keep the layout consumed by the current manifest and the TU5 patcher. |
| `sdmc:/switch/fnv-nx/update/`, `sdmc:/switch/fnv-nx/dlc/` | TU5 and the six official packages | Keep the recursive discovery and title-frame preservation behaviour. |

The base's `dist/switch/katamari-nx`, `katamari.toml` and PGO data are left behind. Base keys from other games keep
their names; the rebased build does not rename a player's line.

The base's CVar loader logs `Config: unknown cvar '<name>'` for a line that has no registered CVar
(`sdk/src/core/cvar.cpp`, `FinalizeInit`) and ignores it. A parse error is reported as `CONFIG NOT LOADED: ...` on
stderr and then in the log (port 193). A line being present in an old toml is therefore not evidence that it changes
behaviour.

## Key compatibility table

"Base CVar" is the definition at `680dee40`. "Rebased build" says what the grafted tree must do with an old line.

### Shared keys — read by both builds

| Key | Last FNV use | Base CVar / default at `680dee40` | Rebased build |
|---|---|---|---|
| `banjo_renderer` | `"renut"` in the console test profiles | `app/src/renut_engine/gpu/banjo_renut_select.cpp`, default `"native"` | Reads it. Keep `"renut"` in FNV profiles. |
| `renut_gpu_backend` | `"deko3d"` in the Ryujinx profile | `app/src/renut_engine/gpu/backend/backend.cpp`, default `"d3d12"` | Reads it. Keep `"deko3d"` for Switch/Ryujinx; PC chooses its own backend. |
| `renut_dlc_folder` | absolute path to the local `dlc_clean` folder in the PC launcher profile; default `"dlc"` on Switch | `app/src/renut_engine/dlc_install.cpp`, default `"dlc"` | Reads it. Keep the explicit absolute value **only** in the gitignored PC launcher/profile; player tomls use `"dlc"` or omit it. |
| `log_level` | `"info"` | `sdk/src/core/logging.cpp`, default `"info"` | Reads it. Keep. |
| `log_file` | absolute log path in the PC capture profile | `sdk/src/core/logging.cpp`, default `""` | Reads it. PC test profile only; never publish the path. |
| `log_file_writer` | `false` in the PC capture profile | `sdk/src/core/logging.cpp`, default `true` | Reads it. PC test profile only. |
| `banjo_cpu_profiler` | `false` in the packaged settings | `app/src/profiler/profiler.cpp`, default `false` | Reads it. Keep `false` in play profiles; enable for a profiling run only. |
| `banjo_show_fps` | `false` | `app/src/profiler/profiler.cpp`, default `true` | Reads it. Keep `false` for image comparisons. |
| `nfsmw_captura_cada_s` | `15` / `10` in capture profiles, `0` in play | `app/src/native/nfsmw_nativo_captura.cpp`, default `0` | Reads it. Keep `0` in play/A-B profiles. |
| `nfsmw_captura_max` | `40` / `30` / `18` in capture profiles | same file, default `20` | Reads it. Test-only. |
| `banjo_renut_ab_target` | `10` in `renut_ab.toml` | `app/src/renut_engine/gpu/banjo_renut_tuning.cpp`, default `0` | Reads it. A-B profile only. |
| `banjo_renut_ab_s` | `30` in `renut_ab.toml` | same file, default `4` | Reads it. A-B profile only. |
| `banjo_renut_game_gamma` | enabled for the accepted PC image step; **not set** in the current TU5 test profile or in `tools/package_tu5_console.py` | `app/src/renut_engine/gpu/backend/present.cpp`, default `false` | Reads it. Decision gate: add an explicit A/B before deciding whether the FNV play profile sets `true`. Do not change the base default silently. |
| `mnk_mode` | `true` in the PC capture profile | `sdk/src/input/mnk/mnk_input_driver.cpp`, default `false` | Reads it. PC keyboard testing only. |
| `masseffect_native_flat_identity` | `true` in the PC capture profile | `app/src/me/me_native_system.cpp`, default `false` | Reads it. PC performance/test profile. |
| `masseffect_native_fast_pair` | `true` | same file, default `false` | Reads it. PC performance/test profile. |
| `masseffect_native_raw_microcode` | `true` | same file, default `false` | Reads it. PC performance/test profile. |
| `masseffect_native_pm4_fast` | `true` | same file, default `false` | Reads it. PC performance/test profile. |
| `masseffect_notify_no_lock` | `true` | `app/src/me/me_ring_wait.cpp`, default `false` | Reads it. PC performance/test profile. |
| `masseffect_native_diag_reuse` | `false` | `app/src/me/masseffect/masseffect_native_draws.cpp`, default `true` | Reads it. PC test profile only. |
| `masseffect_nvk_cache_per_stage` | `true` | same file, default `false` | Reads it. PC test profile only. |
| `masseffect_native_indices_cache` | `true` | same file, default `false` | Reads it. PC test profile only. |
| `masseffect_native_dedupe_max_fingerprint` | `16384` | same file, default `0` | Reads it. PC test profile only. |
| `masseffect_native_compare_fast` | `true` | same file, default `false` | Reads it. PC test profile only. |
| `masseffect_native_fast_copy` | `true` | same file, default `false` | Reads it. PC test profile only. |
| `masseffect_native_fingerprint_mode` | `1` | same file, default `0` | Reads it. PC test profile only. |

These keys all have the same spelling in the old FNV tree and the target base. A rebased build reads them with no
translation layer; no compatibility shim is needed.

### FNV-only keys

These do not exist at `680dee40`. They are read only if their FNV source is grafted; otherwise an old line is ignored
with the base's `Config: unknown cvar` warning.

| Key | Last FNV use | FNV definition | Rebased build |
|---|---|---|---|
| `fnv_heap_code_noop` | `true` in console/Ryujinx and PC profiles | `sdk/src/system/function_dispatcher.cpp`, default `false` | Graft and keep `true` in the FNV test play profile; it is the documented mitigation for invalid indirect calls into the copied-code heap region. |
| `fnv_deko3d_expand_bgra_vertices` | `true` in one Ryujinx BGRA profile; `false` by default | `app/src/renut_engine/gpu/render/vertex_format.cpp`, default `false` | Graft as an opt-in A/B key only. Play profile omits it (native BGRA). No Switch result exists yet. |
| `fnv_dlc_unlock_packs` | never enabled | `app/src/renut_engine/dlc_install.cpp`, default `false` | Graft only if the hide list gains a real pack; the six supplied packs are not unlock-only, so this key currently has no effect. |
| `fnv_skip_dispatch`, `fnv_force_present`, `fnv_swap_resolve`, `fnv_log_r11` | diagnostics only, not in player profiles | FNV debug CVars / helpers | Do not ship a profile that sets them. Carry code only where a verified FNV path still needs it. |
| `fnv_preserve_resolved_depth` | tested and rejected | removed CVar | Not grafted. |

### Profiles written by the current packager

`tools/package_tu5_console.py` currently writes these three files:

| Profile | Keys beyond the common settings |
|---|---|
| `renut.toml` | `nfsmw_captura_cada_s = 15`, `nfsmw_captura_max = 40` |
| `renut_play.toml` | `nfsmw_captura_cada_s = 0` |
| `renut_ab.toml` | `nfsmw_captura_cada_s = 0`, `banjo_renut_ab_target = 10`, `banjo_renut_ab_s = 30` |

Common settings are `banjo_renderer = "renut"`, `renut_gpu_backend = "deko3d"`, `fnv_heap_code_noop = true`,
`log_level = "info"`, `banjo_cpu_profiler = false` and `banjo_show_fps = false`. The active Ryujinx profile also has
`fnv_deko3d_expand_bgra_vertices = true` and shorter capture counts; that is a diagnostic profile, not the play profile.
Reconcile the gamma key and the BGRA key above before making a new package.

## Grafts added after the conflict resolution

These were the remaining FNV-specific pieces from the modified-path audit. Each is one commit in
`docs/ultimate-rebase-plan.md`'s history and leaves the base's newer general code in place:

| Path | Graft | Why |
|---|---|---|
| `sdk/src/system/function_dispatcher.cpp` | `fnv_heap_code_noop` CVar, `FnvHeapCodeNoop`, and guarded invalid indirect targets | FNV copies code words into a guest callback table and calls them through `bctrl`; the old stack/callback dumps stay behind. |
| `sdk/src/kernel/xboxkrnl/xboxkrnl_io.cpp` | Drop `FILE_NON_DIRECTORY_FILE` only for `d:\` disc checks, plus bounded `.bsa`/`.esm`/`Fallout` open evidence | The VFS reports a directory where the console reports a device, which otherwise shows the dirty-disc error. The open lines are the DLC/TU5 mounting evidence. |
| `sdk/src/core/guest_memory_switch.cpp` | `MaterializeOwnProcess()` fallback when no hbloader handle exists | A direct NRO launch needs a real process handle for the guest-memory mapping SVCs; the console loader path is unchanged. |
| `sdk/src/system/xmemory.cpp` | PC-only `0x80000000` and `0x78100000` fixed mappings | FNV reads a string pointer below the XEX image and a CRT-committed range that the SDK leaves free on PC; console memory is already backed there. |
| `tools/renut_shader_dump.py` | `--data` unaligned shader-container scan | FNV's containers live in `shaderpackage.sdp` and the BSAs, not only in `default.xex`; no game data is added to the tree. |

`tools/fnv_pch_decls.py` was removed after this audit: it only restored declarations for the store-watch and
skip-dispatch diagnostics that are deliberately left behind. The base's `tools/renut_state_tables.py` reference-address
flags already cover FNV's evidence, so its count flags were not grafted.

## Post-codegen hot-copy lists

`app/src/cpu/hot/localized.txt` and `localized_bulk.txt` are now comment-only. The target base's lists are Katamari
profiles; FNV's validated tree had neither file. The first rebased post-codegen pass stopped at
`sub_82759C98 is not a generated function`: `tools/localize_native.py` requires every hand/list entry to exist in this
XEX, and that matrix-copy function is Katamari's. Emptying the lists keeps the base's generic localizer and the rest of
its post-codegen sequence, and matches the validated FNV build (no localized copies). The base's
`banjo_hand_natives.h` stays unchanged because `hand.txt` is already FNV's empty list: no native call is generated from
it.

## Generated-tree verification after the corrected post-codegen

The full `tools/post_codegen.py` pass then finished with `POST3_EXIT=0`. Its late steps report no localized copies
(`card_groups`, `vec_dp_merge` and `vec_const_fold` all see 0 copies), no Katamari `switch_goto` targets, and
`setjmp`/`longjmp` still listed as reasons not to rewrite registers (22 functions in each r1 proof). Three independent
checks are clean:

| Check | Result |
|---|---|
| `tools/direct_calls.py --check --gen app/generated` | `203907 direct calls present, 0 still convertible` (exit 0) |
| `tools/built_ptr_scan.py --image out/renut_image.bin --gen app/generated --overrides app/overrides.toml` | `0 candidates` (73,605 registered functions, 51,435 `.pdata` functions; exit 0) |
| `tools/pointer_fixpoint.py --image out/renut_image.bin --scratch out/ptrscan --dry-run` | one pass, 34,445 gaps, 16 candidates, 0 accepted; rejected as 14 `no code` and 2 `extends beyond its gap` (exit 0) |

The generator log's many `Unexpected float16_4 pack instruction` lines and its one unresolved conditional branch near
`0x825E9A70` are left as generator evidence: the corrected generated tree still registers every expected function in
that area (the new generator splits the old combined function at `0x825E9A64`, `0x825E9A78`, …) and the three checks
above pass. No hand edit to generated code was made.

Those scan numbers were from the earlier tree. After the 664 base-to-TU5 address remaps the scans were re-run and
appended under `docs/fnv-near-exact.md`: `built_ptr_scan.py` now lists 14 built-pointer candidates and
`pointer_fixpoint.py --dry-run` reports 55 candidates, 37 accepted and 18 rejected. Its accepted/rejected lists are
byte-identical to the validated TU5 pass in `out/ptrscan_tu5/pass1/`. None is added to `app/overrides.toml`: the
validated TU5 tree left them unregistered and no validated scene reached a call through one. The fresh outputs are
`out/ptrscan/final/` and `out/ptrscan/final-fixpoint/`.

## Isolated PC build dependencies and the Katamari movie hook

The first isolated PC configure hit two base build dependencies that are ignored binaries rather than source:
`app/thirdparty/reblue-XenosRecomp/thirdparty/dxc-bin/{bin,lib}/x64/*` and
`out/glslang/StandAlone/glslangValidator.exe`. The base tree has the CMake rules but omits the binaries, as does the
validated FNV tree. They are hard-linked here from the validated FNV tree (no copies, no tracked-file changes); the
620 Xenos shader containers in `out/renut_shader_dump` are hard-linked from that tree for the same reason. The build
regenerates its translated shader cache from them with the rebased base translator.

The first link then failed only on `sub_825944E8`, `sub_825945C0`, `sub_82594880`, `sub_825948D8`, `sub_82594988`,
`sub_825949E8` and `sub_82565A90`, all referenced by the base's `src/cpu/katamari_wmv_ffmpeg.cpp`. None is a function in
this XEX and the validated FNV tree had no movie hook. That source and its app-level FFmpeg link block were removed from
`app/CMakeLists.txt`; the SDK keeps its own FFmpeg libraries for XMA audio. This is a game-specific removal, not a
change to the shared movie hook source.

## TU5 patched-XEX codegen identity

The first rebased PC run failed at `XThread::Execute - No function registered at 82C66740` because the generated tree
came from the unpatched base XEX (`0.0.0.3`, `code=...82FD4950`, image `...83190000`). The validated FNV run generated
from ReXGlue's patched XEX (`default.xexp`, `0.0.5.3`, `code=...82FE1350`, image `...831B0000`): the patch shifts
guest functions by up to `0xDD50`, so base-address hooks name symbols the TU5 generator never emits.

The FNV-specific fix is one reason: make the rebase generate the same TU5 identity as the validated build. A hard link
to the validated `default.xexp` sits beside `app/assets/default.xex` (ignored game data, no copy); codegen therefore
sees version `0.0.5.3` and the TU5 function table. The 664 base→TU5 address pairs were derived mechanically from the
validated tree's own 62 equal-length FNV files, with zero ambiguous destinations, and applied once to the rebase's
tracked FNV address-bearing files (1,414 occurrences). The unchanged base/VFS/renderer code around those addresses is
untouched; only the numeric guest addresses and comments move.

`app/renut_config.toml` now includes the validated TU5-only `config/renut_funcs_tu5.toml` and
`overrides_tu5_audited.toml` instead of the base-XEX sweeps. The old `config/renut_funcs.toml` and `overrides.toml`
remain in the tree for the base analysis record; they are no longer codegen inputs. `config/renut_hooks.toml` keeps the
same three FNV hooks at their TU5 addresses (`822A84D0`, `822A943C`, `8255DC3C`). No generated file was hand-edited.

The first link then named twenty old-XEX `state.cpp` hooks. That file is longer in the base tree, so the equal-line address scan could not derive its map. Its 231 hook lines were matched to the validated TU5 `state.cpp` by the guest function they hook (`SetRenderStateHook<N>`, `GetRenderState_*`, `GetSamplerState_*`, `D3D_SetViewport`); 230 addresses moved to the TU5 entries and one was already correct. Two old addresses happened to be registered as unrelated TU5 functions, so they were retargeted as well rather than left to link and hook the wrong code. All 231 final hook addresses are registered in the regenerated `renut_register.cpp`; the newer base state code around them is unchanged.

The first Vulkan rebase run also printed `FNV_TEMP_VK_BIND` on stderr. That graft was an unbounded temporary trace from the FNV investigation, not one of the kept renderer findings, so it is removed here rather than carried into the rebase. The descriptor bind itself is unchanged.

## TU5 calling convention, v0 hand-over and setjmp/longjmp

`tools/cc_entry_census.py` first named 434 functions reading a vector register on entry; eight of those were pointer-reached and read `v0` or `v63`. Inspecting their first vector operations showed value-independent forms that the entry tool did not yet treat like `cc_exit_census.py`: `vxor vD,vS,vS` (including `vxor v59,v63,v63`), `vsrw v0,...`, and the float-estimate source forms. The entry tool now applies the exit tool's whole-destination and one-source rules. That leaves one real hit: pointer-reached `sub_82985970` reaches `loc_F0000002` with a branch that skips its earlier `vxor`/`lvx` and stores the incoming `v0` through `r6` (`stvx128 v0,r0,r6`). `app/config/scratch_vectors_read_on_entry.txt` lists `v0` with that reason; `reg_liveness` keeps `v0` live at every indirect call and the census ends `none`. The TU5 regeneration changed its count from 19,251 indirect sites / 619,417 register-sites omitted to 19,066 / 600,715, so 185 sites and 18,702 register-sites now hand `v0` over. The image hash remains `C0BC3164...17CA`; `direct_calls.py --check` still reports 0 convertible calls.

`tools/cc_exit_census.py` lists 105 of 43,699 indirect call sites reading an `EXIT_DEAD` register. `tools/cc_exit_reads.py` classifies all 105 as the same value-independent form, the debug trap `twi 31,r0,22` (106 reads counted because one site reaches it from two paths); `ppc_trap` only logs.

The FNV setjmp/longjmp pair survives the machine-copy passes. Both generated bodies are byte-identical to the validated TU5 tree: `sub_82C53B50` (setjmp, 461 lines, SHA-256 `c571b099...f80cb2d7`) and `sub_82C53740` (longjmp, 510 lines, SHA-256 `945c0fd3...83e4836c`). The regenerated tree still has 7 `ppc_setjmp` and 24 `ppc_longjmp` call sites, both addresses remain registered, `localize_native` made 0 copies, and both `r1_preserve` proofs still list 22 functions as `setjmp / longjmp` (left unrewritten).

The rebuilt PC verify run `rebase-vulkan-verify-v0` (180 s, Vulkan, guard on every call) confirms `0.0.5.3`, seven DLC packages, all 13 scripted presses, no `FATAL`, no unregistered function, `instruction forms self-check: 44534 of 44534`, and `0 differences` in generated-code self-checks, the r1 mirror (3,967,886,046 calls), and stack forwards (239,004 checks). The localized-copy lists are comment-only, so the native-copy comparison itself has 0 calls; the checks that run are all clean. Its late captures match the validated final5 opening state (mean absolute RGB difference 7.56/255 against `captura_016_0161s`).

## Switch fallback and BGRA play-profile decision

`app/CMakeLists.txt` keeps the base's Ryujinx fallback only as a shared
mechanism; the value is game-specific and is now FNV's
`/switch/fnv-nx/fnv.nro` for gameplay or `/switch/fnv-nx/fnv_pgo.nro` for
training. Ryujinx starts an NRO without argv, and with
the base Katamari value the rebased NRO read no config, reported
`--game_data_root was not provided` and never reached gameplay. The first
failed run's evidence is in `out/runs/rebase-deko3d-doc1`. hbloader on a console
passes argv, so that path is unchanged there.

`fnv_deko3d_expand_bgra_vertices` was carried as an opt-in diagnostic with no
Switch result. The rebased NRO now has one: on the same build and input script,
late Doc-scene captures are 8.96-12.20/255 from the validated frames with it
off and 0.92-1.02/255 with it on, with opening frames byte-identical either
way. The code default is unchanged; the isolated player `renut.toml` and
`renut.play.toml` set the key true so the shipped profile matches the validated
one. This is an emulator finding, not a console measurement.

## TU5 name-entry background on the ultimate rebase

The installed emulator NRO and the last output of `switch_ultimate`
had different hashes. The prior visual symptom also predates the
rebase. In the reference PC Vulkan capture, the keyboard backdrop
samples the room texture with UV at location 0. The corresponding
Ryujinx draw samples the same texture with uninitialized coordinates.

The rebased profile's 193-entry DKSH cache contains exactly the same
programs as the older cache for the name-entry pipeline
(VS `B666E5B7DB29B531`, PS `86FCF0630EEC2F0E`). Running those
programs through the shader translator from the installed Ryujinx
1.3.3 reproduced the failure without a live emulator. With alpha
test specialized to Always, output trim `65528` (DKSH key
`2a106a9fd33c8a46`) emits a fragment program with no UV input in
either SPIR-V or GLSL. Keeping the first target's alpha export
changes trim to `65520` (key `50a4d6b2bba7874e`) and restores
the input in both. The generic variants `dd9d0eab68f6b600` and
`b539232819d10d48` both retain UV.

The FNV deko3d draw and prebuild paths now retain this one alpha
export. The original render target and color write mask remain
in force, and the corrected specialized variant is already in
the verified cache. The capture script now targets the FNV
profile and keeps prior logs. The post-intro console fence stall
is a separate issue.

Full validation exposed a second problem upstream of the name-entry
draw. In `ultimate-keyboard-alpha-preserved`, frame 6388 event 7618,
the HDR room is intact before downsample. The embedded VS writes
TEXCOORD0 to location 4 while the downsample PS reads location 0.
The resulting 320x180 resolve and the later name-entry source are
flat; an alpha-only build still presents white in frame 8452.

The rebased generated GLSL package had an experimental location 0/4
swap in VS `B666E5B7DB29B531` and a location 4 input in PS
`86FCF0630EEC2F0E`. The other 617 shaders retained their normal
locations. Restoring the three declarations made those two GLSL
files byte-for-byte equivalent to the original TU5 GLSL source.
The normal shader packager rebuilt all 619 entries. The original
generated package and NRO were archived before replacing the local
generated package. The verified binary embeds GLSL package SHA-256
`c71cbde6fb060fe2d88e13c196a7da83aa401d08fcd68bab33d83cd70e85c7e4`.

Ryujinx Vulkan run `ultimate-keyboard-canonical` mounted TU5 and
opened all six DLCs. In frame 9110 with the keyboard open, draw 52
reads populated UVs at location 0, the source contains the blurred
room and the same room is visible in final presentation event 245.
The local rebase emulator profile uses this exact NRO (SHA-256
`4b8ab2b2cc02415270942af00f7c843ab50be7decfdaabf4d981181ccbb27d86`).
Eden remained active at the owner's request; this is visual
validation only. Native Switch and the post-intro fence stall
remain unverified by this run.

## TU5 deko3d startup cache and tutorial profile (2026-11-29)

The canonical NRO stayed at SHA-256 `4b8ab2b2cc02415270942af00f7c843ab50be7decfdaabf4d981181ccbb27d86`.
The previous 193-entry cache missed five UAM programs from the restored GLSL.
Their keys are `8afbfafa3dc1bbb4`, `34d6268f020f08b5`, `237995ed27b517cf`,
`e4b634573b9e4f0a` and `5f06015aa681c802`. The runtime appended all
five. The 198-entry cache SHA-256 is
`189b987f2f5ed612ae11ee107b541b83cf70770c64d6ea303c6af26f65a7fb03`.

In `out/emu_runs/ultimate-perf-warm`, the same NRO read all 198
entries and rebuilt the old index from its five appended entries.
It logged zero UAM compiles, zero render waits for UAM and zero
prebuild waits through the keyboard. TU5 `0.0.5.3` and all six
DLC opened. RenderDoc frame 8679 shows the room in the keyboard
background, with the UV input linked at location 0 at event 52 and
final presentation at event 245. The next startup,
`ultimate-perf-index`, loaded all 198 entries from the index and
walked zero records. Both runs used temporary diagnostic settings.

`tools/package_tu5_console.py --include-cache` now generates and
checksums the matching index when packaging a verified DKSH file.
The generated 3,248 bytes matched the runtime index byte for byte.
A package smoke test using that real cache and fixture game files
also checked every entry in the package checksum manifest.

The tutorial still produced Ryujinx's `GPU processing thread is too
slow` warnings with a warm cache. The full draw path handled all
immediate draws in the room. The device snapshot report shows 625–837
bytes kept per draw across the sampled transition, against a 12,896-byte
full snapshot. The separate draw-source report estimates full-copy
bytes from the number of immediate draws. The active snapshot deltas
already avoid most of those bytes. The emulated GPU timestamp
reports and the CPU stack samples identify work to inspect. Switch
frame time and the post-intro hardware fence require a native test.

The stack profile was symbolized against `app/out/switch_ultimate/renut`,
the ELF for this NRO. The base's bulk selector with `--min-samples 1
--merge` found 147 eligible guest functions. It excluded 83 small
functions, 26 tiny leaves and one timebase reader. The selection and
the 12 preview shards are under `out/emu_runs/ultimate-perf-warm`.
The selector's legacy label says “console samples”, but these are
Ryujinx samples. The preview read the finished generated tree, so
it did not have matching liveness data. Use the normal post-codegen
sequence and a PC guard run before enabling the candidate batch.

The final local package keeps the rebased NRO, TU5, six DLCs and
both shader-cache files. The player profiles preserve the verified
BGRA, gamma and button settings and turn off the libnx call counters.
`renut_play.toml` also turns off the per-draw diagnostics and timed
screenshots. Run `ultimate-perf-play` used that file plus only the
controller script. It again loaded 198 entries directly from the
index with zero UAM compiles or waits. Frame 8654 shows the room in
the keyboard backdrop. The comparison against frame 8679 had an
RGB mean absolute difference of 3.27/255 across the full image.

Earlier frame 7786 in that run presented a white image after the
intro. The room is visible in the HDR target before event 7766,
which writes white in the composited frame before scan-out. The
later keyboard backdrop is intact. The two timed control captures
were at different game frames, so they do not establish the cause
or duration of this white frame. GPU processing waits still appear
with the player profile.

## Native post-intro fault and SD reads (2026-11-29)

The native run loaded all 198 DKSH entries from the index and compiled
zero shaders. After the intro it submitted a batch of 784 GPFIFO
entries. The queue accepted the submission but a fence timed out
repeatedly, and deko3d reported a GPU fault after 1,949 submissions
with 1,946 known complete. The crash report's `2359-0001` symbolizes
to `dkQueueAcquireImage` through `Deko3DSwapChain::acquireTexture`
and `PresentLocked`. A texture header mismatch was logged around
the stall, but the binder already uses the recorded device fetch
constant in that case. The log does not identify the GPU command
responsible for the fault.

The console log has 67 slow reads of `FNVIntro.bik`, 65 consecutive
transitions and a 414.4 ms longest read. The standard 256 KiB window
admits at most 64 KiB and the movie requests 128 KiB. The opt-in
`fnv_io_bink_read_ahead` setting gives read-only Bink files a 512 KiB
window. It keeps the existing short-read, failure and low-hit-rate
fallbacks. Replaying the recorded movie ranges against the original
file gives 17 fills and 50 hits with byte-for-byte equality.

The matching Ryujinx movie intervals both contain 170 requests
and 20.8 MiB. The original path made 166 direct reads and two fills.
The targeted window made 43 fills, answered 127 requests already
in RAM and needed zero direct reads in the interval. These are file
path counters, not measurements of physical SD transactions or FPS.
The console range-cache had zero hits in 36 entries before the
fault, so the package disables exact-range caching and timed
captures. BSA and ESM retain their ordinary read sizes and window.
The console's largest slow-read totals are Textures BSA (11,067 ms),
Meshes BSA (6,173 ms), and FalloutNV.esm (3,988 ms). Those sums cover
the logged slow calls only, including calls on different threads.

The console profile with early sends keeps the same NRO and I/O
settings, and differs from the control only by
`banjo_deko3d_kick_submit` and `banjo_deko3d_eager_kicks`.
Both use the existing deko3d list boundaries. The Switch build
`7b4cbecadf0a2cd422d155b9800ab3f1f16ceadfa1c378b5fa92f2768792737c`
ran in Ryujinx as `ultimate-native-fault-candidate`. It logged 86
kick submissions across its reports and zero UAM compiles. TU5 and
all six DLCs opened. RenderDoc frame 9718 shows the room behind
the name keyboard and a matching location 0 at event 52.
A result from the native queue is needed to confirm whether the
earlier sends avoid the post-intro fault.

## Native retest and depth-resolve sampling (2026-11-29)

The next native log used the build with the movie read-ahead change.
All reports counted zero partial kick submissions, so that run did
not exercise the early-submit profile. The first room frame reported
three resolves into the 1280x720 D24FS8 destination `5600FE1C`,
followed by its first read of the packed words as RGBA8. The stall
started immediately after this transition. The driver finally
reported `FifoErrorIdleTimeout` and refused subsequent submissions,
including an eight-word retry. The `2359-0001` stack now ends in
`dk::detail::Queue::flush` through `SubmitAndAdvance`. This identifies
the queue failure without establishing which command caused it.

FNV's same-header branch in `BindTextureLocked` kept the depth
resolve alive but always sampled its own image, even when
`banjo_gpu_depth_words_view = false`. That branch now honors the
setting. The off path owns a separate single-level RGBA8 texture
with the resolve's dimensions and scale, updated through the
existing `CopyDepthWords` once per new resolve. It does not replace
the guest's depth destination. Both paths use views owned by the
images they sample and retire their descriptors with those images.

Switch NRO `4448379a0dd99d86decc7ed893be21240c658fca26efa8ad89cff33fcdaa48b6`
passed `ultimate-native-depth-copy-fixed` in Ryujinx with TU5 and
all six DLCs. On frame 6364 the runtime named the separate image of
`5600FE1C` after its third resolve. The complete run counted 161
copy binds and zero direct view binds. RenderDoc frame 7144 event
7083 copies a 1280x720 RGBA8 image, and all 3,686,400 bytes in the
source and destination were identical in replay. Frame 9461 shows
the room during name entry. The update includes a same-binary
control profile with the original view path for native testing.

## Native copy retest and independent GPU submissions (2026-11-30)

The next console run used the corrected depth-copy path. Its first
room frame (1672) named the separate image for `5600FE1C`. The logs
counted copies and zero direct views, and then repeated the same
784-entry submission and unsignalled fences. The driver ended with
`FifoErrorIdleTimeout` even after retries down to one eight-word
entry. Confined to this test, sampling the original image was ruled
out as a necessary condition for the stall. Splitting a submission
after the queue is already unhealthy did not recover it.

Two alternatives isolate independent parts of the transition.
`ultimate-no-depth-compression` changed only
`banjo_deko3d_depth_compression` to false, reported uncompressed
depth targets and zero hardware depth decompresses, and reached
the name-entry keyboard on Ryujinx.

Every native retest recorded zero partial submissions at guest
kicks. `fnv_deko3d_split_draws` uses the existing long-frame
submission function before recording the next draw at a configured
list size. This works without a guest kick. It defaults to zero
and is inactive outside deko3d. The diagnostic profile sets 128
and retains the failing run's depth-copy and compression settings.
The new NRO SHA-256 is
`1c5c2e53d5683a945e7c996548e27abc53a11f0b5f48216742891b87fe129d7b`.
In `ultimate-forced-split`, the log records three 128-draw
submissions before the first read of `5600FE1C`, then at least
256 splits through the tutorial. Both tests loaded TU5 and six
DLCs and opened the keyboard. RenderDoc frame 10138 shows the
blurred room in the keyboard backdrop on the split profile.
Frame 9841 from the no-compression run shows Doc Mitchell and
the lit room. The native driver timeout and Switch performance
remain unverified for both profiles.

## First HDR room GPU trace (2026-11-30)

The latest native run with compressed depth and 128-draw splits
reduced the largest GPU submission from 784 to 219 GPFIFO entries.
The first GPU fence still timed out at 06:32:23.610. The first
D24FS8 resolve appeared at 06:32:34.362 and the separate RGBA8
copy of its words was first sampled at 06:32:34.468. That copy
cannot account for the earlier stall. CPU-side I/O timing alone
does not explain the outstanding GPU work in that interval.

The optional `fnv_deko3d_trace_first_room` setting arms on the first
draw with an RGBA16F color target and D32F/S8 depth target. During
that frame it logs the ordered draws and the GPU fence results at
16-draw boundaries. It uses the synchronous command-list path
only while tracing that frame. The diagnostic package also turns
off depth compression and leaves the separate depth resolve copy
enabled. On a native retry, the first delayed or missing fence
can be matched to the preceding draw log and its shader hashes.

Ryujinx opened the TU5 name keyboard with all six DLC packages.
Frame 5600 logged 1,032 draws and all 64 traced GPU fences
signalled, with two seconds or more on several lists and a
maximum of 5,234 ms. No guest UAM compile was reported. The
same run still measured 725.88 and 570.24 ms per frame in
successive tutorial windows before the keyboard. Ryujinx's
Vulkan translation and capture overhead are part of that
measurement. The latest native log, independently, reports 8–11 s
of GPU time per submission after the queue stall, including a
window of only three SD reads taking 4.9 ms total.

For the independent CPU work, the archived one-millisecond
Ryujinx profile from `ultimate-perf-warm` yielded a preview of
147 eligible machine-localized FNV functions. The current list
has no enabled copies. The latest native log has watchdog stacks
and timing counters, but stack sampling is disabled, so it
cannot rank functions for hand-written replacements. The
147-copy batch needs the PC guard and coverage check before the
Switch build can take it.

The same-NRO 4x anisotropy run observed the requested cap and
submitted 20 traced lists. Ryujinx raised a NullReferenceException
while translating a texture descriptor after 19 lists completed.
The launcher also ended its capture when it detected a Ninja process
during a build-metadata query. The comparison is incomplete and
does not establish an improvement. The diagnostic profile keeps
the game's anisotropy. The separate cap profile changes only that
setting.

The SD log also reports real startup hitches. The two consecutive
22,020,096-byte reads of `Data/FalloutNV.esm` took 447.4 ms and
283.9 ms. The read-ahead window served 19,961 of 20,241 requests
from RAM in that first 15-second report. Exact-range reuse was
three reads in that interval, so raising the exact-range cache
would target very few of those requests. The existing startup
trace and preload path can be evaluated separately for the two
large reads and the texture archive reads.

The 147-copy PC guard probe compiled in isolation. It loaded TU5
and the six add-ons and ran the scripted opening, but logged no
calls compared against the originals. The generated code still
has 22,323 direct calls to 126 of those candidates across 227
translation units. Linking the hook objects alone cannot compare
those calls. An isolated retry has redirected the direct callers
of one sampled candidate, `sub_82D3FEF0`, through the normal
`direct_calls.py` pass, with the other generated lines unchanged.
Neither probe enables the batch in the installed PC or Switch
build.

### Native timing priorities for the next capture

At the first HDR room frame, two 7,744 KiB dedicated target
allocations took 9.7 ms and 68.2 ms. After the stall the GPU
reported seconds of work in intervals without further dedicated
target allocations. The symbolized watchdog shows the game thread
in `Drain` from the ring range hook and the render worker in
`nvFenceWait`. In the stalled windows with 0.0–0.1 fps, total
CPU use was 36–39% of one core. Stack sampling and the libnx call
counters were disabled in that capture.

The XMA worker took 170–225 ms of CPU per ten-second stalled
window, with zero decoding fallbacks on the requesting thread.
The existing idle-only wake option can be measured in an
audio-specific comparison with decode latency and underruns
recorded. The profiling configuration enables per-thread
sampling, libnx counters and timed memory and GPU reports.
The separate I/O trace records the startup access sequence,
including the large ESM reads, for a bounded preload test.

### Guarded PC verification from a new game

The isolated TU5 PC build finished linking. The first automated run
selected Continue, and its count flag bypassed the comparison guard.
The corrected run disabled counting, selected New and confirmed the
new-game prompt. It reached the opening room's DLC inventory notice.
All 147 localized copies ran. The last report recorded 64,816,313
completed comparisons with zero reproducible differences. It also
recorded 25 differences that did not recur on retry. Of 91,907,210
calls that could not be compared through return, 91,907,090 stopped
at matching stores before the comparison ended. The CPU batch is
still isolated from the Switch build.

## Native fence retest after skipping the intro (2026-11-30)

The console log identifies Switch build 82fde7e044, TU5 0.0.5.3 and
198 indexed DKSH cache records. With first-room tracing off, the
test reproduced the black screen. At 14:01:13.658 the renderer sent
its first 128-draw split (219 GPFIFO entries). The first two-second
fence warning followed at 14:01:15.679, before the depth resolve at
14:01:26.383 and first read of its separate copy at 14:01:26.486.
Later fences repeatedly waited at least 16 seconds. The worst
reported interval had 0.02 game FPS and 10,722.91 ms of GPU time
per completed timed interval. Another zero-FPS window had just one
SD read taking 4.5 ms. No UAM compiles or blocking cache waits were
reported in these windows.

The missing optional Fallout INTRO Vsk.bik lookup also occurs in
the Ryujinx trace that reached name entry. The native timing places
the stall in the initial room submissions after skipping the movie.
The first 16 draws in the reference Ryujinx trace use two shader
pairs and target the same 1280x720 color and depth surfaces logged
on Switch. A native trace is needed to attribute the wait to a
specific draw group or an earlier operation queued with it.

The follow-up overlay enables first-room tracing on the same NRO.
Its TOML parses identically to the default except for the trace flag,
so the change is confined to recording and synchronizing groups of
16 draws during the first HDR frame. This profile changes submission
timing and is for diagnosis. Native results are pending.

### First-room trace on hardware

The 17:13 console run loaded Switch build 82fde7e044 and traced room
frame 1133. All 31 logged 16-draw submissions signalled. Their waits
totalled 35.65 s with a median of 146.4 ms and a maximum of 6,638.4 ms.
Several batches with vertex shader 55450C and pixel shaders A445FD
or 844BAE took seconds, with other batches using the same shaders
completing much faster. For example, lists 1227 and 1229 used the same
shader pair with comparable index counts and took 6,435.5 and 35.9 ms.
The trace also records 15 draws after the final timed 16-draw batch.

The console continued processing frames at 0.02 to 0.04 FPS. The
queue reported an error at 17:16:08.570. The crash stack in the
matching ELF leads from PresentLocked through acquireTexture to
dkQueueAcquireImage. That is where the queue error surfaced in
presentation. The log does not identify the first faulty command.

The next hardware comparison uses the same NRO and trace profile
with the anisotropy cap set to 4x. The baseline used the game's 8x
filtering for 245 samplers. The control tests whether lowering
texture sampling cost reduces the fence delays. Its result is
pending, and image quality may differ.

### Native 4x filtering comparison

The 17:22 run used the same build and set the anisotropy cap to 4x.
The sampler summary still counts the guest's requested 8x values.
The cap is applied to the host sampler descriptor after those
counters are recorded.

All 511 draw descriptions match the prior native trace. Across
the same 31 batches, total fence waits went from 35,646.9 ms to
35,262.9 ms (1.08% lower), and the peak went from 6,638.4 ms to
6,575.8 ms. Paired batch timings have a correlation of 0.999996.
The game still reported 0.03 FPS and never opened the keyboard.
No crash report was captured in this run.

The next control restores the game's default anisotropy and changes
only the hardware depth-culling flag (Zcull) relative to the original
trace. The same NRO and depth-testing configuration are used.

### Zcull-off hardware comparison

The 17:29 run reported Zcull off, with the game's filtering. The
same 31 first-room fences completed in 35,329.8 ms total and the
longest took 6,575.8 ms. Later intervals measured 0.02 to 0.05 FPS.
At 17:33:35.396 the queue reported an error, with no usable fault
address in the driver report. The crash had the same swapchain
acquisition stack as the initial trace.

Two opt-in trace settings permit one draw per submission and a
trace continuing into following frames. Their defaults preserve
the previous one-frame, 16-draw trace when tracing is enabled.
The narrow submissions serialize rendering and change timing.
The purpose is to associate the delay with a smaller amount of
GPU work and record the following room frame.

### Plume presentation and UAM cache audit

The native crash points to dkQueueAcquireImage. PresentLocked
reported the deko3d device loss but discarded the return value
before acquiring a swapchain image. It now returns when the
deko3d queue is already lost, and checks again after any staged
present finishes. This handles the secondary abort without
repairing the GPU queue or the stall that preceded it.

All 198 DKSH records in the distributed cache passed the container
check. The archived GLSL matches cached default entries for vertex
shader 55450CAF0312902C (2,304 bytes DKSH) and fragment shaders
A445FD7CDD438E57 (207,360 bytes DKSH) and 844BAE2F60C5E50D
(549,632 bytes DKSH). Both large fragment sources use a loop over
Xenos control-flow cases. The logs reported no live UAM compiles
during the stall. The cache identifies the default programs;
the variant log is needed to check the specialization alongside
the narrow draw trace. The compiled size alone does not identify
the cause of the native slowdown.

Decoding the three default programs from the distributed DKSH
cache showed 176 instructions and no scratch operations for the
vertex shader. The two fragment shaders use 255 registers each:
19,400 / 51,484 static instructions, of which 14,252 / 42,406
are scratch loads and stores. These counts are static and do
not measure which paths the hardware ran.

The guest bytecode for the two fragments has a predicated skip
around a straight-line loop body and one predicated back edge
(9 to 6 and 14 to 10). The recompiler rejects backward jumps
in the structured path, so each full fragment fell back to a
program-counter dispatch loop. Preserving those finite-control
loop shapes in the translation is a candidate for reducing
register spills. Shader semantics and the hardware stall still
need verification before replacing the cached fragments.

### Switch lighting shader build, 30 November 2026

XenosRecomp now recognizes a forward conditional guarding a straight-line EXEC
body with a predicated back edge to the first EXEC. It emits a guarded do/while
and retains the existing fallback for unsupported control flow. Two observed
first-room fragment programs were regenerated. The other 617 entries in the
embedded table were compared with the previous table and match.

| Fragment | Maxwell instructions, before / after | Registers | Scratch loads and stores |
| --- | ---: | ---: | ---: |
| A445FD7CDD438E57 | 19,400 / 507 | 255 / 35 | 14,252 / 0 |
| 844BAE2F60C5E50D | 51,484 / 670 | 255 / 39 | 42,406 / 0 |

A desktop OpenGL comparison of the old and new GLSL tested 12,800 pixels,
including four specialization states per shader. Discard masks agreed and
the maximum absolute channel error was 1.1920928955078125e-7.
The local TU5 package contains the verified embedded table and 234 DKSH
cache entries. NRO SHA-256:
`99bd355be3740569df0423ad083fadaabfdbe891cbb4fa3272a06b4f4f2efaac`.

The initial instrumented Ryujinx run loaded all 234 cache entries and opened
FNVIntro.bik. Ryujinx then terminated with a host stack overflow while its
invalid-memory handler recursively tried to read a guest thread name.
That run did not validate the first room. Console FPS and queue stability
require a new hardware measurement.

Repeating the embedded NRO test without RenderDoc produced the same host
thread-name stack overflow near video open. In a separate control run the
archived first-room executable played the video and accepted the skip.
For the native test, the SD folder pairs that executable (SHA-256
`c56415e81b7193c0143668832d796734f06674b0c58e3e2d8c1d4ff5a3e8913a`)
with the new v1 GLSL package beside it and the 234-record DKSH cache.
The loader gives the external v1 table priority. The embedded executable
and its symbols are archived separately. Both executables and both shader
artifacts remain available for diagnosis.

Run 025 missed the down press and was excluded. For run 026, the input
script held Down for 0.4 s at 111 s. The highlighted “Nueva” row and the
“¿Comenzar una partida nueva?” prompt were both observed. The skip led to
the in-game Classic Pack inventory notification.

Run 026 rendered Doc Mitchell seated in the room after the video skip. The guest then requested the Switch name keyboard (XamShowKeyboardUI). The emulator displayed 23.60 FPS in one observed room frame. This is a single emulator sample. Native performance and keyboard background correctness remain unverified.
