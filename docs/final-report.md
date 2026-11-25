# Final report — FNV-NX TU5 0.0.5.3 ultimate rebase

## Scope

Rebase the isolated Fallout: New Vegas Xbox 360 TU5 port (`425307E0` / `4AC955AA`) onto
`renut_nx_ultimate_base` `680dee40e2743782f9384b53e0bc052a137c43cc`, target base tree
`556de1bf555abcd49e64437ab598e8a0ab8fb97d`, then assemble a local handoff package. Work was done in
`out/fnv-ultimate-rebase`; the tracked tree was clean at final HEAD `a45d14d18b700557443886246428a3212a180b36`
before the final documentation commits.

The rebase rule was: base tree wins shared files; only verified game-specific FNV work is grafted, each piece with a
reason. `master`, `out/tu5-work`, both base copies, `app/generated` and `app/out/pc` in the base tree were left
untouched. No game data was committed or uploaded. Final documentation commits were made as
`CypherNoodle <CypherNoodle@users.noreply.github.com>` and `ultimate-rebase-plan` was pushed only after the user's
explicit authorization.

## Built identity

| Artifact | Size | SHA-256 |
|---|---:|---|
| `renut.nro` | 84,885,796 | `C0217F4641AC04FB8EC5FC954E0DE1B44D3E0547BA5FC67412BBA1AE86C33DB6` |
| `renut.stripped.elf` | 84,902,648 | `1A88641A4D1F37DCC59B7E6AAA6595559A0B76725F172E32E1566DCA7194F226` |
| `renut.map` | 54,335,001 | `4626388D100A739C385C8E7EA159A2E69DB5FBFD1E9980A56BD95544137F41FF` |
| `renut.nacp` | 16,384 | `B2CA55E934F6C97718F2848825EC33BEA59B4043A9DB9A9A7C1BAD0F5484492A` |
| `renut_image.bin` | 18,546,688 | `C0BC31643F40FA49BD39129CA3385AA39816D69026838BB464CB10DA311D17CA` |
| PC `renut.exe` | 116,502,016 | `CA1C60E320B8754280605A155D1C61216A16453F5B559974A105879FFA0F56B1` |

`REX_IMAGE_SIZE` is `0x11B0000ull`, `REX_CODE_SIZE` is `0xDF1350ull`. The Switch shader package is the validated
619-shader FNV package/cache, not the rebase PC's 620-entry pipeline cache.

## Graft result

- 664 unambiguous base→TU5 address pairs applied to 62 files / 1,414 occurrences; `direct_calls.py --check --gen
  app/generated` reports 204,848 direct calls and 0 still convertible.
- All 231 `state.cpp` hooks retargeted to registered TU5 functions; only the first `sub_` in each
  `BANJO_RENUT_HOOK` was changed.
- Generated setjmp/longjmp bodies are byte-identical to validated TU5; 7 `ppc_setjmp` and 24 `ppc_longjmp` call sites
  remain.
- SharedConstants: base through offset 1552, FNV `texture_integer_scale[32]` appended at 1552 → 1680; `sizeof` 1680,
  `kSharedLines` 27, `RENUT_SHARED_VECTORS` 105.
- Renderer conflicts resolved piece by piece: base gamma array/`piecewise` and Present bookkeeping win; FNV Swap
  diagnostic, `0x3B70` device ramp, `keep_unresolved`, lazy pixel-shader registration, depth handoff, integer-scale
  block and verified D3D XDK offsets were grafted.
- Temporary `KEYWATCH` / `CACHEWATCH` / `OUTWATCH` / `ASYNCWATCH` / `FNV_TEMP_VK_BIND` diagnostics were removed; bounded
  `RGPU_WARN("FNV ...")` diagnostics remain.
- `rectangle_list_gs.hlsl` omits `SV_ClipDistance0`: including it made `uam` fail with
  `Error compiling program: -4`.
- `app/CMakeLists.txt` uses `REX_SWITCH_FALLBACK_EXE="/switch/fnv-nx/renut.nro"`; `FNV_RENUT_RENDERER` is defined for
  both `renut` and `banjo_renut_gpu`.
- Codegen warnings remain documented, not hidden: `Unexpected float16_4 pack instruction at 8245B184` and
  `Unresolved conditional branch to 0x825E9A70 from 0x825E9A60`.

## PC validation

`rebase-vulkan-verify-v0` (180 s, Vulkan) reported renderer Vulkan, XEX patch `0.0.0.3` → `0.0.5.3`, seven DLC
packages, all 13 scripted presses, `instruction forms self-check: 44534 of 44534`, and 0 differences in generated-code
self-checks, the r1 mirror (3,967,886,046 calls) and stack forwards (239,004 checks). There was no `FATAL`, no
`No function registered`, and no stderr `FNV_TEMP` line. Late captures match the validated `tu5-vulkan-doc-final5`
opening state; `captura_011_0165s` is 7.56/255 mean absolute RGB from `captura_016_0161s`.

