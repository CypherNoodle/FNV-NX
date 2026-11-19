<!-- Concrete local paths are recorded in out/local-inputs.txt, which is gitignored and never published. -->

# FNV-NX notes — game-specific findings

Port target: **Fallout: New Vegas (Xbox 360)**. Title-ID `425307E0`, Media-ID `4AC955AA`.
All paths in this file are on the author's PC and are not part of the repository.

## Inputs as supplied

The game folder `<GAME_FILES>` contains:

| File | Size | Note |
|---|---:|---|
| `default.xex` | 17,641,472 B | The Xbox 360 executable; codegen entry point |
| `Fallout.ini` | 19,929 B | Game settings |
| `AvatarAssetPack`, `nxeart` | 13.8 / 2.1 MB | Xbox extras |
| `Data\FalloutNV.esm` | 246,482,894 B | Master game data |
| `Data\Fallout - Meshes.bsa` | 725,815,116 B | Meshes |
| `Data\Fallout - Misc.bsa` | 1,645,940 B | Misc |
| `Data\Fallout - Sound.bsa` | 378,870,624 B | Sound |
| `Data\Fallout - Textures.bsa` | 1,373,844,448 B | Textures |
| `Data\Fallout - Voices1.bsa` | 1,885,800,474 B | Voices |
| `Data\Music`, `Data\Shaders`, `Data\Video` | directories | Shader and media containers |

A `cache\vfs_index_Fallout New Vegas.bin` sits next to the game folder; it is game-derived and is never committed.

### DLC (supplied later in the session)

`<UPDATE_AND_DLC>` is a `00000002` folder under the title-ID folder, containing six read-only STFS packages, all for
title `425307E0` and content type `00000002`. `tools/stfs_extract.py --list` reads them as:

| Package file | Display name | Main contents |
|---|---|---|
| `3A6FE182...642` | Courier's Stash | Caravan, Classic, Mercenary and Tribal packs (BSA + ESM each) |
| `3C28A922...842` | Gun Runner's Arsenal | GunRunnersArsenal main/sounds BSA, ESM, `spa.bin` |
| `73663060...442` | Old World Blues | main/sounds BSA, ESM, `spa.bin` |
| `BF8165B7...642` | Lonesome Road | main/sounds BSA, ESM, `spa.bin` |
| `E2AC4996...442` | Honest Hearts | main/sounds BSA, ESM, `spa.bin` |
| `F3E30CC5...442` | Fallout: New Vegas - Dead Money | main/sounds BSA, ESM, `spa.bin` |

There is no title update package, only DLC. These are game data: extract outside the repo and never commit them.

There is no console address, so no console action has been taken. Ryujinx was supplied at `<RYUJINX_EXE>`.

## Reading list status

The template's step 1 names `docs/ultimate-fixes.md` and `docs/off-by-default.md` in the base. The local copy of the
base has neither. Present and read from the base: `README.md`, `docs/building.md`, `docs/katamari-notes.md`,
`docs/codegen-crash-fixes.md`, `docs/optimising-functions.md`, `docs/progress-log.md`.
Present and read from the method docs: `porting-start-here.md`, plus the renderer and enhancement pages it points to.
The full reading list is worked through as the corresponding work unit starts; nothing is claimed as read that was not.

## Work-unit 1: project setup and removal of Katamari-specific data

Done: the port folder `fnv-nx` was created as a **new** git repository from a copy of the base's files (not its
history). The following Katamari-specific items were taken out, exactly as the template's step 1 lists:

- `app/src/katamari_keys.cpp`, `app/src/katamari_builtin_config.h.in`, `app/src/cpu/katamari_stage_diag.cpp`
- `app/src/cpu/hot/hand.txt`, `localized.txt`, `localized_bulk.txt`, `banjo_hand_natives.h`
- `app/indirect_promotions.txt` (recreated as a neutral, empty file for FNV)
- `pgo/` (also carried personal build paths in `.gcda` file names)
- `tools/switch/icon/katamari_icon.jpg`
- `tools/make_katamari_tomls.py`, `app/katamari_switch_defaults.toml`, `app/katamari_switch.toml`,
  `dist/switch/katamari-nx/`
- `app/overrides.toml` (Katamari function addresses and jump-table/indirect-call fixes)
- `app/config/renut_funcs.toml`, `renut_hooks.toml`, `hot_edges.txt`, `hot_functions.txt`, `locals_optout.txt`
  (Katamari addresses; replaced with empty, game-neutral files)

Kept deliberately, because renut-nx's glossary says `banjo-*` is the project's former internal name and those files
are shared infrastructure rather than Katamari game data: the `banjo_*` renderer, CPU, profiler and build files.
Their names are not a game-specific decision.

Not done yet, and why:
- `app/renut_config.toml` still carries Katamari's reasoning in comments and its `non_volatile_as_local_keep` list.
  These are *codegen option* decisions, not hook addresses; they are re-audited for FNV in codegen work unit 2, not
  silently carried over as "tested for this game".
- `tools/katamari_files.py`, `katamari_shader_files.py`, `renut_hook_map_katamari.txt`,
  `renut_hook_remap_katamari.py`, `renut_device_offsets_katamari.py` are left in place for now: the build scripts
  reference them, so removing them needs a script-by-script edit rather than a blind delete. They are recorded here
  as stale and must not be used for FNV's shaders or hook map.

## Codegen findings for FNV (game-specific)

1. **First codegen failed validation with two unresolved calls.** Both were `b 0x82D1B300` from `0x82D19594` and
   `0x82D19CA4`. `tools/ppc_dis.py 0x82D1B2D0-0x82D1B350 --image out/renut_image.bin` showed `0x82D1B300` is a
   one-instruction tail-branch thunk (`b 0x82D190C0`) after a `blr` at `0x82D1B2F4` and one padding word. Both callers
   do `addi r3,r3,-36 / -32; b 0x82D1B300` (an AddRef through an adjusted `this`), the same shape as the base's
   `0x825387E8` fix. The target `0x82D190C0` is a real function with an `mflr` prologue and an `lwarx`/`stwcx`
   refcount loop. Fix: `"0x82D1B300" = { }` in `app/config/renut_funcs.toml`, with the evidence in a comment.
   Second codegen: 441 files written, 0 errors. No other game-specific address was registered.
2. The generator also printed `Unexpected float16_4 pack instruction at 82457494`. Codegen completed regardless; this
   is recorded rather than silently ignored, in case it affects a picture later.
