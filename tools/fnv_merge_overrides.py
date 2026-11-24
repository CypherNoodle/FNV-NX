#!/usr/bin/env python3
"""fnv-nx: merge duplicate function keys in app/overrides.toml.

The gap sweep registers a plain `"0xADDR" = { }` line; read_before_write.py then adds `"0xADDR" = { share_registers =
true }`. TOML forbids redefining a key in one table, so keep the richest definition (the one with properties) and drop
the plain duplicate. Comments stay with their line. Idempotent.
"""
import os
import re
import sys

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
PATH = os.path.join(ROOT, "app", "overrides.toml")
KEY = re.compile(r'^\s*"(0x[0-9A-Fa-f]+)"\s*=\s*\{([^}]*)\}')


def main():
    raw = open(PATH, newline="").read()
    eol = "\r\n" if raw.count("\r\n") * 2 > raw.count("\n") else "\n"
    lines = raw.replace("\r\n", "\n").split("\n")
    seen = {}
    for i, line in enumerate(lines):
        m = KEY.match(line)
        if m:
            seen.setdefault(m.group(1), []).append((i, "{" + m.group(2) + "}" != "{}"))
    drop = set()
    for entries in seen.values():
        if len(entries) < 2:
            continue
        rich = [i for i, has_props in entries if has_props]
        keep = rich[-1] if rich else entries[-1][0]
        for i, _ in entries:
            if i != keep:
                drop.add(i)
    if not drop:
        print("no duplicates")
        return
    out = [line for i, line in enumerate(lines) if i not in drop]
    with open(PATH, "w", newline="") as f:
        f.write(eol.join(out))
    print("removed", len(drop), "duplicate function keys")


if __name__ == "__main__":
    sys.exit(main())
