## Fallout NX Port Progress

### Identity
- Title-ID: 425307E0, Media-ID: 4AC955AA, XEX v0.0.0.3, XDK 2.0.11626
- Image range: 0x82000000–0x83190000

### Codegen config (the deciding fix)
- `non_volatile_as_local = false` and `elide_lr_stores = false` (Alice's working config)
- Without these, FNV's codegen elides XDK __savegprlr/__restgprlr helpers, causing r1/r31 corruption
- Alice avoids this by keeping helpers; FNV was turning them into C++ locals incompletely

### Root cause summary (chronological)

1. **`0x40990008` crash** — state tables repointed from Katamari to FNV (`0x8302F3D0`/`0x8302F890`)
2. **Low-memory `0x78A00000` crash** — committed guest region `0x78100000..0x79100000`
3. **`0x2100025C` access violation** — clobbered r31 from leaf write-backs; fixed by `non_volatile_as_local = false`
4. **Guard page fault loop** (3688 occurrences) — stack-top sentinel; guard page restored
5. **`0x656AB504` crash** — structured pointer access after `0x21000000` region commit; resolved
6. **Draws dropped** — `DeviceDeclarationLocked` gated on `Video::GuestDevice()` which is 0 in FNV (CreateDevice unhooked); fixed by removing the gate
7. **FATAL null-call at 0x57B** — callback global at `[0x82FFFA68]` is 0; callback `sub_822A7F48` not invoked (or writes 0)

### Key files modified
- `app/renut_config.toml` — `non_volatile_as_local = false`, `elide_lr_stores = false`, `fnv_heap_code_noop = true`
- `sdk/src/system/xthread.cpp` — restored upper guard page in `AllocateStack`
- `sdk/src/system/xmemory.cpp` — removed spurious blank line
- `tools/post_codegen.py` — removed `fnv_helper_regs.py` call; added `fnv_pch_decls.py` run
- `tools/fnv_pch_decls.py` — new file: restores hand-added PCH declarations
- `app/src/renut_engine/gpu/render/draw.cpp` — call `DeviceDeclarationLocked(device)` without GuestDevice gate
- `tools/find_cb_refs.py`, `tools/find_cb_refs2.py` — debug scripts (untracked)

### Current status (2026-11-19) — VERIFIED RUNNING
- Full rebuild done (build_rebuild2.log, BUILD_EXIT=0) after adding `fnv_heap_code_noop = true`.
  Build note: `out/build_final.bat` calls `vcvars64.bat` (UCRT/MSVC INCLUDE paths). Running `cmake --build`
  directly without that environment fails compiling FFmpeg thirdparty (`errno.h`/`stdio.h`/`windows.h` not found).
- Verified run `out/pc_runs/boot_noop_verify/` (25 s, `--banjo_renderer=renut --renut_gpu_backend=vulkan
  --fnv_heap_code_noop=true`):
  - **0 FATAL**, 0 "unregistered function", 0 "nonfatal invalid call"
  - Render resolution 1280x720, Swap with real front buffer (`front=40537E20`/`40537E80`), device declaration emitted
  - **587 game frames @ 58.51 fps, 2348 draws** in 10 s; r1 mirror checked after 175M calls, 0 differences
  - The old `FATAL ... guest address 0x0000057B` (sub_825E2470, null callback at `[0x82FFFA68]`) no longer fires.
- Runtime CVar note: `fnv_heap_code_noop` defaults to false in `function_dispatcher.cpp`. It is defined in the
  codegen config `app/renut_config.toml` for documentation/rebuild consistency but must be passed at runtime
  (`--fnv_heap_code_noop=true`) to take effect. The clean regenerated build itself no longer produced the bad
  indirect call in this run, so no mitigation log lines appeared.
- Historical blocker (resolved in this build): `FATAL ... 0x0000057B` — null callback at `[0x82FFFA68]`,
  callback `sub_822A7F48` (table `0x82189AA8`) not invoked / writes 0. Separate class from the register corruption
  fixed earlier; `fnv_heap_code_noop` remains available as a mitigation should it recur.