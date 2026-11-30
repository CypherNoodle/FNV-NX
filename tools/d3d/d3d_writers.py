"""Static scan of the generated code for Direct3D's command-buffer (PM4) writers: the functions that call one of
Direct3D's two "space" functions, or load the device's write pointer (+48), store words after it with `stwu rX,4(rY)`
and store the pointer back. Banjo's Direct3D is not one address range (the game was linked with profile-guided
function order: the hot Direct3D functions sit between hot game functions at 0x8220-0x8229, the rest at
0x8264D-0x82658), so the census build (tools/d3d/d3d_census_build.py) hooks this list instead of a range.

   python tools/d3d/d3d_writers.py [--callers]     prints one line per function: address, instructions, why
   --callers: also the direct callers of every writer (one level), to see the entry points.
   --game fnv-tu5: use Fallout: New Vegas TU5's verified ring helpers.
   --gen: path to another generated tree.
"""
import argparse, glob, os, re

ROOT = os.path.abspath(os.path.join(os.path.dirname(os.path.abspath(__file__)), '..', '..'))
GEN = os.path.join(ROOT, 'app', 'generated')
# Direct3D's space functions: the kick / next segment (soft limit, +56) and the "more space" of the flush writers
# (hard limit, +52), and the inline-data allocator.
SPACE = {'82210ab0': 'kick', '821e2940': 'more space', '8222d240': 'inline data'}
# XDK 2.0.11626 in FNV TU5. These are the callees in the generated PPC:
# the ring guarantee branch calls 82232918, and the hard-limit branch
# calls 82232A20, which writes PM4 words and returns the ring pointer.
FNV_TU5_SPACE = {'82232918': 'ring guarantee', '82232a20': 'ring hard limit'}
DEF = re.compile(r'^DEFINE_REX_FUNC\((?:__imp__)?(\w+)\) \{$')
BL = re.compile(r'^\s*// bl 0x([0-9a-f]{8})$')
LOAD48 = re.compile(r'^\s*// lwz r(\d+),48\(r(\d+)\)$')
STORE48 = re.compile(r'^\s*// stw r(\d+),48\(r(\d+)\)$')
STWU4 = re.compile(r'^\s*// stwu r(\d+),4\(r(\d+)\)$')
INSN = re.compile(r'^\s*// [a-z]')


def scan(gen=GEN):
    funcs = {}
    for f in sorted(glob.glob(os.path.join(gen, 'renut_recomp.*.cpp'))):
        cur = None
        for ln in open(f, encoding='utf-8', errors='ignore'):
            m = DEF.match(ln)
            if m:
                cur = {'name': m.group(1), 'calls': [], 'n': 0, 'load48': 0, 'store48': 0, 'stwu': 0}
                funcs[m.group(1)] = cur
                continue
            if cur is None:
                continue
            if ln.startswith('}'):
                cur = None
                continue
            if INSN.match(ln):
                cur['n'] += 1
            m = BL.match(ln)
            if m:
                cur['calls'].append(m.group(1))
                continue
            if LOAD48.match(ln):
                cur['load48'] += 1
            elif STORE48.match(ln):
                cur['store48'] += 1
            elif STWU4.match(ln):
                cur['stwu'] += 1
    return funcs


def writers(funcs, space=SPACE):
    out = {}
    for name, f in funcs.items():
        why = []
        for c in f['calls']:
            if c in space and space[c] not in why:
                why.append(space[c])
        if f['load48'] and f['store48'] and f['stwu']:
            why.append('writes after +48 (%d words in the listing)' % f['stwu'])
        if why:
            out[name] = why
    return out


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--gen', default=GEN)
    parser.add_argument('--game', choices=('banjo', 'fnv-tu5'), default='banjo')
    parser.add_argument('--callers', action='store_true')
    args = parser.parse_args()
    funcs = scan(args.gen)
    space = FNV_TU5_SPACE if args.game == 'fnv-tu5' else SPACE
    w = writers(funcs, space)
    by_addr = {}
    for name in funcs:
        m = re.match(r'sub_([0-9A-F]{8})$', name)
        if m:
            by_addr[m.group(1).lower()] = name
    if args.game == 'fnv-tu5':
        print('%d command-buffer writer candidates (of %d functions)' % (len(w), len(funcs)))
    else:
        print('%d functions write the command buffer (of %d)' % (len(w), len(funcs)))
    for name in sorted(w):
        print('%s  %4d instructions  %s' % (name, funcs[name]['n'], '; '.join(w[name])))
    if args.callers:
        print()
        targets = {n[4:].lower() for n in w if n.startswith('sub_')}
        callers = {}
        for name, f in funcs.items():
            for c in f['calls']:
                if c in targets and name not in w:
                    callers.setdefault(name, set()).add(by_addr.get(c, c))
        print('%d functions call a writer without being one' % len(callers))
        for name in sorted(callers):
            print('%s -> %s' % (name, ' '.join(sorted(callers[name]))))


if __name__ == '__main__':
    main()
