"""Start a film: a folder with the two files that you fill in, scenes.py and edit.py.

python3 films/kit/new.py brave-little-boat "Syl and the Brave Little Boat" """
from __future__ import annotations

import os
import re
import sys

import tools

TEMPLATE = os.path.join(tools.FILMS, "template")


def checked(name: str) -> str:
    """A name for a folder or a version that works everywhere."""
    if not re.fullmatch(r"[a-z0-9]+(-[a-z0-9]+)*", name):
        raise SystemExit("Use small letters and hyphens, for example brave-little-boat. No child's name: the folder is public.")
    return name


def main(folder: str, title: str) -> str:
    place = os.path.join(tools.FILMS, checked(folder))
    os.makedirs(place)                      # stops if the film exists already
    for sub in ("clips", "pictures"):
        os.makedirs(os.path.join(place, sub))
    for name in sorted(os.listdir(TEMPLATE)):
        if name.endswith((".py", ".md")):
            with open(os.path.join(TEMPLATE, name)) as source, open(os.path.join(place, name), "w") as made:
                made.write(source.read().replace("TITLE OF THE FILM", title))
    return place


if __name__ == "__main__":
    print(main(*sys.argv[1:]), "is ready: write scenes.py first, then run python3 ../kit/prompts.py there")
