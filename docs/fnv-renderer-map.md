# FNV renderer map (in progress)

The first three batches are signature-match candidates. The XDK audits below
identify the verified hooks. The current PC baseline runs reNut on Vulkan.

## Method

`tools/renut_sigmatch.py` with `--nb` pointing at another port's generated tree whose D3D functions are already mapped
(the addresses and their evidence are in that port's `docs/alice-renderer-map.md`) and `--game` pointing at FNV's
`app/generated`. The hook list used was
`out/alice_hooks_for_sigmatch.cpp` (temporary, gitignored). Each candidate below was then checked with `ppc_dis.py`
against both images; several are instruction-for-instruction matches with a constant shift in the device offsets.

The full 12-hook run of the tool exhausted memory, so each hook was matched with `--only` separately. Scores are
weighted Jaccard similarities (1.00 = identical instruction/import multiset).

| D3D function | Alice address | Best FNV candidate | Score | Note |
|---|---|---|---:|---|
| XGRegisterPixelShader | 82B54CE0 | **sub_82791C90** | 1.00 | Exact multiset |
| XGRegisterVertexShader | 82B54ED8 | **sub_827932D8** | 0.91 | Strong |
| SetPixelShader | 82B54D18 | **sub_8221B508** | 0.84 | Verified by disassembly (see below) |
| SetTexture | 82B54520 | **sub_82220660** | 0.83 | Strong |
| SetVertexShader | 82B54FD0 | **sub_8222C2F8** | 0.82 | Strong |
| DrawIndexedVertices | 82B56180 | **sub_82221040** | 0.77 | Strong |
| SetStreamSource | 82B51CD8 | **sub_822222A8** | 0.77 | Strong |
| DrawVertices | 82B55D68 | **sub_82D14D48** | 0.76 | Strong |
| BeginVertices | 82B55368 | **sub_82D14868** | 0.75 | Strong |
| SetIndices | 82B51DF8 | **sub_82222600** | 0.63 | Medium, needs a caller check |
| Swap | 82B59050 | **sub_82200478** | 0.51 | Verified by disassembly (see below) |
| InitializeApiState | 82B65C30 | sub_8279E200 | 0.49 | Weak; needs table evidence |

## Second batch of signature matches

More entries from Alice's renderer map, matched the same way (`out/alice_hooks2.cpp`, temporary). The strong ones were
checked by disassembly; the weak ones are recorded as candidates only.

| D3D function | Alice address | FNV candidate | Score |
|---|---|---|---:|
| SetViewport | 82B51C58 | **sub_82215AB0** | 0.88 (verified: same D3DVIEWPORT9 conversion, only register allocation differs) |
| Issue (query) | 82B4CD98 | **sub_821F7300** | 0.79 |
| BeginIndexedVertices | 82B55828 | **sub_8220EDD8** | 0.76 |
| SetScissorRect | 82B51B60 | **sub_82215760** | 0.72 |
| SetRenderTarget | 82B51E88 | **sub_82230670** | 0.72 |
| SetDepthStencilSurface | 82B521D8 | **sub_82232240** | 0.63 |
| GetData (query) | 82B4D048 | sub_821F0000 | 0.51 |
| ReleaseQuery | 82B4CB38 | sub_8279D570 | 0.49 |
| BeginTiling | 82B5F1E8 | sub_8223CB10 | 0.47 |
| EndTiling | 82B5F540 | sub_82204B98 | 0.39 |
| ShaderBindings | 82B5BC38 | sub_82BF49B8 | 0.34 |

## Third batch (full Alice address list)

All 32 mapped addresses in Alice's `docs/alice-renderer-map.md` were matched in one pass (`out/alice_all_hooks.cpp`,
`out/sigmatch_all.py`). New candidates with a score >= 0.5:

| D3D function | Alice | FNV candidate | Score |
|---|---|---|---:|
| PatchFetches | 82B5A3A8 | **sub_82206978** | 0.97 |
| SetViewport (float setter) | 82B4F5F0 | **sub_82215858** | 0.71 |
| Initialization draw | 82B5BF60 | **sub_82790128** | 0.72 |
| SetPredication | 82B5F078 | sub_82205050 | 0.58 |
| XMemFree | 82DCF580 | sub_82C5B440 | 0.50 |
| GetCurrentThreadId | 82DCCB50 | **sub_82218888** | 1.00 |

