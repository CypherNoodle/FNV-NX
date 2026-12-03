# FNV near-exact forms: PC census and verdicts

Scope: the isolated full rebase in `out/fnv-ultimate-rebase`, tree at `f244e79e`.
The PC binary is `app/out/pc_ultimate/renut.exe`, configured with the exact
forms: `BLUR_FPCR_ONE_MODE=OFF`, `BLUR_NEAR_EXACT=OFF`,
`BANJO_GENERATED_NO_TRAPPING_MATH=OFF`, all three
`BANJO_GEN_*_ELIDE=OFF`. This is the same build that passed
`rebase-vulkan-verify-v0`.

## Run

`out/pc_runs_ultimate/rebase-nearexact-census-v0/rebase-nearexact-census-v0.log`
is a 240 s Vulkan run with `--banjo_diag_runtime_census=true` and the
semicolon input script

```
14:START;25:START;30:DOWN;32:A;35:A;50:START;62:A;66:A;70:A;74:A;78:A;82:A;86:A;90:A
```

It reported `XEX patch applied successfully: ... new version: 0.0.5.3`, seven
DLC packages in place, `instruction forms self-check: 44534 of 44534`, and the
DLC notices in the saved-game list. There were no `FATAL`, assertion or
unregistered-function lines. The 23 ten-second census windows are therefore
menus-to-Doc gameplay, not only a boot measurement.

## Forms with a runtime census

| Form | Count in the 23 windows | Sites / detail | Verdict and action |
|---|---|---|---|
| CG-13 (`BLUR_FPCR_ONE_MODE`, Switch on) | 13 of 23 windows met a denormal; at most 145 of 9,389 FPU-mode regions a second (mean 6,193), at most 1 any-mode cold path a second; about 12,384 flush-mode switches a second in the game code | 33 cumulative sites, 23,814 counts. 11,108 are `vmsum3fp128` in `sub_82C0F1A0`, plus 165 `vmulfp128`, 32 `vmsum4fp128` and 22 `vaddfp128`: all VMX code, which the 360 also flushes. 12,472 counts are `banjo::FormsSelfCheck`'s deliberate denormals at start-up. Four `lfs`/`stfs` counts in `sub_827883F8` (`renut_recomp.37.cpp` lines 17361, 17365, 17384, 17388) are scalar values immediately packed with `lvx` at line 17427 onward, so the VMX path flushes them too. Full list: `tools/census_sites.py --exe app/out/pc_ultimate/renut.exe --denormal`. | Keep CG-13 on in the Switch build. No game-side division, normalisation, zero guard or replay state was found in the sites. This is PC census evidence, not a console A/B. |
| #1 `REX_NX_SNAN_PASS` (signalling NaNs at float copy stores) | 0 | none | Cleared; leave the exact form. |
| #2 `REX_NX_FCTI_NO_NAN` (NaNs into float-to-integer) | 0 | none | Cleared, but it is one of blur-nx's `BLUR_NX_ONLY` exclusions; no reason to enable it. |
| #17 `REX_NX_DIV_NO_CHECK` | 0 signed div-by-zero, 0 `INT_MIN / -1`, 0 unsigned div-by-zero | none | Cleared; leave the exact form. |
| #41 `REX_NX_FCMP_NO_UN` (float compare with NaN) | 1,876 | Only a cumulative counter is logged; no site list is emitted by the PC census. | **Not cleared.** Leave `BLUR_NEAR_EXACT` off. |
| #42 `REX_NX_VMINMAX_FAST` (vector max/min lanes differ) | 1,730 of 307,060 lanes (0.56 %) | Only a cumulative counter is logged. | **Not cleared**; it is also excluded by `BLUR_NX_ONLY`. Leave `BLUR_NEAR_EXACT` off. |
| #5 `REX_NX_XER_SO_ZERO` | 0 | none | Cleared; leave the exact form. |
| #19 `REX_NX_NO_TRAPS` | No trap lines reached in the run | none | No basis to enable it. |
| #3 FPSCR writes / #4 reads | 90 writes, 0 mode changes, 0 non-nearest; 90 reads | The "FPSCR rounding mode written by the guest" counter is to nearest 90, toward zero 0, up/down 0. | `BANJO_GEN_FP_SIGN_OPS` stays on: its round-up/round-down condition is never met in this run. |
| #32 guest compare-and-swap | 1,475,642 of 24,867,311 compare-and-swaps tabled; 2,191,377 not tabled (table full); 65,536 words written, 47,993 by one thread only | Cumulative counter only. | Recorded; no ABI/CAS relaxation change. |
| #38 card marks | 5,805,776,723 generated-tree marks, 0 copy-run marks (0 on pages Renut reads) | `BLUR_CARD_VIEWS_ONLY` remains at the base's exact rule. | No change. |
| #49 resampling, #43 exp memo, #57/#34 waits, near-exact audio | 0 / 0 / 1,057,759 successful single-object waits, 15,564 polls, 56 timed out / 0 gains and 0 ramps | These are related exact items, not switches being requested. | No change. |

