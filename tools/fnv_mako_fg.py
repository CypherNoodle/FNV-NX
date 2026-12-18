"""Prepare personal MAKO FG V1.33 assets for Deko3D, outside the source tree.

Input is the public model directory, not the Linux runtime. --check-only
validates the weights and ABI without compiling any shaders.
"""
import argparse
import hashlib
from pathlib import Path
import struct
import subprocess
import tempfile
import math

ROOT = Path(__file__).resolve().parents[1]
BIN = ROOT / "out/deko3d_tools"
MOTION = ROOT / "app/src/renut_engine/gpu/shaders/host/fnv_mako_motion.comp"
REV = "5756c98390729436fd9a0b2fbb0930b9f1accdeb"
SOURCE = "https://huggingface.co/eugeniosegala/MAKO-FG/tree/" + REV
HASHES = {
    "transport.spv": "e3538ff85fec5c4d2adb45964419e7960cb90456b2315fff26456d0506c94f9c",
    "weights.bin": "0169b959f5d09789fb920bd5c0fbade8df560afdf1f9b580d01770bdb0b4f85f",
}


def unpack_weights(raw):
    if len(raw) != 914 or struct.unpack_from("<8sI", raw) != (b"MFGTVQ\0\0", 2):
        raise ValueError("Unknown MAKO weights header")
    pos = 12
    weights = bytearray()
    for name, inputs, outputs in [(b"mixture.0", 22, 8), (b"mixture.2", 8, 3)]:
        if struct.unpack_from("<I9s4I", raw, pos) != (9, name, inputs, outputs, 1, int(outputs == 8)):
            raise ValueError("Unexpected mixture layer")
        pos += 29
        end = pos + 4 * (inputs + 1) * outputs
        weights.extend(raw[pos:end])
        pos = end
    if pos != len(raw) or not all(math.isfinite(v) for v in struct.unpack("<211f", weights)):
        raise ValueError("Invalid mixture parameters")
    return weights


def inputs(root):
    model = root / "model" if (root / "model").is_dir() else root
    for name, digest in HASHES.items():
        if hashlib.sha256((model / name).read_bytes()).hexdigest() != digest:
            raise ValueError(f"Expected MAKO FG V1.33 {name} from {SOURCE}")
    return model / "transport.spv", unpack_weights((model / "weights.bin").read_bytes())


def check_program(data):
    magic, _, control, code, offset, count = struct.unpack_from("<4s5I", data)
    if (magic != b"DKSH" or count != 1 or not code or control + code != len(data)
            or offset + 36 > control or struct.unpack_from("<I", data, offset)[0] != 5
            or struct.unpack_from("<3I", data, offset + 24) != (8, 8, 1)
            or struct.unpack_from("<I", data, offset + 20)[0] > 65536):
        raise ValueError("Invalid compute shader or excessive scratch requirement")


def adapt_transport(text):
    """Adapt only the pinned 1.33 shader. Reject other SPIRV-Cross symbol layouts."""
    ubo = "layout(std140) uniform "
    edge = "vec3 _3765 = _195(_3747, _3749, _3751, _3753, _3755, _3757, _3759, _3761, _3763);"
    output = "vec3 _3746 = _3765;"
    for marker in (ubo, edge, output, "vec2 _3726 = _3735;", "vec2 _3727 = _3736;",
                   "float _3728 = _3737;", "vec3 _3721 = _3738;", "vec3 _109(sampler2D",
                   "layout(binding = 6, std430) readonly buffer _981_983"):
        if text.count(marker) != 1:
            raise ValueError(f"Unsupported MAKO FG 1.33 translation near {marker}")
    text = text.replace(ubo, "layout(std140, binding=0) uniform ")
    # The original 8x8 edge pass contains a shared-memory barrier. Every lane
    # must enter it together, including padded pixels in the last workgroup.
    text = text.replace(edge, """vec3 _3765 = _3721;
    if (_983._m0[28] != 0u) {
        """ + edge.replace("vec3 _3765", "_3765") + """
    }""")
    # Native Motion Boost: two taps along the estimated trajectory. Operate
    # on generated output only and skip identical pixels (including the HUD).
    return text.replace(output, output + """
    uint boost = _983._m0[27];
    if (boost != 0u && _3728 < 1.0) {
        vec2 delta = _3727 - _3726;
        float speed = length(delta);
        float extent = float(_367._m1) / 720.0;
        float gain = smoothstep(1.5 * extent, 10.0 * extent, speed);
        if (gain > 0.0) {
            float level = float(boost);
            vec2 shift = delta * min(0.045 * level, extent * level / speed);
            vec2 p = vec2(_3438);
            vec3 a = _109(_1583, p + _3726 - shift);
            vec3 b = _109(_1589, p + _3727 + shift);
            vec3 soft = mix(a,b,_367._m8);
            // Limit cross-silhouette colour bleed on fast pans.
            vec3 residual = clamp(soft - _3746, vec3(-0.18), vec3(0.18));
            _3746 = clamp(_3746 + residual * (gain * 0.23 * level * (1.0-_3728)), 0.0, 1.0);
        }
    }""")


