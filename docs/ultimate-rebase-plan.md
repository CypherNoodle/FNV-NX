# Ultimate-base rebase plan for FNV-NX

Status: **base tree imported, FNV graft not started**. The base snapshot commit `85c4bf4d` is byte-for-byte the upstream
tree at `680dee40`; the planning docs are restored in a separate documentation graft. No FNV game code has been moved,
and no code generation, build, console or emulator run has been performed. The validated `master` checkout,
`out/tu5-work`, and both base copies are untouched. All work is in the isolated `ultimate-rebase-plan` worktree.

## Checkpoints and inputs

| Item | Value |
|---|---|
| Original port | FNV-NX `master` at `41381453daccea52aee07f6d985742edb3e991e5` |
| Rebase worktree | sibling worktree on branch `ultimate-rebase-plan`, branched from `master` at `41381453`; base snapshot `85c4bf4d`, then documentation graft only |
| Local base used by the original port | `dcd7e2907a7ce84d9cfcf28e657d96624aa69d45` (2026-11-03), read-only |
| Target base | `renut_nx_ultimate_base` `680dee40e2743782f9384b53e0bc052a137c43cc` (2026-11-24), read-only |
| Behaviour reference | the validated TU5 PC Vulkan build and captures at `master`; there is no shipped release NRO |
| Game | Fallout: New Vegas, title ID `425307E0`, media ID `4AC955AA`, XDK `2.0.11626` |
| Concrete local paths | gitignored `out/local-inputs.txt`; never committed |
| Console | no address or approval; every console step stays deferred |

The method is the upstream `docs/rebasing-a-port-prompt.md`: a full rebase, not a merge. The new branch starts as the
base's whole tree and only game-specific work is grafted back with one reason per piece.

## Inventory counts and evidence

Tracked-file inventories were generated from `git ls-files -s` (blob hashes, so no working-tree noise) into the
gitignored `out/rebase-inventory/`:

| Comparison | Added | Removed | Modified |
|---|---:|---:|---:|
| FNV vs the old local base `dcd7e290` | 14 | 259 | 72 |
| FNV vs the target base `680dee40` | 19 | 1,006 | 307 |

Of the 72 paths FNV modified against the old base, **71 were also changed by the newer base**. The only FNV-modified
shared path the newer base did not change is `docs/progress-log.md`, and even there the base has its own history at that
path, so the FNV entries must be merged into the base's file rather than replacing it. This is why a three-way "FNV file
wins" merge is wrong: every shared file starts as the base's current form and receives only FNV's verified lines.

The full name lists are `fnv-added-vs-old.txt`, `fnv-removed-vs-old.txt`, `fnv-modified-vs-old.txt`,
`fnv-added-vs-upstream.txt`, `fnv-missing-vs-upstream.txt`, `fnv-modified-vs-upstream.txt` and `modified-overlap.txt`
under `out/rebase-inventory/`.

## Lineage

FNV-NX was created from a **copy** of the old ultimate base at `dcd7e290` without that repository's history; its first
commit records the import and removes Katamari data. The target base's README, credits table and `docs/ultimate-fixes.md`
contain no Fallout/FNV work. Nothing from FNV-NX needs to be de-duplicated against a base port of the same game. Most of
the apparent FNV "changes" are the old base plus FNV's game layer; the target base has moved on through ports 253-283.

## A. Graft: game-specific pieces, one commit each

