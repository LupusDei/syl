"""What every other file of the kit needs: the programs on this machine, the children's names, and the film being worked on.

Run the kit from the folder of a film, for example:  cd films/loyal-dogs && python3 ../kit/build.py out/film.mp4"""
from __future__ import annotations

import array
import hashlib
import importlib.util
import json
import os
import re
import shutil
import subprocess
from functools import cache

KIT = os.path.dirname(os.path.abspath(__file__))
FILMS = os.path.dirname(KIT)
PRIVATE = os.environ.get("SYL_FILMS_PRIVATE") or os.path.join(FILMS, "private")      # names, voice, music: never in git
HOMEBREW = ("/opt/homebrew/bin", "/usr/local/bin")                                    # an agent's PATH often lacks these
MODEL = "ggml-base.en.bin"
FPS, WIDTH, HEIGHT = 24, 720, 960                                                     # what the video model delivers


def has(name: str) -> bool:
    """Is a program on this machine?"""
    return any(place and os.path.exists(place) for place in (shutil.which(name), *(os.path.join(home, name) for home in HOMEBREW)))


@cache
def program(name: str) -> str:
    """Full path of a program, wherever this machine keeps it."""
    for place in (shutil.which(name), *(os.path.join(home, name) for home in HOMEBREW)):
        if place and os.path.exists(place):
            return place
    raise SystemExit(f"{name} is missing on this machine. Run: python3 {os.path.join(KIT, 'setup.py')}")


def run(command: list[str]) -> subprocess.CompletedProcess:
    """Run a program; if it fails, stop with its own words instead of a long traceback."""
    done = subprocess.run(command, capture_output=True, text=True)
    if done.returncode:
        raise SystemExit(f"{os.path.basename(command[0])} failed:\n{done.stderr[-1500:]}")
    return done


def ffmpeg(*arguments: str) -> str:
    """Run ffmpeg and return its report."""
    return run([program("ffmpeg"), "-hide_banner", "-nostats", "-y", *arguments]).stderr


def probe(path: str, entries: str) -> str:
    """What ffprobe says about a file, for example probe(path, "format=duration")."""
    return run([program("ffprobe"), "-v", "error", "-show_entries", entries, "-of", "csv=p=0", path]).stdout.strip()


def duration(path: str) -> float:
    return float(probe(path, "format=duration"))


@cache
def counted(path: str, changed: float) -> int:
    """How many pictures a clip has; counted once, and again only if the file has changed."""
    found = run([program("ffprobe"), "-v", "error", "-select_streams", "v:0", "-count_packets", "-show_entries", "stream=nb_read_packets", "-of", "csv=p=0", path])
    return int(found.stdout.strip().strip(","))


def pictures(path: str) -> int:
    """How many pictures (frames) a clip has."""
    return counted(path, os.path.getmtime(path))


def samples(path: str, rate: int, start: float = 0, end: float | None = None, filters: str = "anull") -> array.array:
    """A sound, or a part of it, as numbers in one channel."""
    part = ["-ss", str(start), *([] if end is None else ["-t", str(round(end - start, 3))])]
    raw = subprocess.run([program("ffmpeg"), "-v", "error", *part, "-i", path, "-vn", "-ac", "1", "-ar", str(rate),
                          "-af", filters, "-f", "s16le", "-"], capture_output=True, check=True).stdout
    return array.array("h", raw)


def megabytes(size: int) -> str:
    """A size as Finder and GitHub show it."""
    return f"{size / 1e6:.1f} MB"


def checksum(path: str) -> str:
    """The SHA-256 of a file."""
    with open(path, "rb") as file:
        return hashlib.sha256(file.read()).hexdigest()


def model() -> str:
    """The file from which whisper-cli recognises English speech (142 MB; setup.py gets it)."""
    for path in (os.environ.get("SYL_WHISPER_MODEL"), os.path.join(PRIVATE, MODEL), f"~/.syl/episodes/{MODEL}", f"~/code/runway/explainers/models/{MODEL}"):
        if path and os.path.exists(os.path.expanduser(path)):
            return os.path.expanduser(path)
    raise SystemExit(f"The speech model is missing. Run: python3 {os.path.join(KIT, 'setup.py')} get")


def load(name: str, folder: str = "."):
    """A table file of a film, edit.py or scenes.py, as a module. HERE in it is the folder of the film."""
    here = os.path.abspath(folder)
    path = os.path.join(here, f"{name}.py")
    if not os.path.exists(path):
        raise SystemExit(f"There is no {name}.py in {here}. Go to the folder of a film first (films/<name>).")
    spec = importlib.util.spec_from_file_location(f"{name}_of_a_film", path)
    module = importlib.util.module_from_spec(spec)
    module.HERE = here
    spec.loader.exec_module(module)
    return module


def clip(film, name: str) -> str:
    return os.path.join(film.HERE, "clips", name)


def out(film, name: str) -> str:
    """A file that the kit itself makes; the folder out/ can be deleted at any time."""
    os.makedirs(os.path.join(film.HERE, "out"), exist_ok=True)
    return os.path.join(film.HERE, "out", name)


def name(path: str) -> str:
    """s1_a for .../clips/s1_a.mp4"""
    return os.path.splitext(os.path.basename(path))[0]


def newer(made: str, sources: list[str]) -> bool:
    """Is a file there and younger than everything it was made from?"""
    return os.path.exists(made) and all(os.path.getmtime(made) > os.path.getmtime(s) for s in sources)


def media(film, kind: str, name: str) -> str:
    """A piece of music or a sound effect (kind: music, fx): the film's own, or else the shared one."""
    own = os.path.join(film.HERE, kind, name)
    return own if os.path.exists(own) else os.path.join(PRIVATE, kind, name)


def children() -> list[dict]:
    """[{"spoken": the name written so that it is said right, "heard": [every way the recogniser writes it]}, ...]
    The real list is private. Without it the made-up children of the example are greeted."""
    real = os.path.join(PRIVATE, "names.json")
    with open(real if os.path.exists(real) else os.path.join(FILMS, "names.example.json")) as file:
        return json.load(file)


def unnamed(text: str) -> str:
    """The opposite of said: {child1} for every way in which the name of the first child is written. For everything that may end up in a public file."""
    for i, child in enumerate(children(), 1):
        for name in sorted((child["spoken"], *child["heard"]), key=len, reverse=True):
            text = re.sub(rf"(?<!\w){re.escape(name)}(?!\w)", f"{{child{i}}}", text)
    return text


def said(line: str) -> str:
    """A line with the children's names in the places of {child1}, {child2} ..."""
    return line.format(**{f"child{i}": child["spoken"] for i, child in enumerate(children(), 1)})
