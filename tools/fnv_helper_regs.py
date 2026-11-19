#!/usr/bin/env python3
"""fnv-nx: keep callee-saved r28-r31 intact across the XDK shared prologue/epilogue helpers.

The FNV XEX (XDK 2.0.11626) calls a shared helper in the prologue (0x82C42440/0x82C42478/...)
that stores r28..r31 to the guest stack, and branches to a matching helper in the epilogue
that loads them back. reNut comments those helper calls out; leaf functions that clobber
r28..r31 (for example sub_82C6EA50's `li r31,49`) then write the clobbered value back to
ctx.r31 via REX_LEAF_STORE, violating the ABI: a caller keeping its r31 in a local mirror
reads the garbage back after the call and its frame pointer is destroyed (the 0x2be/0x35e
r1 corruption). The real epilogue restores r31, so reNut must NOT write it back.

This step removes those write-backs in functions that use the shared helper. Idempotent.
"""
import os
import re
import sys

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
GEN = os.path.join(ROOT, 'app', 'generated')


def main():
    gen = sys.argv[sys.argv.index('--gen') + 1] if '--gen' in sys.argv else GEN
    func_re = re.compile(r'^DEFINE_REX_FUNC\((\w+)\)')
    removed = 0
    for name in sorted(os.listdir(gen)):
        if not re.match(r'renut_recomp\.\d+\.cpp$', name):
            continue
        path = os.path.join(gen, name)
        lines = open(path, encoding='utf-8', errors='replace').read().split('\n')
        ranges = []
        cur = None; start = 0
        for i, l in enumerate(lines):
            m = func_re.match(l)
            if m:
                if cur:
                    ranges.append((cur, start, i))
                cur = m.group(1); start = i
        if cur:
            ranges.append((cur, start, len(lines)))
        changed = False
        for fn, a, b in ranges:
            if 'bl 0x82c424' not in '\n'.join(lines[a:a+12]).lower():
                continue
            for i in range(a, b):
                new = re.sub(r'\s*REX_LEAF_STORE\(l_r(2[89]|3[01]), r(2[89]|3[01])\)', '', lines[i])
                if new != lines[i]:
                    lines[i] = new
                    removed += 1
                    changed = True
        if changed:
            open(path, 'w', encoding='utf-8').write('\n'.join(lines))
    # The hand-added sub_827C9F88 skip-diagnostic calls this SDK export; keep its declaration in the
    # generated PCH (regenerated PCHs otherwise drop it and recomp.204.cpp fails to compile).
    pch = os.path.join(gen, 'renut_pch.h')
    if os.path.isfile(pch):
        text = open(pch, encoding='utf-8').read()
        new = text.replace('void fnv_watch_store(uint32_t ea);',
                           'void fnv_watch_store(uint32_t ea, uint64_t value = 0);\nbool fnv_should_skip_dispatch();', 1)
        if new != text:
            open(pch, 'w', encoding='utf-8').write(new)
    print(f'fnv_helper_regs: removed {removed} leaf write-backs of r28-r31')


if __name__ == '__main__':
    main()