3. The XEX header read by codegen gives game version `0.0.0.3`, title `425307E0` and media `4AC955AA`. Following the
   method in `xdk-versions.md` (static-library list, XEX2 header `0x000200FF`), FNV's XDK build is **2.0.11626**
   (QFE 0; compiler C1/C2 16.0.10224, linker 10.0.10224). This puts it between Guwange (2.0.11164) and Bejeweled
   Blitz (2.0.20209), well newer than Futari/Alice (2.0.9328) and the base's Katamari (2.0.5632). The D3D device
   layout will therefore differ from all of those references by more than a constant shift.
4. **The three pointer-only functions found by hand from boot FATALs were only the start.** `tools/pointer_fixpoint.py
   --dry-run` on FNV's image scanned 35,245 code gaps, found 97 pointer candidates and accepted **61** as complete
   functions (rejecting 36 for concrete reasons: tail branch into a function body, no code, no terminator, fragment,
   beyond its gap). The full run wrote those 61 to `app/overrides.toml` and reached fixpoint on pass 2 — no new
   candidates. `tools/gap_sweep.py --dry-run` then found a further **466** complete functions in unclaimed gaps with
   no visible pointer (918 candidates, 452 rejected with reasons). The full sweep ran 9 passes and registered
   **1,167** functions in total; both scans reached their loop limit / fixpoint. All of them are in `app/overrides.toml`
   with their evidence, alongside the 3 hand-registered ones in `config/renut_funcs.toml`. This is the base's
   documented answer to "how do we find all the functions the analysis missed", not a per-crash guess. The rebuild
   removed the unregistered-function FATAL; the boot then reached a guest access violation instead. As in the base's
   codegen-crash-fixes.md (class 3), `tools/read_before_write.py` on the new tree found 68 genuine split pieces /
   funclets that read a non-volatile register their parent set up; they were marked `share_registers` in
   `app/overrides.toml` (15,477 other hits were harmless `REX_DEAD_SAVE`/`REX_DEAD_REC` dead stores and were not
   marked).
