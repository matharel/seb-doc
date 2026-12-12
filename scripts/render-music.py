from pathlib import Path
import argparse
import hashlib
import re
import shlex
import shutil
import subprocess
import tempfile
import time
import sys

ROOT = Path.cwd()
SCRIPT_DIR = Path(__file__).resolve().parent
CONTENT = ROOT / "content"
OUTPUT = ROOT / "assets/music"
CACHE = ROOT / ".cache/lilypond"
SNIPPET = SCRIPT_DIR / "snippet.ily"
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
        shutil.copyfile(tmp / "score.svg", pending)
        pending.replace(target)


def clean_unused(seen):
    # Only remove files recorded in our cache, never unrelated assets.
    removed = 0
    for stamp in CACHE.iterdir() if CACHE.is_dir() else ():
        if not stamp.is_file() or not re.fullmatch(r"[0-9a-f]{64}(?:\.audio)?", stamp.name):
            continue
        if stamp.name not in seen:
            name = stamp.name.removesuffix(".audio")
            extension = "flac" if stamp.name.endswith(".audio") else "svg"
            (OUTPUT / f"{name}.{extension}").unlink(missing_ok=True)
            stamp.unlink()
            removed += 1
    print(f"LilyPond : {removed} ressource(s) obsolète(s) supprimée(s)")

def notify_hugo():
    REVISION.parent.mkdir(parents=True, exist_ok=True)
    REVISION.write_text(
        f'{{"revision": {time.time_ns()}}}\n',
        encoding="utf-8",
    )

def build(force=False, clean=False):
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
        if clean:
            clean_unused(set())
        return

    config = SNIPPET.read_bytes()
    includes = [
        str(path.relative_to(SCRIPT_DIR)).encode("utf-8") + b"\0" + path.read_bytes()
        for path in sorted(SCRIPT_DIR.rglob("*.ily")) if path not in {SNIPPET, SCRIPT_DIR / "audio.ily"}
    ]
    version = subprocess.check_output(["lilypond", "--version"])
    environment = digest(b"\0".join([
        Path(__file__).read_bytes(), config, version, *includes,
    ]))
    if any(attrs.get("audio") == "true" for _, attrs, _ in jobs):
        try:
            import music_audio
        except ImportError as error:
            raise SystemExit(f"Audio LilyPond : installer python-mido ({error})") from None
        font = music_audio.soundfont()
        audio_environment = digest(environment.encode() + b"\0" + music_audio.environment(font))

    OUTPUT.mkdir(parents=True, exist_ok=True)
    CACHE.mkdir(parents=True, exist_ok=True)
    seen = set()
    compiled = reused = 0

    def render(location, key, extension, env, cacheable, compiler):
        nonlocal compiled, reused
        stamp_name = key + (".audio" if extension == "flac" else "")
        if stamp_name in seen:
            return
        seen.add(stamp_name)
        target = OUTPUT / f"{key}.{extension}"
        stamp = CACHE / stamp_name
        if (not force and cacheable and target.is_file()
                and stamp.is_file() and stamp.read_text() == env):
            reused += 1
            return
        print(f"Compilation : {location} [{extension}]", flush=True)
        try:
            compiler(target)
        except (OSError, ValueError, subprocess.CalledProcessError) as error:
            raise SystemExit(f"{location}: échec {extension} ({error})") from None
        stamp.write_text(env)
        compiled += 1

    for location, attrs, code in jobs:
        mode = attrs.get("mode", "snippet")
        key = digest(f"{mode}\n{code}".encode("utf-8"))
        cacheable = r"\include" not in code and b"\\include" not in config

        loop = attrs.get("loop") == "true" and mode != "full"
        svg_key = digest(f"{key}\nloop".encode()) if loop else key

        render(location, svg_key, "svg", environment, cacheable,
               lambda target: compile_svg(code, mode, target, loop))

        if attrs.get("audio") == "true":
            audio_key = digest((f"{key}\n{attrs.get('tempo', '80')}\n"
                                f"{attrs.get('metronome', 'false')}\n{attrs.get('loop', 'false')}").encode())
            render(location, audio_key, "flac", audio_environment, cacheable,
                   lambda target: music_audio.compile_audio(
                       score_source(code, mode), mode, attrs, target, font, SCRIPT_DIR))

    if compiled or not REVISION.exists():
        notify_hugo()

    print(f"LilyPond : {compiled} compilé(s), {reused} en cache")
    if clean:
        clean_unused(seen)


def snapshot():
    # Watch inputs only, not generated SVGs or the cache.
    state = {}
    for path in (*CONTENT.rglob("*.md"), *SCRIPT_DIR.rglob("*.ily"),
                 Path(__file__), SCRIPT_DIR / "music_audio.py"):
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
    parser.add_argument("--force", action="store_true", help="Recompiler toutes les partitions")
    parser.add_argument("--clean", action="store_true", help="Compiler puis supprimer les SVG et audios obsolètes")
    parser.add_argument("--serve", nargs=argparse.REMAINDER, help="Lancer Hugo et surveiller les sources")
    args = parser.parse_args()
    if not CONTENT.is_dir():
        parser.error("Lancer le script depuis la racine du site (content/ absent)")
    if args.serve is not None:
        if args.force or args.clean:
            parser.error("--serve ne se combine pas avec --force ou --clean")
        return serve(args.serve)
    build(force=args.force, clean=args.clean)
    return 0


if __name__ == "__main__":
    try:
        raise SystemExit(main())
    except KeyboardInterrupt:
        raise SystemExit(130) from None
    except (OSError, ValueError, subprocess.CalledProcessError) as error:
        raise SystemExit(f"LilyPond : {error}") from None