| Piece | Files / lines to carry | Why it is needed |
|---|---|---|
| Game identity and code generation | `app/renut_manifest.toml`, `app/renut_config.toml`, `app/overrides.toml`, `app/config/renut_funcs.toml`, `app/config/renut_hooks.toml`, `app/config/renut_crt.toml`, evidence comments in all of them; gitignored `out/tu5-audit/{hook_candidates,loading_hooks,address_candidates}.tsv` | The generator must know this XEX, its 11626 hooks, function starts, switch tables, setjmp/longjmp pair and verified overrides. Keep `non_volatile_as_local = false`, `elide_lr_stores = false`, `fnv_heap_code_noop = true`, FNV `setjmp 0x82C47400` / `longjmp 0x82C46FF0`, and only override remaps whose bodies were checked instruction-for-instruction. |
| Game layer sources | new `app/src/fnv_keys.cpp`, new `app/src/fnv_loading.cpp`, FNV lines in `app/CMakeLists.txt`, `app/src/renut_app.h` | Keyboard/display-sync stubs, loading-frame publication and the game-root fallback exist for FNV alone. Carry `FNV_RENUT_RENDERER=1` to both `renut` and `banjo_renut_gpu`; a renderer-only define left the FNV draw paths dormant. |
| Title Update 5 and DLC | FNV lines in `app/src/renut_engine/dlc_install.cpp`, `sdk/src/filesystem/virtual_file_system.cpp`, `sdk/src/kernel/xam/{xam_content,xam_enum,xam_ui}.cpp`, `sdk/src/system/{runtime,content_manager}.cpp`, `tools/package_tu5_console.py` | The validated run needs the six official packages, recursive discovery, the TU5 title frame preservation, licenses and the patched `default.xexp`. The base's generic DLC/VFS work (port 265 in particular) stays; only FNV's discovery and TU5 lines are reapplied. |
| XDK 11626 renderer findings | FNV lines in `app/src/renut_engine/gpu/{backend,d3d,guest,render}/*`, `app/thirdparty/plume/{plume_deko3d,plume_vulkan}.*`, `app/thirdparty/reblue-XenosRecomp/XenosRecomp/{shader_common.h,shader_recompiler.cpp}`, `app/src/me/banjo_renderdoc.cpp`, `app/thirdparty/uam/mesa-imported/codegen/nv50_ir_peephole.cpp` | Verified device/command-buffer offsets, XDK tiling extents, packed-depth sampling, BGRA vertex attributes, entry-point clearing, gamma ramp at `0x3B70`, presentation/ring-wait hooks and the TU5 shader workload fixes. Base's newer renderer form is the file; these are the only lines copied onto it. |
| Audit/post-codegen tools | new `tools/fnv_device_offsets.py`, `tools/fnv_merge_overrides.py`, `tools/fnv_remap_hooks.py`, FNV's `--data` scan in `tools/renut_shader_dump.py` | They reproduce the verified generated tree and shader evidence. The `fnv_pch_decls.py` pass, the `post_codegen.py` call, the state-table count flags, the store-card watch and the PCH comment are left behind with the diagnostics they served; port 224 and later base post-codegen work wins. |
| Notes and evidence | new `docs/fnv-notes.md`, `docs/fnv-port-prompt.md`, `docs/fnv-renderer-map.md`, `docs/status.md`, console RC breakdowns, FNV entries appended to `docs/progress-log.md`, gitignored validated runs under `out/tu5-work/out/tu5_runs` | Keeps the decisions, rejected variants and run evidence auditable without copying game data. |
| Player install contract | `docs/fnv-ultimate-notes.md` (this branch), profiles made by `tools/package_tu5_console.py` | Existing installs use `switch/fnv-nx/renut.nro`, `renut.toml` and the cache beside it; the rebased package must not rename them. See the key table there. |

### Shared-path graft map

The 72 FNV-modified shared paths start from the base's file in every case. Grouped by purpose, with the reason for
reapplying only FNV's lines:

- **Codegen/config:** `app/renut_config.toml`, `app/overrides.toml`, `app/config/{hot_edges,hot_functions,locals_optout}.txt`,
  `app/config/renut_{crt,funcs,hooks}.toml`, `app/indirect_promotions.txt`, `app/src/cpu/hot/hand.txt`,
  `tools/post_codegen.py`, `tools/store_cards.py`, `sdk/resources/templates/codegen/pch_h.inja`,
  `tools/renut_state_tables.py`, `tools/renut_shader_dump.py`. Evidence-backed FNV addresses and decisions only.