def mixture_glsl(weights):
    """Specialize the verified 22->8->3 network, preserving accumulation order.

    UAM does not reliably unroll the array loops from SPIRV-Cross. Generate
    scalar expressions instead of loading 211 floats per moving pixel.
    """
    def literal(value):
        s = format(value, ".9g")
        return s if "." in s or "e" in s else s + ".0"

    w = [literal(v) for v in struct.unpack("<211f", weights)]
    inputs = [f"_{v}.{c}" for v in range(67, 71) for c in "xyz"]
    inputs += [f"(_{v}.{c} / 32.0)" for v in (71, 72) for c in "xy"]
    inputs += ["_73", "_74"]
    inputs += [f"dot(abs(_{a} - _{b}), vec3(0.333333343))"
               for a, b in ((67, 68), (69, 70), (69, 67), (70, 68))]
    lines = ["vec3 _742 = vec3(log(max((1.0-_74)*_73, 1e-6)), "
             "log(max(_74*(1.0-_73), 1e-6)), -6.0);"]
    for i in range(8):
        lines.append(f"float h{i} = {w[176+i]};")
        for j, feature in enumerate(inputs):
            lines.append(f"h{i} += ({w[22*i+j]}) * {feature};")
        lines.append(f"h{i} = max(h{i}, 0.1*h{i});")
    for i, c in enumerate("xyz"):
        lines.append(f"_742.{c} += {w[208+i]};")
        for j in range(8):
            lines.append(f"_742.{c} += ({w[184+8*i+j]}) * h{j};")
    return "\n    ".join(lines) + "\n    "


