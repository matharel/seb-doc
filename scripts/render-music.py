from pathlib import Path
import argparse
import hashlib
import re
import shlex
import subprocess
import tempfile
import time
import sys

ROOT = Path.cwd()
SCRIPT_DIR = Path(__file__).resolve().parent
CONTENT = ROOT / "content"
OUTPUT = ROOT / "assets/music"
CACHE = ROOT / ".cache/lilypond"
REVISION = ROOT / "data/lilypond_revision.json"

FENCE = re.compile(r"^(`{3,}|~{3,})(.*)$")


def digest(data):
    return hashlib.sha256(data).hexdigest()


def blocks(path):
    fence = None
    for number, line in enumerate(path.read_text(encoding="utf-8").splitlines(), 1):
        if fence is None:
            match = FENCE.fullmatch(line)
            if match:
                fence, info = match.groups()
                if fence[0] == "`" and "`" in info:
                    fence = None
                    continue
                start = number
                lines = []
        elif re.fullmatch(rf"{fence[0]}{{{len(fence)},}}[ \t]*", line):
            info = info.strip()
            if info == "lily" or info.startswith(("lily ", "lily\t")):
                yield start, info[4:].strip(), "\n".join(lines).strip()
            fence = None
        else:
            lines.append(line)
    if fence is not None and (info.strip() == "lily" or info.strip().startswith(("lily ", "lily\t"))):
        raise ValueError(f"{path.relative_to(ROOT)}:{start}: bloc lily non fermé")


def attributes(raw):
    if not raw:
        return {}
    if not (raw.startswith("{") and raw.endswith("}")):
        raise ValueError("attributs attendus entre accolades")
    lexer = shlex.shlex(raw[1:-1], posix=True)
    lexer.whitespace += ","
    lexer.whitespace_split = True
    lexer.commenters = ""
    attrs = {}
    for item in lexer:
        key, sep, value = item.partition("=")
        if not sep or key not in {"caption", "source", "zoom", "mode", "audio", "loop", "metronome", "tempo"} or key in attrs:
            raise ValueError(f"attribut invalide : {item}")
        attrs[key] = value
    if attrs.get("mode", "snippet") not in {"snippet", "rhythm", "full"}:
        raise ValueError("mode attendu : snippet, rhythm ou full")
    for flag in ("source", "audio", "loop", "metronome"):
        if attrs.get(flag, "false") not in {"true", "false"}:
            raise ValueError(f"{flag} attendu : true ou false")
    if "tempo" in attrs:
        if not re.fullmatch(r"[1-9][0-9]*", attrs["tempo"]) or not 20 <= int(attrs["tempo"]) <= 400:
            raise ValueError("tempo attendu : entier de 20 à 400")
    if "zoom" in attrs:
        zoom = attrs["zoom"]
        if not re.fullmatch(r"[0-9]+(?:\.[0-9]+)?", zoom) or not 0 < float(zoom) <= 10:
            raise ValueError("zoom attendu : nombre positif <= 10")
    return attrs


def score_source(code, mode):
    music = code

    if mode == "snippet":
        music = '\\score {\n  \\new Staff \\relative c\' {\n' + code + '\n  }\n  \\layout {}\n}\n'

    elif mode == "rhythm":
        music = '\\score {\n  \\new RhythmicStaff {\n' + code + '\n  }\n  \\layout {}\n}\n'

    return music


def crop_svg(source, target):
    # Measure the actual drawing, but keep LilyPond's SVG and vertical layout.
    svg = source.read_text(encoding="utf-8")
    start = svg.index("<svg ")
    end = svg.index(">", start)
    header = svg[start:end]
    width = re.search(r'\bwidth="([0-9.]+)mm"', header)
    viewbox = re.search(r'\bviewBox="([^"]+)"', header)
    if width is None or viewbox is None:
        raise ValueError("dimensions SVG LilyPond inattendues")
    width_mm = float(width.group(1))
    x, y, w, h = viewbox.group(1).split()

    bounds = subprocess.check_output([
        "inkscape", str(source), "--query-x", "--query-width",
    ], text=True)
    left_px, width_px = map(float, bounds.split())
    if width_px > 0:
        # Inkscape reports CSS pixels (96 dpi); viewBox uses staff units.
        mm_per_px = 25.4 / 96
        units_per_mm = float(w) / width_mm
        padding_mm = 1
        left = float(x) + (left_px * mm_per_px - padding_mm) * units_per_mm
        new_width_mm = width_px * mm_per_px + 2 * padding_mm
        new_w = new_width_mm * units_per_mm
        header = re.sub(r'\bwidth="[^"]+"', f'width="{new_width_mm:.6f}mm"', header, count=1)
        header = re.sub(r'\bviewBox="[^"]+"', f'viewBox="{left:.6f} {y} {new_w:.6f} {h}"', header, count=1)
        svg = svg[:start] + header + svg[end:]
    target.write_text(svg, encoding="utf-8")