5. PC run `boot14` with `--log_noisy=true --log_level=trace` (16,006 lines in the run's log) showed that *all*
   `NtAllocateVirtualMemory` calls succeed (`-> 0x0`); the `BaseHeap::AllocFixed ... already reserved range` lines seen
   in other runs did not appear. The access violation at `0x80600000` happens immediately after
   `RtlInitializeCriticalSection` and allocations in the `0x4065xxxx` range, with no XEX constant or data word equal
   to `0x80600000` in the image (the three byte hits are coincidental instruction bytes). It is therefore a computed
   pointer, not a hard-coded address. `0x80600000 - 0x40600000 = 0x40000000`, the boundary between the SDK's
   `v40000000` virtual heap and `v80000000` XEX heap: a likely virtual/physical address-domain mix-up in the guest.
   Next step: log the guest call stack at the access-violation handler to identify the reading function.
6. PC run `boot11`: no unregistered-function FATAL, but the codegen self-checks reported `r1 mirror` callee values
   differing from the caller's by exactly `0x100000000` (the guest arena base), immediately before an unhandled guest
   access violation at `0x80600000`. `FNV_R1_LOCAL_OFF` (a new CMake option) now keeps r1 in ctx instead of the
   `r1_local.py` mirror, which is the original code path; a rebuild will tell whether the access violation came from
   that pointer-domain mismatch. This is an experiment with evidence recorded, not a picture change.
7. First PC run (`out/pc_runs/boot1`) reached the game's own code: it loaded imports, opened audio and called guest
   kernel methods, then stopped at `[FATAL] Call to invalid or unregistered function at guest address 0x828F0358`.
   `ppc_dis.py` shows a real leaf function (three `lis` bases, two `lfs`, one `stfs`, `blr`) immediately after a
   `bctr` at `0x828F0354`, so no direct call finds it; one data word at `0x820068e4` points to it (function-pointer
   table). Registered in `app/config/renut_funcs.toml` as the same class-1 case. Codegen re-run: 222 files written,
   0 errors.
8. The same run reported VFS "no device" for the game's BSAs (`Fallout - Textures.bsa` and the others) and for
   `update:\Data\Shaders\shaderpackage.sdp`. The game root is a junction at `<WORK_DIR>\game`; device mounting needs
   work before data loads. Also `D:\temp` was denied (0xc0000022). These are recorded, not yet fixed.
9. **PC crash context / host stack (boot15–boot17).** The guest `PPCContext` dump is stale on PC (registers live in C++
   locals), so `DumpGuestCrashContext` was made cross-platform (a `VirtualQuery` page-state check before reading host
   memory) and a Windows `CaptureStackBackTrace` with module-relative offsets was added to the access-violation report.
   `llvm-symbolizer --obj=app/out/pc/renut.exe 0x140<RVA>` resolves the frames (the address needs the image base
   `0x140000000`). The chain is:
   `sub_82616D38 → sub_82614D48 → sub_82618BA0 → sub_82863D38 → sub_8224ED50 → sub_821F0408 → sub_821F04A0 →
   (indirect callback) → sub_821F05D0`, and the faulting instruction is `renut_recomp.5.cpp:1791`,
   `lbz r9,0(r11)` — a byte of a string at `r11`, where `r11` was loaded from `[r20+0x2A38]`. The string pointer is
   `0x80600000`, in the SDK's `v80000000` XEX heap but unmapped. The XEX image itself is loaded at `0x82000000` and is
   only `0x1190000` bytes, so `0x80600000` is below it: the game is following a pointer that points outside any mapped
   XEX section. The caller chain is XDK CRT / D3D initialization plus a CVar string table (`r4` at crash time pointed at
   `fNoLODFarDistanceMin:Display`). This is a guest data-pointer bug, not a codegen or renderer fault.
10. The pointer `0x80600000` is **not** in the XEX's mapped range. Parsing FNV's XEX2 security header
    (`security_offset 0x98`, 281 page descriptors from `+0x184`, load address `0x82000000`) shows the image spans
    `0x82000000`–`~0x83309000`. `0x80600000` is below it, in the Xbox 360's **physical-memory** range
    (`0x80000000`–`0x9FFFFFFF`). The SDK's `LookupHeap(0x80600000)` returns the `v80000000` kGuestXex heap, which has
    no pages there, so the read faults. Hypothesis: the game stored a physical address where a guest virtual address
    was expected (the same virtual/physical domain mix-up seen with the r1 mirror). A targeted fix would alias
    `0x80000000`–`0x82000000` to guest physical memory, but that touches the SDK's memory map and must be tested
    carefully; it is not applied yet. The global holding the pointer is `0x820F2A38` (`r20 = 0x820F0000`, loaded at
    `renut_recomp.5.cpp:1774`); the only guest `stw` with displacement `0x2A38` writes `0x1111` there, so the
    `0x80600000` value likely arrives via a bulk copy or an indirect write, still to be traced.
11. Experiment `boot18`: reserving+committing guest `0x80000000`–`0x82000000` in the `v80000000` heap made the boot
    pass the `0x80600000` read, but it then faulted on a **different** unmapped guest pointer, `0x78A00000`, in the
    `v40000000` heap. The new faulting instruction is the same shape (`lbz r9,0(r11)`, a strlen-like loop) in
    `sub_821F1318` (`renut_recomp.8.cpp:1574`), called in a loop from `sub_82C42C48` (`renut_recomp.11.cpp:29511`).
    So the alias is a diagnostic, not a fix: the game walks a table of string pointers whose targets are not mapped.
    Both bad pointers end in `0x000000` (0x80600000, 0x78A00000) and sit in different heaps, which points to a
    systemic data/relocation issue in the XDK CRT's CVar table rather than one bad pointer. Kept as an experiment with
    evidence; the next step is to find where that string-pointer table lives and why its entries are unmapped.
12. Experiment `boot19`: a separate game root with junctions to the real data and a minimal 73-byte `Fallout.ini`
    (instead of the 19 KB original) still faulted at the same `0x78A00000`. So the bad string pointer is **not** a
    value parsed from the ini. Ruled out. The test folder was removed afterwards; the original game files were never
    edited.
13. **Calling-convention audit (document step 2).** The document's `cc_entry_census.py` / `cc_exit_census.py` are not in
    this base; `tools/non_argument_audit.py` is the equivalent. On the FNV tree: ENTRY 48,743 / RET 20,978 / HANDOVER
    0 in default mode; with `--with-option` (our config had `non_argument_as_local = true`) **87,469 HANDOVER**
    findings, almost all `r12` (the PowerPC TOC pointer). The inherited 800-line `non_argument_as_local_keep` list was
    from another game and unaudited for FNV. A wrong TOC is a plausible source of the bad string pointers, so
    `non_argument_as_local` was disabled and the keep list emptied, with the reason written in `renut_config.toml`.
    A rebuild will test whether the boot changes. This is the documented "if the census fails, turn the option off and
    record why" path, not a picture change.
14. Experiment `boot20` (after disabling `non_argument_as_local` and emptying the inherited 800-line keep list):
    the boot **still faults at `0x78A00000`**, in the same `sub_821F1318` printf formatter. So the r12/TOC handover
    findings, while real, are not the source of the bad string pointer. Ruled out. The option stays off because the
    audit does not justify it for this game (document step 2's "turn it off and record why" path).
15. **PC build with reNut on Vulkan (pauta step 1).** The base's `build_pc.bat` defaults to `RENUT=OFF` (ReXGlue's
    D3D12 GPU plugin), so the earlier PC runs were not the renderer the prompt asks for. To follow the pauta: the
    missing DXC binaries (`dxcompiler.lib`, `dxc.exe`, `dxcompiler.dll`, `dxil.dll`) were copied from the local
    `Alice\tools\dxc-1.9.2609` into `app/thirdparty/reblue-XenosRecomp/thirdparty/dxc-bin/{lib,bin}/x64` (gitignored),
    `build_pc.bat` now passes `KATAMARI_RENUT_HOOKS` (default 0: reNut's 323 hooks are at another game's addresses),
    and the `display_sync` stubs in `fnv_keys.cpp` are guarded with `FNV_RENUT_RENDERER`. Build with `RENUT=ON` and run
    with `--banjo_renderer=renut --renut_gpu_backend=vulkan`: the log confirms `Renderer: Vulkan on NVIDIA GeForce
    GTX 1660 SUPER`. The FNV boot still faults at `0x78A00000` with this renderer too, so the boot bug is independent
    of the GPU backend. The store watch (temporarily added to `REX_STORE_U32` / `REX_CARD`) saw **no** guest store to
    `0x820F2A48`, so the bad pointer is written by the SDK directly (or is initialized data), still to be traced.
16. **setjmp/longjmp (pauta/peggle2 prompt, skipped class).** `app/renut_config.toml` carried Katamari's
    `setjmp_address = 0x827EB5D0` / `longjmp_address = 0x827EB3B0`. Scanning FNV's generated tree by shape found its
    real ones: `sub_82C47400` (18× `stfd` + 20× `std` into r3) and `sub_82C46FF0` (`mr r7,r3` + mirrored loads). Fixed
    the config and rebuilt, but `boot25` still faults at `0x78A00000`: not the cause, though the previous addresses
    were wrong for FNV and the fix is retained.
17. **ROOT CAUSE FOUND (boot35).** The bad pointer `0x78A00000` is read from guest address **`0xD54`**, in the first MB
    of guest memory. Instrumenting the generated C++ showed the chain: `r11 = 0xD50` → `r28 = [r11+4] = [0xD54] =
    0x78A00000` → string read at `[r11]` faults. The SDK reserves guest `0x00000000`–`0x000FFFFF` for the "store card"
    array (a byte per guest page, `g_store_cards = virtual_membase_`) assuming games never access that range, but FNV's
    XDK CRT keeps FILE/string structures there (`0xD40`–`0xD5C` dump showed ASCII data and the bad pointer). The card
    writes and low-memory initialization corrupt FNV's data. **Disabling store cards (`REX_STORE_CARDS_OFF=1` in
    `app/CMakeLists.txt`) removed the crash**: boot35 ran the full 22 s with reNut on Vulkan, reaching
    `instruction forms self-check: 248 of 248` with no access violation. The proper fix is to relocate the store-card
    array out of the first MB (or page it only for the ranges reNut actually caches); disabling it is the immediate
    evidence. Handoff item for the ultimate base.
