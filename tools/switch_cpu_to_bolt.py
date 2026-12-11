import argparse
from bisect import bisect_right
from collections import Counter
from pathlib import Path
import re
import struct
import subprocess

parser = argparse.ArgumentParser(description="Convert FNV Switch self-time buckets to BOLT no-LBR samples.")
parser.add_argument("elf", type=Path)
parser.add_argument("nro", type=Path)
parser.add_argument("log", type=Path)
parser.add_argument("output", type=Path)
args = parser.parse_args()

with args.nro.open("rb") as nro:
    header = nro.read(0x28)
if header[0x10:0x14] != b"NRO0":
    parser.error("invalid base NRO")
start, text_size = struct.unpack_from("<II", header, 0x20)
if start != 0:
    parser.error("NRO text must start at zero")
log = args.log.read_text(encoding="utf-8")
windows = re.findall(r"^\[cpu profile\].*\(code 0x([0-9a-f]+) bytes\)", log, re.M)
if not windows or any(int(size, 16) != text_size for size in windows):
    parser.error("profile text size differs from the base NRO")

nm = "C:/devkitPro/devkitA64/bin/aarch64-none-elf-nm.exe"
symbols = subprocess.check_output([nm, "-n", "-S", "--defined-only", str(args.elf)], text=True)
named = [(int(a, 16), int(n, 16), s) for a, n, s in
         re.findall(r"^([0-9a-f]+) ([0-9a-f]+) [TtWw] (\S+)$", symbols, re.M)]
names = Counter(name for _, _, name in named)
by_address = {}
for address, size, name in named:
    if size and names[name] == 1:
        by_address.setdefault(address, (size, name))
starts = sorted(by_address)

counts = Counter()
hot = Counter()
skipped = 0
for raw, count in re.findall(r"^\s*\d+\.\d+%\s+\+0x([0-9a-f]+) x(\d+)$", log, re.M):
    address, count = int(raw, 16), int(count)
    index = bisect_right(starts, address) - 1
    if index >= 0:
        entry = starts[index]
        size, name = by_address[entry]
        # One 16-byte bucket can include several instructions. Keep only those
        # fully inside one symbol so a cross-boundary bucket cannot mislabel it.
        if address + 16 <= entry + size:
            counts[name, address - entry] += count
            hot[name] += count
            continue
    skipped += count

if not counts:
    parser.error("no samples matched ELF functions")
with args.output.open("w", encoding="utf-8", newline="\n") as output:
    output.write("no_lbr cycles\n")
    for (name, offset), count in sorted(counts.items()):
        output.write(f"1 {name} {offset:x} {count}\n")
print(f"{len(windows)} windows, {sum(counts.values())} mapped samples, {skipped} skipped, {len(hot)} functions")
for name, count in hot.most_common(20):
    print(f"{count:7d} {name}")