`sub_82D14D48` scores 0.76 for DrawVertices, 0.77 for DrawIndexedVertices and 0.65 for the tessellation candidate —
one function cannot be all three, so those need caller evidence before use. XMemAlloc (0.35) and the constructor
(0.30) are too weak to claim. The four `82B664xx` fence/critical-section addresses are not in Alice's generated tree.

## Futari reference (checked at the user's suggestion)

Futari's `docs/futari-notes.md` (downloaded from GitHub) lists its XDK 2.0.9328 D3D functions: CreateVertexShader
`sub_8209B498`, CreatePixelShader `sub_8209B2B0`, CreateTexture `sub_8209D2E0`, DrawVertices/DrawIndexedVertices
`sub_8209D800`/`sub_8209DCE0`, DrawVerticesUP `sub_8209DC98`, Clear `sub_820A19F0`, Resolve `sub_820A2280`, Swap
`sub_820A5408`, SetGammaRamp `sub_82099520`/`sub_82099450`, SetShaderGPRAllocation `sub_8209B098`,
SetRingBufferParameters `sub_820A92E0`. Its CRT anchors: setjmp `0x8215B3E0`, longjmp `0x8215AFA0`, memcpy
`0x8207DAC0`.

Checking those addresses in FNV's image: **none coincide** — they land on data or unrelated instructions. FNV's XDK is
2.0.11626 (see `docs/fnv-notes.md`), two builds newer than Futari's, so the XDK libraries are linked at different
addresses. Futari's docs are still useful as *method* and as a second set of named function shapes, but not as an
address source for FNV. The signature matching against Alice's tree remains the mapping mechanism.

## Import-caller evidence (independent of the signature match)

FNV's XEX imports the `Vd*` video helpers; the generated code calls them as `__imp__VdSwap(ctx, base)`, etc. Searching
`app/generated/renut_recomp.*.cpp` for those calls and walking back to the enclosing `DEFINE_REX_FUNC` gives the guest
function directly. This confirmed the Swap signature match and adds device-lifecycle entries:

| Import called | FNV function (sole caller where noted) | Meaning |
|---|---|---|
| `VdSwap` | **sub_82200478** | D3DDevice_Swap — the only caller, as in Alice's map |
| `VdInitializeEngines`, `VdSetGraphicsInterruptCallback` | **sub_8279E868** | D3D_XenonGpu_Initialize |
| `VdInitializeRingBuffer` | **sub_8279C2B8** | D3DDevice_SetRingBufferParameters |
| `VdSetGraphicsInterruptCallback`, `VdShutdownEngines` | **sub_8279ECA8** | D3D_CDevice_Uninitialize |
| `VdInitializeScalerCommandBuffer` | sub_827A62A8 | presentation setup (to be identified) |

`tools/ppc_callers.py` on the FNV image adds the call chain around those anchors:

- `sub_821F6E9C` and **`sub_827A1308`** call Swap (`sub_82200478`). `sub_827A1308` is a full guest function
  (`mflr`/`stwu -176` prologue) whose call sequence is imports, `sub_821F6E50`, then Swap — the Present shape from
  Alice's map (Synchronize/Resolve/KickOff, then Swap). This is FNV's **D3DDevice_Present** candidate.
- `sub_8279E9A4` calls `sub_8279E868` (the VdInitializeEngines caller), i.e. it is above the GPU-initialize step.

`ppc_dis.py` shows `sub_8279E868` builds the engine-callback arguments (`lis r11/r10,0x82090000`, `lis r9,0x827A0000`,
`addi` offsets, `li r5,0`) before the `Vd*` calls, and `sub_8279C2B8` reads device fields and calls a helper before the
ring-buffer import — both are device-lifecycle shapes, not application code.

## Disassembly checks

**SetPixelShader** — FNV `sub_8221B508` vs Alice `82B54D18`: identical instruction sequence (mflr/bl, stwu -128,
`lwz r31,<binding>(r3)`, the previous-resource fence, the 13740/13736-style threshold pair, the branch to the flush
helper, the `rlwimi`/`rlwinm` packet word). The device field offsets differ by a constant: binding 0x3244 vs 0x328C
(−0x48), fence 0x2A9C/0x2AA0 vs 0x2B1C/0x2B20 (−0x80), threshold 0x35AC/0x35A8 vs 0x35EC/0x35E8 (−0x40).

