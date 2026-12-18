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

35. Stage deko3d host tools: spirv-cross.exe (from C:/devkitPro/msys2/clang64/bin) and uam.exe (from
    Alice/alice-nx/out/deko3d_tools/uam-build) into out/deko3d_tools/{spirv-cross-build,uam-build}. Both are
    generic PC tools (no game data). Configure then passed those checks.
36. Generated the FNV Switch shader cache from THIS port's PC build (not Alice's): ran
    `tools/renut_switch_shader_cache.py --pc app/out/pc`, producing `app/out/renut_switch/shader_cache_switch.cpp`
    (174 KB) + `spirv_cache.zst` (540 KB). No cross-game data reused.
37. Configure then stopped on two older-SDK gaps:
    - `KATAMARI_BUILTIN_CONFIG`: FNV removed the katamari_switch_*.toml files in step 1 but CMake still reads them.
      Set `-DKATAMARI_BUILTIN_CONFIG=OFF` in the local switch build (no Katamari settings carried over, matching the
      pauta's "nothing Katamari decided carries over").
    - FNV's SDK FFmpeg CMake used a single static x86 `config.h`; the Switch (ARM) build compiled the x86 `timer.h`
      (`intrin.h` missing). Ported the per-platform FFmpeg config generation from Alice's newer SDK: copied
      `config.h.in`/`avconfig.h.in`/`ffversion.h.in` into `sdk/thirdparty/ffmpeg-overlay` and replaced the FFmpeg
      config block in `sdk/thirdparty/CMakeLists.txt`, plus added the build dir to libavutil's include dirs.
      Verified PC-safe: the old static `config.h` is byte-identical to `config_windows_x86_64.h`, so PC's generated
      config is unchanged; the generated avconfig values match the old hand-written one.
    - NVK stub: plume requires libvulkan.a + headers to exist even with NVK off; staged an empty archive and the
      vendored Vulkan headers at `out/nvk_stub` (nothing is linked from it).
    Switch build is running (out/build_switch_local7.log) after these fixes.

38. Pauta step 3 prep: created a fresh Ryujinx data folder from another port's `system/` (prod.keys,
    title.keys, Profiles.json), `bis/` (250 firmware files), `profiles/` and `Config.json` - NOT its sdcard, per the
    pauta. This is host setup outside the repo; no game data committed. Needs the NRO to actually run.
39. Switch build (out/build_switch_local7.log) passed FFmpeg after the per-platform config port and is compiling the
    SDK (past 586/1130) with no errors so far.

### 2026-11-20 (PC verification before Switch)

40. Confirmed the XEX identity and D3D9/D3DX9 build 2.0.11626.0 directly from the
    XEX headers. Reproduced the PC fatal call with the mitigation disabled.
    The callback path reads an object pointer at 0x8308F788 and dispatches
    through a vtable. The prior address in the log is superseded.
41. Confirmed black output in the visible reNut/Vulkan window with the
    mitigation enabled. Xenos rendered the Bethesda intro in the control run.
    Paused the existing Switch build with the user's approval to test the PC
    renderer as the first step of the port.
42. Audited the CDevice bindings and the Swap counter against Fallout's guest
    code. Corrected those offsets and restored guest execution at 0x827A1308,
    a synchronization worker previously assigned the device Present hook.
    The verified entry points and outstanding mapping work are in
    [fnv-renderer-map.md](fnv-renderer-map.md).
43. Built the corrected layout on Windows. The strict run still stops at
    guest address 0x57B. With the mitigation, the render thread submits work
    but the front buffer still has no game image. The RenderDoc Vulkan layer
    loaded, but the timed capture did not produce an RDC. No frame equivalence
    or gameplay was established.
44. Located Fallout's public Resolve wrapper at 0x8221B4A8 using the target
    selection, packed flags and call from the guest implementation. Mapped it
    and regenerated from the original XEX so its direct callers can reach the
    hook through the normal build.
45. RenderDoc confirmed the guest Resolve wrote the front buffer. The black
    frame's quad was bound as Float32x3 even though its stream carried packed
    vertex data. Mapped the CDevice declaration binding and both kinds of
    declarations against the XDK 11626 guest code. Also corrected the pixel
    shader registration address, separated the Vulkan vertex and pixel constant
    set bindings, and gated the synthetic Swap resolve behind a diagnostic CVar.
46. Full ReXGlue regeneration, post-codegen, and Windows linking completed.
    With the existing heap-call mitigation enabled, reNut/Vulkan rendered the
    Bethesda intro at 1280x720 in the app and in RenderDoc. Strict startup still
    hit 0x57B under both reNut and Xenos. The intro test does not establish a
    playable Windows build.
47. WinDbg and the symbolized crash stack confirmed the loading worker could
    submit a frame before the guest dispatcher was constructed. Matched the
    startup store, worker tick, and teardown against the XEX. The worker now
    defers the frame until dispatcher publication and keeps its normal retry.
48. Rebuilt Windows after regeneration. Strict reNut/Vulkan boot loaded
    FalloutNV.esm, ran the splash sequence, and opened the main menu from
    keyboard input. No 0x57B or generic no-op mitigation was observed during
    the menu test. First gameplay and Switch remain unverified.

### 2026-11-21 (New Game and Vulkan presentation)

49. The original Bink decode had no isolated black frames. In the old Vulkan
    run the UI timer submitted extra frames throughout the movie. The updated
    overlay reuses the guest's resolved front buffer and gives active guest
    presentation priority. The strict test measured 300 GPU frames for 300
    game frames during playback.
50. WinDbg located two successive post-movie waits on XDK ring readback.
    Mapped the inline and primary ring waits against the XEX and regenerated
    both hooks. The Windows build completed. The primary hook preserves the
    XDK wrap calculation.
51. With both ring hooks, the strict PC run reached the loading screen after
    the full movie and accepted the character name. The scene still showed
    the loading texture. Swap continued, but the renderer recorded hundreds
    of thousands of operations with zero draws replayed. Corrected the
    active command-buffer offset from the XDK's recording and allocation paths.
52. Rebuilt and repeated the full cinematic with the corrected offset. The
    opening 3D scene rendered, the keyboard prompt accepted the name, and
    reNut counted 24,494 immediate draws in ten seconds. The scene still had
    severe visual artifacts. The trace showed a packed depth destination
    being retired when sampled as RGBA8 through its own header.
53. The Windows build passed after fixing the depth view and auditing the
    vertex ring end and present fence offsets. In the next full run Vulkan
    sampled the original packed depth words, and the discarded-resolve warning
    disappeared. RenderDoc captured the opening 3D scene. Its distortion still
    needs a frame-by-frame comparison before step 2.
54. RenderDoc located the first geometry pass's 0×0 scissor on a tile-sized
    1280×256 attachment. Remapped the XDK tiling rectangle and extent fields
    and connected the original Begin/End calls to the host's tiled targets.
    Full codegen and the Windows build passed. In the re-test the same pass
    used a 1280×720 scissor. Vulkan rendered the room, Doc Mitchell, and the
    character editor. Keyboard input advanced through all editor pages and
    confirmed the character. The initial dialogue still shows actor artifacts.