def specialize_transport(text, weights):
    """Use only the transport ABI issued by MakoFG::Record on Switch."""
    def span(src, start, end, replacement):
        if src.count(start) != 1 or src.count(end) != 1:
            raise ValueError(f"Unknown MAKO transport block at {start}")
        a = src.index(start)
        return src[:a] + replacement + src[src.index(end, a):]

    # The edge sampler already has linear min/mag filters and clamp-to-edge.
    # This is the model's hardware bilinear specialization.
    text = text.replace("#define SPIRV_CROSS_CONSTANT_ID_1 false",
                        "#define SPIRV_CROSS_CONSTANT_ID_1 true")
    # No desktop homography, rolling-shutter coefficients or occlusion
    # bitplanes are supplied by the Switch motion estimator.
    text = text.replace("_983._m0[10]", "0u").replace("_983._m0[26]", "0u")
    text = span(text, "float _612[22];", "vec3 _805 = exp(", mixture_glsl(weights))
    # Only transport mode 2 runs. Keep padded invocations alive through
    # Spectral Edge's shared-memory barrier, including 540-line frames.
    text = span(text, "ivec2 _3449;", "bool _3711 =",
                "ivec2 _3445 = ivec2(_367._m0, _367._m1);\n    ")
    # Each 8x8 workgroup shares four bilinear taps per moving pixel. For
    # supported sizes 7 * grid / size <= 2, so a 4x4 tile covers every tap.
    # Keep the scalar path for an unusually small target or a future grid.
    # All lanes load the tile before the static-pixel early return in _183.
    anchor = "vec3 _109(sampler2D"
    if text.count(anchor) != 1:
        raise ValueError("Unknown MAKO flow sampler layout")
    text = text.replace(anchor, """
shared vec4 fnvTile[16];
ivec2 fnvOrigin;
bool fnvUseTile;
vec2 fnvGridPoint(ivec2 p) {
    return (vec2(p) + 0.5) * vec2(_367._m4, _367._m5)
         / vec2(_367._m6, _367._m7) - 0.5;
}
void fnvLoadTile() {
    ivec2 grid = ivec2(_367._m4, _367._m5);
    fnvUseTile = all(lessThanEqual(7 * grid, 2 * ivec2(_367._m6, _367._m7)));
    fnvOrigin = ivec2(floor(fnvGridPoint(ivec2(gl_WorkGroupID.xy) * 8)));
    int i = int(gl_LocalInvocationIndex);
    if (fnvUseTile && i < 16) {
        ivec2 cell = clamp(fnvOrigin + ivec2(i & 3, i >> 2), ivec2(0), grid - 1);
        int b = 4 * _367._m2 + cell.y * grid.x + cell.x;
        vec4 v = vec4(_1188._m0[b], _1188._m0[b + _367._m2], 0.0, 0.0);
        if (_367._m8 != 0.5)
            v.zw = vec2(_1188._m0[b+2*_367._m2], _1188._m0[b+3*_367._m2]);
        fnvTile[i] = v;
    }
    barrier();
}
vec4 fnvGetFlow(ivec2 p) {
    vec2 xy = fnvGridPoint(p);
    ivec2 offset = ivec2(floor(xy)) - fnvOrigin;
    if (!fnvUseTile || any(lessThan(offset, ivec2(0))) || any(greaterThan(offset, ivec2(2))))
        return vec4(_101(4,p), _101(5,p), _101(6,p), _101(7,p));
    int i = 4*offset.y + offset.x;
    vec2 f = fract(xy);
    vec4 v = mix(mix(fnvTile[i],fnvTile[i+1],f.x),
                 mix(fnvTile[i+4],fnvTile[i+5],f.x),f.y);
    return v * (vec2(_367._m6,_367._m7) / vec2(_367._m4,_367._m5)).xyxy;
}
""" + anchor)
    text = text.replace("ivec2 _3729 = _3438;", "fnvLoadTile();\n    ivec2 _3729 = _3438;")
    if text.count("fnvLoadTile();") != 1:
        raise ValueError("Missing shared motion load")
    # The packed mask is exactly the RGB equality test below. Static pixels
    # use zero flow, so skip the motion reads, warps and network for them.
    # For midpoint interpolation the second vector is the first negated.
    text = span(text, "ivec2 _2305 = ivec2(_367._m0, _367._m1);", "vec3 _2738 = _2477;", """
    _176 = texelFetch(_1583, _175, 0).rgb;
    _177 = texelFetch(_1589, _175, 0).rgb;
    if (all(equal(_176, _177))) {
        _178 = _176; _179 = _177;
        _180 = vec2(0.0); _181 = vec2(0.0);
        _182 = 1.0;
        return _176;
    }
    _456 = vec2(_175);
    _408 = vec2(_367._m0, _367._m1);
    _455 = false; _462 = false; _468 = false;
    vec4 offsets = fnvGetFlow(_175);
    _180 = offsets.xy;
    _181 = _367._m8 == 0.5 ? -_180 : offsets.zw;
    _178 = _109(_1583, _456 + _180);
    _179 = _109(_1589, _456 + _181);
    float _2497 = 0.0;
    vec3 _2477 = _75(_176, _177, _178, _179, _180, _181, 0.5, _367._m8);
    """)
    return text


def prepare(args):
    spv, weights = inputs(args.source)
    if args.check_only:
        print("MAKO FG V1.33 inputs verified, 211 finite mixture parameters")
        return
    if not args.out:
        raise ValueError("Specify --out <folder beside fnv.nro>/mako-fg")
    args.out.parent.mkdir(parents=True, exist_ok=True)
    with tempfile.TemporaryDirectory(dir=args.out.parent) as tmp:
        folder = Path(tmp)
        text = subprocess.check_output([args.cross, spv, "--version", "450", "--no-es",
                                        "--glsl-emit-push-constant-as-ubo"], text=True)
        text = specialize_transport(adapt_transport(text), weights)
        transport = folder / "transport.comp"
        transport.write_text(text, encoding="ascii")
        for name, shader in [("motion", MOTION), ("transport-v2", transport)]:
            output = folder / (name + ".dksh")
            result = subprocess.run([args.uam, "-s", "comp", "-o", output, shader],
                                    stdout=subprocess.PIPE, stderr=subprocess.STDOUT, text=True)
            print(result.stdout, end="")
            if result.returncode or "error:" in result.stdout.lower():
                raise RuntimeError(f"UAM failed for {name}")
            check_program(output.read_bytes())
        (folder / "mixture.f32").write_bytes(weights)
        args.out.mkdir(exist_ok=True)
        for name in ("motion.dksh", "transport-v2.dksh", "mixture.f32"):
            (folder / name).replace(args.out / name)


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("source", type=Path)
    parser.add_argument("--out", type=Path)
    parser.add_argument("--check-only", action="store_true")
    parser.add_argument("--cross", type=Path, default=BIN / "spirv-cross-build/spirv-cross.exe")
    parser.add_argument("--uam", type=Path, default=BIN / "uam-build/uam.exe")
    prepare(parser.parse_args())