**Swap** — FNV `sub_82200478` vs Alice `82B59050`: same prologue, same three saved arguments, same helper call, same
`addi r10,r3,-2`, same `addi r4,r28,28`, same swap-count increment. The count is at device +0x4188 in FNV vs +0x41C8
in Alice (−0x40).

## Initial renderer checklist

1. Remap the rest of the ~150 `BANJO_RENUT_HOOK` entries in `app/src/renut_engine/gpu/d3d/hooks/` from Katamari's
   addresses to FNV's, by signature matching plus per-function evidence. This doc covers 12.
2. Build FNV's D3D device-offset table. The differences above are not one uniform shift, so every site has to be
   derived (the base has `tools/renut_device_offsets.py`, which consumes a per-game sites JSON that does not exist yet).
   **First pass done**: `tools/fnv_device_offsets.py` compares the mapped functions against Alice's image and reports
   repeated shifts: `−0x48` for the shader-binding fields (0x328C/0x3290/0x31BC → 0x3244/0x3248/0x3174), `−0x80`
   for the previous-resource fence fields (0x2B1C/0x2B20 → 0x2A9C/0x2AA0) and some sampler fields, `−0x40` for the
   threshold/counter fields (0x35EC/0x35E8 → 0x35AC/0x35A8, and the Swap count 0x41C8 → 0x4188), and `−0x66` for
   two sampler bytes in SetTexture. These are candidates, not a complete table: each site still has to be checked
   with a getter and with a PC capture before a renderer hook uses it.
3. Find FNV's render and sampler state dispatch tables and private-field getters. Fallout TU5's render table is
   **`0x8303F7E0`** (101 records) and its sampler table is **`0x8303FCA0`** (20 records). The guest initializer
   at `0x827A8BC0` reads the render table, and the TU5 image matches all 182 registered render-state hooks and
   40 sampler-state hooks at their respective indices.
4. Extract FNV's shader containers from `default.xex` and the BSAs (`tools/renut_shader_dump.py`). **Done for the
   XEX and `Data/Shaders/shaderpackage.sdp`**: the tool found 0 containers in the XEX but 405 vertex and 384 pixel
   containers in the sdp (614 unique after dedup) in `out/renut_shader_dump` (gitignored). A `--data` option was added
   to the tool for unaligned data files; the containers are still to be run through XenosRecomp/DXC/SPIRV-Cross and
   checked against a PC capture. Some shaders may also live in the BSAs and in DLC archives.
5. Build with `RENUT=ON` on the PC, capture with RenderDoc and compare a frame before any Switch work.
6. Only then: deko3d native renderer, Ryujinx verification, enhancements, PGO and the package.

## XDK 2.0.11626 CDevice audit (2026-11-20)

The supplied XEX has Title-ID `425307E0` and Media-ID `4AC955AA`. Its static-library
header (`0x000200FF`) reports D3D9 and D3DX9 2.0.11626.0. The linker reports 10.0.10224.0.
The following fields were checked against Fallout's own PowerPC load or store instructions.

| Field | FNV offset | Evidence in the XEX |
|---|---:|---|
| Index buffer | `0x3144` | `0x8222260C`, load, and `0x82222684`, store |
| Render targets and depth surface | `0x3148–0x3158` | `0x8223067C` adds 3154 to the index before multiplying by 4. `0x82232258` stores depth and `0x822322C0–0x82232324` reads all five pointers |
| Stream buffers and strides | `0x315C`, `0x31A0` | `0x82222318–0x82222320` indexes the buffer array. `0x822223A0` stores the stride byte and `0x822223A8` reads the declaration stride from `0x2EE8` |
| Texture bindings | `0x31B0` | `0x8222066C–0x82220684` adds 3180 to the sampler index before multiplying by 4 |
| Viewport and scissor enable | `0x3218`, `0x2F00` | Viewport stores at `0x822159D8–0x82215A20`. `0x822157C8` loads scissor enable |
| Scissor rectangle | `0x3234` | Four stores at `0x822157CC–0x822157E0` |
| Pixel and vertex shaders | `0x3244`, `0x3248` | `0x8221B514` / `0x8221B58C` and `0x8222C320` / `0x8222C398` |
| Predication and tiling surfaces | `0x3254–0x325C`, `0x3268` | `0x82205074`, `0x82205150–0x82205178`, plus five surface comparisons at `0x822050AC–0x82205120` |
| Active command buffer | `0x35A0` | `0x8220B184` reads the buffer pointer before checking buffer + `0x98`. `0x8279EE50` reads the same pointer and uses its fixed-storage range at +`0x98` / `0x9C`. |
| Inline vertex ring end | `0x3554` | `0x82D14858` restores the write pointer from this field. `0x82D14868` and `0x8220EDD8` save it for vertex and indexed vertex data. |
| Swap count | `0x4188` | `0x82200494` and `0x822004A8` |
| Present fence tag | `0x3B30` | `0x82200AAC` stores the tag. Swap reads the tag before calling the XDK fence wait. |