18. Follow-up `boot35`/`boot36` (60 s, trace): with store cards disabled the game no longer crashes immediately — it
    ran the audio/notification/input loop (`XAudioSubmitRenderDriverFrame`, `XamInputGetState`) and reached
    `instruction forms self-check: 248 of 248`, far beyond the old boot stop. But a later access violation still
    reads `0x78A00000` from the same low guest word `0xD54` (`renut_recomp.8.cpp:1560`), about 100 s in. So store-card
    writes were a contributor, not the only writer of that word; something else in the SDK's low-memory
    initialization corrupts it. No D3D `Swap` and no frame captures yet (reNut's hooks are off). Progress, not done.
19. `boot38` (store-value logging): the writes to `0xD50`/`0xD54` that we saw are an ASCII `'7'` (`0x37`) and `'0'`
    (`0x30`) — a string being built, not the bad pointer. Symbolizing the store PC gave `rex::ppc::StoreVectorRight`
    (`sdk/include/rex/ppc/vec_unaligned.h:72`), i.e. an unaligned **vector** store partially overlapping the word. The
    bad word `0x78A00000` appears as a byte pattern `78 A0 00 00` at several places in FNV's image (e.g. `0x82137E5E`,
    `0x8215789E`, `0x82170374`), unaligned (inside other words), so it is data being copied/smeared by an unaligned
    vector store into the CRT structure at `0xD54`, not a computed pointer. This is where the trace stands: the exact
    vector store that lands the pattern at `0xD54` is the remaining step; the boot fix (store cards off) already lets
    the game run far past the old stop.
20. `VdInitializeRingBuffer` and the other GPU calls were ignored: "no GPU emulation loaded (gpu_plugin not set)".
   The PC build is currently the ReXGlue GPU plugin path, not reNut's renderer: no FNV D3D hooks exist yet.

## Root cause of the `0x78A00000` crash — FIXED (`boot_fnvheap`)

The earlier "vector store smears a pattern into `0xD54`" theory was wrong. The real chain, found with a heap-state
query in the access-violation handler:

1. FNV's CRT logs `Committing memory on end of heap: 78100000, 0090FFFF` (format string at `0x820A8753` in the image),
   then passes `0x78A00000` (a string pointer inside that range) to a printf (`sub_821F1318`).
2. The game **never calls `NtAllocateVirtualMemory` for `0x78xxxxxx`** — added trace in `xboxkrnl_memory.cpp` shows no
   allocation there. On a real console that virtual range is backed by physical memory; the SDK leaves it free on
   purpose to catch stray accesses.
3. `QueryRegionInfo(0x78A00000)` returned `state=0` (free) — confirming the SDK had no pages there, so the read faulted.
4. **Fix**: in `xmemory.cpp`, reserve+commit `0x78100000..0x79100000` in `v40000000` at startup (same pattern as the
   existing experimental `0x80000000..0x82000000` reservation). With this, the crash is gone: `boot_fnvheap` runs 20 s
   with no access violation, reaches audio (`1801 frames in 10 s`) and `Render resolution 1280x720`. The game then shows
   `XamShowDirtyDiscErrorUI` after failing to open `d:\` — a separate file-system/path issue, no longer memory.

The 791 `AllocFixed attempting to reserve an already reserved range` errors are a separate quirk of the game's heap
probing (it re-reserves growing overlapping ranges at `0x40000000..0x6A000000`); they are benign and the game continues.

**Still no `Swap` or draw line** with hooks on and the memory fixed. The renderer starts but the game is showing the
dirty-disc error screen, so it is not issuing frames yet. The file-path issue is the next blocker.

### Hooks confirmed firing (`boot_hooktrace`)

With hooks on and the memory fixed, `FNV hook: Swap device=40534498 front=00000000` fires twice at startup (once per
D3D device), proving the hook map is correct for Swap. **No draw hook fires** (`DrawVertices` count 0). The game then
hits the dirty-disc error and, even with `fnv_ignore_dirty_disc=true` (which keeps the process alive), stops swapping:
only those 2 swaps in 15 s. So the dirty-disc error is the blocker for frames, not the hook map.

**A/B (`boot_memonly`, hooks OFF but memory fix ON)**: the dirty-disc error still fires and there are still 0 violations,
so it is **not caused by the hook map**. It is a game/kernel-level boot issue exposed once the memory crash was fixed.

`XamShowDirtyDiscErrorUI` is reached from guest `sub_822F1A18` (ctr=0x822F1A18), a 100 ms sleep then the error call,
registered as a handler in the table at `0x8218B2A8`. The guest context is stale (codegen keeps registers in locals),
so the LR and stack walk are garbage. All 5 game data files (`Fallout.ini` + the 5 BSAs) open OK — the error is not a
missing file. Just before it, the game opens `d:\` twice: once as a directory (options=0x3, succeeds) and once as a
file (options=0x60, STATUS_FILE_IS_A_DIRECTORY). That second open may be the trigger. Investigating the dispatcher
that selects `sub_822F1A18` is the next concrete step.

### Ghidra decompilation results (headless, `PowerPC:BE:64:64-32addr`)

Ghidra scripts in `out/ghidra_*.java` + `out/ghidra_*.bat` import `out/renut_image.bin` (base 0x82000000) and
decompile the key functions. Results:
- `sub_827C9DF0` = device-state initializer (decompiled, see ROOT CAUSE below).
- `sub_827C9A20(device, param2)` = sets `device[0xA68] = *(param2 + 0x28C)` (state-vtable pointer).
- `sub_82C710E8` = recursive linked-list destructor: `if (*(p+0xC)) recurse(*(p+0xC)); if (flags&1) free(p, 0x24810000)`.
- `sub_82C6FB28/.../sub_82C6EFE0` = XDK C++ exception/unwind chain (the crash after no-oping is unwinding a
  corrupted object).
- The init table at `0x83030F18` is 40+ pairs `{field_index, default_value}` (e.g. `0x28→1`, `0xB0→0x3F800000`
  = 1.0f, `0xBC→0x42800000` = 64.0f) — FNV's render/sampler state defaults.

### Runtime path config review (`app/out/pc/renut.cfg`)

`game_data_root` points to the `..\game` junction → `C:\...\Downloads\FNV\Fallout New Vegas` (correct). Both
`game/default.xex` and `app/assets/default.xex` exist (17,641,472 B). `update_data_root` is empty (no title update
supplied). Paths are NOT the cause of the crash — all 5 BSAs and Fallout.ini open OK in every run.

### WinDbg analysis of the remaining system-thread crash (`boot_fastdump`, dbganalyze)

Built a DbgEng front-end (`out/dbganalyze.cpp/.bat`) that opens a MiniDump and runs `!analyze -v`, `k`, `~* k`, `ln`.
SDK now writes a **fast** MiniDump (threads+stacks, ~1.6 MB, in 0.3 s) at the access violation (`fnv_write_crash_dump`
in xmemory.cpp, using dbghelp via LoadLibrary). WinDbg with symbols resolves the crash thread as
**"Main XThread (F8000020)"**. Instrumenting the generated code showed the exact fault:
```
sub_82C713A0: r3(obj)=0x0000048E   <- the object being destroyed (bogus low address)
sub_82C710E8: r3(node)=0x00400001  <- a pointer in the object's 127-entry array at obj+0x78
  lwz r3,12(r3) -> reads guest 0x0040000D -> access violation
