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

Possible next steps:
- Run game with `fnv_heap_code_noop = true` and verify no FATAL from null callback (may allow progression past 0x57B)
- If still blocked, document as known issue and proceed with pauta steps 2–7 (game boots, draws render)