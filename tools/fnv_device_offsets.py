#!/usr/bin/env python3
"""fnv-nx: compare D3D functions mapped from another port's image to FNV's and list the guest device-field offsets
that moved. Used as the first step towards FNV's device-offset table for reNut (tools/renut_device_offsets.py).

For each (name, reference address, FNV address) pair, walk both functions instruction by instruction; where the
opcode and the instruction shape match but a D-form displacement differs, print the two offsets and their shift.
A shift repeated across independent functions is a candidate for that class of device field.

  python tools/fnv_device_offsets.py --ref <other port out/renut_image.bin> --image out/renut_image.bin
"""
import argparse
import os
import sys

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from ppc_mini import Image, decode  # noqa: E402

# name, reference address, FNV address: addresses from docs/fnv-renderer-map.md.
PAIRS = [
    ("SetPixelShader", 0x82B54D18, 0x8221B508),
    ("SetVertexShader", 0x82B54FD0, 0x8222C2F8),
    ("SetTexture", 0x82B54520, 0x82220660),
    ("SetStreamSource", 0x82B51CD8, 0x822222A8),
    ("SetIndices", 0x82B51DF8, 0x82222600),
    ("Swap", 0x82B59050, 0x82200478),
]
D_FORMS = ("lwz", "stw", "lfs", "stfs", "lfd", "stfd", "lbz", "lhz", "ld", "std")


def main():
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("--ref", required=True, help="reference port's out/renut_image.bin (Alice)")
    ap.add_argument("--image", default=os.path.join(os.path.dirname(os.path.dirname(os.path.abspath(__file__))),
                                                    "out", "renut_image.bin"))
    ap.add_argument("--count", type=int, default=100)
    a = ap.parse_args()
    ref = Image(a.ref, 0x82000000)
    game = Image(a.image, 0x82000000)
    for name, ra, ga in PAIRS:
        print("=== %s: ref %08X -> FNV %08X" % (name, ra, ga))
        for i in range(a.count):
            x = decode(ref.word(ra + 4 * i), ra + 4 * i)
            y = decode(game.word(ga + 4 * i), ga + 4 * i)
            if x.op != y.op or not x.op.startswith(D_FORMS) or x.imm == y.imm:
                continue
            print("  +%03X %-5s ref %6d -> FNV %6d  shift %+d" % (4 * i, x.op, x.imm, y.imm, y.imm - x.imm))


if __name__ == "__main__":
    main()
