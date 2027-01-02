"""Is everything here that one needs to make a film of Syl? The first thing to run on a new machine.

python3 films/kit/setup.py                      looks, and says what is missing and how to get it
python3 films/kit/setup.py get                  brings the private studio (names, voice, music, ids) and the speech model
python3 films/kit/setup.py get loyal-dogs       brings the raw clips of one film, so that it can be cut again (list shows which there are)
python3 films/kit/setup.py get films            brings the finished films into films/private/films
python3 films/kit/setup.py get syl-loyal-dogs.mp4       brings only one of them
python3 films/kit/setup.py get sources          anything else that list shows, by its name without .zip, into films/private/making-of
python3 films/kit/setup.py list                 shows what lies on the private shelf"""
from __future__ import annotations

import importlib.util
import os
import platform
import sys

import cast
import store
import tools

SPEECH_MODEL = f"https://huggingface.co/ggerganov/whisper.cpp/resolve/main/{tools.MODEL}"
MODEL_SUM = "a03779c86df3323075f5e796cb2ce5029f00ec8869eee3fdfb897afe36c6d002"
FILTERS = ("xfade", "acrossfade", "sidechaincompress", "loudnorm", "ebur128", "tpad", "amix", "blackdetect", "freezedetect")
GET = "python3 films/kit/setup.py get"


def hint(program: str) -> str:
    """How this machine gets a program."""
    if platform.system() == "Darwin":
        return "brew install " + {"whisper-cli": "whisper-cpp", "ffprobe": "ffmpeg"}.get(program, program)
    return {"whisper-cli": "pip install faster-whisper", "gh": "see https://cli.github.com"}.get(program, f"sudo apt-get install {program.replace('ffprobe', 'ffmpeg')}")


def programs() -> list[tuple[bool, str, str]]:
    """(is it here, what, how to get it) for every program."""
    return [(tools.has(p), p, hint(p)) for p in ("ffmpeg", "ffprobe", "curl", "gh")]


def filters() -> tuple[bool, str, str]:
    """An ffmpeg without these filters cannot build a film."""
    known = tools.run([tools.program("ffmpeg"), "-hide_banner", "-filters"]).stdout if tools.has("ffmpeg") else ""
    lacking = [f for f in FILTERS if f" {f} " not in known]
    return not lacking, "ffmpeg's filters" + (f" ({', '.join(lacking)} missing)" if lacking else ""), hint("ffmpeg")


def listener() -> list[tuple[bool, str, str]]:
    """Something that understands speech: whisper-cli with its model, or the Python package faster-whisper, which brings its own."""
    if tools.has("whisper-cli"):
        return [(True, "whisper-cli", ""), (has_model(), "speech model", GET)]
    return [(importlib.util.find_spec("faster_whisper") is not None, "a speech recogniser", hint("whisper-cli"))]


def has_model() -> bool:
    try:
        return bool(tools.model())
    except SystemExit:
        return False


def studio() -> list[tuple[bool, str, str]]:
    """The private files. Without names.json the films would greet the made-up children of the example."""
    needed = {"names.json": "the children's names", "ids.json": "upload ids of the cast", cast.VOICE_LONG: "Syl's voice", "music": "the music library", "fx": "the effects"}
    return [(os.path.exists(os.path.join(tools.PRIVATE, name)), what, GET) for name, what in needed.items()]


def look() -> list[tuple[bool, str, str]]:
    python = (sys.version_info >= (3, 9), f"Python {platform.python_version()}", "Python 3.9 or newer")
    return [python, *programs(), filters(), *listener(), *studio()]


def line(here: bool, what: str, how: str) -> str:
    return f"ok       {what}" if here else f"MISSING  {what}   ->  {how}"


def report() -> int:
    """0 if nothing is missing"""
    found = look()
    print("\n".join(line(*one) for one in found))
    ready = all(here for here, _, _ in found)
    print("Everything on this machine is ready. The session also needs the Higgsfield connector: look for a tool whose name ends in generate_video_batch." if ready
          else "Get what is missing, then run this again.")
    return int(not ready)


def get_model() -> str:
    os.makedirs(tools.PRIVATE, exist_ok=True)
    path = os.path.join(tools.PRIVATE, tools.MODEL)
    tools.run([tools.program("curl"), "-sSfL", "-o", path, SPEECH_MODEL])
    if tools.checksum(path) != MODEL_SUM:
        raise SystemExit(f"The speech model that arrived is not the one it should be. Delete {path} and try again.")
    return f"speech model: {os.path.getsize(path):,} bytes"


def get_studio() -> str:
    return f"studio: {store.refresh_studio()} new files in {tools.PRIVATE}"


def get_films() -> str:
    films = [name for name in store.names() if name.endswith(".mp4")]
    return "\n".join(store.fetch(name, os.path.join(tools.PRIVATE, "films")) for name in films)


def home(film: str) -> str:
    """Where the raw material of a film belongs. The first five films were made before the kit; their scripts name the children,
    so they are unpacked where git does not look."""
    place = os.path.join(tools.FILMS, film)
    return place if os.path.exists(os.path.join(place, "edit.py")) else os.path.join(tools.PRIVATE, "making-of", film)


def there(what: str, *names: str) -> str:
    """The first of these names that lies on the shelf."""
    known = store.names()
    for name in names:
        if name in known:
            return name
    raise SystemExit(f"There is no {what} on the private shelf. What there is: python3 films/kit/setup.py list")


def archive(what: str) -> str:
    """The archive that is meant: the raw clips of a film, or another collection."""
    return there(what, f"{what}-making-of.zip", f"{what}.zip")


def get_clips(film: str) -> str:
    return f"{store.unpack(archive(film), home(film))} new files in {home(film)}"


def bring(what: str) -> str:
    """What is asked for by its name: all films, one film, or an archive."""
    if what == "films":
        return get_films()
    return store.fetch(there(what, what), os.path.join(tools.PRIVATE, "films")) if what.endswith(".mp4") else get_clips(what)


def get(what: str | None = None) -> None:
    if what:
        print(bring(what))
    else:
        print(get_studio())
        print(get_model() if tools.has("whisper-cli") and not has_model() else "speech model: already here, or not needed")


def main(arguments: list[str]) -> int:
    if arguments[:1] == ["get"]:
        get(*arguments[1:])
        return 0
    if arguments[:1] == ["list"]:
        print("\n".join(f"{tools.megabytes(size):>10}  {name}" for name, size in sorted(store.names().items())))
        return 0
    return report()


if __name__ == "__main__":
    sys.exit(main(sys.argv[1:]))