The old `Present` candidate at `0x827A1308` accepts a worker context in r3. It waits
on the event at context +60, looks up the D3D device separately, and may call the true
Swap at `0x827A140C`. It returns a status. The native device-only, void `Present`
handler does not match this ABI, so this entry runs the original guest code.
`0x82200478` remains the Swap hook, confirmed by the VdSwap call and its callers.

The public Resolve wrapper at `0x8221B4A8` calls `0x827A8BE0` at `0x8221B4E8`.
The wrapper passes device, flags and source rectangle in r3–r5. It inserts two
zero arguments in r6–r7, then forwards the destination texture, point and level in
r8–r10. Its input slice and color arrive in r9–r10, its depth in f1, and its
stencil and resolve parameters at entry SP + `0x5C` and `0x64`. The implementation
selects one of four color targets or the depth target and encodes the Resolve flags
into the copy destination word at `0x827A8E50`. This entry uses the existing public
Resolve hook with the verified FNV ABI.

The XDK's initializer at `0x8279E200`
writes the built-in declaration at device + `0x3050` and calls the FVF routine
at `0x827934C0`. The FVF routine stores its selector at device + `0x3140`,
passes device + `0x3050` to its declaration builder, and stores the bound
declaration pointer at device + `0x2ED8`. The builder starts its element list
52 bytes into that object, at `0x827903AC`. The initializer also reads present
interval at `0x35F0` and behavior flags at `0x5E88` before setting the
defaults. The port runs the guest initializer for this XDK.

The guest setter at `0x82214AF8` writes the same binding and marks the state
dirty. The constructor at `0x82791DB8` allocates a declaration and calls
`0x82791CC8` to store the element count at object + `0x18` and copy the elements
to object + `0x34`. reNut reads immutable declarations using that count and
reads the FVF declaration from the draw snapshot.

The pixel shader constructor at `0x827931E8` calls `0x82791C90` with the shader
object and its physical microcode address. The helper stores the address at
object + `0x18`. The virtual container begins at object + `0x28`. Both the
creator hook and the draw-time lookup use the address stored in the object.

### Ring range waits (2026-11-21)

In separate runs after the New Game cinematic, WinDbg found the main guest
thread in `0x8278FC10` under two different XDK ring waits. Keep the shared
blocker in guest code because it also services other GPU waits.

| FNV ring function | Inputs and readback | reNut behavior |
|---|---|---|
| `0x8220FB48` | Device, inline range end and epoch in r3–r5. Reads the ring readback pointer at device + `0x2A90`, then its inline cursor at +`0x04`. | Flush deferred vertices and queued fills, drain the render queue and run ready callbacks. |
| `0x82207558` | Device, primary range start and size in r3–r5. Checks the primary cursor at readback +`0x3C`. | Drain the same consumers and return `(begin + size) & mask` using the guest device mask at +`0x3B08`. |

The Xenos reference still executes both original routines. The remaining
lifecycle, fence fields and Clear entry points still need a title-specific audit.

### Opening scene tiling (2026-11-21)

In the first scene capture, the main geometry pass bound a 1280×256 color
attachment and used a 0×0 scissor. A later full-screen pass sampled its output.
The `BeginTiling` call at `0x82219EEC` passes the device in r3, flags in r4,
count in r5, the rectangle list in r6, color in r7, clear depth in f1 and
stencil in r9. The `EndTiling` call at `0x8221B3C4` passes a null destination
because this path issues its per-tile resolves before ending. The reNut hooks
set and clear the host tiling extent around the original XDK calls.

