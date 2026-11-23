"""Make a local console test folder from an isolated FNV-NX TU5 build."""

import argparse
import hashlib
import os
import shutil
from pathlib import Path
from zipfile import ZIP_DEFLATED, ZipFile

from deko3d_variant_cache import read_cache


def archive_sources(tree, destination):
    omitted = {".git", "out", "__pycache__", ".vs", "node_modules"}
    with ZipFile(destination, "x", compression=ZIP_DEFLATED, compresslevel=3) as archive:
        for label in ("app", "sdk", "tools"):
            source = (tree / label).resolve(strict=True)
            for folder, dirs, files in os.walk(source):
                folder = Path(folder)
                relative = folder.relative_to(source)
                dirs[:] = sorted(
                    name for name in dirs
                    if name not in omitted
                    and not (label == "app" and not relative.parts and name in {"assets", "cache"})
                    and not (folder / name).is_symlink()
                    and not (folder / name).is_junction()
                )
                for name in sorted(files):
                    path = folder / name
                    if not path.is_symlink():
                        archive.write(path, Path(label) / relative / name)


def digest(path):
    with path.open("rb") as stream:
        return hashlib.file_digest(stream, "sha256").hexdigest()


def write_readme(output, validation):
    (output / "LEEME.md").write_text(
        "# FNV-NX TU5 0.0.5.3 — prueba local de Switch\n\n"
        "Copia el contenido de `SD` a la raíz de la tarjeta. En Atmosphère, mantén R al abrir un juego "
        "para iniciar el menú homebrew en modo aplicación. Abre `switch/fnv-nx/renut.nro`. "
        "Conserva una copia de tu instalación anterior si ya tienes una.\n\n"
        "Reserva al menos 11 GB libres en la SD para la copia y para que el port instale los seis DLC al iniciar. "
        "Esta carpeta contiene los datos locales del juego y el TU5.\n\n"
        f"Estado de la prueba en Ryujinx: {validation} La prueba en consola física queda pendiente.\n\n"
        "Comprueba en consola la detección de DLC y prueba Nueva partida. Anota cuánto tarda la transición "
        "al tutorial tras omitir la cinemática y guarda los logs y capturas de `switch/fnv-nx`.\n\n"
        "El NRO lee `renut.toml`. Para cambiar de perfil, guarda tu `renut.toml` y copia el perfil elegido "
        "con ese nombre. `renut_play.toml` desactiva las capturas. `renut_ab.toml` ejecuta el control "
        "A/B 10 de 30 segundos por mitad.\n\n"
        "Para capturar un perfil de CPU, usa `banjo_cpu_profiler = true` en `renut.toml`. El ELF, el mapa "
        "y las fuentes de esta build están en `symbols/`, fuera de la SD.\n",
        encoding="utf-8",
    )


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--tree", type=Path, required=True, help="The isolated TU5 build source tree.")
    parser.add_argument("--sd-game", type=Path, required=True, help="Local test data folder with game_root, update and dlc.")
    parser.add_argument("--game-root", type=Path, help="Use a separately verified game data layout.")
    parser.add_argument("--output", type=Path, required=True, help="A new folder for the console test package.")
    parser.add_argument("--validation", required=True, help="Observed Ryujinx result for the package notes.")
    parser.add_argument("--include-cache", action="store_true", help="Include the DKSH cache tested with the staged NRO.")
    args = parser.parse_args()
    tree = args.tree.resolve(strict=True)
    data = args.sd_game.resolve(strict=True)
    game_root = args.game_root.resolve(strict=True) if args.game_root else data / "game_root"
    output = args.output.resolve()
    build = tree / "app/out/switch_tu5"
    for required in (
        build / "renut.nro", build / "renut", build / "renut.map",
        game_root / "default.xex", game_root / "default.xexp",
        data / "update/Update.esm", data / "update/Update.bsa",
    ):
        if not required.is_file():
            parser.error(f"Required file missing: {required}")
    if output.exists() or output.is_relative_to(data) or output.is_relative_to(game_root):
        parser.error("Choose a new output folder outside the emulator's game data.")
    packages = sorted(
        p for p in (data / "dlc").iterdir()
        if p.is_file() and len(p.name) == 42 and all(c in "0123456789abcdefABCDEF" for c in p.name)
    )
    if len(packages) != 6:
        parser.error("The local data must contain all six official DLC packages.")
    output.parent.mkdir(parents=True, exist_ok=True)
    game_files_size = sum(path.stat().st_size for folder in (game_root, data / "update")
                          for path in folder.rglob("*") if path.is_file())
    build_files_size = sum((build / name).stat().st_size for name in ("renut.nro", "renut", "renut.map"))
    package_size = game_files_size + build_files_size + sum(path.stat().st_size for path in packages)
    if shutil.disk_usage(output.parent).free < package_size + 1024**3:
        parser.error("Insufficient space for the game files, build and source snapshot.")
    if digest(build / "renut.nro") != digest(data / "renut.nro"):
        parser.error("The locally tested NRO differs from the build.")
    if args.include_cache:
        cache = data / "deko3d_shaders.bin"
        variants = read_cache(cache)
        if not variants or cache.stat().st_size != 24 + sum(12 + len(code) for code in variants.values()):
            parser.error("The DKSH cache is missing, incompatible or incomplete.")

    game = output / "SD/switch/fnv-nx"
    symbols = output / "symbols"
    (game / "dlc").mkdir(parents=True)
    symbols.mkdir()
    shutil.copy2(build / "renut.nro", game)
    shutil.copytree(game_root, game / "game_root")
    shutil.copytree(data / "update", game / "update")
    for package in packages:
        shutil.copy2(package, game / "dlc")

    settings = (
        'banjo_renderer = "renut"\n'
        'renut_gpu_backend = "deko3d"\n'
        'fnv_heap_code_noop = true\n'
        'log_level = "info"\n'
        'banjo_cpu_profiler = false\n'
        'banjo_show_fps = false\n'
    )
    (game / "renut.toml").write_text(settings + "nfsmw_captura_cada_s = 15\nnfsmw_captura_max = 40\n", encoding="utf-8")
    (game / "renut_play.toml").write_text(settings + "nfsmw_captura_cada_s = 0\n", encoding="utf-8")
    (game / "renut_ab.toml").write_text(
        settings + "nfsmw_captura_cada_s = 0\nbanjo_renut_ab_target = 10\nbanjo_renut_ab_s = 30\n",
        encoding="utf-8",
    )
    shutil.copy2(build / "renut", symbols / "renut.elf")
    shutil.copy2(build / "renut.map", symbols)
    archive_sources(tree, symbols / "source.zip")
    verified_files = [game / "renut.nro", symbols / "renut.elf", symbols / "renut.map", symbols / "source.zip"]
    if args.include_cache:
        verified_files.append(game / cache.name)
        shutil.copy2(cache, game)
        if digest(cache) != digest(game / cache.name):
            raise ValueError("The DKSH cache changed during packaging.")
    for file, original in (
        ("renut.nro", build / "renut.nro"),
        ("game_root/default.xex", game_root / "default.xex"),
        ("game_root/default.xexp", game_root / "default.xexp"),
        ("update/Update.esm", data / "update/Update.esm"),
        ("update/Update.bsa", data / "update/Update.bsa"),
    ):
        if digest(game / file) != digest(original):
            raise ValueError(f"File changed during packaging: {file}")
    (output / "SHA256SUMS.txt").write_text(
        "".join(f"{digest(path)}  {path.relative_to(output).as_posix()}\n" for path in verified_files),
        encoding="ascii",
    )
    repository = Path(__file__).resolve().parents[1]
    for name in ("LICENSE", "THIRD_PARTY_NOTICES.md"):
        shutil.copy2(repository / name, output)
    write_readme(output, args.validation)
    print(output)


if __name__ == "__main__":
    main()