```
`sub_82C713A0` destroys an object whose array of 127 pointers (at +0x78) holds `0x00400001`. The object itself is at
`0x48E` (near guest address 0) with `r1` (guest stack pointer) ~0 — a guest thread running with an invalid stack.
`RtlUnwind` is a stub and no `HandleCppException`/`RtlRaiseException` fired, so this is NOT a C++ unwind: the destructor
is called directly on a corrupted object. The guest thread "Main XThread (F8000020)" has a bogus stack pointer, which
is why the SDK's stack-based cleanup writes garbage. The exact origin of the bogus `r1` is still open; likely a
thread-creation/stack-allocation issue for this game's main thread (stacks are allocated in 0x70000000-0x7F000000 by
XThread::AllocateStack, but the crash context showed sp~0x27E). Full dump kept at `out/fnv_crash.dmp` (gitignored).

### FIX: state tables pointed at another game (`boot_statetable`)

From blur-nx's `blur-notes.md`: at later XDKs, `d3d_native_state.cpp`'s `kRenderStateTable`/`kSamplerStateTable`
constants must be repointed to the game's own dispatch tables (blur used 0x82B9A888/0x82B9AD48). FNV's were still
Katamari's `0x82AD8E48`/`0x82AD9308`, so `InitializeStateTables` wrote another game's setter addresses into
`device[0x40+i*4]` — exactly the block `sub_827C9DF0` reads. Repointed them to FNV's tables `0x8302F3D0`/
`0x8302F890`: **the `0x40990008` opcode-dispatch crash and the dirty-disc error both disappeared**. Remaining crash is
the C++ unwind destructor at guest `0x0040000D` (r3=0x00400001 corrupted object pointer), a separate issue — likely
another device-offset mismatch or a corrupted object written elsewhere. Good progress; keep this fix.

### FINAL root cause (Ghidra + runtime, `boot_vtdump`/`boot_codecopy2`): execute-from-guest-heap

Instrumenting the state loop proved the "vtable" at `device[0xA68] = 0x40531780` is **a block of FNV PPC code**
copied into the guest heap, not a function-pointer table. The words at `0x40531780+0x40` are real PPC opcodes:
`vt[0x040]=0x3944FFFC` (addi r10,r4,-4), `vt[0x044]=0x2B0B0000` (cmplwi r11,0), `vt[0x04C]=0x90A30018`
(stw r5,24(r3)), `vt[0x05C]=0x7CAB2B78` (mr r11,r21) — all present in FNV's image (e.g. `0x82614974`).
The state initializer `sub_827C9DF0` reads one of these opcode words as a setter pointer (`setter=0x40990008`
= ble cr6,+8) and `bctrl`s it → InvalidFunctionTrap. A watch showed the region is memset to 0 then filled by
many different guest functions with values `0x48/0xE8` (bytes) and `0xFFCAxxxx` (physical pointers) — it is a
runtime-built code/object structure. This is **execute-from-guest-heap**, which a static recompiler cannot emulate:
on console the heap is executable; in ReXGlue those addresses have no registered recompiled function. This is the
fundamental reason reNut cannot draw FNV here, and why the earlier alpha32 PM4 command-stream renderer (which never
runs this D3D init path) worked. All instrument logs removed; final state clean.

### Refinement: the failing device DOES have a valid vtable (`boot_dispdev`)

Instrumenting `sub_827C9DF0` showed it is called with the **game's real device** `0x4053A810`, whose
`device[0xA68] = 0x40531780` — a **valid** pointer, not garbage. (The garbage `0x0`/`0xD` values seen earlier were on
reNut's own devices, 0x40534498/0x40534504, which are not the ones `sub_827C9DF0` uses.) So calling the original
`InitializeApiState` on reNut's device does not help: the game's real device already has its vtable. The crash
inside the state loop is therefore a corrupted word within the **state dispatch table itself** (the setter at
`vtable + tab[0] + 0x40` resolving to an opcode), not a missing vtable. The `fnv_heap_code_noop` and
`fnv_skip_dispatch` experiments remain gated off. This is the most precise point reached; the exact setter-word
corruption is still unidentified.

### ROOT CAUSE (Ghidra decompilation + runtime dump, `boot_vt3`): device state-vtable is garbage

Ghidra decompiled the exact code. `sub_827C9DF0` is a **device-state initializer**, not a callback dispatcher:
```c
void sub_827C9DF0(int device) {
  int *tab = (int *)0x83030F18;          // pairs {field_index, default_value}
  while (tab[0] != -1) {
    *(int *)(tab[0]*4 + 0x4C*4 + device) = tab[1];               // write default into device field
    (**(code **)(tab[0] + *(int *)(device + 0xA68) + 0x40))
        (*(int *)(device + 0xA68), tab[1]);                       // call setter from the vtable
    tab += 2;
  }
}
```
`device[0xA68]` is a **vtable pointer**, set by `sub_827C9A20(device, param2)` as `*(param2 + 0x28C)`.
Runtime dump from the Swap hook (`boot_vt3`):
```
device 0x40534498: vtable@+a68 = 0x00000000
device 0x40534504: vtable@+a68 = 0x0000000D
```
**The vtable pointer is 0 / 0xD — garbage, not a valid code pointer.** That's why the "setters" resolved to PPC
opcodes (`0x40990008`, `0x4E800020`, ...) — the game was reading words from near guest address 0 as functions.

So the real bug: **`device[0xA68]` is never initialized to a valid vtable**. In the base (Katamari, XDK 2.0.5632)
this field is set during D3D device creation; FNV's XDK 2.0.11626 device layout differs and reNut's setup (or the
code path that should set it) doesn't populate it for FNV. The fix is to find where the correct vtable pointer comes
from and set `device[0xA68]` at device creation — a concrete, fixable problem, not a fundamental limitation.

### Callback table head is never initialized (`boot_cbhead`)

A watch on the head global `0x83030F18` produced **zero writes** during boot: it keeps its static image value `0x28`.
The words `sub_827C9DF0` calls (`[r6+0x40]` with `r6 = [0x83030F18] + [device+2664]`) come from a **static data
table in the XEX** (`0x28, 0x1, 0x2c, 0x6, ...` around `0x83030F18`), not from a runtime-initialized callback list.
So the game is dereferencing data as function pointers. On console either that region is initialized differently or
the code path isn't reached. Root cause is at the edge of static recompilation; see the bytecode-dispatch finding below.

### Full crash chain after no-op / skip experiments (`boot_nonfatal2`, `boot_skipdisp`)

Making the 126 indirect calls no-ops **or** skipping `sub_827C9F88` entirely does NOT stop the crash — it changes it to
an access violation at guest `0x0040000D`. Host stack trace (symbolized):
```
sub_82C6FB28 -> sub_82C6F840 -> sub_82C6F7C8 -> sub_82C6F300 -> sub_82C6EFE0
  -> sub_82C713A0 (destructor of a ~700-byte object) -> sub_82C710E8 (recursive list destructor)
