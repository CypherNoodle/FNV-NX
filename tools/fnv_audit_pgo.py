"""Check actual GCC branch feedback for selected Ninja objects without relinking."""
import argparse
from pathlib import Path
import re
import subprocess

DEFAULTS = [
    "CMakeFiles/banjo_renut_gpu.dir/src/renut_engine/gpu/render/draw.cpp.obj",
    "rexglue-sdk/src/filesystem/CMakeFiles/rexfilesystem.dir/devices/startup_trace.cpp.obj",
]

def audit(build, ninja, target, reports):
    cmd = subprocess.check_output([ninja, '-t', 'commands', target], cwd=build,
                                  text=True).splitlines()[-1]
    flags = cmd.split(' -MD ')[0]
    if ' -fprofile-use=' not in flags or ' -MD ' not in cmd or ' -c ' not in cmd:
        raise ValueError('Expected GCC profile-use compile command')
    # Use Ninja's relative spelling. Absolute output names change GCC's gcda key.
    dest = (build / Path(target).with_suffix('.s')).resolve()
    if not dest.is_relative_to(build) or not dest.parent.is_dir():
        raise ValueError(target)
    flags += ' -Wmissing-profile -Wcoverage-mismatch -Wno-error=coverage-mismatch'
    with dest.open('xb'):
        pass
    try:
        result = subprocess.run(flags + ' -S -o "' + dest.relative_to(build).as_posix() + '" ' +
                                cmd.split(' -c ')[-1], cwd=build, capture_output=True,
                                text=True, errors='replace')
    finally:
        dest.unlink(missing_ok=True)
    log = result.stderr
    (reports / (target.replace('/', '#') + '.log')).write_text(log, encoding='utf-8')
    if result.returncode:
        raise RuntimeError(log[:1000])
    counters = log.count('number of counters')
    missing = log.count('[-Wmissing-profile]')
    warnings = log.count('[-Wcoverage-mismatch]')
    print(target, 'counter mismatches:', counters, 'missing:', missing,
          'other profile warnings:', warnings - counters)
    return bool(warnings or missing or counters)

if __name__ == '__main__':
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('build', type=Path)
    parser.add_argument('reports', type=Path)
    parser.add_argument('targets', nargs='*')
    args = parser.parse_args()
    config = (args.build / 'CMakeCache.txt').read_text()
    ninja = re.search(r'^CMAKE_MAKE_PROGRAM:\w+=(.+)$', config, re.M)[1]
    args.reports.mkdir(exist_ok=True, parents=True)
    results = [audit(args.build.resolve(), ninja, t, args.reports.resolve())
               for t in args.targets or DEFAULTS]
    raise SystemExit(2 if any(results) else 0)
