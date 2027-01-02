"""Is anything private in the files that git would publish? test.py runs this every time, too.

python3 films/kit/safe.py        looks for the children's names (in texts, in file names, and spoken in clips), ids and addresses of the user's accounts,
                                 folders of this machine, hidden notes in pictures"""
from __future__ import annotations

import os
import re
import subprocess
import sys
from concurrent.futures import ThreadPoolExecutor

import listen
import tools

PLACES = ("films", ".claude/skills/syl-films")
PRIVATE_THINGS = {
    "an account number": r"\buser_[A-Za-z0-9]{20,}",
    "an upload or job id": r"\b[0-9a-f]{8}-[0-9a-f]{4}-[0-9a-f]{4}-[0-9a-f]{4}-[0-9a-f]{12}\b",
    "a mail address": r"[\w.+-]+@[\w-]+\.[a-z]{2,}\b",
    "a folder of this machine": r"/(?:Users|home)/[a-z]\w+",
}
WITH_A_VOICE = (".mp4", ".mov", ".m4v", ".webm", ".mp3", ".m4a", ".wav")
HIDDEN_NOTES = (b"Exif\0", b"http://ns.adobe.com", b"c2pa", b"tEXt", b"iTXt")       # what cameras and generators write into pictures


def published() -> list[str]:
    """Every file here that is in git or would be added to it: whatever .gitignore names is left out."""
    root = os.path.dirname(tools.FILMS)
    listed = subprocess.run(["git", "-C", root, "ls-files", "-co", "--exclude-standard", *PLACES], capture_output=True, text=True).stdout
    return [os.path.join(root, name) for name in listed.splitlines()]


def names() -> list[str]:
    """The children's names in every spelling, if this machine knows them."""
    known = os.path.exists(os.path.join(tools.PRIVATE, "names.json"))
    return [name for child in tools.children() for name in (child["spoken"], *child["heard"])] if known else []


def in_text(text: str) -> list[str]:
    """What is private in a text. The names themselves are not repeated here."""
    found = [what for what, pattern in PRIVATE_THINGS.items() if re.search(pattern, text)]
    return found + ["a child's name"] * any(re.search(rf"\b{re.escape(name)}\b", text) for name in names())


def spoken(path: str) -> str:
    """What is said in a clip or a recording. Syl says the children's names aloud in every film, so nothing with a voice goes into git before somebody has listened to it."""
    voice = path.lower().endswith(WITH_A_VOICE) and "audio" in tools.probe(path, "stream=codec_type")
    return listen.transcript(path) if voice and names() else ""


def look_into(path: str) -> list[str]:
    """What is private in a file, or in its name."""
    with open(path, "rb") as file:
        inside = file.read()
    try:
        return in_text(os.path.basename(path) + "\n" + inside.decode())
    except UnicodeDecodeError:
        aloud = ["a child's name, said aloud"] * bool(in_text(spoken(path)))
        return in_text(os.path.basename(path)) + ["hidden notes"] * any(note in inside for note in HIDDEN_NOTES) + aloud


def findings(files: list[str]) -> list[str]:
    """One line for every file with something private in it."""
    with ThreadPoolExecutor(4) as pool:
        found = dict(zip(files, pool.map(look_into, files)))
    return [f"PRIVATE  {os.path.relpath(path)}: {', '.join(what)}" for path, what in found.items() if what]


def main() -> int:
    files = list(filter(os.path.exists, published()))
    wrong = findings(files)
    known = "" if names() else " (the children's names are not known here, so nobody looked for them)"
    print("\n".join(wrong) or f"nothing private in the {len(files)} files that git would publish{known}")
    return int(bool(wrong))


if __name__ == "__main__":
    sys.exit(main())