`rebase-nearexact-census-v0` (240 s, exact forms, same script) produced 23 ten-second windows, 44,534/44,534 expected
forms, no fatal and no unregistered function. CG-13 met denormals in 13/23 windows, at most 145 of 9,389 FPU-mode
regions per second and at most one any-mode cold path per second; CG-13 stays on. Near-exact #1/#2/#17/#5 are 0; #41 is
1,876 NaN compares and #42 is 1,730 of 307,060 vector max/min lanes, so `BLUR_NEAR_EXACT` and `BLUR_NX_ONLY` stay off.
FPSCR writes are 90, all nearest, with no mode change; up/down rounding is 0, so `BANJO_GEN_FP_SIGN_OPS` stays on.
Forms without a runtime census stay at exact defaults. Final pointer re-check: 14 built-pointer candidates; 37 accepted
and 18 rejected gap candidates, with both lists byte-identical to validated TU5; no unproven candidate was registered.

The census covers title, DLC notices, New Game and Doc's interior only. Inventory/Pip-Boy, the keyboard backdrop and a
longer walk outside were not measured; any later codegen change requires another CG-13 run.

## Switch-format / Ryujinx validation

The NRO was run twice in the isolated `out/ryujinx-ultimate` profile with the same semicolon-separated 13-press
script. `rebase-deko3d-doc2` used the code default; `rebase-deko3d-doc3-bgra` changed only
`fnv_deko3d_expand_bgra_vertices = true`. Both logs report `XEX patch applied successfully: base version: 0.0.0.3, new
version: 0.0.5.3`, open all six DLC `.esm` files and their `.bsa` archives, and contain no `FATAL`, no unregistered
function and no failed shader compile. Each run produced 13 captures; each NRO-folder TOML was restored after the run.

Frames were matched to the validated TU5 Ryujinx `renut_032` run by picture, not wall-clock. For late Doc frames 010,
011 and 012, the default profile is 8.96, 12.20 and 7.96/255 away; BGRA-on is 0.92, 0.92 and 1.02/255 away. The black
transition frame is 0.00/255 from the nearest reference black frame (the earlier monotonic comparison cited 0.67/255
against a different black frame). Opening frames are byte-identical in both modes. This is an emulator A/B only; the
code default remains unchanged and only the shipped player TOMLs enable BGRA.

### Face buttons

All three shipped player TOMLs set `input_xbox_layout = false`, so Switch A/B/X/Y press the game's A/B/X/Y **by
letter**. The driver and base default (`true`) is by Xbox 360 position (Switch B acts as A, A as B, Y as X, X as Y),
which is the mapping used by the two Ryujinx runs above. This is a profile-only change: the NRO, shaders and frame
evidence are untouched. A byte-for-byte reproduction of the recorded 13-press route needs `input_xbox_layout = true`
temporarily, or a translation of its presses; no run with the letter mapping has been recorded.

### Console runs (2026-11-25)

The user's native runs render the intro but present no frame after the second movie is skipped. The expanded 183-record
DKSH cache was confirmed loaded (`183 variants`, `0 walked`, `uam 0 compiles ... 0 failed`) and removed its three
run-time compiles, but the GPU fence still does not signal after a 784-entry submission; retries at 2/4/8/16/32 s
follow. The startup duplicate `BaseHeap::AllocFixed` spam is unrelated: all 1,073 lines were written in 8 ms at boot,
more than two minutes before the stall. Its repeated line is now gated behind `log_noisy` in source without changing
any allocation decision. The shipped NRO is unchanged, so that silence needs a new build. See `progress-log.md` and
the package's `CONSOLE-TEST-NOTES.md` for the correlation and limits.

## Handoff package

`out/final-handoff` contains:

- `player/switch/fnv-nx/` with the NRO, three profiles, `renut.cfg`, shader/cache files and junctions for game data.
- `symbols/` with ELF/map/NACP/image, `source.zip` (tracked sources plus `app/generated`), symbolized profiler output
  and a sample profile-to-source mapping check.
- `evidence/` with PC Vulkan, PC census, both Ryujinx runs, the matching reference frames and repeatable comparison
  scripts.
- `base-handoff/` with game-neutral patches and a what/why/test/key note.
- `README.md`, `WARNINGS.md`, `VALIDATION-COMMANDS.md`, `CONSOLE-TEST-NOTES.md`, `PROFILER-SETUP.md`, `MANIFEST.txt`
  and `SHA256SUMS.txt`.

No game data is a regular file in the package; the three data directories are junctions to the validated local TU5
data and are excluded from the hash list.

## Not done / decisions left

- Native Switch runs exist, but no successful post-movie console run, no console timing, and no release-vs-rebase hardware A/B.
- No console address or approval was requested.
- No OCR-visible Doc Mitchell dialogue was captured.
- The Ryujinx keyboard backdrop remains an emulator-path defect with no shipped pixel-changing workaround.
- `banjo_renut_game_gamma` still has no explicit A/B; it stays at its carried value.
- `fnv_deko3d_expand_bgra_vertices` has emulator A/B evidence and is enabled in player TOMLs, not in the code default.
- The A/B profile `renut_ab.toml` uses target 10, a confirmed do-nothing control, with 30 s halves.
- The letter-layout TOMLs have not been run in Ryujinx or on a console; the change is source-verified only.

The build is ready for a console decision, not for a claim of console validation.
