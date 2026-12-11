# Experimental GCC PGO + LTO + BOLT build (Switch)

`BANJO_SWITCH_BOLT_PREPARE` is an opt-in, separate build mode for preparing a Switch executable for LLVM BOLT. It does
not change the normal or release build. Run the dedicated script from the repository root; it uses a separate build
directory and the current in-place GCC PGO profile:

```powershell
tools\build_switch_bolt_prepare.bat
```

The script expects `out/fnv-tu5-pgo-inplace/*.gcda`, uses `app/out/fnv-bolt-pgo-use`, and leaves the normal release
build directory alone. Use the same source revision, code-generation settings, and in-place form as the GCC PGO profile
was trained with. The existing `tools/build_switch_release.bat` defaults remain untouched.

When the target links, the build keeps `fnv.bolt-input.elf` next to the normal outputs. The ELF is unstripped and linked
with relocation records; the normal stripped ELF and NRO are still packaged as usual. This mode also disables GCC's
block partitioning for participating translation units, which BOLT cannot consume reliably.

This is **BOLT preparation**, not a BOLT-optimized release. A compatible `llvm-bolt` binary and a BOLT `.fdata` profile
for this exact executable are still required before running BOLT. The Switch PGO `.gcda`/stream profile is not a BOLT
profile and cannot be substituted for `.fdata`. Keep the BOLT output in another experiment directory, inspect BOLT's
diagnostics, then package and validate that output separately. The toolchain/runtime path and frame-time effect on
Switch hardware are not yet validated; compare console captures before promoting the result.

## Compatibility check with LLVM BOLT 21.1.8

GDB with the matching Ubuntu debug symbols identified two failures before BOLT could write
an output. Both reproduce with a minimal devkitA64/libnx program linked as a PIE with
`--emit-relocs` and `--no-relax`. The checks run without a gameplay profile.

1. BOLT 21.1.8 omits allocatable sections at virtual address zero from its address lookup.
   The stock libnx script starts `.text` at zero. Moving `.crt0` to its own section at zero
   let BOLT find the rest of `.text`, but startup still failed in `BinaryFunction::addRelocation`
   with a null containing-function pointer. The first relocation in that section is the
   branch to `__libnx_exception_entry` at offset `0x8c`. [LLVM address lookup](https://github.com/llvm/llvm-project/blob/llvmorg-21.1.8/bolt/lib/Core/BinaryContext.cpp#L1949-L1956)
2. Moving the probe's base to `0x400000` bypassed the first failure for diagnosis. The next
   crash was in `AArch64MCSymbolizer::adjustRelocation` at line 138, where BOLT dereferences
   a null symbol for the `R_AARCH64_ADR_GOT_PAGE` relocation at `argvSetup+0x38`
   (`0x400298` in the probe). This relocation refers to libnx's `__argdata__`.
   The libnx linker script puts that symbol on the next page after `.main.tls`, but its
   ELF symbol entry names `.main.tls` as its section. BOLT discards the symbol as outside
   its section before disassembling the reference. Skipping `_start` still reproduced the
   crash. [LLVM AArch64 symbolizer](https://github.com/llvm/llvm-project/blob/llvmorg-21.1.8/bolt/lib/Target/AArch64/AArch64MCSymbolizer.cpp#L134-L145)

The shifted ELF is a diagnostic input. A Switch-compatible BOLT build needs to handle the
zero-based startup and preserve the semantics of the unresolved GOT relocation. Exercise
both cases on the small probe before trying a BOLT pass on the full game.

### Building the patched tool

`tools/bolt-switch-llvm21.patch` targets the official LLVM 21.1.8 source release.
It registers real input sections at address zero, retains the defined `_start`
assembly symbol, uses the size to recognize the existing `.text` section, and
leaves an unresolved AArch64 GOT relocation on BOLT's encoded-address fallback.
Build BOLT separately from the installed copy. With Ubuntu's
LLVM 21 development package and its build dependencies installed, run these commands
from the extracted LLVM source root.

```sh
git apply --check /path/to/FNV-NX/tools/bolt-switch-llvm21.patch
git apply /path/to/FNV-NX/tools/bolt-switch-llvm21.patch
cmake -S bolt -B build-fnv-bolt -G Ninja \
  -DLLVM_DIR=/usr/lib/llvm-21/lib/cmake/llvm -DBOLT_TARGETS_TO_BUILD=AArch64 \
  -DBOLT_ENABLE_RUNTIME=OFF -DLLVM_INCLUDE_TESTS=OFF -DCMAKE_BUILD_TYPE=Release
cmake --build build-fnv-bolt --target llvm-bolt --parallel 5
```

### Probe results and Switch packaging

The patched tool processed the stock libnx probe, the probe with a separate startup
section, the shifted diagnostic ELF, and the full FNV ELF in a diagnostic pass
with output directed to `/dev/null`. BOLT's normal rewrite moved the entry
point and put unwind data in an additional load segment. `elf2nro` packages
the first three load segments.

A separate probe kept `.crt0` at zero in its own section and reserved file-backed
space in the existing RX segment with `__bolt_reserved_start` and
`__bolt_reserved_end`. With `--lite --align-text=64 --funcs=^step$`, BOLT rewrote
`step` into that area and updated the call from `main`. The rewritten ELF
retained entry zero, MOD0, and three page-contiguous RX, R, RW segments.
`elf2nro` converted it successfully.

Ryujinx 1.4.0 booted a second probe with a C++ function selected for BOLT
rewriting. Both the control and the rewritten NRO logged `BOOT=OK` and
`REWRITTEN_STEP=43`. The rewritten function moved from `0x6e0` to `0x21000`
in that test. The control's exception test stopped at an unsupported read of
`GCSPR_EL0` in libgcc. The BOLT probe exited before logging the C++ catch.
Its relocated function has an FDE in the new `.eh_frame`, while
`__EH_FRAME_BEGIN__` still points to the original table. Exception unwinding
in the BOLT NRO remains unverified.

Before applying this layout to the game, verify the startup and unwind paths in
the rewritten NRO. A release also needs a gameplay profile tied to its exact ELF.
[elf2nro source](https://github.com/switchbrew/switch-tools/blob/master/src/elf2nro.c)