- **Build/host:** `app/CMakeLists.txt`, `README.md`, `tools/{build_host.bat,build_pc.bat,cfg_host.bat,pc_env.bat,run_pc.ps1,run_ryujinx_rdc.ps1}`.
  FNV source list, define propagation, Vulkan/PC host paths and capture switches; base build logic, host tools and README win.
- **Game layer and TU/DLC:** `app/src/renut_app.h`, `app/src/renut_engine/dlc_install.cpp`,
  `sdk/src/filesystem/virtual_file_system.cpp`, `sdk/src/kernel/xam/{xam_content,xam_enum,xam_ui}.cpp`,
  `sdk/src/system/{runtime,content_manager}.cpp`. FNV root/DLC/TU5 lines only.
- **Renderer, XDK and shaders:** `app/src/renut_engine/Fps.h`, `app/src/renut_engine/gpu/backend/{present,queued,video}.*`,
  `app/src/renut_engine/gpu/d3d/{d3d.h,d3d_native.h,d3d_native_state.cpp}`,
  `app/src/renut_engine/gpu/d3d/hooks/{device,draw,resource,shader,state}.cpp`,
  `app/src/renut_engine/gpu/guest/{command_buffers.cpp,resources.h}`,
  `app/src/renut_engine/gpu/render/{draw,texture_layout,textures,ui_scale,upload_ring,vertex_format}.*`,
  `app/src/me/banjo_renderdoc.cpp`, `app/thirdparty/plume/plume_{deko3d,vulkan}.*`,
  `app/thirdparty/reblue-XenosRecomp/XenosRecomp/{shader_common.h,shader_recompiler.cpp}`,
  `app/thirdparty/uam/mesa-imported/codegen/nv50_ir_peephole.cpp`. Verified FNV lines only.
- **Diagnostics that remain game-specific:** FNV lines in `sdk/src/system/{function_dispatcher,xmemory}.cpp` for the
  heap no-op mitigation and direct-launch fallback. The local crash dump, personal path and old watches are left behind;
  ports 282-283's crash reports win.
- **Evidence:** `docs/progress-log.md` FNV entries merged into the base's log. All other FNV docs are new paths.

`app/src/cpu/hot/banjo_hand_natives.h` is not in the graft: FNV's copy is the base's file with the hand natives removed
and three enum values kept. The target base already has those enum values and its hand natives, so the base file wins
unchanged.

## B. Base already has: left behind

The target base's tree is the project from now on. Leave behind FNV's older copies of shared files, including:

- Ports 253-283: generic DKSH variants, compile-thread/core layout, dynamic resolution, memory governor and crash
  reports, VFS index and DLC-in-place work, render-thread rounds, DKSH index, audout retries and abort reports.
- `docs/ultimate-fixes.md`, `docs/off-by-default.md`, `docs/rebasing-a-port-prompt.md`, `tools/ult_port_sync.py`, the
  FFmpeg generated-header fix (base has generated headers in `sdk/thirdparty/FFmpeg/`), image and SDK fixes. The old
  `sdk/thirdparty/ffmpeg-overlay/{avconfig,config,ffversion}.h.in` files are not grafted.
- The `MASSEFFECT_AUTO_INPUT` harness in `sdk/src/input/mnk/mnk_input_driver.cpp`: it is already present at the old base
  and target base. Only the local `out/tu5-work/start_tu5_test.ps1` passes the proven timeline; it is not grafted.
- Base build fixes for host paths, PGO profiles, RenderDoc bindings and diagnostic tools. Take them in their newer form.
- All generic renderer, kernel, VFS, XAM and debugger work that the target base has in a later form.

## C. Deliberately not grafted

- The Katamari layer: `app/src/katamari_keys.cpp`, its hooks/lists/natives, `dist/switch/katamari-nx`, `pgo/`,
  `pgo-inplace/`, `tools/make_katamari_tomls.py`, Katamari shader records and tomls. They are removed from the base tree
  as part of the first graft commit, not copied from FNV's deleted-file list.
- Local-only crash/diagnostic code in `sdk/src/system/xmemory.cpp` (including the hard-coded home path), store watches,
  `KEYWATCH` / `CACHEWATCH` / `OUTWATCH` / `ASYNCWATCH` and old RenderDoc probes. Ports 282-283 supply crash reporting.
