## Fallout NX Port Progress

### Identity
- Title-ID: 425307E0, Media-ID: 4AC955AA, XEX v0.0.0.3, XDK 2.0.11626
- Image range: 0x82000000–0x83190000

### PC DLC and Title Update 5

- Use the six official Xbox 360 packages for the first check. The installer scans `dlc`
  next to the executable by default and extracts the packages into the active user data root.
- Set the saved PC path `update_data_root` to the extracted Title Update 5 directory
  to mount its data at `update:`. The saved path wizard configuration takes precedence
  over its startup defaults when a local configuration already exists.
- This build uses the base executable. Before placing `default.xexp` beside the game XEX,
  regenerate from the patched image and verify the hook addresses against it.
- After adding or moving a hook, rerun `python tools/direct_calls.py --redo` for an existing
  generated tree before compiling it. The DLC startup fix adds a hook at `sub_8279C240`.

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

### PC startup and renderer recheck (2026-11-20)

- Windows x64 built against the locally configured MSVC and Clang toolchain. An explicit
  reNut/Vulkan run with `fnv_heap_code_noop=false` reproduced the fatal call to
  `0x0000057B`, with guest LR `0x825E2794`. The block at `0x825E2780–0x825E2790`
  loads the singleton at `0x8308F788`, dereferences its vtable, and calls the
  slot at +`0x44`. This supersedes the earlier address and function-pointer
  interpretation. In `sub_822A7F48`, the non-null branch constructs the object
  through `sub_82853D90` and stores it at `0x822A8280`. The allocation-failure
  branch stores zero.
- A subsequent visible CDB run with the mitigation off hit the initializer,
  constructor, and consumer in that order. The singleton was nonzero at the
  consumer and the run stayed alive for the test interval. The earlier fatal
  run observed a null object. This establishes a startup-order difference
  between runs and does not establish a fix for the failure.
- With the existing no-op mitigation, the baseline reNut run showed a black
  Vulkan window and reported no game image for the PNG capture. The Xenos control
  with the same XEX and mitigation produced the Bethesda introduction at 1280×720.
  The Xenos observation is a reference for the renderer investigation.

- Symbolizing the strict crash placed the premature call on the periodic
  loading thread (`0x82557648`). The dispatcher was still null when its loading
  frame entered `0x82556DB0`. The loader now defers this frame at `0x82557794`
  until the dispatcher is published. The hook resumes at `0x82557798` and
  keeps the original loop timing and shutdown check. Publication follows
  the guest store at `0x822A8280` and is cleared before guest teardown.
- After a complete regeneration and Windows build, reNut/Vulkan loaded
  `FalloutNV.esm` and advanced to the title screen with
  `fnv_heap_code_noop=false`. Keyboard Start opened the menu and the
  New Game option displayed its confirmation.
