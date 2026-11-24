#!/usr/bin/env python3
"""Map reNut's D3D hooks (still at N&B/Katamari addresses) onto Fallout: New Vegas
functions, and explicitly disable the ones with no FNV counterpart.

Two sources of FNV addresses, both derived from FNV's own image (no other game's
offsets are used as addresses):
  * docs/fnv-renderer-map.md: signature match against a reference tree, checked by
    disassembly and by the Vd* import callers (22 hand-picked hooks).
  * out/renut_map/state_tables.txt: FNV's render (101) and sampler (20) dispatch
    tables, paired by index with the reference game's tables. This maps all 222
    templated Set/GetRenderStateHook and Set/GetSamplerStateHook entries.

Everything else becomes BANJO_RENUT_UNHOOKED_* so turning KATAMARI_RENUT_HOOKS on
cannot hook an unrelated FNV function at a stale Katamari address. Only the macro
name and the sub_ address on the hook line change; bodies and comments are kept.
"""
import os
import re
import sys
from collections import Counter

ROOT = os.path.abspath(os.path.join(os.path.dirname(os.path.abspath(__file__)), '..'))
HOOKS = os.path.join(ROOT, 'app', 'src', 'renut_engine', 'gpu', 'd3d', 'hooks')
STATE_TABLE = os.path.join(ROOT, 'out', 'renut_map', 'state_tables.txt')

# hand-verified FNV addresses (hook name -> address), docs/fnv-renderer-map.md
FNV = {
    'XGRegisterPixelShader_hook': '82791C90',
    'XGRegisterVertexShader_hook': '827932D8',
    'D3DDevice_SetPixelShader_hook': '8221B508',
    'D3DDevice_SetTexture_hook': '82220660',
    'D3DDevice_SetVertexShader_hook': '8222C2F8',
    'D3DDevice_DrawIndexedVertices_hook': '82221040',
    'D3DDevice_SetStreamSource_hook': '822222A8',
    'D3DDevice_DrawVertices_hook': '82D14D48',
    'D3DDevice_BeginVertices_hook': '82D14868',
    'D3DDevice_SetIndices_hook': '82222600',
    'D3DDevice_Swap_hook': '82200478',
    'D3D_InitializeApiState_hook': '8279E200',
    'D3DDevice_SetViewport_hook': '82215AB0',
    'D3D_SetViewport_hook': '82215858',
    'D3DDevice_SetScissorRect_hook': '82215760',
    'D3DDevice_SetRenderTarget_hook': '82230670',
    'D3DDevice_SetDepthStencilSurface_hook': '82232240',
    'D3DDevice_SetPredication_hook': '82205050',
    'D3D_XenonGpu_Initialize_hook': '8279E868',
    'D3DDevice_SetRingBufferParameters_hook': '8279C2B8',
    'D3D_CDevice_Uninitialize_hook': '8279ECA8',
    'D3DDevice_Present_hook': '827A1308',  # candidate: sole caller of Swap
}

# state table: (kind, reference index, get/set) -> FNV address
STATE = {}
if os.path.isfile(STATE_TABLE):
    for line in open(STATE_TABLE, errors='replace'):
        p = line.split()
        if len(p) >= 6 and p[0] in ('render', 'sampler') and p[2] in ('get', 'set'):
            STATE[(p[0], int(p[1]), p[2])] = p[4]
TEMPLATE = {
    'SetRenderStateHook': ('render', 'set'),
    'GetRenderStateHook': ('render', 'get'),
    'SetSamplerStateHook': ('sampler', 'set'),
    'GetSamplerStateHook': ('sampler', 'get'),
}

DISABLE = {
    'BANJO_RENUT_HOOK': 'BANJO_RENUT_UNHOOKED_HOOK',
    'BANJO_RENUT_HOOK_SHARED': 'BANJO_RENUT_UNHOOKED_HOOK_SHARED',
    'BANJO_RENUT_HOOK_RAW': 'BANJO_RENUT_UNHOOKED_HOOK_RAW',
    'BANJO_RENUT_HOOK_RAW_SHARED': 'BANJO_RENUT_UNHOOKED_HOOK_RAW_SHARED',
}
UNHOOKED = set(DISABLE.values())
MACRO_RE = re.compile(
    r'\b(BANJO_RENUT_(?:UNHOOKED_)?HOOK(?:_RAW)?(?:_SHARED)?)\(\s*sub_([0-9A-F]{8})\s*,?\s*(\w+)?(<(\d+)>)?')


def fnv_addr_for(name, tpl_idx):
    if tpl_idx is not None and name in TEMPLATE:
        kind, gs = TEMPLATE[name]
        return STATE.get((kind, int(tpl_idx), gs))
    return FNV.get(name)


def main():
    dry = '--dry' in sys.argv
    stats = Counter()
    used = {}
    for path in sorted(os.listdir(HOOKS)):
        if not path.endswith('.cpp'):
            continue
        full = os.path.join(HOOKS, path)
        with open(full, encoding='utf-8', newline='') as f:
            text = f.read()
        out = []
        for line in text.splitlines(keepends=True):
            m = MACRO_RE.search(line)
            if not m:
                out.append(line)
                continue
            macro, sub, name, _, tpl = m.group(1), m.group(2), m.group(3), m.group(4), m.group(5)
            if macro in UNHOOKED:
                stats['already_disabled'] += 1
                out.append(line)
                continue
            addr = fnv_addr_for(name, tpl)
            if addr:
                if addr in used:
                    print(f'WARNING: sub_{addr} already hooked by {used[addr]}; disabling duplicate {name}')
                    stats['dup_disabled'] += 1
                    out.append(line.replace(macro, DISABLE[macro], 1))
                    continue
                used[addr] = name + (f'<{tpl}>' if tpl else '')
                out.append(line[:m.start(2)] + addr + line[m.end(2):])
                stats['mapped'] += 1
            else:
                out.append(line.replace(macro, DISABLE[macro], 1))
                stats['disabled'] += 1
        if not dry:
            with open(full, 'w', encoding='utf-8', newline='') as f:
                f.write(''.join(out))
        print(f'{path}: mapped={stats["mapped"]} disabled={stats["disabled"]} (cumulative)')
    print('\nRESULT:', dict(stats))
    print(f'unique FNV addresses hooked: {len(used)}')


if __name__ == '__main__':
    main()
