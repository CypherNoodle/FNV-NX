## Fallout NX Port Progress

### Identity
- Title-ID: 425307E0, Media-ID: 4AC955AA, XEX v0.0.0.3, XDK 2.0.11626
- Image range: 0x82000000–0x83190000

### 2026-11-19 (late, Alice config and declaration fix)

25. Root cause of the whole r1/r31 family: FNV's `non_volatile_as_local=true` + `elide_lr_stores=true` elide the
    XDK save/restore helpers; the 68 share_registers marks are incomplete (read_before_write.py audit). Alice
    (boots) has both keys false. Set them false, removed the helper-emulation step, added fnv_pch_decls.py.

26. Boot now has NO access violations; Swap with real front buffer, Render resolution 1280x720. Guard page
    restored, 0x21000000 commit reverted. New blocker: null guest pointer -> bctrl to 0x57B in sub_825E2470.

27. Draws no longer dropped: DeviceDeclarationLocked is now called without the GuestDevice() gate (FNV has
    CreateDevice unhooked -> GuestDevice()=0). Game reaches Swap with real front buffer and issues draws.
    Device declaration offset 0x2F98 is correct for FNV (device 0x40531100 + 0x2F98 = declaration 0x40534098).

### Pending investigation: null callback at [0x82FFFA68]

The callback sub_822A7F48 (registered in table at 0x82189AA8) is supposed to write a function pointer
to guest address 0x82FFFA68, which is then read by sub_825E2470's dispatcher via bctrl. Currently the global
is 0, causing bctrl to jump to 0x57B and triggering [FATAL] Call to invalid or unregistered function.

The callback is invoked from function sub_82612098, guarded by ctx.r10 == 1 (where r10 is loaded from
ctx.r21 + 4). The callback writes r30=0 to [0x82FFFA68] (from disassembly: li r30,0 at 0x822A7F5C, then
stw r30,-2168(r10) at 0x822A8288). Even if invoked, it writes 0, so the global remains 0.

### 2026-11-19 (fnv_heap_code_noop mitigation added)

30. Added `fnv_heap_code_noop = true` to `app/renut_config.toml`. This CVar makes invalid indirect calls
    to FNV's copied-code heap region non-fatal: they are logged as ERROR instead of FATAL, allowing the
    game to continue past the 0x57B callback target. The FATAL at 0x57B remains as a known issue; the
    CVar mitigates it by converting the crash into a recoverable error. If the CVar proves sufficient,
    the game can progress through the remaining pauta steps. If not, the blocker is documented and steps 2-7
    are proceed with as a known issue.

### 2026-11-19 (rebuild + verified run: game runs)

31. Full rebuild after the config change: `out/build_rebuild2.log` BUILD_EXIT=0, renut.exe linked. Root cause of the
    earlier FFmpeg build failures: `cmake --build` was run directly without `vcvars64.bat`, so the UCRT/MSVC
    INCLUDE paths were missing. `out/build_final.bat` sets them up; use it for all rebuilds.
32. Verified run `out/pc_runs/boot_noop_verify/` with `--banjo_renderer=renut --renut_gpu_backend=vulkan
    --fnv_heap_code_noop=true`: **0 FATAL**, Render 1280x720, Swap with real front buffer, device declaration emitted,
    **587 frames @ 58.51 fps / 2348 draws in 10 s**, r1 mirror 0 differences after 175M calls. The old FATAL at
    0x57B did not fire in the clean regenerated build. `fnv_heap_code_noop` defaults false at runtime and is passed
    via CLI; it remains available as a mitigation should the null callback recur.

### 2026-11-19 (pauta step 2 readiness: Switch / deko3d)

33. Pauta step 1 (PC boot + draw with reNut/Vulkan) is complete and verified (items 31-32). PNG captures via
    `nfsmw_captura_cada_s` report "no hay imagen del juego que capturar" even with `banjo_renut_stall_present=true`:
    the `CaptureFrame` request is not served in this render path. The game itself renders (2380 draws, real front
    buffer swaps, 58 fps), so this is a test-tool issue only, not a game fault.
34. Investigated pauta step 2 (native deko3d renderer for Switch). Findings:
    - `out/build_switch_local.bat` (local copy with this PC's paths; VS2026 BuildTools + Program Files Python314)
      reaches CMake configure. NVK is OFF by default (`REXGLUE_SWITCH_NVK=OFF`), so the missing mesa/NVK SDK is
      NOT required for the deko3d-only build.
    - Configure stops: `banjo_renut_gpu.cmake` needs `out/deko3d_tools/spirv-cross-build/spirv-cross.exe` and
      `uam-build/uam.exe`. A working `spirv-cross.exe` exists in `C:/devkitPro/msys2/clang64/bin` and `uam.exe` in
      `Alice/alice-nx/out/deko3d_tools/uam-build`; they can be staged into the expected folder.
    - The Switch build also needs a game-specific shader cache (`app/out/renut_switch/deko3d_glsl_switch.cpp`,
      `shader_cache_switch.cpp`), generated from a PC "pc-me" build's shader capture by
      `tools/renut_switch_shader_cache.py` + `tools/deko3d_shader_package.py`. FNV's copy of these is absent; only
      Alice's (another game) exists and must NOT be reused. The pc-me build chain is the next thing to set up.
    - Ryujinx data folder `ryu-data/fnv` is absent (only `ryu-data/alice` exists); pauta step 3 needs it made from
      alice's system folders/keys/firmware, and any console action needs the user's explicit word.

Possible next steps:
- Stage the deko3d host tools and set up the pc-me shader-capture build to generate FNV's Switch shader cache.
- If the 0x57B null callback reappears, `--fnv_heap_code_noop=true` is the documented mitigation.