- The FNV XDK layout and the misidentified presentation worker are recorded in
  [the renderer map](fnv-renderer-map.md#xdk-2011626-cdevice-audit-2026-11-20).

### New Game and presentation (2026-11-21)

- The New Game cinematic is `Data/Video/FNVIntro.bik`. An offline decode
  yielded 8,692 frames with normal contiguous fades and zero isolated black
  frames. During playback, the old Vulkan build rendered 822–889 frames in
  intervals of 300 game frames. The overlay timer was submitting extra black
  frames because the game creates its D3D device in guest code. The overlay
  now follows the guest present timestamp and reuses the existing front buffer.
  The strict Vulkan test measured 300 game frames and 300 GPU frames in each
  complete ten-second sample containing 300 cinematic frames.
- Two WinDbg captures after the cinematic identified separate XDK ring waits
  at `0x8220FB48` and `0x82207558`. reNut drains its queued ring consumers at
  both calls. The primary ring hook retains the wrap calculation from the
  original XEX. See the [ring wait audit](fnv-renderer-map.md#ring-range-waits-2026-11-21).
- With both ring hooks, the strict PC build advanced through the complete
  movie and accepted the character name. The 3D scene was still missing.
  Swap ran continuously while the renderer counted recorded operations and
  zero replays. The recording check was reading device + `0x34B4` from the
  inherited layout. Fallout's XDK reads the active command-buffer pointer
  from device + `0x35A0`. A second strict run after the offset fix submitted
  24,494 immediate draws in a ten-second interval of the opening 3D scene.
  The scene rendered with severe visual artifacts, so the PC baseline still
  requires render validation.
- In the opening scene, Fallout sampled a `24_8_FLOAT` depth resolve as
  `8_8_8_8` through the same texture header. reNut now binds the packed words
  view and keeps the original depth resolve. A strict run counted 363 such
  binds in a ten-second interval and no longer reported dropping the resolve
  for the RGBA8 fetch. RenderDoc saved the first scene, which still shows
  visible distortion after the depth fix.
- The opening room and character editor now render in strict PC mode after
  remapping `BeginTiling`, `EndTiling` and `ClearF`. RenderDoc measured the
  scene scissor changing from 0×0 to 1280×720. Keyboard input accepted the name
  and completed the character editor. Visual artifacts on Doc Mitchell still
  need comparison against Xenos.
- Pass-boundary tracing refined the face defect: the scene pass's depth
  (`25288`, later resolved to `26062` R32_FLOAT) holds about `0.0453` at the
  sampled face texel, but the post-composite pass binds a fresh depth `891`
  that is still `0` before event 3055. Event 2664 is a fullscreen depth draw
  with `NEVER` and vertex Z `0`, so it cannot seed that target. Hair depth
  `0.0402` therefore passes `GreaterEqual` against `0` and overwrites the face.
  The rejected `fnv_preserve_resolved_depth` experiment only changed a resolve's
  post-clear and did not address this boundary. reNut now records the frame's
  largest R32 depth resolve and, before the identified face/hair pixel shader,
  copies it into the post-composite depth target with the nearest-texel UI
  depth shader (`FnvSceneDepthHandoffLocked`). This is FNV-only and must be
  confirmed visually at Doc Mitchell before it is accepted.

### Xenia compatibility issue #850 and gamma ramp

- [Xenia issue #850](https://github.com/xenia-canary/game-compatibility/issues/850)
  records the same face corruption and says Canary build `d119505` fixed faces;
  the report separately notes some scenes can still be too bright or too dark.
  That commit changes integer `num_format` texture scaling and gamma decoding
  for `8_8_8_8_GAMMA` MSAA resolves. Those are renderer paths to audit against
  Renut's matching draw and resolve evidence, not blanket color adjustments.
- A controlled Renut run with `banjo_renut_game_gamma=true` exposed a concrete
  bug in the optional scan-out path: the active FNV device ramp decoded to
  `[0]=0/505/505`, `[64]=0/785/785`, `[128]=14/14/14`, `[255]=501/501/501`.
  The output was visibly cyan/green. `D3DDevice_SetPWLGamma` stores 128
  base/delta pairs per channel in the device buffer, but `Video::NoteGameGamma`
  treated that buffer as a 256-entry lookup table. The renderer now tracks
  which setter wrote the device ramp and expands the PWL segments at the 256
  scan-out values. The CVar remains off by default; re-test its logged ramp
  values and image before enabling it in any profile.

### Title Update 5 PC viewport

The patched XEX uses `0x82215D08` for the `D3DVIEWPORT9*` wrapper and
`0x82215AB0` for its scalar callee. The TU5 address `0x82215AB0` also
happens to be the base XEX's wrapper address. An address substitution in
the TU5 tree swapped the hook signatures. A D3D12 capture shows the effect
before scanout: the last scene draws target a 1280×736 surface with a
1×0 scissor. The source correction reinstates the two signatures. See the
[progress log](progress-log.md#tu5-black-frame-diagnosis-2026-11-23)
for the capture events and runtime status.

### TU5 Switch intro and DLC check

Ryujinx confirms the six DLC packages are installed before the reported
black image. In one retry the log recorded both movie paths. The local
`Fallout INTRO Vsk.bik` is a byte-identical alias of `FNVIntro.bik` created
for the path set in `Fallout.ini`. The warm-cache test logged the same
two requests. The tracer only logs `FNVIntro.bik` when its open is slow.
The configured movie therefore has more complete I/O coverage.

The 117,936-byte shader (`2933e069d6bfb52a`) compiled and is in DKSH.
The warm-cache retry advanced past it to `ps_844BAE2F60C5E50D`
(`5b89059a0c52a9f2`). Its DKSH requires 96,256 bytes of local memory per
warp. Plume's deko3d queue had 65,536 bytes, so the renderer rejected
three pipelines using that shader at the start of the tutorial.

The rebuilt Switch NRO provides 98,304 bytes per warp. The following
opening-scene shader `ps_47DB445AD4A6C0B6` uses 95,232 bytes and is now
cached with the previous shader. The uncached replay observed a
second blocking compile for the same GLSL from the prebuild.

### Doc Mitchell geometry in the Switch renderer

The ultimate-base porting prompt supersedes the older example's test
instructions. FNV-NX's initial commit `425306e4` records the ultimate
base as its starting point. For a visual defect, capture the same scene
in the PC Vulkan build and in Ryujinx's Vulkan backend, then identify
the draw in RenderDoc before changing rendering code. Ryujinx rates and
load times are diagnostic observations; use same-session controls on
Switch for performance claims.

With the 144 KiB NRO and precompiled generic shaders, the user reached
Doc Mitchell after the DLC notices. The screenshot shows stretched
triangles around his arms and jacket. PC snapshots of the same scene
show a normal silhouette. Compare the draw's vertex inputs, post-VS
positions, indices and skinning constants in the two captures before
changing the shader, declaration or renderer settings.

The paired Vulkan captures isolate the defect to the main geometry pass
(513 draws on both backends). Pixel histories in the Ryujinx capture
identify events 1557 and 1567 as the triangles covering the background.
The equivalent PC draws are 430 and 434, matched by draw order, index
count and source vertex bytes. The 97 and 108 unique vertices match
byte for byte between platforms. At byte 16 of each 48-byte vertex, PC
reads `B8G8R8A8_UNORM` and Ryujinx 1.3.3 reads `R8G8B8A8_UNORM`.
For example, PC presents the stored bytes `04 07 06 00` to the shader
as `06 07 04 00`, normalized, while Ryujinx presents `04 07 06 00`.
Those lanes carry the blend indices in these draws. Plume already sets
`DkVtxAttribState::isBgra`. Ryujinx's vertex format mask omits bit 31.
This explains the different attributes seen by the two vertex shaders
and gives a specific hypothesis to test in Ryujinx.

Input location 15 is `BlendIndices0` in XenosRecomp's vertex input
map. The first opt-in experiment applied ExpandFloat to all BGRA
attributes. Run `tu5-doc-bgra-expand` showed a corrupted image after
the intro and had no Doc geometry pass at 430 or 455 seconds. That
scope was rejected.

The narrowed init-only `fnv_deko3d_expand_bgra_vertices` experiment
routes only BGRA blend-index declarations through the existing CPU and
GPU ExpandFloat conversions. The normal PC and Switch profiles keep
their native vertex formats by default. The test is limited to FNV on
Deko3D and the generated shader package is shared. The input layout
hash includes the host format, attribute offsets and stream stride, so
a pipeline recorded with packed indices cannot be reused for expanded
indices.

The first narrowed replay also sampled only the 12-draw screen after
the intro. RenderDoc confirms that those draws never bind blend-index
attributes, so the captures do not exercise the new conversion. For
the next replay, input pulses after the intro last 1.1 seconds to
cover guest input polls during emulation.

An independent RenderDoc replay changed only vertex input location 6
(the compacted version of `BlendIndices0`) in Ryujinx shader 50699.
The replay of the same frame removed the stretched jacket and trousers.
The original and corrected images are in `replay-input-bgra` under
`out/emu_runs/tu5-doc-bgra-held-input`. The replay controls for pose,
matrices, textures and render state.

Pixel history of the fingers also identified event 5483 (Ryujinx
shader 51027). The PC event at the same draw ordinal is 1936 with the
same 1,429 indices and the BGRA `BlendIndices0` input. Swapping the
two input components in both Ryujinx shaders removes the deformation
from the hands as well as the jacket and trousers in the same frame
(`replay-body-hands/doc-replay-bgra.png`).

Manual validation reproduced the deformation with the conversion
disabled. The same NRO showed Doc's sleeves, hands, and trousers
correctly with `fnv_deko3d_expand_bgra_vertices = true` in the
`tu5-doc-bgra-hybrid-20261123-172604` run. The run mounted TU5
0.0.5.3 and detected six installed DLC packages. The post-intro
background can remain on screen while Ryujinx's native
Software Keyboard applet waits for the character name. Guest
controller scripts do not complete that applet. Confirm the name
with the emulator UI before evaluating the tutorial. The normal
local Ryujinx launcher now loads the enabled setting. The Switch
kit keeps native BGRA as its default and offers `renut_bgra.toml`
for a comparison on the physical console.

### TU5 keyboard backdrop in Ryujinx

The name-entry backdrop is correct in the isolated PC Vulkan build but
flat in Ryujinx's Vulkan backend. The relevant pair is VS
`B666E5B7DB29B531` and PS `86FCF0630EEC2F0E`. Disabling vertex-output
pruning still exported locations 0–25 without giving the fragment
program an input. The cached Maxwell programs in
`2a106a9fd33c8a46` and `50a4d6b2bba7874e` match the programs dumped
from Ryujinx byte for byte; both declare the interpolated input and
contain the two IPA reads.

Changing the input map from perspective (`0x0a`) to screen-linear
(`0x0f`) was confirmed in a later Maxwell dump. Ryujinx still produced
the same Vulkan SPIR-V byte for byte, with no varying input, and the
background remained flat. The fault is therefore not the guest
shader's interpolation mode, nor missing VS outputs, nor a bad DKSH
cache entry. The isolated PC Vulkan renderer does not go through
Ryujinx's Maxwell decoder and displays the room correctly. No native
Switch result exists for this scene. A workaround would need to avoid
the decoder path that drops the varying, or be fixed in Ryujinx; see
[progress log](progress-log.md#tu5-keyboard-maxwell-dump) for the
captures and run identifiers.

### TU5 isolated PC Vulkan validation

The isolated PC Vulkan build was validated with the six DLC packages
mounted. `tu5-vulkan-doc-final5` uses the SDK's deterministic
`MASSEFFECT_AUTO_INPUT` pad script instead of host key events. ReXGlue's
keyboard bindings are A = `Semicolon,Space`, Start = `X,Return`, and
D-pad down = `Shift+Down`; synthetic host keys were unreliable because
the menu input depends on window focus. The pad script timeline
`85:START`, `110:DOWN`, `A` at 114/118/122/126/130/134/138/142 s
selects Nueva and completes the new-game flow consistently.

The final log shows the XEX patch changing version `0.0.0.3` to
`0.0.5.3` and opens all four DLC `.bsa`/`.esm` pairs. Captures from
151 s onward show DLC inventory notices in the opening gameplay state.
That establishes Vulkan gameplay after New Game with the six DLCs in
the isolated `0.0.5.3` build. No OCR-visible Doc Mitchell dialogue was
captured: repeated A presses after load and short movement scans in
`tu5-vulkan-autopad2` through `tu5-vulkan-autopad7` left the same
opening state unchanged. The PC `.fos` saves found in
`Documents/My Games/FalloutNV/Saves` are PC-format and were not usable
as Xbox 360 TU5 save containers. The Ryujinx keyboard backdrop remains
unfixed; the clean NRO and DKSH cache were left in place.
