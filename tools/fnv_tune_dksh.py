"""Compare UAM code generation for the known variants of Fallout's Switch shaders."""
import argparse
import csv
import functools
import os
import shutil
import struct
import subprocess
import tempfile
from collections import defaultdict
from concurrent.futures import ThreadPoolExecutor, as_completed
from pathlib import Path

import deko3d_shader_stats as stats
import deko3d_variant_cache as cache
from package_tu5_console import cache_index


def metrics(code):
    data = stats.dksh_stats(code)
    ops = data["classes"]
    return (data["instr"], data["gprs"], data["scratch"],
            *(ops.get(k, 0) for k in ("tex", "mem", "scratch", "ldc")))


def improves(old, new):
    return (all(b <= a for a, b in zip(old, new))
            and (new[0] < old[0] or (new[1]+7)//8 < (old[1]+7)//8 or new[2] < old[2]))


def compile_with_flags(key, stage, text, flags):
    """Compile a reference variant with a specific UAM pass set."""
    with tempfile.TemporaryDirectory() as tmp:
        src = Path(tmp) / "variant.glsl"
        out = Path(tmp) / "variant.dksh"
        src.write_bytes(text)
        env = os.environ.copy()
        env["UAM_BANJO_FLAGS"] = str(flags)
        result = subprocess.run([cache.UAM, "-s", stage, "-o", str(out), str(src)],
                                capture_output=True, text=True, env=env)
        if result.returncode != 0 or not out.is_file():
            return key, None, (result.stdout + result.stderr).strip()[:300]
        return key, out.read_bytes(), ""


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    for arg in ("baseline", "sources", "exclude", "manifest", "output"):
        parser.add_argument(arg, type=Path)
    parser.add_argument(
        "--candidate-flags",
        nargs="*",
        type=lambda value: int(value, 0),
        default=[1471 | 512 | 2048 | 8192],
        help="additional UAM pass sets to compare against the cache (accepts decimal or 0x-prefixed values)",
    )
    args = parser.parse_args()
    stats.TABLE = stats.opcode_table()
    stats.classify = functools.lru_cache(maxsize=65536)(stats.classify)
    # Standard UAM passes plus texture clustering and register-pressure passes.
    os.environ["UAM_BANJO_FLAGS"] = str(1471 | 512 | 2048 | 8192)
    # The runtime hashes shader bytes including CRLF when present in the package.
    sources = {p.stem: p.read_bytes().decode("utf-8") for p in args.sources.glob("*.glsl")
               if not (args.exclude / p.name).exists()}
    base = cache.read_cache(str(args.baseline / "deko3d_shaders.bin"))
    specs = defaultdict(set)
    for line in args.manifest.read_text().splitlines():
        name, _, spec = line.strip().partition(" ")
        if name in sources:
            specs[name].add(spec)
    for name in sources:
        if cache.fnv1a64(sources[name].encode()) in base:
            specs[name].add("")
    if sources.keys() != specs.keys():
        raise ValueError("baseline lacks variants for one or more shaders")
    updated = {}
    args.output.mkdir(exist_ok=True, parents=True)
    report = (args.output / "uam.tsv").open("w", newline="")
    writer = csv.writer(report, delimiter="\t")
    labels = ["instr", "gprs", "scratch", "tex", "mem", "scratch_ops", "ldc"]
    writer.writerow(["shader", "key", "selected", "baseline", "best_flags",
                     *["old_"+k for k in labels], *["new_"+k for k in labels]])

    def compare(item):
        name, spec = item
        defines = "".join(f"#define SPIRV_CROSS_CONSTANT_ID_{i} {v}u\n"
                          for i, v in (p.split("=") for p in spec.split(",") if p))
        text = cache.variant_text(sources[name], defines).encode()
        key = cache.fnv1a64(text)
        before = base.get(key)
        baseline = "cache"
        if before is None:
            # Pipeline manifests include specializations not yet encountered at runtime. Compile their
            # reference with the runtime's default pass set instead of aborting the entire batch.
            _, before, error = compile_with_flags(key, "vert" if name.startswith("vs_") else "frag", text, 1471)
            if not before:
                raise RuntimeError(f"baseline {name} {key:016X}: {error}")
            baseline = "compiled"
        old = metrics(before)
        best, best_code, best_flags = old, None, "cache"
        stage = "vert" if name.startswith("vs_") else "frag"
        for flags in sorted(set(args.candidate_flags)):
            _, candidate, error = compile_with_flags(key, stage, text, flags)
            if not candidate:
                raise RuntimeError(f"{name} {key:016X} flags={flags}: {error}")
            candidate_metrics = metrics(candidate)
            if improves(best, candidate_metrics):
                best, best_code, best_flags = candidate_metrics, candidate, str(flags)
        return name, key, baseline, best_flags, old, best, best_code

    def run(pool, batch):
        selected = set()
        print(f"Comparando {len(batch)} variantes", flush=True)
        futures = [pool.submit(compare, item) for item in batch]
        for i, future in enumerate(as_completed(futures), 1):
            name, key, baseline, best_flags, old, new, code = future.result()
            take = improves(old, new)
            if take:
                selected.add(name)
                updated[key] = code
            writer.writerow([name, f"{key:016X}", int(take), baseline, best_flags, *old, *new])
            if i % 10 == 0 or i == len(batch):
                report.flush()
                print(f"{i}/{len(batch)}, mejoras acumuladas {len(updated)}", flush=True)
        return selected

    with ThreadPoolExecutor(6) as pool:
        first = [(name, min(group, key=lambda s: (len(s), s))) for name, group in sorted(specs.items())]
        selected = run(pool, first)
        selected.update(run(pool, [(name, s) for name, original in first
                                   for s in sorted(specs[name] - {original})]))
    report.close()
    sd = args.output / "SD/switch/fnv-nx"
    sd.mkdir(exist_ok=True, parents=True)
    bin_path = sd / "deko3d_shaders.bin"
    with bin_path.open("wb") as out:
        out.write(b"BDKC" + struct.pack("<I", 1) + cache.TAG)
        for key, old in (base | updated).items():
            code = updated.get(key, old)
            out.write(struct.pack("<QI", key, len(code)) + code)
    verified = cache.read_cache(str(bin_path))
    if verified != base | updated:
        raise ValueError("cache verification failed")
    idx = sd / "deko3d_shaders.bin.idx"
    idx.write_bytes(cache_index(verified))
    if idx.read_bytes() != cache_index(verified):
        raise ValueError("index verification failed")
    shutil.copyfile(args.baseline / "deko3d_glsl.bin", sd / "deko3d_glsl.bin")
    print(f"{len(selected)} shaders, {len(updated)} variantes mejoradas, {len(verified)} verificadas", flush=True)


if __name__ == "__main__":
    main()