def compile_svg(code, mode, target, loop=False):
    if loop and mode != "full":
        code = '\\bar ".|:"\n' + code + '\n\\bar ":|."'

    music = score_source(code, mode)
    with tempfile.TemporaryDirectory() as tmp:
        tmp = Path(tmp)
        (tmp / "score.ly").write_text(
            '\\version "2.26.0"\n\\include "snippet.ily"\n\n' + music + '\n',
            encoding="utf-8",
        )
        subprocess.run([
            "lilypond", "-I", str(SCRIPT_DIR), "--svg",
            "-dno-point-and-click", "score.ly",
        ], cwd=tmp, check=True)
        pending = target.with_suffix(".tmp")
        crop_svg(tmp / "score.svg", pending)
        pending.replace(target)


def clean_unused(seen, extensions=("svg", "flac")):
    # Only remove files recorded in our cache, never unrelated assets.
    removed = 0
    for stamp in CACHE.iterdir() if CACHE.is_dir() else ():
        if not stamp.is_file() or not re.fullmatch(r"[0-9a-f]{64}(?:\.audio)?", stamp.name):
            continue
        extension = "flac" if stamp.name.endswith(".audio") else "svg"
        if extension in extensions and stamp.name not in seen:
            name = stamp.name.removesuffix(".audio")
            (OUTPUT / f"{name}.{extension}").unlink(missing_ok=True)
            stamp.unlink()
            removed += 1
    print(f"LilyPond : {removed} ressource(s) supprimée(s)")
    return removed


def clean():
    removed = clean_unused(set())
    if CACHE.is_dir() and not any(CACHE.iterdir()):
        CACHE.rmdir()
    if removed:
        notify_hugo()


def notify_hugo():
    REVISION.parent.mkdir(parents=True, exist_ok=True)
    REVISION.write_text(
        f'{{"revision": {time.time_ns()}}}\n',
        encoding="utf-8",
    )