- Experimental Ryujinx shader/cache variants (fragcoord, fragall, unconditional fragcoord, `KEYWATCH` key changes).
  No fragcoord variant ships until a capture proves the `(79,68,49)` room backdrop returns.
- Doubtful hook/opcode-only candidates and the disabled widescreen block.
- Untracked `fnv-nx/tools/*.ps1` user scripts, PC-format saves, generated code, shader dumps and cached NROs.
- Any off-by-default key that has not passed its own A/B or census.

### Final disposition of unchanged shared paths

After the grafts, these FNV-modified paths remain exactly as the target base has them:

| Paths | Reason |
|---|---|
| `app/src/cpu/hot/banjo_hand_natives.h` | FNV's copy only removed hand natives and kept enum values the base already has. |
| `app/src/renut_engine/gpu/backend/video.h` | The base's `NoteGameGamma(const uint8_t *, bool)` already carries the piecewise flag; the conflict resolution was a no-op. |
| `app/src/renut_engine/gpu/guest/command_buffers.cpp` | The base's generalized last-chunk `static_assert` supersedes FNV's 32-byte-only form. |
| `README.md`, `tools/build_host.bat`, `tools/build_pc.bat`, `tools/cfg_host.bat`, `tools/pc_env.bat`, `tools/run_pc.ps1`, `tools/run_ryujinx_rdc.ps1` | Newer base build/host logic and machine-local paths win; the proven user scripts stay untracked. |
| `sdk/resources/templates/codegen/pch_h.inja`, `tools/post_codegen.py`, `tools/store_cards.py` | They only served the store watch and skip-dispatch diagnostics left behind above. `tools/fnv_pch_decls.py` was removed for the same reason. |
| `sdk/src/kernel/xboxkrnl/xboxkrnl_memory.cpp`, `sdk/src/kernel/xboxkrnl/xboxkrnl_video.cpp` | Low-noise one-shot diagnostics with no game effect; the base's crash and IO reports remain. |
| `sdk/thirdparty/CMakeLists.txt` | The base carries generated FFmpeg headers; the old configure-time generation and its `.h.in` files stay behind. |
| `tools/renut_state_tables.py` | The base already has reference render/sampler address flags, with counts matching FNV's evidence. |

## Player install compatibility

See `docs/fnv-ultimate-notes.md` for the full key table. The install contract is:

- `sdmc:/switch/fnv-nx/renut.nro`
- `sdmc:/switch/fnv-nx/renut.toml` — the only toml the NRO reads; `renut_play.toml` and `renut_ab.toml` are profiles
  copied over that name.
- `sdmc:/switch/fnv-nx/deko3d_shaders.bin` — optional cache beside the NRO.
- `game_root/`, `update/` and `dlc/` beside them.

The base's `katamari-nx`/`katamari.toml` names are not adopted. Base keys from other games are not renamed silently;
unknown lines are ignored with `Config: unknown cvar '<name>'` (base `sdk/src/core/cvar.cpp`, `FinalizeInit`).

## Modules and generated tree

`app/renut_manifest.toml` has one entrypoint and no `[[modules]]` table: code generation is a single flat tree. Run the
base's full `tools/post_codegen.py` once on that tree (a generator "up to date" run writes nothing; use
`rexglue codegen --ignore-stamp` when fresh text is needed). Verify that `pointer_fixpoint` and `direct_calls` see every
registered function. If a future manifest adds a second XEX/DLL, revisit this decision before generating.

## Execution phases and gates

0. **Inventory (this document).** Done. No FNV code moved.
1. **Base tree first.** Done: commit `85c4bf4d` has the exact upstream tree at `680dee40` (`556de1bf...`, 24,255 files);
   `git ls-files -s` matches the upstream index, including tracked PGO `.gcda` files and generated FFmpeg headers.
   `docs/ultimate-sync.md` records the import. Later base ports come in with
   `tools/ult_port_sync.py --range 680dee40..<new base commit>` once the FNV grafts are settled.
