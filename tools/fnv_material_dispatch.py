"""Lower the dispatch loop of the Fallout TU5 light-loop material family for UAM.

Input and output are folders of generated GLSL. Only the matched material shaders
are emitted. The input fingerprints pin the control flow this pass handles.
"""
import argparse
import hashlib
import re
from pathlib import Path


MATERIALS = {
    "01D8481ED0513CC3": "c48ffbe55fb5ce836c0df4281a6ce7d33bf79f22c3a40b26af96858c85353b31",
    "202E70CCA70641C4": "09d4ae3f4b16e51f94c63c7c95ee5b6f0da1fa7ad3b5d53ace2aabbd54ce2858",
    "29044BE3CEC4B37D": "102ae2a7c2f01d281d3bb213d5f1f2d2c5f711320da7b5eda7f0e07e1aa9f553",
    "3FAA6ABE9E9D01F4": "02544ec6aca819de06619deab39dc915923d2cddff3f860a23c2c2f054bbb137",
    "4EBCBDCC82CCEECE": "fe2bb838199f3f09f295bad9018bb6b110e41310e7b867e7f22230ce9dcf84c2",
    "581D87F03C5E88D1": "0e4d12abe55d96fd3e0f24cbe913a3eddb398af1dcfd2e4bdeff2abac0a4bfbe",
    "6190E7D86B936E48": "17bc3e4573e62ce665b50476cdc91e47e83ed89f467789ac09997ec17b021e19",
    "72F4B750E5A0DA3A": "63c820fbd0daa061930e22b18564bf9b550c1f528f9ecd79f2aee3f5737e2154",
    "8E0DDE0B0EF1DFA5": "b35192f4df6ab8e528ab32e371c1bd23517b8a3df52b5bda09b8c8f31a14f39b",
    "A8AD3DABA8C05192": "4736f0d97719bd2c8e0024f1eec3e564a94eaf60ef1c6b664f201fa66bcc84b7",
    "C8C5613993DA72A3": "6e08b4d7555f81666c61e5bf3fc8acb21495630ae0596289d2703dcf8362083f",
    "D287DFBCAE152F86": "4bd6d711e78e6a8de414349eb9a1f89a3d315bc4de43e8b1d00604157d9da78d",
    "D7A2553AFE847246": "e07c9be08044204b8fabb6d8c7a584fa0f0c3a6cb0671362cd830467d5dfd272",
    "DC716ACC54910D80": "84d8f195c3572664d3fa436e0a672cd85441ebea0f79476856cb23800a8ae8c4",
    "DDCBB14BF17C1CDD": "4f52c53bfc62a720115aba7f24284096ef048e887c438c251f3f8771f716dd09",
    "EEC4CF104F8A3049": "c5f44c90060e945a7b242bff601ac998da28212f103c1cca84cbfdddf9f77a34",
    "EFC655BAFD2A6A1F": "42443a4b98c010d11b54a6d4021bc06a8a81674c4fc07e94c0a5dcf70342db83",
    "F22241CD65ECC011": "30aa6d68c0f88f6282011ad3f41b1f4dd9e93f508ab04172c3e65d3231c5d072",
}


def lower(source):
    prefix, loop = source.split("    for (;;)\n    {\n")
    match = re.search(r"        switch \((_[0-9]+)\)\n        \{\n", loop)
    state = match[1]
    setup = loop[:match.start()]
    cases, suffix = loop[match.end():].split("        }\n        break;\n    }\n")
    labels = list(re.finditer(r"^            (?:case (\d+)u|default):\n", cases, re.M))
    blocks = {int(label[1]): cases[label.end():following.start()]
              for label, following in zip(labels, labels[1:])}
    relay = re.search(rf"{state} = (_\d+);\s+continue;", cases)[1]
    active = {0}
    paths = {}
    while active:
        entry = active.pop()
        body = blocks[entry]
        end = entry
        while not body.rstrip().endswith("break;\n            }"):
            end += 1
            body += blocks[end]
        targets = set(map(int, re.findall(rf"{relay} = (\d+)u;", body)))
        if any(target < entry for target in targets):
            raise ValueError("unexpected backward edge between dispatch states")
        paths[entry] = body
        active.update(targets - paths.keys())

    result = [prefix]
    for entry, body in sorted(paths.items()):
        # A dispatch re-runs the translated phi assignments on each entry.
        # A continue to this entry repeats the loop. A forward edge falls
        # through to its matching guard. Normal completion skips all guards.
        normal_exit = body.rindex("break;")
        body = body[:normal_exit] + f"{state} = 0xffffffffu;" + body[normal_exit + 6:]
        result.extend([f"    if ({state} == {entry}u)\n    {{\n        do {{\n",
                       re.sub(rf"\b{state}\b", f"{entry}u", setup), body,
                       f"        }} while ({state} == {entry}u);\n    }}\n"])
    return "".join(result) + suffix


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("source", type=Path)
    parser.add_argument("destination", type=Path)
    args = parser.parse_args()
    args.destination.mkdir(parents=True, exist_ok=True)
    for shader, expected in MATERIALS.items():
        name = f"ps_{shader}.glsl"
        data = (args.source / name).read_bytes()
        if hashlib.sha256(data).hexdigest() != expected:
            raise ValueError(f"unrecognized translation of {name}")
        (args.destination / name).write_bytes(lower(data.decode()).encode())


if __name__ == "__main__":
    main()