## Forms without a runtime census

| Form | Evidence | Verdict |
|---|---|---|
| `BLUR_NX_R1_ASSUME=1` (`r1_preserve.py --near-exact`) | Post-codegen default off. The same census run's verify lines report `r1 mirror checked after 995282594 calls ... 0 differences`; no frame-exact A/B with the assumption on. | Leave off. |
| `BLUR_LOCALIZE_ABI_TRUST=1` | Post-codegen default off. It changes calls into hand-written assembly or `setjmp`/`longjmp`; FNV has real `setjmp 0x82C53B50` / `longjmp 0x82C53740` pairs with 7 and 24 call sites, verified byte-identical to TU5. No PC verify was run with ABI trust on. | Leave off. |
| `BANJO_GEN_LR_MOVES_ELIDE`, `BANJO_GEN_NV_SAVES_ELIDE`, `BANJO_GEN_BACK_CHAIN_ELIDE` | CMake OFF in both `pc_ultimate` and `switch_ultimate`; `app/renut_config.toml` keeps `elide_lr_stores = false` and `non_volatile_as_local = false`. sa2-nx's non-volatile-saves elision tinted characters even with self-checks passing; no lockstep frame comparison was made here. | Leave off. |
| `SASRT_HOT_LR_ELIDE` | No guard run with it on. | Leave off. |
| `BANJO_GENERATED_NO_TRAPPING_MATH` | CMake OFF in both builds. `app/generated/fp_env_files.txt` lists 17 generated files with guest FPSCR writes; the CMake rule would keep those on `-ftrapping-math` if the switch were enabled. No census counts this form. | Leave off. |

## Pointer candidate re-check

Run again after the final address remaps:

- `tools/built_ptr_scan.py --image out/renut_image.bin --gen app/generated
  --overrides app/overrides.toml`: 14 built-pointer candidates
  (`0x8258DCF8`, `0x8260A638`, `0x826297F0`, `0x82A8F788`, and the ten
  `0x82CB4B00`-`0x82CB4B90` entries), with 72,486 registered functions and
  51,490 `.pdata` functions. Output: `out/ptrscan/final/`.
- `tools/pointer_fixpoint.py --image out/renut_image.bin --scratch
  out/ptrscan/final-fixpoint --dry-run`: 34,712 gaps, 55 candidates, 37
  accepted, 18 rejected (`no code` 15, `extends beyond its gap` 2, fragment
  reading an undefined register 1). Its accepted and rejected lists are
  byte-identical to the validated TU5 pass in `out/ptrscan_tu5/pass1/`. None
  of these gap entries is added to `app/overrides.toml`: the validated TU5
  tree did not register them either, and no validated scene reached a call
  through one. They stay candidates until a scene proves the pointer is used.
  Output: `out/ptrscan/final-fixpoint/`.

The December 3 Switch logs exercise `0x826297F0`. TU5 disassembly shows an
eight-instruction virtual-call thunk, ending at `0x8262980C`, that adjusts
the interface pointer by 164 bytes and dispatches vtable slot 272. Register
this entry in `app/overrides_tu5_audited.toml`. The logs show the skipped
call during regular gameplay and near the armour slowdown. Whether
executing the thunk resolves that slowdown still needs a console test.
