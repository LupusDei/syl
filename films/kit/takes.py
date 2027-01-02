"""Check fresh takes before cutting them: the words, the names, her pitch, the length, and a sheet of pictures to look at.

python3 ../kit/takes.py clips/s*_a.mp4        a take is called s<number of the scene>_<letter>.mp4

The words are checked here. The pictures only you can check: read every sheet out/look-s1_a.jpg and compare it with the scene."""
from __future__ import annotations

import difflib
import os
import re
import sys
from concurrent.futures import ThreadPoolExecutor

import listen
import look
import tools

LEAST_ALIKE = 0.72              # below this she said something else; the film as a whole must reach 0.80
SQUEAL = 290                    # Hz; her own voice lies between 190 and 230
ANIMALS = set("woof arf ruff bark bow wow woo aroo grr yip yap neigh whinny squeak meow ah aw oh ooh hm hmm mm mmm".split())
NUMBERS = "zero one two three four five six seven eight nine ten eleven twelve thirteen fourteen fifteen sixteen seventeen eighteen nineteen twenty".split()


def normal(text: str) -> list[str]:
    """Bare words, with small numbers written out: the recogniser likes to write 3 for three."""
    return [NUMBERS[int(w)] if w.isdigit() and int(w) <= 20 else w for w in listen.plain(text)]


def alike(wanted: str, heard: str) -> float:
    """0 to 1: how much of the script one can still understand."""
    return difflib.SequenceMatcher(None, normal(wanted), normal(heard), autojunk=False).ratio()


def understood(line: str, text: str) -> float:
    """The same for a line of the script and what the recogniser wrote. A name counts as said in every spelling that names.json knows."""
    return alike(line, tools.unnamed(text))


def says(text: str, phrase: str) -> bool:
    """Whole words only: "Al" must not be found in "all"."""
    return re.search(rf"(?<!\S){re.escape(' '.join(listen.plain(phrase)))}(?!\S)", " ".join(listen.plain(text))) is not None


def names_missing(text: str) -> list[str]:
    """Which children did not hear their name?"""
    return [f"child{i}" for i, child in enumerate(tools.children(), 1) if not any(says(text, name) for name in child["heard"])]


def scene_of(film, path: str) -> dict:
    n = int(re.match(r"s(\d+)_", os.path.basename(path)).group(1))
    return next(s for s in film.SCENES if s["n"] == n)


def words_in(text: str) -> str:
    """What is left when (barking), [music], *sighs* and a "Woof!" are taken away: something that somebody may really have said."""
    spoken = re.sub(r"[\(\[*♪][^)\]*♪]*[\)\]*♪]", " ", text)
    return "" if set(listen.plain(spoken)) <= ANIMALS else spoken.strip(" .-♪")


def wrong_words(scene: dict, text: str) -> list[str]:
    """What is wrong with the words of one take."""
    if not scene["line"]:
        return [f"nobody should speak here, but one hears: {words_in(text)}"] if words_in(text) else []
    score, missing = understood(scene["line"], text), names_missing(text) if "{child" in scene["line"] else []
    return [f"other words (only {score:.2f} alike)"] * (score < LEAST_ALIKE) + [f"name not heard clearly: {m}" for m in missing]


def height(path: str) -> tuple[float, str]:
    """The middle of her pitch in the whole take."""
    found = [p for a, b in listen.speech(path) for p in listen.pitches(tools.samples(path, 8000, a, b, "highpass=f=80,lowpass=f=1500"))]
    return (sorted(found)[len(found) // 2] if found else 0.0), listen.middle(found)


def check(film, path: str) -> str:
    scene, text = scene_of(film, path), listen.transcript(path)
    wrong, seconds = wrong_words(scene, text), tools.pictures(path) / tools.FPS
    pitch, words = height(path) if scene["line"] else (0.0, "nobody speaks")
    wrong += [f"she squeals: {words}"] * (pitch > SQUEAL) + [f"{seconds:.2f} s instead of {scene['seconds']}"] * (abs(seconds - scene["seconds"]) > 0.1)
    return f"{tools.name(path):7s} {scene['name']:12s} {'AGAIN? ' + '; '.join(wrong) if wrong else 'words ok'}   {seconds:.2f} s   {words}\n        heard: {tools.unnamed(text) or 'nothing'}\n        look at {look.take(path)}"


def here(paths: list[str]) -> list[str]:
    """The same list, or a plain sentence about what is wrong with it."""
    if not paths:
        raise SystemExit("Name the clips to look at, for example clips/s1_a.mp4 clips/s2_a.mp4")
    lost = [path for path in paths if not os.path.exists(path)]
    if lost:
        raise SystemExit(f"Not here: {', '.join(lost)}")
    return paths


def main(paths: list[str]) -> None:
    film = tools.load("scenes")
    os.makedirs("out", exist_ok=True)
    with ThreadPoolExecutor(4) as pool:
        print("\n".join(pool.map(lambda path: check(film, path), here(paths))))


if __name__ == "__main__":
    main(sys.argv[1:])
