"""Make a local console test folder from an isolated FNV-NX TU5 build."""

import argparse
import hashlib
import os
import re
import shutil
import struct
from pathlib import Path
from zipfile import ZIP_DEFLATED, ZipFile

from deko3d_variant_cache import TAG, read_cache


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


def cache_index(variants):
    # Match CacheIndexHead and CacheIndexRecord in banjo_renut_deko3d.cpp.
    # read_cache retains the order of the records in the binary.
    records = []
    end = 24
    for key, code in variants.items():
        offset = end + 12
        size = len(code)
        if offset >= (1 << 40) or size >= (1 << 24):
            raise ValueError("A DKSH record does not fit the cache index.")
        records.append((key, offset, size))
        end = offset + size
    first_key, first_offset, first_size = records[0]
    last_key, last_offset, last_size = records[-1]
    header = struct.pack(
        "<4sI16s6Q2I", b"BDKI", 1, TAG, end, len(records),
        first_key, last_key, first_offset, last_offset, first_size, last_size,
    )
    return header + b"".join(struct.pack("<QQ", key, offset | (size << 40)) for key, offset, size in records)


def write_profiles(game):
    settings = (
        'banjo_renderer = "renut"\n'
        'renut_gpu_backend = "deko3d"\n'
        'input_xbox_layout = false\n'
        '# Game menu shortcut. Thanks to Blur (blur-nx).\n'
        'input_menu_combo = "A+B+X+Y+L+R"\n'
        'fnv_right_stick_sensitivity = 100  # 50-150%. Try 75 for finer aim.\n'
        'fnv_rumble_strength = 100  # 0-100%. Requires vibration enabled.\n'
        '# FPS limit: "30", "60", or "Off". Restart after editing this file.\n'
        'frame_cap = "Off"\n'
        'fnv_gamma = 1.0  # Lower is brighter, higher is darker (0.5 to 2.0).\n'
        'fnv_heap_code_noop = true\n'
        'fnv_deko3d_expand_bgra_vertices = true\n'
        'fnv_renut_upscale_filter = 0  # 3 nearest, 0 bilinear, 2 FSR Full, 5 FSR Lite, 6 MAKO\n'
        'fnv_renut_mako_sharpness = 0.8\n'
        'fnv_render_distance_percent = 100\n'
        'fnv_memory_runahead = false\n'
        'fnv_lsfg = false  # Thanks to PalindromicBreadLoaf, Dolphin NX, and NetherSX2 NX.\n'
        'banjo_renut_game_gamma = true\n'
        'banjo_gpu_depth_words_view = false\n'
        'fnv_deko3d_split_draws = 128\n'
        'banjo_deko3d_depth_compression = false\n'
        'audio_switch_frames_in_queue = 24\n'
        'audio_switch_pump_frames = 2\n'
        'audio_xma_kick_wake_idle_only = true\n'
        'fnv_system_core_xma = false\n'
        'fnv_io_stream_reuse = false\n'
        'banjo_renut_alpha_to_mask_test = false\n'
        'banjo_renut_draw_counts = false\n'
        '# Filtrado de texturas: 0 = valor del juego; 1, 2, 4, 8 o 16 = limite. Reinicia tras cambiarlo.\n'
        'banjo_renut_anisotropy_cap = 0\n'
        'four_core_mode = true\n'
        'banjo_forwarder_program_id = "05FCBEFDFED8D000"\n'
        'log_level = "info"\n'
        'banjo_cpu_profiler = false\n'
        'banjo_show_fps = false\n'
        'switch_perf_count_calls = false\n'
        'fnv_io_bink_read_ahead = true\n'
        'masseffect_io_ranges_mb = 0\n'
        'nfsmw_captura_cada_s = 0\n'
    )
    play = (
        settings
        + 'banjo_renut_smaa = true\n'
        + 'banjo_renut_smaa_after_ps = "6CCC50CFFD132933"\n'
        + 'banjo_renut_smaa_quality = 1\n'
        + 'banjo_renut_dynamic_resolution_handheld = false\n'
        + 'banjo_renut_dynamic_resolution_docked = false\n'
        + 'banjo_renut_render_height_handheld = 720\n'
        + 'banjo_renut_render_height_docked = 720\n'
        + 'banjo_renut_display_height_docked = 720\n'
    )
    shutil.copyfile(Path(__file__).resolve().parent / "profiles" / "fnv.toml", game / "fnv.toml")
    (game / "fnv_smaa.toml").write_text(play, encoding="utf-8")
    (game / "fnv_calidad.toml").write_text(
        play.replace("render_height_handheld = 720", "render_height_handheld = 900")
        .replace("render_height_docked = 720", "render_height_docked = 1080")
        .replace("display_height_docked = 720", "display_height_docked = 1080"),
        encoding="utf-8",
    )
    (game / "fnv_io_trace.toml").write_text(
        settings
        + 'masseffect_io_trace_record = true\n'
        + 'masseffect_io_trace_record_s = 300\n'
        + 'masseffect_io_trace_markers = "falloutnv.esm,textures.bsa,meshes.bsa,sound.bsa"\n',
        encoding="utf-8",
    )
    (game / "fnv_io_preload.toml").write_text(
        settings
        + 'masseffect_io_preload = true\n'
        + 'masseffect_io_preload_mb = 16\n'
        + 'masseffect_io_preload_coalesce_kb = 256\n'
        + 'masseffect_io_preload_opens = 0\n',
        encoding="utf-8",
    )
    (game / "renut_play.toml").write_text(
        play,
        encoding="utf-8",
    )
    (game / "renut_ab.toml").write_text(
        play + "banjo_renut_ab_target = 10\nbanjo_renut_ab_s = 30\n",
        encoding="utf-8",
    )
    (game / "renut_gpu_test.toml").write_text(
        settings + "banjo_deko3d_kick_submit = true\nbanjo_deko3d_eager_kicks = true\n",
        encoding="utf-8",
    )
    for name in ("fnv_smaa.toml", "fnv_calidad.toml", "fnv_io_trace.toml",
                 "fnv_io_preload.toml", "renut_play.toml", "renut_ab.toml", "renut_gpu_test.toml"):
        path = game / name
        path.write_text(normalize_fnv_profile(path.read_text(encoding="utf-8")), encoding="utf-8")


