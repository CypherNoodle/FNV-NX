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

6. Fixed the host build: the base's scripts pointed at another PC's VS/Python/drive paths, and three generated
   FFmpeg headers were absent. `rexglue.exe` now builds. Handoff note for the ultimate base is outside the repo.
7. Pointed `app/assets` at the game folder (a junction; gitignored) and ran codegen. The generator read the XEX
   correctly: Title-ID `425307E0`, Media-ID `4AC955AA`, version 0.0.0.3, image `82000000+1190000`. The first run
   failed validation with two `UnresolvedCall`s to a tail-branch thunk at `0x82D1B300`; `ppc_dis.py` confirmed the
   documented "function reached only by a tail jump" shape, so the address was registered in
   `app/config/renut_funcs.toml` and the second run completed: 441 generated files, 0 errors.
8. Started `tools/post_codegen.py` in full (still running).
9. The user supplied the DLC folder after the initial placeholders. It holds six `00000002` STFS packages (Courier's
   Stash, Gun Runner's Arsenal, Old World Blues, Lonesome Road, Honest Hearts, Dead Money), all for title `425307E0`.
   There is no title update. All six were extracted with `stfs_extract.py` into `<WORK_DIR>\dlc` (outside the repo,
   never committed): 9.5 + 58.4 + 406.7 + 448.6 + 252.7 + 247.1 MiB.
10. `post_codegen.py` needed two files the copy of the base did not carry because they are game-specific and
    gitignored: an empty `app/src/cpu/hot/hand.txt` and the `app/generated/hot/` directory. Both were created (empty).
    The full pass completed with exit 0 (42,617 indirect-call sites, 225,580 calls, 5,166 CAS rewrites, 19,704
    constant loads folded, 0 hand-written copies because there is no console profile yet).
11. Replaced the base's `katamari_keys.cpp` with `fnv_keys.cpp` (same shared keys and stubs, no game-specific text),
    removed the Katamari stage diagnostic from CMake and `renut_app.h`, and added an empty `banjo_hand_natives.h`
    for the include in `banjo_hot_guest.cpp`. First PC build failed because `out/glslang/StandAlone/glslangValidator.exe`
    was absent (gitignored in the base copy); `tools/build_glslang.bat` built it, and the PC build was retried.

12. PC build completed after adding `banjo::hand` enum values, display-sync stubs and the missing source files.
13. First boot run reached guest code and failed at pointer-only function `0x828F0358`; registered it with evidence.
14. Second run failed at `0x00000000` because every bare BSA path resolved to "no device". Added a game-neutral VFS
    fallback device for relative paths in the SDK (handoff note outside the repo) and rebuilt.
15. Third run read `Fallout.ini` and the BSAs correctly (VFS fixed) but still hit `0x00000000` with no GPU loaded.
16. Runs with `--gpu_plugin=xenos` survived 40/60/150 s without FATAL, but produced no captured frames. No picture is
    claimed: reNut's renderer is not in this build because no FNV D3D hooks exist yet.

Next: find FNV's swap/D3D hooks and set up reNut on the PC, then verify a first picture with RenderDoc. Console, PGO
and the installer remain deferred until their inputs exist.

## 2026-11-18 (reNut hooks + low-memory fix + dirty-disc investigation)

17. Mapped 243 reNut D3D hooks onto FNV addresses (22 hand-verified + 222 from FNV's render/sampler state tables),
    disabled the other 110 as `BANJO_RENUT_UNHOOKED_*`, enabled `KATAMARI_RENUT_HOOKS=1`. `D3DDevice_Swap_hook`
    confirmed firing (device 0x40534498) — the hook map is correct.
18. Root-caused the `0x78A00000` read crash: FNV's CRT uses guest `0x78100000..0x79100000` without an
    `NtAllocateVirtualMemory` call; on console that virtual range is backed by physical memory. Reserved+committed
    it at startup: crash gone, game reaches audio and `Render resolution 1280x720`.
19. New blocker: `XamShowDirtyDiscErrorUI` (exit) ~100-300 ms after boot, plus an intermittent null indirect call
    (`guest 0x00000000`). A/B proved both are independent of the hook map. Decompilation audit (72k functions,
    1 non-boot ERROR), function-start audit (1285/1285 valid) and import audit (203/203 exported) all clean — so
    the null call is a null function pointer in guest memory, not a decompile/import error.
20. Added HOST stack traces to `XamShowDirtyDiscErrorUI` and `InvalidFunctionTrap` (guest ctx was stale) to name
    the exact guest caller. Next, on the next clean build: run with `--fnv_ignore_dirty_disc=true`, symbolize the
    `FNV dirty-disc host frame` lines, then fix the triggering call. Removed the on-every-store diagnostic that
    skewed boot timing.

## 2026-11-19 (r1 fix + boot progress)

21. Proved the r1 corruption was not optimisation-dependent (`-O1` reproduced `0x2be`/`0x35e` exactly).
22. Found the root cause: XDK shared prologue/epilogue helpers save/restore `r28-r31`; `sub_82C6EA50`'s
    temporary `r31` write was written back to `ctx` by reNut, corrupting `sub_82C91C48`'s frame pointer and `r1`.
    Added `tools/fnv_helper_regs.py` to post_codegen to drop those write-backs. `FNV_R1_LOCAL_OFF=OFF` enables
    the detecting mirror; `REX_STORE_CARDS_OFF` kept defined for the recomp.
23. Kept the upper stack guard page readable to stop a 355-fault loop reading the stack-top sentinel.
24. Final `-O3` build clean; no r1 mismatches; game reaches Swap hook and `Render resolution 1280x720`.
    New blocker: single read of guest `0x2100025C` in `sub_82E2B250` (uncommitted v00000000 region).
    Next: trace where that guest pointer is built (r31 at the call is `0x40656650`, so the value changes later),
    or commit the region if it is a legit uncommitted allocation.

## 2026-11-19 (late, Alice config)

25. Root cause of the whole r1/r31 family: FNV's non_volatile_as_local=true + elide_lr_stores=true elide the
    XDK save/restore helpers; the 68 share_registers marks are incomplete (read_before_write.py audit). Alice
    (boots) has both keys false. Set them false, removed the helper-emulation step, added fnv_pch_decls.py.
26. Boot now has NO access violations; Swap with real front buffer, Render resolution 1280x720. Guard page
    restored, 0x21000000 commit reverted. New blocker: null guest pointer -> bctrl to 0x57B in sub_825E2470.

## 2026-11-19 (declaration fix)

27. Draws no longer dropped: DeviceDeclarationLocked is now called without the GuestDevice() gate (FNV has
    CreateDevice unhooked -> GuestDevice()=0). Game reaches Swap with real front buffer and issues draws.
    Next: null callback pointer at [0x82FFFA68] -> bctrl 0x57B; audio-init callback sub_822A7F48 never runs.
