"""Save a finished film for every other machine, on the private shelf (store.py explains it).

python3 ../kit/keep.py out/film.mp4             the film as syl-<folder>.mp4, its raw clips as <folder>-making-of.zip, and the studio with new ids and music
python3 ../kit/keep.py out/film.mp4 longer      a changed film beside the first one, as syl-<folder>-longer.mp4
python3 ../kit/keep.py out/film.mp4 replace     a changed film in the place of the old one, if the user wants it so

scenes.py, edit.py, the README and the light pictures of the film belong into git; this is for what git must not hold."""
from __future__ import annotations

import os
import sys
import tempfile

import new
import store
import tone
import tools


NOT_IN_GIT, REPLACE = ("clips", "music", "fx", "ids.json"), "replace"


def made_here(film) -> set[str]:
    """Clips that the kit makes itself from others: they need not be kept."""
    return {f"clips/{take}.mp4" for take in getattr(film, "REPAIRS", {})} | {f"clips/{take}_m.wav" for take in tone.recordings(film)}


def material(film) -> list[str]:
    """Everything that git does not hold and that the kit cannot make again."""
    leave = made_here(film)
    return [f for f in store.files(film.HERE, NOT_IN_GIT) if f not in leave]


def clips(film, folder: str, place: str) -> str:
    """The raw material in one archive, together with what another machine has kept."""
    name = f"{folder}-making-of.zip"
    store.refresh(name, film.HERE)
    return store.pack(film.HERE, material(film), os.path.join(place, name))


def name_for(folder: str, path: str, more: str = "") -> str:
    """The film's name on the shelf. Another version is never replaced unasked."""
    if more not in ("", REPLACE):
        return name_for(f"{folder}-{new.checked(more)}", path)
    name = f"syl-{folder}.mp4"
    there = store.sums()
    if name in there and more != REPLACE and there[name] != tools.checksum(path):
        raise SystemExit(f"Another version of this film lies on the shelf already, as {name}. Ask the user. To keep both, give this one a second name: "
                         f"python3 ../kit/keep.py {path} longer\nTo put it in the place of the old one: python3 ../kit/keep.py {path} {REPLACE}")
    return name


def main(path: str, more: str = "") -> None:
    film, folder = tools.load("edit"), os.path.basename(os.getcwd())
    store.still_private()
    name = name_for(folder, path, more)
    with tempfile.TemporaryDirectory() as place:
        copy = os.path.join(place, name)
        os.link(path, copy) if os.stat(path).st_dev == os.stat(place).st_dev else tools.run(["cp", path, copy])
        sent = [copy, clips(film, folder, place), store.pack_studio(place)]
        store.upload(*sent)
        print("on the private shelf:", ", ".join(f"{os.path.basename(p)} ({tools.megabytes(os.path.getsize(p))})" for p in sent))


if __name__ == "__main__":
    main(*sys.argv[1:])