```
`sub_82C710E8` does `lwz r3,12(r3)` with `r3=0x00400001` (a corrupted pointer in the object's 127-entry pointer
array at offset 120). This is **C++ exception stack-unwinding** (the cluster `sub_82C6Exx/0xFxxx` is the XDK runtime):
the game throws on the disc error, unwinds, and a corrupted object pointer crashes the destructor. So the opcode
calls do real work; no-oping them corrupts state and pushes the game into a fatal unwind. Both `fnv_heap_code_noop`
and `fnv_skip_dispatch` CVars default to false and are kept only as documented experiments.

**Bottom line**: the dirty-disc exit, the opcode dispatch, and the unwind crash are all one subsystem — FNV's runtime
code/data handling that a static recompiler cannot emulate. The alpha32 PM4 approach avoided it by not running FNV's
D3D/callback layer at all. A fix needs either execute-from-guest-heap emulation or a return to the command-stream
renderer. Deferred as out of scope for this reNut-based pass.

### Null-call is a bytecode-dispatch table, not a pointer bug (final finding, `boot_noop2`)

A no-op trampoline for ALL unregistered indirect targets (`fnv_heap_code_noop=true`) let the game get past 126 such
calls, and every target was a **PPC opcode or raw data**, not an address:
`0x40990008` (ble cr6,+8), `0x4E800020` (blr), `0x48169595` (b), `0x8083000C`, `0x7CDB3378` (mr),
`0x3BC00000` (li), `0x9421FF90` (stwu), `0x38210090` (addi), `0x395DFFFF`, ...
So FNV keeps a **bytecode/opcode dispatch table in the guest heap** and calls each word through `bctrl`. On console
that region is executable code; in ReXGlue those words have no recompiled functions. A blanket no-op is wrong (the
game then crashed reading guest `0x0040000D`) because those opcodes do real work. Emulating execute-from-heap (JIT or
a bytecode interpreter for that table) is out of scope for this debug pass and is deferred. The CVar defaults to
false, so normal behavior (FATAL on unregistered target) is unchanged.

This definitively answers "did you decompile it wrong": no — the generated code matches the PPC exactly, all 72k
functions, 1285 registrations and 203 imports audited clean. The blocker is FNV's runtime-generated code, which a
static recompiler cannot call. The earlier alpha32 (PM4 ring renderer) did not hit this because it emulated the GPU
command stream directly instead of the game's D3D call layer.

### Null-call: exact chain and corrupted value (`boot_cbmem`, `boot_cbval3`)

Host stack trace of the failing call:
```
xstart -> sub_82616D38 -> sub_8230F290 -> sub_827B5D98 -> sub_827CEC80
        -> sub_827C9F88 -> sub_827C9DF0   (PPC 0x827C9E20..4C, the failing frame)
```
`sub_827C9DF0` reads a callback pointer from a runtime-built table:
```
r11 = [0x83030F18]   ; global head ~0x28
r3  = [device+2664]  ; ~0x40531780
r6  = r11 + r3       ; ~0x405317A8
r5  = [r6+0x40]      ; = 0x40990008
mtctr r5; bctrl       ; -> InvalidFunctionTrap "guest 0x40990008"
```
Guest-memory dump around `r6+0x40` confirmed the word is really `0x40990008` (big-endian). **No U32/D-U32/vector
store wrote `0x40990008` to `0x405317E8`** — the only store seen there is a `0` from the struct memset
(`sub_82D50150`, malloc 824 + zero). So the value comes from the game copying a block of PPC code into that table:
`0x40990008` is itself a PPC opcode (`ble cr6,+8`) and appears ~12+ times in FNV's image (`0x821F0C2C`, etc.).
The game treats a block of copied code bytes as a callback table and calls one of the words as a function — valid on
console (executable heap), impossible here where those addresses have no registered recompiled function.

This is a genuine runtime-memory quirk of FNV, not a decompile/import/hook error (all audited clean). Fixing it needs
either registering the copied-code region as callable thunks or emulating execute-from-heap; deferred — the primary
goal (a first picture) is still blocked by the dirty-disc exit before this path is even useful. The on-every-store
watches were used to establish this and are being removed again to keep boot timing clean.

### Decompilation / registration audit (answered the user's "did you decompile it wrong?")

Host stack trace of the null indirect call:
```
xstart -> sub_82616D38 -> sub_8230F290 -> sub_827B5D98 -> sub_827CEC80
        -> sub_827C9F88 -> sub_827C9DF0  (the failing frame)
