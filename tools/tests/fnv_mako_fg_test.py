"""Offline checks for FNV-NX frame generation. No compiler or GPU needed."""
from pathlib import Path
import re
import struct
import sys
import tomllib
import unittest

ROOT = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(ROOT / "tools"))
import fnv_mako_fg as kit

GPU = ROOT / "app/src/renut_engine/gpu"
PRESENT = (GPU / "backend/lsfg_present.cpp").read_text(encoding="utf8")
MENU = (ROOT / "app/src/game_menu.cpp").read_text(encoding="utf8")


class FrameGeneration(unittest.TestCase):
    def test_profiles(self):
        profiles = [tomllib.loads((ROOT / path).read_text(encoding="utf8"))
                    for path in ("tools/profiles/fnv.toml", "dist/switch/fnv-nx/fnv.toml")]
        keys = dict(fnv_frame_generation=0, fnv_fg_multiplier=2, fnv_mako_fg_mode=2,
                    fnv_mako_fg_flow=60, fnv_mako_fg_real_fps=0, fnv_mako_fg_motion_boost=1,
                    fnv_mako_fg_spectral_edge=True, fnv_mako_fg_anti_lag=False)
        for profile in profiles:
            self.assertEqual(profile["fnv_lsfg_mode"], 1)
            for key, value in keys.items():
                self.assertIs(type(profile[key]), type(value))
                self.assertEqual(profile[key], value)
                self.assertIn('"' + key + '"', MENU)
                self.assertIn('(' + key + ',', PRESENT)
        self.assertNotIn("cap < 40", PRESENT)
        self.assertIn("!anti_lag || st.jobs.empty()", PRESENT)

    def test_partition_budget(self):
        self.assertIn("st.partition_credit += uint32_t(target - split)", PRESENT)
        self.assertIn("st.partition_credit %= uint32_t(split)", PRESENT)
        for target in (40, 50, 60):
            for split in range(1, target + 1):
                credit = 0
                shown = 0
                for _ in range(split):
                    count, credit = divmod(credit + target - split, split)
                    shown += 1 + min(2, count)
                self.assertEqual(shown, min(3*split, target))
                self.assertEqual(credit, 0)
        self.assertIn("frames_since_reset_ && selected_", PRESENT)
        self.assertIn("show(*job.gen[g]", PRESENT)

    def test_grid_and_mask_bounds(self):
        for w,h in [(640,360), (960,540), (1280,720), (1920,1080), (1422,800)]:
            for mode in range(4):
                for pct in range(25,101):
                    stride = 100*(4+mode)
                    gx,gy = [((p*pct+stride-1)//stride+7)//8*8 for p in (w,h)]
                    plane = gx*gy
                    self.assertEqual((8*plane*4) % 256, 0)
                    for n in (1,2):
                        last = (8*(n-1)+7)*plane + (gy-1)*gx + gx-1
                        self.assertLess(last, 8*n*plane)
                    pitch, bits = (w+3)//4, (w+31)//32
                    self.assertLess(pitch*h+(2*h-1)*bits+(w-1)//32, h*(pitch+2*bits))

    def test_kit_rejects_unknown_inputs(self):
        with self.assertRaises(ValueError):
            kit.unpack_weights(bytes(914))
        with self.assertRaises(ValueError):
            kit.adapt_transport("layout(std140) uniform bogus")
        with self.assertRaises(ValueError):
            kit.check_program(bytes(128))

    def test_flow_tile_addresses(self):
        # Compare both axes against the original clamped bilinear reads,
        # including padded lanes in the final workgroup at 540p and 800p.
        for pixels in (360, 540, 640, 720, 800, 900, 960, 1080, 1280, 1422, 1600, 1920):
            grids = {((pixels*pct+step-1)//step + 7)//8*8
                     for step in (400, 500, 600, 700) for pct in range(25, 101)}
            for grid in grids:
                self.assertLessEqual(7*grid, 2*pixels)
                def first(p):
                    return ((2*p+1)*grid-pixels)//(2*pixels)
                def clamped(i):
                    return min(grid-1, max(0, i))
                for start in range(0, pixels, 8):
                    origin = first(start)
                    tile = [clamped(origin+i) for i in range(4)]
                    for lane in range(8):
                        tap = first(min(start+lane, pixels-1))
                        i = tap-origin
                        self.assertEqual(tile[i:i+2], [clamped(tap), clamped(tap+1)])
        motion = kit.MOTION.read_text(encoding="utf8")
        self.assertIn("if (options.w != 0) return;", motion)
        self.assertNotIn("mask[", motion)

    def test_specialized_network_order(self):
        # Verify both weight matrices, biases, feature order and f32 round-trip.
        raw = struct.pack("<211f", *[(i - 101) / 317 for i in range(211)])
        text = kit.mixture_glsl(raw)
        values = []
        for i in range(8):
            lines = re.findall(rf"^\s*h{i} \+= \(([^)]+)\) \* (.+);$", text, re.M)
            self.assertEqual(len(lines), 22)
            self.assertEqual([f for _, f in lines[:12]],
                             [f"_{n}.{c}" for n in range(67, 71) for c in "xyz"])
            self.assertEqual([f for _, f in lines[12:18]],
                             [f"(_{n}.{c} / 32.0)" for n in (71, 72) for c in "xy"] +
                             ["_73", "_74"])
            self.assertEqual([re.search(r"abs\(([^)]+)\)", f)[1] for _, f in lines[18:]],
                             ["_67 - _68", "_69 - _70", "_69 - _67", "_70 - _68"])
            values.extend(float(v) for v, _ in lines)
        values.extend(float(v) for v in re.findall(r"float h\d = ([^;]+);", text))
        for c in "xyz":
            lines = re.findall(rf"_742\.{c} \+= \(([^)]+)\) \* h(\d);", text)
            self.assertEqual([int(i) for _, i in lines], list(range(8)))
            values.extend(float(v) for v, _ in lines)
        values.extend(float(v) for v in re.findall(r"_742\.[xyz] \+= ([-0-9.e+]+);", text))
        self.assertEqual(struct.pack("<211f", *values), raw)

    def test_predictor_retries(self):
        source = (ROOT/"sdk/src/core/runahead.cpp").read_text(encoding="utf8")
        self.assertIn("ab_off || (disabled & bit)", source)
        self.assertIn("if (began < sample.next)", source)
        self.assertIn("sample.next = began + delay * second", source)
        self.assertIn("sample.peeks = stats.peeks", source)
        self.assertIn("sample.hits = stats.found", source)
        self.assertIn("stats.peeks - sample.peeks", source)
        self.assertIn("++received;", source)


if __name__ == "__main__":
    unittest.main()