2. **Graft in small commits.** Copy the added FNV-only files; reapply the 72-file FNV delta onto the base files with
   three-way patches, resolving every conflict as "base form + only FNV's verified lines". Remove the Katamari/PGO/dist
   layer in the same phase. One logical piece per commit, with the reason from section A.
3. **Code generation and PC.** Fresh `tools/codegen.ps1`, full `tools/post_codegen.py`, PC build to gameplay with TU5
   and six DLCs, `tools/run_pc_verify.ps1` at 0 differences, `tools/built_ptr_scan.py`, and a PC run to the Doc Mitchell
   opening state. Record every fix in `docs/fnv-ultimate-notes.md`.
4. **Calling convention.** `tools/cc_entry_census.py` / `tools/cc_exit_census.py`; entry must be none and every exit read
   value-independent. Verify the FNV setjmp/longjmp pair survives the machine copies.
5. **Switch and Ryujinx.** Done: built the NRO with FNV's shader package and DKSH cache, ran it in an isolated Ryujinx
   profile with junctions for game files, and compared captures by picture, not wall-clock. The argv-less fallback was
   corrected to FNV's path; `fnv_deko3d_expand_bgra_vertices` got its own on/off A/B before the player toml enabled it.
6. **Not-exact censuses.** Done on the PC build for the reachable scripted path through the title, DLC notices,
   menu, New Game and the Doc Mitchell interior: 23 ten-second windows in `rebase-nearexact-census-v0`, with
   numbers, sites and verdicts in `docs/fnv-near-exact.md`. CG-13 was re-run after the final address remaps. The
   no-census forms (`BLUR_NX_R1_ASSUME`, ABI trust, frame elisions, `-fno-trapping-math`) remain off with their
   reasons recorded. Inventory/Pip-Boy, the keyboard backdrop and a longer walk outside were not part of this
   scripted window; any later codegen change requires another CG-13 run.
7. **Hot functions and PGO.** Check FNV's hot lists against the base's machine copies; optimise only what the censuses
   and profiles sample. Old PGO profiles do not fit the new tree. Leave it ready for a fresh instrumented build.
8. **Package and handoff.** Done: `out/final-handoff` has the NRO/toml/cache package under the player folder and
   names above, ELF/map/source snapshot, play/A-B tomls, frame-matched evidence and a handoff for general fixes. The
   progress log and `docs/final-report.md` record PC, emulator and package status, census results, what was measured and
   what needs a console decision. No game data or built artifact is tracked.

## Rules carried through

Pixel-identical by default. Remove work rather than moving it to another thread or core. One build and one emulator run
at a time; no build during an emulator run and no source edits during a build. Check free disk space before
codegen/build/package steps. Never publish game data or personal paths, and commit locally as
`CypherNoodle@users.noreply.github.com`. Nothing was pushed until the user explicitly authorized a final push of
`ultimate-rebase-plan`; no game data, built artifact, generated source or source snapshot was pushed. Console work requires explicit permission and only touches
`sdmc:/switch/fnv-nx`.

## Open items / decisions deferred

- No shipped release NRO: the reference is the validated TU5 PC Vulkan build and its captures on `master`.
- No console address or approval: all console measurements and the release-vs-rebase A/B are next steps only.
- The Ryujinx keyboard backdrop remains a documented emulator-path defect; no pixel-changing workaround is adopted.
- Native Switch validation has not been performed; the rebased NRO is validated in Ryujinx only.
- `banjo_renut_game_gamma` still needs an explicit play-profile decision. `fnv_deko3d_expand_bgra_vertices` now has
  Switch A/B evidence and is enabled in the isolated player toml; its code default is unchanged.
- The absolute PC `renut_dlc_folder` value stays in the gitignored PC launcher/test profile only, never in a player toml.
- The local handoff package is assembled; the only remaining decision is whether to authorize native console work.
- The shipped player TOMLs set `input_xbox_layout = false` (Switch face buttons by letter), a profile-only change made
  after the recorded runs; no run with the letter mapping has been recorded.