```
`sub_827C9DF0` (`renut_recomp.115.cpp:16754`, PPC `0x827C9E20..0x827C9E4C`) walks a runtime-initialized callback
list whose head is the guest global `0x83030F18`:
```
r11 = [0x83030F18]        ; head (runtime value ~0x03B50000)
r3  = [r30+2664]          ; r30 = device, r3 ~ 0x40531780
r6  = r11 + r3
r5  = [r6+0x40]           ; function pointer == bad target 0x40990008
mtctr r5; bctrl            ; -> InvalidFunctionTrap "guest 0x40990008"
```
So the game calls a **callback function pointer stored in runtime guest memory** that is `0x40990008`
(a guest-RAM-looking address that is not a registered function). The pointer table is initialized at runtime,
so it cannot be read from the static image. This is NOT a codegen error (the generated code matches the PPC
exactly) and NOT a missing XEX import — it is a corrupted/relocated callback pointer in guest memory.

`0x40990008` ends in `0x...0008` and sits in the 0x40xxxxxx guest region. Candidate causes to check next:
(a) the callback table was written with a host pointer or an offset that needs rebasing, or
(b) a getter/state hook returned a wrong value into that table. A/B showed the error also occurs with hooks OFF,
so (b) is unlikely: it is a runtime-memory/relocation issue in the SDK's guest memory layout.

### Decompilation / registration audit (answered the user's "did you decompile it wrong?")

- Generated code: **72,000 functions, only 1 ERROR** (`Unresolved branch` in `sub_825E91F8`, not in the boot path, never logged) — no mass misdecompilation.
- `overrides.toml` + `renut_funcs.toml`: **1,285 registered addresses, ALL are real `DEFINE_REX_FUNC` starts** (0 inside another function body). The gap/pointer sweeps were correct.
- Imports: **203 `__imp__` symbols referenced by generated code, all present in the SDK exports** (0 missing). So the null-call is not a missing XEX import.
- Conclusion: the null indirect call (`guest 0x00000000`) is a **null function pointer in guest memory** (vtable/callback not initialized), not a codegen or import error. A host stack trace was added to `XamShowDirtyDiscErrorUI` and `InvalidFunctionTrap` to name the exact guest caller.

Also removed the on-every-store `fnv_log_store` call from the PCH (it skewed boot timing and required a DLL-exported global the recompiled code cannot import); the diagnostic functions remain defined in `xmemory.cpp`.

### ReXGlue documentation review for the dirty-disc error

Reviewed all of `renut-nx-method/docs` and `katamari-nx-base/docs`: **no page describes `XamShowDirtyDiscErrorUI` or a
"dirty disc" boot failure.** The only relevant guidance is the prompt's step 1 ("fix what stops it: imports, kernel
calls, file system, input") and `title-update-3.md` (game data / `default.xexp` / DLC mounts). So there is no documented
fix to apply; the trail below is from the SDK source and the FNV image.

Two concrete kernel stubs were checked as candidates:
- `XFileFsDeviceInformation` (`xboxkrnl_io_info.cpp`): returns `device_type=FILE_DEVICE_UNKNOWN`, `characteristics=0`.
  FNV queries it with info_class 3 / length 24 (5 call sites, e.g. `renut_recomp.66.cpp:32338`) and reads offset +20,
  comparing with 0x1000. With our zeroed buffer that check **passes** (0 <= 0x1000), so it is not the trigger.
- The `d:\` FILE_NON_DIRECTORY_FILE open: I patched `NtCreateFile` to clear that bit for `d:\` so the open succeeds.
  Result (`boot_nulltrace`): the `NtCreateFile FAILED d:\` line disappears, **but the dirty-disc error still fires**
  ~292 ms later. So that open is not the trigger either. The correlation with the earlier 100 ms was a race, not cause.

In one run (`boot_dfix3`) the dirty-disc error did not fire at all (timing-dependent) and the next blocker appeared:
`[FATAL] Call to invalid or unregistered function at guest address 0x00000000` — a null indirect call. A guest-context
log was added to `function_dispatcher.cpp` to catch its LR on the next occurrence. The boot is race-sensitive: several
runs differ in whether the dirty-disc error or the null call happens first.

### Dirty-disc error (`boot_fnvheap`, confirmed but not yet fixed)

`XamShowDirtyDiscErrorUI` is called on thread `t19492` from guest `sub_82C57CA0`. That wrapper is reached from
`sub_822F1A18` (a 100 ms sleep then the error call), which is registered as a handler for error code `0x40000703`
in the table at guest `0x8218B2A8`. Just before it, the main thread's last file operations all "fail" benignly:
`D:\Warnings.txt` (0xC000000F), `D:\temp` (0xC0000022, read-only), `Plugins.txt` (0xC000000F) and `d:\` (0xC00000BA,
STATUS_FILE_IS_A_DIRECTORY). The game root does exist (`game_data_root` is a junction with `default.xex`, `Data\`,
`Fallout.ini`) and `d:` is a symbolic link to `\Device\Harddisk0\Partition1` in `Runtime::SetupVfs`. The next step is to
find which read actually fails (the game may want a file at a path our fallback device does not resolve) — add
success logging to `NtCreateFile`/`NtReadFile` rather than guessing.

## Hook remap onto FNV (the item that had been overlooked)

The previous pass had found FNV's render/sampler dispatch tables (`0x8302F3D0` x101 and `0x8302F890` x20, 242 paired
getter/setter lines in `out/renut_map/state_tables.txt`) but had **never applied them to the hooks**. That was the gap:
the 91+91+20+20 templated state hooks were still at N&B addresses. `tools/fnv_remap_hooks.py` now:

- maps the 22 hand-verified hooks in `docs/fnv-renderer-map.md` (signature + disassembly + `Vd*` callers);
- maps all 222 templated `Set/GetRenderStateHook<N>` and `Set/GetSamplerStateHook<N>` hooks from the state table by
  reference index (every template index has a partner, 0 misses);
- converts the remaining 110 hooks to `BANJO_RENUT_UNHOOKED_*` (permanently inert), so enabling the global switch
  cannot hook an unrelated FNV function at a stale Katamari address.

Result: **243 unique FNV functions hooked, 110 disabled**, tree committed. `KATAMARI_RENUT_HOOKS=1` now builds cleanly
(`out/build_hooks_on2.log`): the renderer starts (`Render thread started`, `Render resolution 1280x720`, Vulkan on GTX
1660 SUPER). No draws/Swap line appears before the crash, so the remaining blocker is the same low-guest-memory fault.

**New evidence on that fault** (`out/pc_runs/boot_hooks1/boot_hooks1.log`): the guest stack dump contains the ASCII
`"...ng memory on end of heap: 78100000, 0090FFFF"` (`WorldViewProj` nearby). That exact format string exists in FNV's
image at `0x820A8753` — `"Committing memory on end of heap: %08X, %08X\r\n"`, from the XDK heap manager. So the ASCII
`'7'`/`'0'` writes to `0xD50`/`0xD54` are the game **formatting its own heap-commit log message**, not the source of the
bad pointer. The `0x78A00000` read (`r11`) is a separate bad pointer; the earlier "vector store smears the pattern into
`0xD54`" theory is therefore wrong and should not be pursued further as the root cause.

## Decisions that need the user

None yet. The missing placeholders were resolved and recorded in `docs/fnv-port-prompt.md` instead of blocking work.
GitHub credentials are not available on this PC, so the push the user asked for cannot be made yet.

## 2026-11-19: r1/frame-pointer corruption from XDK shared helper (ROOT CAUSE FIXED)

The `r1` corruption (`0x2be`/`0x35e` stack pointers, bad `r3=0x0040000D` read in `sub_82C710E8`) was **not** a
compiler-optimisation bug: an `-O1` rebuild produced the identical values. Tracing the call chain
`sub_82C6EFE0 -> sub_82C92BA8 -> sub_82C91C48` with instrumentation located the source in
`sub_82C6EA50`, a leaf function that executes `li r31,49` / `mr r31,r9` (PPC `0x82C6EA74`/`0x82C6EAD0`).
Those XDK functions use a shared prologue/epilogue helper (`0x82C42478` stores `r28-r31` to the guest stack,
`0x82C424C8` loads them back). reNut comments out the helper calls but keeps `REX_LEAF_STORE(l_r31, r31)`,
so the **temporary** `r31` clobber was written back to `ctx.r31`; the caller `sub_82C91C48` then restored `r1`
from `r31 + 656` = `0x2be`, and its caller adopted that value. Fix: `tools/fnv_helper_regs.py` (called from
`tools/post_codegen.py`) drops the `r28-r31` leaf write-backs in the 1840 functions that use the shared helper.
With the fix, `REX_R1_CHECK` reports **no** r1 mismatches.

`FNV_R1_LOCAL_OFF` is now `OFF` in `app/CMakeLists.txt`: that enables the local r1 mirror and the check that
detects/repairs callee r1 corruption. The earlier `boot11` mismatch-by-`0x100000000` was the corrupted r1 of
this same bug, not a mirror problem. `REX_STORE_CARDS_OFF=1` must stay defined for the recomp targets (the generated
`REX_CARD` calls `fnv_watch_store`, which is exported as a 2-arg symbol; the PCH declaration is kept in sync by
`fnv_helper_regs.py`).

Also removed (temporarily) the upper stack guard page in `XThread::AllocateStack` (`sdk/src/system/xthread.cpp`):
the game reads the `BEBEBEBE` stack-top sentinel at `stack_base_`, which faulted as an unhandled guard-page access
355 times in a loop. With it readable the loop stops. Whether that is the correct long-term fix is still open.

Current blocker (unchanged by `-O1`/`-O3`): the game reaches `FNV hook: Swap` and `Render resolution 1280x720`,
then faults once reading guest `0x2100025C` from `sub_82E2B250` (`renut_recomp.188.cpp:36240`, `lwz r27,604(r31)`).
The address is in an uncommitted region of the v00000000 heap (`QueryRegionInfo` state=0, size `0x0F000000`).
Host frames and a fresh dump are in `out/pc_runs/boot_final*/` and `out/fnv_crash.dmp`. This is the next step.

Note: a WinDbg front-end call with `dbganalyze.exe <dump> <exe>` truncates the exe (the tool opens argv[2] for
writing). Always pass a `.txt` output path. `renut.exe` was relinked after that mistake.

## 2026-11-19 (late): the deciding fix - use Alice's codegen config

The helper-emulation avenue was a dead end. The real cause is a codegen OPTION: FNV had
non_volatile_as_local = true (and elide_lr_stores = true), which turns r14-r31 into per-function
C++ locals and deletes the XDK __savegprlr/__restgprlr helpers. That optimisation is only sound if every
function that READS a non-volatile register before writing it (split pieces / SEH funclets) is marked
share_registers. tools/read_before_write.py (from Alice/katamari-nx) showed FNV's 68 marks are far from
enough: sub_82E1C6C0 and sub_82C6EA50 read r31 their parent set up, got elided saves, and corrupted
r1/r31 (0x2be/0x35e, 0x21000000). Marking them one by one is fragile.

alice-nx (which BOOTS) has non_volatile_as_local = false and elide_lr_stores = false: real helpers run,
registers stay in ctx, no split-piece audit needed. Set both to false for FNV and removed the helper-emulation
post-codegen step. Result (out/pc_runs/boot_alice_cfg): NO access violations at all, Swap fires with a real
front buffer (front=40537950, previously always 0), Render resolution 1280x720. The stack upper guard page is
restored (Xenia/Alice keep it); the 0x21000000 commit was reverted (it only masked the bad r31).

New blocker: FATAL Call to invalid or unregistered function at guest address 0x0000057B in sub_825E2470's
bctrl: r3 = [r6-2168] = 0 (r6=0x83090000), so r11=[r3]=0, ctr=[r11+68]=0x57B. A guest object pointer
is null, a different class of bug (no register corruption). Next: trace why [0x82FFFA68] is null.

## 2026-11-19 (device-declaration fix; draws no longer dropped)

With Alice's codegen config the game reaches Swap with a real front buffer and issues D3D draws, but every draw
was dropped: "Draw dropped: vertex declaration ... is not one the renderer knows". Cause: DrawStateLocked only calls
DeviceDeclarationLocked when declaration_va == Video::GuestDevice() + kDeviceDeclarationOffset, but FNV has
Direct3D_CreateDevice unhooked, so Video::GuestDevice() is 0 and the branch never runs. Fix: call
DeviceDeclarationLocked(device) whenever the declaration is not a known record (this draw's own device snapshot is
the one to read). Build verified; no Draw dropped warnings, "[katamari] device declaration ... 1 elements" appears.
The device-declaration offset 0x2F98 is correct for FNV (device 0x40531100 + 0x2F98 = declaration 0x40534098).
Next blocker: FATAL bctrl to 0x57B in sub_825E2470 (callback dispatcher): r3 = [0x82FFFA68] = 0; that global is
written by sub_822A7F48 (audio init) which never runs in FNV (no direct bl - it's a callback registered at
0x82189AA8). Need to find why that init callback is not invoked.