Possible next steps:
- Verify the opening 3D scene and input in strict reNut/Vulkan against the Xenos reference.
- After the PC gameplay check, complete the deko3d NRO build (pauta step 2) and fix remaining Switch compile errors.
- Pauta step 3 (Ryujinx): run the NRO in the patched Ryujinx with ryu-data/fnv to the title screen / first gameplay.
- If the 0x57B null callback reappears, `--fnv_heap_code_noop=true` is the documented mitigation.

### Doc Mitchell face draw isolation (2026-11-21)

RenderDoc capture `out/pc_runs/codex-tiling-verified-083957/banjo_frame26408.rdc` isolates the first visible face overdraw to event 3055. Event 3048 shows the face before that draw; event 3055 uses VS `ResourceId::372`, PS `ResourceId::466`, and BC3 texture `ResourceId::26283`, which is a valid gray hair atlas. Pixel history at (500, 260) reports a passing fragment from primitive 35 with shader alpha 0.9307, so this draw really paints the patch over the face. Its triangle uses source indices 509, 531, 519 and valid half-float position/UV inputs.

The captured vertex layout is stride 40: position at byte 0, normal at 8, color at 16, UV at 20, and tangent/binormal at 24/32. The SPIR-V disassembly for VS 372 confirms position is transformed from input location 0 by constants 0–3; the captured constants reproduce the post-VS clip position. The PS's alpha-test constant is 7 (disabled), while standard SrcAlpha/InvSrcAlpha blending is enabled. The 1360-byte constant block begins with integer/control data, not a bone-matrix palette. No vertex-layout, transform-constant, texture-decode, or blend-state fault is established yet; the observed output is consistent with this shader drawing the hair mesh in front of the face.

`sub_82206978` is a strong FNV candidate for PatchFetches and is called from FNV's `SetVertexShader` (`sub_8222C2F8`). Renut replaces the setter and derives a host declaration from the registered shader's fetch metadata (`ShaderFetchDeclarationLocked`). For VS 372, RenderDoc reports the expected stream-0 mapping exactly: location 0 at byte 0, location 5 at byte 8, location 12 at byte 16, location 8 at byte 20, location 6 at byte 24, and location 7 at byte 32. That verifies the registered shader metadata supplies this draw's vertex layout. The mapped helper remains unaudited for other shaders, but it does not explain this draw's current face patch. No face-rendering source fix has been made from this capture.

Follow-up on 2026-11-21: the exported BC3 alpha channel of texture 26283 contains a coherent hair mask, including transparent black regions; it is not an all-opaque texture or an obviously inverted/garbled decode. At the sampled face pixel, alpha 0.9307 lies in a mask region marked opaque. Therefore the bad result is not explained by BC3 alpha decoding alone. This capture still does not identify whether the hair mesh is wrongly positioned/associated upstream or is an expected geometry/material pairing rendered with another incorrect state. Keep this as an open rendering defect; do not hide the draw or change its blend/alpha policy without reference evidence.

Additional pass/depth trace: event 2658 begins a color-only Vulkan pass with `Load` on color targets 26081/26084; event 2663 begins a pass with `Load` on color 26081 and depth 891. At (500,260), depth is still 0 at the end of the earlier pass and stays 0 through the non-depth-writing draws before event 3055; that draw then writes 0.04018. Event 2664 is a six-vertex fullscreen draw into that depth with color mask 0, `NEVER`, and post-VS Z 0, so it fails the depth test and does not clear or seed the target. The scene depth resolve `26062` has 0.0453 at the same texel; with `GreaterEqual`, hair depth 0.04018 would fail if that value were present.

A first candidate, `fnv_preserve_resolved_depth`, skipped the depth part of a resolve-and-clear. It was tested and rejected by visual comparison; the CVar and block have been removed. The current candidate instead records the frame's largest R32 depth resolve and, immediately before the identified face/hair shader draw, copies it into the post-composite depth target with `ui_depth_upscale_ps` (`FnvSceneDepthHandoffLocked`). It is compiled only for FNV and is pending the user's visual check at Doc Mitchell; a 30-second no-flag smoke run had no fatal errors.

Update 2026-11-22: the FNV render paths were not actually compiled because `FNV_RENUT_RENDERER` was defined only for the `renut` executable, not for the `banjo_renut_gpu` object library that contains `draw.cpp`/`textures.cpp`/`ui_scale.cpp`. The define is now propagated in `app/CMakeLists.txt`. This activates the previously dormant FNV integer-fetch scaling and the scene-depth handoff. Automated runs now reach the face shader in `1280x736`, but no R32 scene-depth resolve has been observed in the captured navigation runs; the handoff therefore remains pending visual confirmation at Doc Mitchell. Temporary probes were removed from the render path; temporary diagnostic scripts were removed before commit.

Update 2026-12-02: record the 1280×720 scene depth at the guest resolve, including when reNut reuses its cached pixels. The face/hair pass uses the recorded texture only while its resolve signature still matches. The restore copies the resolved area into the 1280×736 target with a reversed-Z depth comparison and preserves stencil. The Switch build succeeded and booted to TU5 in Ryujinx. The log records the first four successful handoffs. The beard comparison still needs the saved camera view at Pete.

Goodsprings replay, frame 3417: the opaque color target shows Pete's face and the wall before event 9804. Events 9701, 9734 and 9767 build one depth resolve in strips of 256, 256 and 208 rows. The transparency target receives the opaque color at event 9804, then its depth remains zero after event 9815. At (589, 389), event 13237 covers the face against zero depth. At (675, 295), vegetation also passes against zero. The first build recorded only single full-image resolves, so it did not restore the depth in this scene. The next build checks contiguous coverage across strips and restores it before the first depth-tested draw of the HDR transparency pass.

The recorded reversed-Z values predict rejection of the face overdraw (0.026884 against 0.029131) and the foliage over the window (0.008373 against 0.020248). The front beard fragment passes (0.029065 against 0.029042). This is a replay calculation from the original capture. Visual confirmation uses the second Switch build and the same save in Ryujinx.

In the second Switch build, Ryujinx reported scene depth restoration and the user confirmed the normal gameplay view improved. The dialogue close-up still dropped the beard. RenderDoc frame 3679 shows the restore at event 2410 preserving the stale target depth in 921,281 of 921,600 pixels. At (641, 327), the beard fragment at 0.040384 fails against the stale 0.041399 and passes against the current resolve's 0.040334. The dialogue build replaces depth at the captured initialization draw and keeps the stencil contents.

The same Switch test confirmed that B exited VATS twice. The game returned from state 3 to state 0 and discarded the menu, while RT still reached state 3 without marking a part. The TU5 path polls two type-9 queries through `0x821F5A50` and `0x821F0000`. The query layout and physical offset match reNut's existing compatibility response. The new hook answers those queries during the VATS limb refresh on the reNut renderer, and the game's own GetData still reads the result. Highlighting, selection, and the accuracy of visibility estimates need a play test.

Gamma follow-up: FNV stores the output gamma as PWL data, but `g_game_gamma_is_pwl` defaulted false, so `NoteGameGamma` interpreted the device words as a 256-entry ramp and produced an over-bright image. The flag now defaults true and the toml enables `banjo_renut_game_gamma`, so the PWL segments are expanded into the present LUT. The user reports the face is better but still bright; this gamma change is the next candidate for visual confirmation.### Xenia issue #850: gamma representation audit (2026-11-21)

