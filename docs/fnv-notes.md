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

### Current status (2026-11-19)
- Game boots, reaches Swap with real front buffer (`front=40537Exx`)
- Render resolution 1280x720, draws emitted ("[katamari] device declaration ... 1 elements")
- One remaining blocker: `FATAL: Call to invalid or unregistered function at guest address 0x0000057B` in sub_825E2470
  - Cause: callback at `[0x82FFFA68]` is 0; callback `sub_822A7F48` (table at `0x82189AA8`) not properly invoked
  - The callback is called from `sub_82612098` when `ctx.r10 == 1` (r10 loaded from `ctx.r21 + 4`)
  - Even when invoked, the callback writes 0 to the global (from `li r30,0` at func start)
  - This is a separate class of bug from the register corruption that was previously fixed
- `fnv_heap_code_noop = true` CVar added to `app/renut_config.toml`: makes invalid indirect calls to FNV's copied-code heap region non-fatal (logged as ERROR instead of FATAL, allowing continuation)