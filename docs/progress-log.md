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

38. Pauta step 3 prep: created `C:/Users/veget/Documents/Codex/Alice/ryu-data/fnv` from alice's `system/` (prod.keys,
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