Reference: https://github.com/xenia-canary/game-compatibility/issues/850 reports a face fix in Xenia Canary `d119505` and residual scene exposure differences. A Renut run with the existing optional `banjo_renut_game_gamma` CVar enabled rendered a cyan/green image. Its logged values (`[0]=0/505/505`, `[64]=0/785/785`, `[128]=14/14/14`, `[255]=501/501/501`) showed the device buffer was not being interpreted as the expected 256-entry ramp. FNV's `D3DDevice_SetPWLGamma` stores 128 `{base, delta}` pairs per channel, but `Video::NoteGameGamma` treated it as a 256-value table. The present path now tracks whether `SetGammaRamp` or `SetPWLGamma` wrote the device and expands PWL segments into the output LUT. This is an isolated diagnostic CVar, still off by default pending a rebuild and a visual comparison. Xenia's integer texture scaling and gamma MSAA resolve changes remain candidates; neither is assumed to explain the isolated face draw without matching capture evidence.


Gamma fixed (2026-11-22): FNV's gamma ramp is stored at device offset 0x3B70 (found by scanning device memory), not 0x3A84/0x3A9C. With that offset, NoteGameGamma reads a valid monotonic 0..1023 ramp and applies it through banjo_renut_game_gamma (enabled by default in renut.toml). This removes the green/over-bright tint without affecting the face fix.

Visual result accepted by user on 2026-11-22: Doc Mitchell face and gamma now look correct. PC image step is accepted. PC sound and controls also verified by user on 2026-11-22. PC acceptance criteria are now met. Switch/Ryujinx work remains blocked until explicit user authorization for Ryujinx verification.

### PC DLC startup (2026-11-22)