def normalize_fnv_profile(profile):
    """Use Fallout setting names in the stock profiles loaded as fnv.toml."""
    credits = {
        "banjo": "Banjo-Kazooie: Nuts & Bolts (banjo-nx, ChanseyIsTheBest)",
        "nfsmw": "Need for Speed: Most Wanted (nfsmw-nx, StevensND)",
        "masseffect": "Mass Effect (masseffect-nx, NebadasSwifty)",
    }

    def rename(match):
        indent, upstream, suffix, value = match.groups()
        return f"{indent}fnv_{suffix}{value}  # Thanks to {credits[upstream]} ({upstream}_{suffix})"

    return re.sub(r"(?m)^([ \t]*)(banjo|nfsmw|masseffect)_(\w+)([ \t]*=[^\r\n]*)", rename, profile)


def write_readme(output, validation, nro_name):
    (output / "LEEME.md").write_text(
        "# FNV-NX TU5 0.0.5.3 — prueba local de Switch\n\n"
        "Copia el contenido de `SD` a la raíz de la tarjeta. En Atmosphère, mantén R al abrir un juego "
        f"para iniciar el menú homebrew en modo aplicación. Abre `switch/fnv-nx/{nro_name}`. "
        "Conserva una copia de tu instalación anterior si ya tienes una.\n\n"
        "Reserva al menos 11 GB libres en la SD para la copia y para que el port instale los seis DLC al iniciar. "
        "Esta carpeta contiene los datos locales del juego y el TU5.\n\n"
        "Si el paquete incluye `deko3d_shaders.bin`, copia también su archivo `.idx` para que deko3d "
        "cargue el índice de shaders al iniciar. Si están presentes, conserva `pipeline_list.bin` "
        "y `cache/vfs_index_game_root.bin` para reutilizar los pipelines y el índice de archivos.\n\n"
        f"Estado de la prueba en Ryujinx: {validation} La prueba en consola física queda pendiente.\n\n"
        "Comprueba en consola la detección de DLC y prueba Nueva partida. Anota cuánto tarda la transición "
        "al tutorial tras omitir la cinemática y guarda los logs y capturas de `switch/fnv-nx`.\n\n"
        "Fallos conocidos: falta la cara de Víctor en su monitor y las miniaturas de guardado "
        "pueden verse negras o corruptas.\n\n"
        "El NRO lee `fnv.toml`. Para cambiar de perfil, guarda tu `fnv.toml` y copia el perfil elegido "
        "con ese nombre. Los perfiles desactivan las capturas automáticas. "
        "`renut_play.toml` desactiva además los contadores detallados del renderizado. "
        "`renut_ab.toml` ejecuta el control "
        "A/B 10 de 30 segundos por mitad.\n\n"
        "`fnv.toml` usa el perfil B con LSFG x2. Aporta tu propio lsfg/Lossless.dll o usa fnv_lsfg = false. `fnv_calidad.toml` prueba 900p internos "
        "en portátil y 1080p en dock. Para comparar I/O, prueba primero "
        "`fnv_io_trace.toml` desde el arranque hasta Goodsprings para generar `cache/startup_reads.bin`. "
        "Repite el recorrido con `fnv_io_preload.toml` y compara tiempos de carga, lecturas lentas y "
        "contadores de precarga.\n\n"
        "Para evaluar el bloqueo después de la cinemática, prueba `renut_gpu_test.toml` como `fnv.toml`. "
        "Usa el mismo NRO y el mismo acceso a disco que el perfil normal, con envíos de GPU más pequeños. "
        "Guarda `deko3d.log` y `logs/` de cada prueba.\n\n"
        "Para capturar un perfil de CPU, usa `fnv_cpu_profiler = true` en `fnv.toml`. El ELF, el mapa "
        "y las fuentes de esta build están en `symbols/`, fuera de la SD.\n\n"
        "FNV-NX es un port de Cyphernoodle. Gracias a ChanseyIsTheBest por publicar "
        "[Renut Ultimate y su guía de porting](https://github.com/ChanseyIsTheBest/renut_nx_ultimate_base/blob/main/docs/porting-a-360-game-prompt.md). "
        "Consulta `THIRD_PARTY_NOTICES.md` para los demás créditos.\n",
        encoding="utf-8",
    )


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--tree", type=Path, required=True, help="The isolated TU5 build source tree.")
    parser.add_argument("--build-dir", type=Path, default=Path("app/out/switch_tu5"),
                        help="Switch build directory, relative to --tree or absolute.")
    parser.add_argument("--sd-game", type=Path, required=True, help="Local test data folder with game_root, update and dlc.")
    parser.add_argument("--game-root", type=Path, help="Use a separately verified game data layout.")
    parser.add_argument("--output", type=Path, required=True, help="A new folder for the console test package.")
    parser.add_argument("--validation", required=True, help="Observed Ryujinx result for the package notes.")
    parser.add_argument("--include-cache", action="store_true", help="Include the tested DKSH cache and its startup index.")
    args = parser.parse_args()
    tree = args.tree.resolve(strict=True)
    data = args.sd_game.resolve(strict=True)
    game_root = args.game_root.resolve(strict=True) if args.game_root else data / "game_root"
    output = args.output.resolve()
    build = tree / args.build_dir
    cmake_cache = build / "CMakeCache.txt"
    if not cmake_cache.is_file():
        parser.error(f"Switch build cache missing: {cmake_cache}")
    cache_lines = cmake_cache.read_text(encoding="utf-8").splitlines()
    basename = "fnv_pgo" if "BANJO_PGO:STRING=generate" in cache_lines else "fnv"
    nro = build / f"{basename}.nro"
    shader_library = data / "deko3d_glsl.bin"
    external_shaders = "BANJO_RENUT_RELEASE_SHADERS:BOOL=ON" in cache_lines
    if external_shaders and not shader_library.is_file():
        parser.error(f"Required shader library missing: {shader_library}")
    for required in (
        nro, build / "renut", build / "renut.map", data / nro.name,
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
    build_files_size = nro.stat().st_size + (build / "renut").stat().st_size + (build / "renut.map").stat().st_size
    package_size = game_files_size + build_files_size + sum(path.stat().st_size for path in packages)
    if shutil.disk_usage(output.parent).free < package_size + 1024**3:
        parser.error("Insufficient space for the game files, build and source snapshot.")
    if digest(nro) != digest(data / nro.name):
        parser.error("The locally tested NRO differs from the build.")
    if args.include_cache:
        cache = data / "deko3d_shaders.bin"
        if not cache.is_file():
            parser.error("The DKSH cache is missing.")
        cache_hash = digest(cache)
        variants = read_cache(cache)
        if not variants or cache.stat().st_size != 24 + sum(12 + len(code) for code in variants.values()):
            parser.error("The DKSH cache is incompatible or incomplete.")
        index_data = cache_index(variants)

    game = output / "SD/switch/fnv-nx"
    symbols = output / "symbols"
    (game / "dlc").mkdir(parents=True)
    symbols.mkdir()
    shutil.copy2(nro, game / nro.name)
    shutil.copytree(game_root, game / "game_root")
    shutil.copytree(data / "update", game / "update")
    for package in packages:
        shutil.copy2(package, game / "dlc")

    write_profiles(game)
    shutil.copy2(build / "renut", symbols / f"{basename}.elf")
    shutil.copy2(build / "renut.map", symbols / f"{basename}.map")
    archive_sources(tree, symbols / "source.zip")
    verified_files = [game / nro.name, symbols / f"{basename}.elf", symbols / f"{basename}.map", symbols / "source.zip"]
    if external_shaders:
        shutil.copy2(shader_library, game)
        verified_files.append(game / shader_library.name)
    if args.include_cache:
        verified_files.append(game / cache.name)
        shutil.copy2(cache, game)
        if digest(game / cache.name) != cache_hash:
            raise ValueError("The DKSH cache changed during packaging.")
        index = game / (cache.name + ".idx")
        index.write_bytes(index_data)
        verified_files.append(index)
        for relative in ("pipeline_list.bin", "cache/vfs_index_game_root.bin"):
            source = data / relative
            if source.is_file():
                target = game / relative
                target.parent.mkdir(exist_ok=True)
                shutil.copy2(source, target)
                if digest(target) != digest(source):
                    raise ValueError(f"Cache changed during packaging: {relative}")
                verified_files.append(target)
    for file, original in (
        (nro.name, nro),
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
    write_readme(output, args.validation, nro.name)
    print(output)


if __name__ == "__main__":
    main()
