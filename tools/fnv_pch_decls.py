#!/usr/bin/env python3
"""fnv-nx: keep the hand-added diagnostics' declarations in the generated PCH.

The hand-injected sub_827C9F88 skip guard calls fnv_should_skip_dispatch(), and the generated REX_CARD
macro calls fnv_watch_store (exported from the SDK with two args). A regenerated PCH drops both
declarations, so restore them here, at the very end of post_codegen. Idempotent.
"""
import os
import sys

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
GEN = os.path.join(ROOT, 'app', 'generated')


def main():
    gen = sys.argv[sys.argv.index('--gen') + 1] if '--gen' in sys.argv else GEN
    pch = os.path.join(gen, 'renut_pch.h')
    if not os.path.isfile(pch):
        return
    text = open(pch, encoding='utf-8').read()
    new = text.replace('void fnv_watch_store(uint32_t ea);',
                       'void fnv_watch_store(uint32_t ea, uint64_t value = 0);\nbool fnv_should_skip_dispatch();', 1)
    if new != text:
        open(pch, 'w', encoding='utf-8').write(new)
        print('fnv_pch_decls: restored declarations')


if __name__ == '__main__':
    main()