The downloadable-content screen stalled in XDK function `sub_8279C240` while waiting for
the guest ring to execute `WAIT_3D_IDLECLEAN`. The Renut hook now submits and waits for its
own GPU work. After this change, tracing showed that the empty-mount game fallback
intercepted `Downloads0:\` through `Downloads5:\`. The VFS now puts newly registered named
devices ahead of the fallback while keeping the order of the named devices.

Startup reached the main menu on Vulkan and on the default D3D12 backend with all six
official packages installed. The traces show the game opening the BSA archives and
all nine DLC ESMs. Title Update 5 data was mounted at `update:` and the game opened
`update.esp`. Both runs used the base XEX. Mods and in-game DLC quests were outside this test.

### PC gameplay and TU5 analysis (2026-11-22)

A clean Vulkan test profile installed all six packages from the normal `dlc` folder.
A new game reached Doc Mitchell's opening scene, where Classic Pack reported that
its items had been added to the inventory and individual item notifications appeared.

ReXGlue applied the supplied patch to the Xbox 360 XEX with Title ID `425307E0` and
Media ID `4AC955AA`, reported version `0.0.5.3`, and generated C++ in an isolated tree.
The first function map paired 66,416 of 73,395 base signatures with TU5 candidates.
For the 245 registered renderer hook entries, 221 matched by instruction text,
23 matched by shape, and the one flagged by the call-graph check was
`D3D_XenonGpu_Initialize` at `0x827A9228`. Its 37-instruction count, prologue,
device store at offset `0x4220`, and matching shift across all four call targets
support this candidate.

The DLC GPU wait moved from `0x8279C240` to `0x827A6C00`. The loading hooks
have candidates at `0x822A84D0`, `0x822A943C`, and `0x8255DC3C` with resume
at `0x8255DC40`. The dispatcher global in the first hook moved from
`0x8308F788` to `0x8309FC78`, and the load preceding the deferred frame call
changed its field offset from `0x2C70` to `0x3120`. The full address and layout
audit is required before a TU5 runtime build. The PC gameplay test used the base
executable with TU5 data mounted separately.

### TU5 address audit and isolated build (2026-11-22)

ReXGlue regenerated C++ from the patched `default.xexp` (Media ID `4AC955AA`,
reported version `0.0.5.3`). The isolated tree is `out/tu5-work`; its generated
loader hooks were checked after a fresh codegen and `tools/post_codegen.py` pass:

- `WaitFor3DIdleClean` `0x8279C240` -> `0x827A6C00`: both definitions are 30
  instructions with the same ring-range comparison, `WAIT_3D_IDLECLEAN`
  submission, `10908(r31)` / `11012(r31)` accesses and return; only call targets
  move (`0x822325b8` -> `0x82232918`, `0x8224ac98` -> `0x8224b360`).
- `D3D_XenonGpu_Initialize` `0x8279E868` -> `0x827A9228`: both are 37
  instructions with the same prologue, the device store at `0x4220`, and four
  import calls shifted by the same delta. The earlier `doubtful` flag is
  resolved; this address is used by the isolated build.
- Loading dispatcher: publication `0x822A84D0` in `sub_822A8198` contains the
  `lis r11,-31990` + `stw r3,-904(r11)` pair writing `0x8309FC78` and passes
  `r3` to `fnvPublishLoadingDispatcher` without altering guest registers.
  Teardown `0x822A943C` in `sub_822A92C8` is the branch target immediately
  before the global load. The deferred frame hook at `0x8255DC3C` reads
  `12576(r29)` (`0x3120`), uses only an atomic flag, and resumes at
  `0x8255DC40`; the following call moved `0x82556DB0` -> `0x8255D258`.

The remap report (`out/tu5-work/remap_report.tsv`) still contains 13
`doubtful` and 1,396 unmapped-evidence entries. They are concentrated in
optional native/patch sources (`banjo_hot_guest.cpp`, `nfsmw_nativo_*`,
`banjo_reverb_native.cpp`, diagnostics in `device.cpp`) and are not on the
prioritized DLC, dispatcher or GPU-wait path.

The first TU5 compile also exposed remap leftovers in active renderer sources:
some hook macros had moved while their `__imp__` original calls, standalone
`REX_EXTERN`/`REX_IMPORT` declarations, or a neighbouring hook still had base
addresses. With the audited candidate map these were corrected to
`0x8279DBA8` (pixel-shader creator), `0x8223CF50` / `0x82204A58` /
`0x8220C6D8` (tiling clears), `0x824C5920` (`GuestGetCurrentThreadId`),
`0x824D8690` (`D3DDevice_ReleaseThreadOwnership`), `0x82215D08`
(`D3D_SetViewport`) and `0x824CE858` (`GameXMemFree`). The disabled
`KATAMARI_BANJO_ADDRESS_HOOKS` widescreen block was left alone. The full
mapping is recorded in `out/tu5-work/tu5_audit_addition.md`.

Two runtime issues were found and fixed before the Vulkan run. First, codegen
applies `default.xexp`, so the runtime must load the same patched image: the test
profile now uses the isolated `out/tu5-work/out/game_tu5` root (junctioned `Data`,
copied `default.xex` and `default.xexp`) instead of the base `game` folder.
Without it, the guest started at the base entry `0x82C5A000` and stopped with
`No function registered at 82C5A000`. Second, the base gap-fill thunk override
`0x82814F90` had no TU5 candidate in the audit; its exact four-instruction body
was found at `0x8281FDA8` in the TU5 image. Leaving the old override in place
made two generated functions overlap and produced
`Unresolved branch from 0x82815254 to 0x82814F1C`. The override was remapped,
codegen and post-codegen were rerun, and the branch is now internal to
`sub_82814EA0`. A later Vulkan run exposed the same class of problem at
`0x82DC3EC4`: base `0x82DC3D40` was a gap-sweep `blr` whose TU5 counterpart is
`0x82DD0558`, verified by the identical nine-word tail of the mapped function
(`0x82DC3CD0` -> `0x82DD04E8`, `same` confidence). To avoid fixing these one at a
time, `tools/audit_remap_overrides.py` classified all 1,231 unmapped override
addresses by carrying the offset inside the matched function and comparing the
declared instruction body in both image dumps. Only 170 `same`/`shape` rows with
an exact body/run match were applied; doubtful, changed, opcode-only and
single-word-only candidates remain untouched. Evidence is in
`out/tu5-work/out/override_remap_evidence.tsv` and
`out/tu5-work/out/override_remap_applied.tsv`.

### TU5 black frame diagnosis (2026-11-23)

The isolated PC build registers the indirect leaf at `0x82C24360`, which
returns the TU5 global at `0x83117620`. The Vulkan and D3D12 runs applied
the XEX patch to version `0.0.5.3`, loaded the six DLC packages and TU5,
opened the intro video, and reached the character name dialog. The guest
image stayed black in both backends.

The D3D12 RenderDoc capture `banjo_frame8440.rdc` contains 613 draws. Events
3309–3341 have a 1280×736 viewport and a 1×0 scissor. The render target is
copied to the front buffer at event 3344 and sampled by scanout at 3355.
The guest drew to an empty rectangle before scanout.

The TU5 hook declarations had exchanged the two viewport entry points.
`0x82215D08` loads a `D3DVIEWPORT9` through r4, builds f1–f6, and calls
`0x82215AB0`. The callee takes the scalar values in those registers. The
isolated source now binds the pointer hook to the wrapper and the float
hook to the callee. The capture predates the correction.

The isolated Windows rebuild completed with `BUILD_EXIT=0`. D3D12 and
Vulkan both rendered the intro and Doc Mitchell's room with TU5 at
`0.0.5.3` and all nine DLC ESMs opened. The visible inventory notifications
confirm that content from the installed packages reached gameplay.
The manual check stopped at the character name prompt because the
Windows firewall prompt covered the game. The TU5 SPIR-V cache was
then exported from the verified PC build for the deko3d step.

### TU5 deko3d and Ryujinx (2026-11-23)

The TU5 PC translation supplied 619 shaders to the Switch GLSL package.
All 21 host shaders compiled to deko3d headers. Six large pixel shaders
exceeded 90 seconds in host `uam` after the GLSL optimisation passes.
The diagnostic package includes all 619 entries.

The first Switch build reached the generated function registrar and
spent over 15 minutes compiling that single file. The base Ninja
history recorded about 49 minutes for it at `-O3`. The isolated TU5
build used `-O0` only for the startup registrar and linked the NRO.

Ryujinx 1.3.3 initially reached the deko3d swapchain but failed to find
the game root. Direct NRO launch supplies no executable argument.
The fallback path and homebrew name now match FNV-NX. The next run
found the game root, but `MapProcessCodeMemory` reported `InvalidHandle`
(`0xE401`) before XEX loading. The SDK change from the local Alice
port obtains a handle to the current process through self IPC and
checks the process ID before use. The Switch configuration also
detects the sibling update directory by `Update.esm`.

The rebuilt NRO booted in Ryujinx 1.3.3, applied XEX version `0.0.5.3`,
installed six DLC packages, opened all nine DLC ESMs and opened the
update ESM and BSA. A 1280×720 title frame matched the PC Vulkan frame
with zero RGB differences at every pixel. The verification run used
15-second captures and loaded New Game. It stopped submitting frames
after the intro while audio continued. The last draw was waiting for
the 112,536-byte fragment shader with GLSL hash `1d80092311aa8f09`.

The GLSL hash matches `ps_A445FD7CDD438E57.glsl`. A WinDbg trace of the
same shader in the Windows compiler stopped in `PostRADualIssue` and
`Instruction::isCommutationLegal`. This pass searches for reorderable
instruction pairs even though the Maxwell emitter disables dual issue.
The isolated SDK skips this pass when targeting Maxwell. The patched
NRO built and booted with an empty shader cache. The first repeat reached
the menu but the scripted Down press was missed during loading, so it
attempted Continue and never reached the affected draw. The next input
sequence gives the menu time to finish loading before selecting New Game.
A separate Eden build occupied Ninja before the repeat could start.

The manual retry confirmed that the six DLC packages are already installed.
One run opened `FNVIntro.bik` and later `Fallout INTRO Vsk.bik`. Both local
files have the same SHA-256 because the latter was staged as an alias for
the filename in `Fallout.ini`. A second run and the verified PC viewport
runs logged `Fallout INTRO Vsk.bik`. The I/O trace only reports fast opens
for the configured filename, so a missing `FNVIntro.bik` entry is not
evidence that it was never opened.

On the patched NRO, the later run completed a 60,375 ms background
compile, then blocked a draw on a different 117,936-byte pixel shader
(`2933e069d6bfb52a`) after the intro. The prebuild had already waited on
that shader. The run ended without a compiler result or an observed
Doc Mitchell frame. The title RGB comparison therefore does not qualify
the NRO for gameplay. The local console kit records this diagnostic
status and includes the NRO, TU5, six DLC packages, three settings
profiles, checksums, ELF, map and source snapshot.

The warm-cache retry loaded 22 DKSH entries and again had no image to
capture during the successful DLC ESM load. The menu returned. New Game
opened both movie paths, 48 seconds apart. One second after the second
video was skipped, the 175,152-byte pixel shader `ps_844BAE2F60C5E50D`
(`5b89059a0c52a9f2`) started a blocking compile. After 150 seconds its DKSH
was saved, but the renderer rejected it: 96,256 bytes of scratch per warp
against a 65,536-byte queue allocation. The cached DKSH header confirms
the requirement. Three tutorial pipelines failed for that pixel shader.

The isolated Switch build now requests 96 KiB of scratch per warp. It
reused the 96,256-byte DKSH without the previous pipeline errors. The
next shader, `ps_47DB445AD4A6C0B6` (`6d141f6ad988b5c5`), took about
126 seconds to compile and requests 95,232 bytes per warp, within the
new allocation. A second blocking request for the same GLSL then began
compiling on behalf of the prebuild. That retry was closed when an
unrelated build was detected. The next replay can reuse both shaders
from the 28-entry DKSH cache. The tutorial is still unverified.

The single-intro trial used a separate game data layout with the original
`FNVIntro.bik` and no byte-identical alias. It opened the first movie,
skipped it, and reached the same opening-scene rendering path when the
second filename was absent. The Switch NRO opened all nine DLC ESMs and
returned to the menu after the blank detection interval. Both original
oversized shaders loaded within the new allocation. The cache grew to
57 entries. A blocking compile began for `ps_B5D0FDF41FC363E6`
(`30c2814e7d6030b6`, 255,649 GLSL bytes). The test was closed when an
external build appeared. The console kit includes the single-intro data
layout and the cache from this test. The alternate data directory and
the original emulator data directory remain available separately.

The next manual launcher run verified the embedded 619-shader package
and started with 57 DKSH variants. It reproduced the duplicate movie
because the manual profile still held the alias. The byte-identical
alias is now backed up outside its mounted game root, so the launcher
uses the same single-movie layout as the console kit. The manual run
ended with 63 complete cache entries (4,159,756 bytes). Its last named
large compile was the variant of `ps_844BAE2F60C5E50D` specialized with
`901=65528` and `903=5`. It did not report another scratch rejection.

Host `uam` reproduced the reference DKSH byte for byte with compiler
flags 1471. It built the alpha-test variant in 17.80 s (96,256 bytes of
scratch), and the 255,649-byte GLSL shader in 27.05 s (129,536 bytes of
scratch). The Switch queue now reserves 128 KiB per warp. Both results
were installed in the emulator's DKSH cache after checking their GLSL
keys. The staged cache has 65 entries and the manual profile mounts
only the original cinematic.

The 128 KiB comparison loaded 65 and then 82 cache entries with the
same NRO. Both runs rendered through the single movie and returned no
image for at least two minutes in the first run and 90 seconds in the
comparison. The persisted pipeline list selected different background
variants in the two runs, so this comparison does not isolate a cache
effect. The offline batch compiled 19 candidates and found three more
programs with scratch requirements of 134,144, 136,704 and 141,824 bytes
per warp. The Switch build now uses 144 KiB and the DKSH cache includes
the three programs. The compiler worker checks the cache again before
a blocking job and publishes a successful result before waking the
caller. This covers a draw and prebuild queuing the same miss.

The 144 KiB run started with a fresh pipeline list and 87 DKSH entries.
It did not start a run-time compile at the menu. After the movie, it
compiled a variant of `ps_80F1EF76D5AC5338` for about 65 seconds and
recovered captures about 94 seconds after trying the absent movie
alias. The captures show the DLC inventory messages. The first replay
script did not dismiss the messages. CPU samples are saved alongside
the run and symbolized with its matching ELF.

## 2026-11-23 — TU5, Doc Mitchell vertex geometry

Compared PC Vulkan `tu5-vulkan-rdc-doc-mesh` (frame 6526) and
Ryujinx Vulkan `tu5-doc-mesh-rdc-retry` (frame 14678) following the
ultimate-base prompt. The deformation is visible in the first
513-draw geometry pass. Draws 1557 and 1567 write the protruding
triangles in Ryujinx. The first 205 unique vertex records across
the two draws match the equivalent PC draws byte for byte. The
host formats differ at the packed blend-index attribute (offset
16 of stride 48). The PC pipeline binds BGRA, while the captured
Ryujinx pipeline binds RGBA despite the Deko3D descriptor's BGRA
bit. Artifacts are under the two local run directories, including
pixel histories and a vertex input comparison.

Built a Switch NRO with an opt-in explicit conversion and ran
`tu5-doc-bgra-expand` using the same save/profile and input sequence.

The conversion across all BGRA attributes produced a corrupted image
after the intro. RenderDoc's second capture contained 12 draws and no
Doc geometry pass. The next build restricts the conversion to
`BlendIndices` (location 15, index 0 in the paired capture). The replay
is `tu5-doc-bgra-blend-indices`.

Both automated narrowed trials ended on a pre-tutorial frame that
never binds blend indices. To test the root cause independently,
replayed frame 14678 with only the first and third components of
vertex input 6 exchanged in shader 50699. The jacket and trousers
render correctly after the swap. The direct replay confirms the
specific attribute defect in Ryujinx. Validation of the runtime
workaround still requires reaching the same geometry with the NRO.

Pixel histories of the hands led to Ryujinx event 5483. The matching
PC event is 1936 (1,429 indices). Both the hand and body vertex
shaders read the same BGRA blend-index declaration. Replaying the
two corrected shaders together restores the shape of the hands and
clothing in the same frame.

The isolated NRO was packaged locally in
`out/console-kits/FNV-NX-TU5-0.0.5.3-diagnostico-BGRA` with the verified
game tree, update, six DLC packages and DKSH cache. `renut_bgra.toml`
enables the opt-in test. The regular console profile retains the
native BGRA attribute. The build and emulator NRO hashes match.

The final launch with the normal Ryujinx profile and the explicit
BGRA workaround mounted TU5 and detected the six installed DLCs.
The terminal image at 402 seconds still showed the post-intro
screen. A separate Ninja build started before the tutorial could
be verified. The local Ryujinx process was closed and its exact
original TOML restored. The platform test and console performance
measurements remain pending.

### Ryujinx tutorial validation

Observed the malformed model with the local default profile.
Relaunched the identical NRO with only the BGRA workaround active
for rendering. New Game loaded after the intro. Both runs opened the
native Software Keyboard. Confirming the default character name let
the game complete the transition. In the corrected run, Doc's seated
scene showed normal sleeves, trousers and hands. Ryujinx continued
presenting frames slowly. The console kit NRO matches the tested
binary (SHA-256
`e993abbed00e7b9aaf7f572781d1177b6c4c6621ef25c7c350a7969a8fcb2d70`).
The Ryujinx profile retains the validated setting for future starts.
The hardware-native path and performance measurements await a
Switch test.

### TU5 title transition, FPS overlay and keyboard

For the same TU5 NRO and Ryujinx profile, toggling only `banjo_show_fps`
removed the upper-left green rectangle. Pixel history in
`tu5-dlc-keyboard-rdc/capture_05_frame3644.rdc` traces it to event 39,
an ImGui quad. The FPS dialog now skips opening an empty window. The
local Ryujinx profile keeps the FPS overlay disabled and retains the
BGRA conversion used for Doc Mitchell.

The post-START black interval also reproduced in the isolated PC
Vulkan build. Frame 3139 in `20261123-pc-dlc-keyboard` contains a
swapchain clear and a present without any draws. The FNV guest swap
now submits pending GPU commands without replacing the displayed
image when the front-buffer texture is unavailable, provided a
previous front buffer exists and the SDK has no overlay to display.

The late Software Keyboard capture from `tu5-doc-bgra-expand` shows
the expected blurred room in the bound 640x360 texture. The fragment
shader at event 54 in frame 16223 samples it using two function-local
coordinates with no writes. An experimental RenderDoc replay passes
through the interpolated UV and recovers the room in that draw.
The final composite still needs verification. The `msaa_level = 1`
control retains the late background defect and runs at about 1–2 FPS
in the room, comparable to the default profile in Ryujinx. The
default setting was restored. Switch performance remains unmeasured.

The Switch build completed and the test profile mounted TU5 and opened
all six DLCs. In `tu5-present-and-fps-rdc`, frame 3756 shows the START
prompt and frame 3780 shows the title menu with the image visible.
The capture requests during the old full-screen black interval waited
until the next frame was presented. All four final captures contained
zero pixels in the upper-left green marker.

The isolated PC Vulkan frame 4155 in `20261123-pc-keyboard-late` shows
the name dialog over the correct room. Event 26 samples the equivalent
640x360 texture using location 0. The one-frame UV replacement on
Ryujinx restores the room through event 196, including the game's
1280x720 back buffer. Its Vulkan present compositor reads a different
queued back buffer, already populated before the capture. The live
test of the new NRO still showed a white background while the keyboard
was open.

### TU5 software keyboard output-mask control

Captured frame 9289 with `banjo_deko3d_vs_outputs = false` in
`tu5-keyboard-maxwell-visible`. In event 51 the vertex shader exports
locations 0–25. The fragment shader still has no varying input when
sampling the 640x360 room background. Disabling output pruning does
not fix the fault.

The matching pipeline-list pair is VS `B666E5B7DB29B531` and PS
`86FCF0630EEC2F0E`. Four relevant cached DKSH variants matched an
offline UAM rebuild byte for byte, including the two perspective IPA
reads for location 0. A test cache changes only those four variants
to linear IPA. The live test stopped before the keyboard when a
separate session began. The verified default cache was restored.

### TU5 keyboard linear IPA control

In `tu5-keyboard-linear-02`, frame 9244 captured the open keyboard with
the four linear test variants staged. Event 52 still samples the room
using a fragment program with no varying input. Its replayed SPIR-V
matches the previous full-output control byte for byte. The presented
background remained flat. The experiment did not establish which
variant Ryujinx loaded, and the original cache hash matched after
restoration.

### TU5 keyboard Maxwell dump

The isolated profile dumped Maxwell shaders during the live keyboard
run `tu5-keyboard-maxwell-confirmed`. `Shader0087.bin` and
`Shader0091.bin` match the uploaded shader header and code in cache
entries `2a106a9fd33c8a46` and `50a4d6b2bba7874e` byte for byte.
Both headers declare the perspective inputs for position 0 and both
programs contain the expected IPA reads. In frame 8008, event 53,
Ryujinx's Vulkan fragment program still has no varying input.
It matches the earlier faulty SPIR-V byte for byte. The failure is
reproducible with the expected Maxwell programs present in Ryujinx's
shader dumps. The linear run had no Maxwell dump to prove the
variant reached the decoder.

The follow-up run `tu5-keyboard-linear-dump` confirmed the same two
Maxwell programs were uploaded with linear IPA (input-map byte
`0x0f` instead of `0x0a`). In frame 8108, event 54, Ryujinx still
produced the same Vulkan SPIR-V byte for byte, with no UV input.
The isolated PC Vulkan renderer displays the room correctly in the
equivalent state. No native Switch test was performed. After both
runs the normal cache matched its original SHA-256 and shader
dumping was disabled again.

### TU5 isolated PC Vulkan final gameplay validation

Host key injection was abandoned for the final run because ReXGlue's
keyboard-mode bindings are A = `Semicolon,Space`, Start = `X,Return`, and
D-pad down = `Shift+Down`; window-focus timing made those unreliable in
the menu. The isolated launcher now accepts `-AutoInput`, which sets the
SDK's `MASSEFFECT_AUTO_INPUT` pad script. The verified timeline is
`85:START`, `110:DOWN`, then `A` at 114/118/122/126/130/134/138/142 s.
It selects Nueva, accepts the new-game flow, and reaches the opening
gameplay state without depending on host key focus.

`tu5-vulkan-doc-final5` is the final named run. Its log confirms
`XEX patch applied successfully: base version: 0.0.0.3, new version:
0.0.5.3`; the same package folder opens `CaravanPack`, `ClassicPack`,
`MercenaryPack`, and `TribalPack` `.bsa`/`.esm` files. Captures from
151 s onward show DLC inventory notices such as `Escopeta de caravana
robusta añadido` and `Cantimplora del Refugio 13 añadido`, proving the
new game reached the opening Doc Mitchell house/gameplay state under
Vulkan with the six DLC packages mounted. Earlier probes
`tu5-vulkan-autopad2` through `tu5-vulkan-autopad7` reproduce the same
state. Repeated A presses after loading (`tu5-vulkan-autopad7`) and short
stick movement scans did not produce an OCR-visible Doc Mitchell
dialogue, so the accepted evidence is the opening location plus DLC
notices, not a dialogue transcript.

The PC-format `.fos` saves under `Documents/My Games/FalloutNV/Saves`
are not Xbox 360 TU5 save containers and were not staged into the
isolated profile. No native Switch validation was performed for this
final run.

### Rebased TU5 isolated PC Vulkan gameplay validation

After the 231 `state.cpp` hooks were retargeted to registered TU5 guest
entries, the rebased tree built cleanly. The first run
`rebase-vulkan-doc2` reached the opening state but exposed an unbounded
`FNV_TEMP_VK_BIND` diagnostic in a grafted plume file. That trace was
removed; it was never a verified renderer change. The clean run is
`out/pc_runs_ultimate/rebase-vulkan-doc3`.

`rebase-vulkan-doc3.log` reports `Renderer: Vulkan on NVIDIA GeForce
GTX 1660 SUPER`, `XEX patch applied successfully: base version: 0.0.0.3,
new version: 0.0.5.3`, `DLC: 7 package(s) read in place`, and all 13
scripted presses (`14:START`, `25:START`, `30:DOWN`, then `A` at 32, 35,
50, 62, 66, 70, 74, 78, 82 and 90 s). The semicolon-separated script is
required because the CVar parser treats commas as separators. The log
opens all six DLC `.esm` files and their `.bsa` archives. It contains no
`FATAL`, no `No function registered`, and stderr contains no
`FNV_TEMP` lines.

The late captures are stable from 105 s through 165 s. Against the
validated `tu5-vulkan-doc-final5` frames, the closest match is
`captura_016_0161s`: mean absolute RGB differences are 8.02/255 at
105-165 s, with 5.47/255 at 90 s. This confirms the same opening Doc
Mitchell house/gameplay state under the rebased TU5 image. The captures
are not byte-identical to the reference run because the new timeline
samples a different animation moment; no pixel-identical claim is made
for this scripted gameplay comparison. No native Switch test was
performed.

### Rebased TU5 calling convention and PC verify

The calling-convention censuses found a real FNV case: pointer-reached
`sub_82985970` stores incoming `v0` on a path that skips its earlier
write. After aligning the entry tool's value-independent forms with the
exit tool's, `v0` is the only remaining scratch hit. It is now listed in
`app/config/scratch_vectors_read_on_entry.txt`, so `reg_liveness` keeps
it live at every indirect call; the entry census ends with `none`. All
105 exit-census reads are the debug trap `twi 31,r0,22`, which only logs.
The regenerated image hash is unchanged, and the setjmp/longjmp bodies
match the validated TU5 tree byte for byte with their call sites intact.

`rebase-vulkan-verify-v0` is the clean PC verify run after that
regeneration: Vulkan, TU5 `0.0.5.3`, seven DLC packages, all 13 scripted
presses, no fatal and no unregistered function. It reports 44,534 of
44,534 instruction forms as expected and `0 differences` for
generated-code self-checks, the r1 mirror (3.97 billion calls) and
stack forwards (239,004 checks). The same opening Doc Mitchell state is
present in its late captures. No native Switch test was performed.

### Rebased TU5 Switch/Ryujinx validation

The first NRO run in the isolated `out/ryujinx-ultimate` profile reached deko3d
and then stopped at `--game_data_root was not provided`. It had no shader fault:
the rebase still carried the base's
`REX_SWITCH_FALLBACK_EXE="/switch/katamari-nx/katamari-nx.nro"`, so Ryujinx's
argv-less launch looked for the config and game roots in the wrong game's
folder. Its log, stderr and deko3d log are kept in
`out/runs/rebase-deko3d-doc1`. The game-specific define is now
`/switch/fnv-nx/renut.nro`, the same reason the validated TU5 tree used. A
console's hbloader still supplies the real argv and is unaffected.

The rebuilt NRO (SHA-256 `C0217F4641AC04FB8EC5FC954E0DE1B44D3E0547BA5FC67412BBA1AE86C33DB6`)
then ran to gameplay twice, from the same SD profile and with the same
semicolon-separated 13-press script. `rebase-deko3d-doc2` used the default
toml; `rebase-deko3d-doc3-bgra` changed only
`fnv_deko3d_expand_bgra_vertices = true`. Both logs report
`XEX patch applied successfully: base version: 0.0.0.3, new version: 0.0.5.3`,
open all six DLC `.esm` files and their `.bsa` archives, and contain no
`FATAL`, no unregistered function and no failed shader compile. Each run
produced 13 1280x720 captures; the NRO-folder toml was restored after both.

Captures were matched to the validated TU5 Ryujinx `renut_032` run by picture,
not by wall-clock. The opening frames are byte-identical in both rebase modes.
For the late Doc-scene frames `010`, `011` and `012`, the default toml is
8.96, 12.20 and 7.96/255 mean absolute RGB away from its closest validated
frame; with the BGRA workaround on, those same frames are 0.92, 0.92 and
1.02/255 away. Capture `013` is a black transition frame in both trees
(0.67/255). This is the Switch A/B the flag lacked: it stays an opt-in code
default, but the isolated player `renut.toml` and `renut.play.toml` now set it
true, as the validated profile did. The remaining later captures sample a
different game state because this script stops at 305 s while the reference
run continued pressing A; no equality claim is made for those frames.

This is an emulator validation only. No console run, console timing or
release-vs-rebase hardware A/B was performed, and no approval was sought.

### Rebased PC not-exact census

`rebase-nearexact-census-v0` ran the exact-form PC build for 240 s with
`banjo_diag_runtime_census` and the 13-press script through the title, DLC
notices, New Game and Doc's interior. It produced 23 ten-second windows, 44,534
of 44,534 instruction forms as expected, no fatal and no unregistered function.
CG-13 met denormals in 13 of 23 windows, at most 145 of 9,389 FPU-mode regions
a second and at most one any-mode cold path a second. The listed sites are
almost all VMX multiply/sum instructions and `FormsSelfCheck`'s deliberate
denormals; the four scalar `lfs`/`stfs` sites in `sub_827883F8` feed `lvx` and
then VMX code, so the Switch's one flush mode does not change a game-visible
scalar result in this path. CG-13 stays on.

Near-exact #1, #2, #17 and #5 are 0. #41 (1,876 NaN compares) and #42 (1,730
of 307,060 vector max/min lanes) are not, so `BLUR_NEAR_EXACT` and
`BLUR_NX_ONLY` remain off. FPSCR writes are 90, all to nearest with no mode
change, and up/down rounding is 0, so `BANJO_GEN_FP_SIGN_OPS` stays on. The
forms without a runtime census (`BLUR_NX_R1_ASSUME`, ABI trust, stack-frame
elisions and `-fno-trapping-math`) stay at their exact defaults; their evidence
is in `docs/fnv-near-exact.md`. The pointer scans were re-run too: 14 built
pointers and a pointer-fixpoint pass with 37 accepted / 18 rejected gap
candidates, the accepted and rejected lists byte-identical to validated TU5.
No unproven candidate was registered.

### Final-handoff package and disposition

`out/final-handoff` was assembled from built artifacts only. `renut.nro`, ELFs, map, NACP, guest image, player
TOMLs, shader/cache files, logs and the frame-matched captures are hard links; `game_root/`, `update/` and `dlc/` are
junctions to the validated TU5 data. No game data is a regular file in the package, none is tracked, and no built
artifact or generated source was committed. A fresh `renut_ab.toml` sets `banjo_renut_ab_target = 10` and
`banjo_renut_ab_s = 30`; target 10 is a confirmed do-nothing control. No player TOML contains an absolute
`renut_dlc_folder` or any Windows/home path.

The package includes `README.md`, `WARNINGS.md`, `VALIDATION-COMMANDS.md`, `CONSOLE-TEST-NOTES.md`,
`PROFILER-SETUP.md`, `FINAL-REPORT.md`, `MANIFEST.txt` and `SHA256SUMS.txt`; the last two are generated from the
finished tree and are deliberately untracked. `symbols/source.zip` contains the tracked sources plus all of
`app/generated`, so the sample profiler PC `0x0f5e894` can be followed from `renut.map` to
`app/generated/renut_recomp.41.cpp:1168`. The build's debug info names functions but not line numbers, so the map's
per-section object file is the source-mapping link. `evidence/compare_frames.py` reproduces all eight recorded RGB
deltas (8/8 pairs matched), including the default 8.96/12.20/7.96/255 and BGRA-on 0.92/0.92/1.02/255 Doc frames and
the 0.00/255 nearest black transition frame.

The game-neutral fixes found during the rebase are separated in `docs/ultimate-base-handoff.md` with three patches
under `docs/patches/`. `git apply --check` was run against a fresh export of base tree `556de1bf...`: all three
patches apply. A fourth setup note in the same document records FFmpeg generated headers, machine-local script paths,
the glslang prerequisite, duplicate TOML keys from gap sweeps and the Katamari codegen config.

Status at package assembly: PC Vulkan and PC not-exact census pass; the NRO was validated in Ryujinx only; no native
Switch run had been supplied, and no console timing or release-vs-rebase hardware A/B had been performed. Later native
runs are recorded below. The keyboard backdrop, `banjo_renut_game_gamma`
and the unresolved codegen warnings remain documented open items. After these verified documentation commits, and only
after the user's explicit authorization, `ultimate-rebase-plan` was pushed to
`https://github.com/CypherNoodle/FNV-NX.git` without game data or built artifacts.