def build(rebuild=None):
    # A rebuild is selective: do not touch the other resource type.
    extensions = {None: ("svg", "flac"), "all": ("svg", "flac"),
                  "svg": ("svg",), "audio": ("flac",)}[rebuild]
    jobs = []
    for md in sorted(CONTENT.rglob("*.md")):
        for line, raw, code in blocks(md):
            location = f"{md.relative_to(ROOT)}:{line}"
            try:
                attrs = attributes(raw)
            except ValueError as error:
                raise SystemExit(f"{location}: {error}") from None
            jobs.append((location, attrs, code))

    if not jobs:
        print("LilyPond : aucun bloc")

    # Load audio dependencies only when an audio actually needs rendering.
    music_audio = None
    font = None

    def compile_audio(code, mode, attrs, target):
        nonlocal music_audio, font
        if music_audio is None:
            try:
                import music_audio as audio_module
            except ImportError as error:
                raise SystemExit(f"Audio LilyPond : installer python-mido ({error})") from None
            font = audio_module.soundfont()
            music_audio = audio_module
        music_audio.compile_audio(score_source(code, mode), mode, attrs,
                                  target, font, SCRIPT_DIR)

    OUTPUT.mkdir(parents=True, exist_ok=True)
    CACHE.mkdir(parents=True, exist_ok=True)
    seen = set()
    compiled = reused = 0

    def render(location, key, extension, compiler):
        nonlocal compiled, reused
        stamp_name = key + (".audio" if extension == "flac" else "")
        if stamp_name in seen:
            return
        seen.add(stamp_name)
        target = OUTPUT / f"{key}.{extension}"
        stamp = CACHE / stamp_name
        # Keep the existing keys and accept legacy stamps regardless of their
        # contents. Global dependencies are deliberately not part of validity.
        if rebuild is None and target.is_file() and stamp.is_file():
            reused += 1
            return
        print(f"Compilation : {location} [{extension}]", flush=True)
        try:
            compiler(target)
        except (OSError, ValueError, subprocess.CalledProcessError) as error:
            raise SystemExit(f"{location}: échec {extension} ({error})") from None
        stamp.write_text("ok\n", encoding="utf-8")
        compiled += 1

    for location, attrs, code in jobs:
        mode = attrs.get("mode", "snippet")
        key = digest(f"{mode}\n{code}".encode("utf-8"))

        if "svg" in extensions:
            loop = attrs.get("loop") == "true" and mode != "full"
            svg_key = digest(f"{key}\nloop".encode()) if loop else key
            render(location, svg_key, "svg",
                   lambda target: compile_svg(code, mode, target, loop))

        if "flac" in extensions and attrs.get("audio") == "true":
            audio_key = digest((f"{key}\n{attrs.get('tempo', '80')}\n"
                                f"{attrs.get('metronome', 'false')}\n{attrs.get('loop', 'false')}").encode())
            render(location, audio_key, "flac",
                   lambda target: compile_audio(code, mode, attrs, target))

    # On a manual rebuild, discard obsolete variants of the selected type
    # so they cannot reintroduce a rendering from the previous environment.
    removed = clean_unused(seen, extensions) if rebuild is not None else 0
    if compiled or removed or not REVISION.exists():
        notify_hugo()

    print(f"LilyPond : {compiled} compilé(s), {reused} en cache")


def snapshot():
    # Only Markdown changes can trigger incremental rendering.
    state = {}
    for path in CONTENT.rglob("*.md"):
        try:
            stat = path.stat()
        except FileNotFoundError:
            continue
        state[path] = (stat.st_mtime_ns, stat.st_size, stat.st_ino)
    return state


def serve(hugo_args):
    OUTPUT.mkdir(parents=True, exist_ok=True)
    command = [sys.executable, str(Path(__file__).resolve())]

    def refresh():
        result = subprocess.run(command, cwd=ROOT)
        if result.returncode:
            print("LilyPond : compilation en erreur, en attente d'une modification.",
                  file=sys.stderr, flush=True)

    # Capture the state BEFORE compilation so edits during it are not lost.
    state = snapshot()
    refresh()
    server = subprocess.Popen(["hugo", "server", "--disableFastRender", *hugo_args], cwd=ROOT)
    try:
        while server.poll() is None:
            time.sleep(0.5)
            current = snapshot()
            if current != state:
                state = current
                refresh()
        return server.returncode
    except KeyboardInterrupt:
        return 0
    finally:
        if server.poll() is None:
            server.terminate()
            try:
                server.wait(timeout=5)
            except subprocess.TimeoutExpired:
                server.kill()
                server.wait()


def main():
    parser = argparse.ArgumentParser()
    actions = parser.add_mutually_exclusive_group()
    actions.add_argument("--rebuild", choices=("svg", "audio", "all"),
                         help="Régénérer les ressources du type choisi")
    actions.add_argument("--force", action="store_const", const="all", dest="rebuild",
                         help="Alias de --rebuild all")
    actions.add_argument("--clean", action="store_true", help="Supprimer le cache et ses rendus, sans compiler")
    actions.add_argument("--serve", nargs=argparse.REMAINDER, help="Lancer Hugo et surveiller les sources")
    args = parser.parse_args()
    if not CONTENT.is_dir():
        parser.error("Lancer le script depuis la racine du site (content/ absent)")
    if args.serve is not None:
        return serve(args.serve)
    if args.clean:
        clean()
    else:
        build(rebuild=args.rebuild)
    return 0


if __name__ == "__main__":
    try:
        raise SystemExit(main())
    except KeyboardInterrupt:
        raise SystemExit(130) from None
    except (OSError, ValueError, subprocess.CalledProcessError) as error:
        raise SystemExit(f"LilyPond : {error}") from None
