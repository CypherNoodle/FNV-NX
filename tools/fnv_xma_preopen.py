"""Build an opens-only RXSTRC01 plan for music observed on the SD."""
import argparse
from pathlib import Path
import re
import struct

def plan(root, logs):
    files = {str(p.relative_to(root)).replace('/', '\\').lower(): p
             for p in (root / 'Data/Music').rglob('*') if p.suffix.lower() == '.xma'}
    cost = {}
    for log in logs:
        for key, ms in re.findall(r"SLOW: open 'D:\\(Data\\Music\\[^']+\.xma)' took ([\d.]+) ms \(opened\)",
                                  log.read_text(errors='replace'), re.I):
            key = key.lower()
            if key in files:
                cost[key] = cost.get(key, 0.) + float(ms)
    picks = sorted(cost, key=cost.get, reverse=True)[:8]
    if not picks:
        raise ValueError("No matching music files")
    n = len(picks)
    data = bytearray(struct.pack('<8sIIII', b'RXSTRC01', 1, n, n, 0))
    for key in picks:
        path = files[key]
        name = str(path.relative_to(root)).replace('/', '\\').encode()
        data += struct.pack('<H', len(name)) + name + struct.pack('<QQ', path.stat().st_size, 0)
        print(round(cost[key], 1), name.decode())
    # Worker queues opens immediately. The last timestamp controls pool expiry.
    for i in range(n):
        data += struct.pack('<BBHIQII', 1, 0, 0, i, 0, 0, 360000000*(i+1)//n)
    checksum = 1469598103934665603
    for b in data:
        checksum = ((checksum ^ b) * 1099511628211) & 0xffffffffffffffff
    return data + struct.pack('<Q', checksum)

if __name__ == '__main__':
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('root', type=Path)
    parser.add_argument('output', type=Path)
    parser.add_argument('logs', type=Path, nargs='+')
    args = parser.parse_args()
    blob = plan(args.root, args.logs)
    args.output.parent.mkdir(parents=True, exist_ok=True)
    with args.output.open('xb') as f:
        f.write(blob)