| XDK field or entry point | Value | Evidence |
|---|---|---|
| Tile count and rectangles | `+0x327C`, `+0x3280` | `0x8223CB10` stores r5 and copies the r6 list. `0x82204B98` reads both. |
| Tile origins and extent | `+0x3370`, `+0x342C` | `0x8223CB10` stores each aligned origin, then the maximum right and bottom edges. |
| `ClearF` | `0x8220C778` | BeginTiling passes device, flags, rectangle and color in r3–r6, depth in f1, and stencil in r8. |

After regeneration, RenderDoc sampled the same geometry pass with a 1280×720
scissor. Vulkan drew the room and the actor, with remaining artifacts visible
on the actor during the initial conversation.

## TU5 Direct3D coverage and PM4 writer census (2026-11-30)

This census uses the TU5 image for Media ID `4AC955AA` and TU5's
generated code. The earlier addresses on this page refer to the
base executable. The current source declares 249 active Direct3D
hook bindings. Every one has a generated definition and none
has a direct `__imp__` call bypassing its hook.

| TU5 address | Entry | Generated evidence |
|---|---|---|
| `822003A8` | Swap | Sole caller of `VdSwap`. Two generated calls through the hook. |
| `8221B718` | Resolve | Six calls through the hook. This wrapper zeroes r6–r7 and is the sole direct caller of the extended resolve at `827B35A0`. |
| `827A9228` | Initialize graphics engines | Sole caller of `VdInitializeEngines`. |
| `827A6C78` | Set ring-buffer parameters | Sole caller of `VdInitializeRingBuffer`. |
| `827A6C00` | Wait for 3D idle-clean | Ten calls through the hook. The guest checks the ring guarantee at device +0x38 before calling `82232918`. |
| `8220FE00`, `82207560` | Ring range wait and reservation | Two calls each through their hooks. Both retire queued ring consumers before the guest reuses storage. |
| `8224B360` | Guest CDevice fence wait | Reads the completion pointer at +0x2A90 and the current tag at +0x2A9C. Its low-byte no-kick flag is in r7. r5 reaches the blocker initializer at `8279A4D8`. |

`tools/d3d/d3d_writers.py --game fnv-tu5 --callers` records 110
writer candidates and 119 direct callers outside that set.
`82232918` appears after comparisons against the device's ring
guarantee at +0x38. `82232A20` reads the hard limit at +0x34,
appends PM4 words, writes back +0x30 and returns the new pointer.
This identifies the TU5 helpers for the static scan. A match on
those calls or on the load/store pattern at +0x30 needs a function
and runtime check before it becomes a hook.

The GPU slot wait now lets the queue do its own fence check once.
The guest `BlockOnFence` loop snapshots the render worker's
completion counter before it checks the guest word and callbacks.
Progress that arrives between that check and the wait now causes
an immediate recheck instead of an unnecessary 2 ms timeout.
The fallback timeout still covers progress without a notification.
Physical Switch timings are pending.


The TU5 guest fence entry at `8224B360` still runs its original.
Its no-kick flag lives in r7, while the older native handler was
declared with four parameters and ignores its fourth. Enabling
that handler at the newly mapped address would not preserve the
guest call. The latest symbolized watchdog instead places the
main thread in `Drain` via `8220FE00` and the renderer in
`nvFenceWait` via `WaitSlotLocked`. Returning early from that
hardware wait would allow reuse of ring storage still in use.

An isolated Windows test exercises the production wait function
with progress before the wait, progress after waiter registration,
the fallback timeout and renderer shutdown. All four cases pass.
The TU5 writer scan also preserves the default Banjo-mode results.


### TU5 character confirmation and the HUD, 1 December 2026

On hardware the 276-entry shader cache was loaded. The last full reporting
window before character confirmation recorded 16.27 game FPS. The autosave
header was created. Five watchdog dumps show frame 5857 stationary for
1.1 through 9.2 seconds. The first-room ELF resolves the main thread to
MaybeYield inside guest 8279A5D0. The caller 8224B360 polls the difference
between the current fence tag and the completion word; 827A6170 calls that
wait at 827A62BC while accessing a resource. Audio continued to run.

The deko3d test hook handles that one resource-access call. It flushes
deferred data, retires already submitted slots and submits and waits for
the current list before returning to the resource owner. Other call sites
use the original. A pending current tag when r7 prohibits kicking, or when
the device is already kicking, stays on the guest path. The patch writes
no synthetic completion to guest memory. The target is verified in the
linked disassembly of 827A6170. Physical HUD validation remains pending.