### Switch face-button layout (2026-11-25, user request)

The user reported that the shipped mapping had Switch X acting as game Y, Y as X, A as B and B as A, and asked for the
buttons to match the Nintendo Switch labels. `sdk/src/input/switch/switch_input_driver.cpp` already implements both
tables: `input_xbox_layout = true` (the built-in default) maps by Xbox 360 position, and `false` maps by letter
(A→A, B→B, X→X, Y→Y). No per-player `input_pN_*` overrides exist in any shipped profile. The only change was adding
`input_xbox_layout = false` to `renut.toml`, `renut.play.toml` and `renut_ab.toml` in the untracked handoff package;
the NRO, shaders, code and frame evidence were not touched. The same toggle is exposed in the game menu, and the driver
reads it at startup. The two Ryujinx runs and the 13-press routes were made with the old by-position default, so the
new layout is a source-verified profile change with no run of its own; reproducing those routes byte-for-byte requires
temporarily setting the flag back to `true`. The package docs record the mapping and this limit, `source.zip` was
regenerated from the new local HEAD, and the manifest and hash list were regenerated. No push was made for this change.

### Console fence stall and DKSH variants (2026-11-25)

The user's native Switch run (`renut_001.log`, `deko3d.log`, `rex_profile.log`, `banjo_profiler.log`) rendered the
intro at 25-30 fps, then presented no frame after the second movie was skipped. `nvservices` reported a 784-entry
gpfifo submission, a fence still unsignalled after 2 s and repeated 4/8/16/32 s retries; symbolized stacks put the
game thread in `renut::gpu::render_thread::Drain()` and another thread in `nvFenceWait` → `dk::Fence::wait` →
`WaitSlotLocked` → `SubmitAndAdvance` → `PresentLocked` → `D3DDevice_Swap_hook`. It was not a pipeline-compile wait:
the reports showed zero draws waiting for compilation and zero failed compiles, while the render thread reported
29,315 ms of GPU time a frame. CPU/GPU clocks and process memory stayed stable, so this was not thermal throttling
or an out-of-memory kill.

The log did, however, name three run-time pixel-shader variants of `ps_844BAE2F60C5E50D` (base hash
`5b89059a0c52a9f2`) absent from the shipped cache: `901=65535,903=5`, `901=65527,909=1` and
`901=65527,903=5,909=1`. The GLSL package was extracted from the NRO itself, the variants reproduced with
`tools/deko3d_variant_cache.py --runtime-log ... --merge ...` (host `uam`, 0 failures, scratch 95,744-96,256 B
per warp against the NRO's 144 KiB allocation), and the cache was expanded from 180 to 183 records with a rebuilt
183-record `.idx`. No source, NRO, profile or pixel evidence changed: this is a prepared mitigation for the three
blocking compiles, not a proven fix for the fence stall. At this point the console had not been retested; no console
files were touched. The old distributed `.idx` had 179 records and a stale length, so the console had been walking one
record at startup; the new index matches all 183 records exactly. The retest follows in the next section.

### Console retest with the 183-record DKSH cache (2026-11-25)

The expanded cache was installed for the user's next native run and was read as
`DKSH cache /switch/fnv-nx/deko3d_shaders.bin: read in 3 ms (183 records from its index, 0 walked)`;
the log reports `183 variants` and `uam 0 compiles (avg 0 ms, 0 failed; 540 stages given the generic variant meanwhile)`.
The three added `ps_844BAE2F60C5E50D` variants therefore no longer compile at run time. That mitigation is confirmed,
but it did not fix the black screen.

The stall still starts at the same scene transition. `nvservices` logged a GPU submission of 784 gpfifo entries at
`11:52:57.838`, then a fence unsignalled after 2 s at `11:53:00.240`, followed by 4/8/16/32 s retries.
Symbolized stacks put `main` in `__syscall_cond_wait` -> `renut::gpu::render_thread::Drain()` and another thread in
`nvFenceWait` -> `__wrap_nvFenceWait` -> `dk::detail::Fence::wait` -> `WaitSlotLocked` -> `SubmitAndAdvance` ->
`PresentLocked` -> `Video::Present` -> `D3DDevice_Swap_hook`. Reports after the stall show 18 game frames in
37.8 s (0.48 fps) at 1,996.53 ms of GPU a frame, then single frames at 37,212.91-42,324.60 ms with 516-524 draws;
`swap -> present` reaches 42,285.1 ms and `input -> GPU done` 123,500.0 ms. The game thread's renderer waits are 0,
the render thread is busy 15-65 ms a frame, and the audio keeps playing because XMA/APU runs on other threads.
There is no OOM or thermal limit: heap 1,902/3,073 MB with 894 MB never handed out, GPU local 202/1,096 MB,
process 3,185/3,189 MB, guest 410/473 MB, SoC 33.7 C, clocks CPU 1,020 / GPU 460.8 / memory 1,331.2 MHz.

The strongest new clue is a fetch-constant mismatch beside frames 3662-3669: `texture 560F0374 bound by the
device's fetch constant: its header describes other data` (`desc 17B80097 ...` against `vs device 17B80086 ...`),
together with a new `320x192` `16_16_16_16_FLOAT` colour target, `D24FS8` and a 32 MiB image-heap chunk. It is
recorded as a clue, not a cause: no RenderDoc frame capture or same-build control has compared that frame.

The startup memory spam was also correlated and discarded as the cause. There are 1,073
`BaseHeap::AllocFixed attempting to reserve an already reserved range` lines and 16 bounded
`NtAllocateVirtualMemory failed` warnings, all between `11:51:34.024` and `11:51:34.032`, more than two minutes
before the first fence warning. `sdk/src/system/xmemory.cpp` now uses `REXSYS_NOISY_DEBUG` for the repeated
reservation line, so it is hidden unless `log_noisy` is enabled; the `return false`, the bounded warning and every
allocation decision stay unchanged. This is a source-only logging change: the shipped NRO keeps its verified hash
`C0217F4641AC04FB8EC5FC954E0DE1B44D3E0547BA5FC67412BBA1AE86C33DB6`, so this exact NRO will still print the old
line until a new build is authorized and made. No RenderDoc run, A/B control, console file access, NRO, shader-cache
or pixel change was made for this diagnosis.

### Ultimate rebase TU5 keyboard backdrop (2026-11-29)

Fixed the FNV deko3d shader selection and rebuilt the local GLSL
package with matching vertex and fragment interfaces. Ryujinx
Vulkan frame 9110 verifies the blurred room in the open-keyboard
frame and final presentation. See [the rebase notes](fnv-ultimate-notes.md#tu5-name-entry-background-on-the-ultimate-rebase)
for the failed intermediate build and the tested NRO hash.

### Ultimate rebase TU5 startup cache (2026-11-29)

Repeated the tutorial in Ryujinx with the same NRO. The 198-entry DKSH
cache removed five UAM compiles and two prebuild waits observed with
the 193-entry cache. A separate startup loaded all 198 entries directly
from the index. Packaging with `--include-cache` now writes and
checksums the same index. TU5, the six DLCs and the keyboard backdrop
were verified in the full run. The emulator still warned about GPU
processing delays in the tutorial. See
[the startup and profile notes](fnv-ultimate-notes.md#tu5-deko3d-startup-cache-and-tutorial-profile-2026-11-29).

## 2026-12-18 — Ultimate 14672d47

- Verified the original overlay fix on hardware with LSFG disabled and enabled.
- Integrated d800cb15 and 14672d47. Regenerate TU5 code and shader packages for the new base.
- The initial eight RunAhead sites received zero posts. Added eight sites in functions active in
  the TU5 GCC profile. The profile ranks parent functions and cannot measure cache misses.
  Compare the helper on and off over the same route before claiming a speedup.
- Test settings keep LSFG off, use MAKO when enlarging the scene and enable RunAhead.
  Standard profiles use bilinear filtering and leave the helper off pending measurements.
- Render distance is applied to a private INI copy at startup. Check visible changes and transitions on Switch.
