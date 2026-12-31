"""The last inspection of a finished film: everything a machine can check, side by side, and the sheets that you have to look at.

python3 ../kit/verify.py out/film.mp4

"ok" is measured. "LOOK" does not mean wrong: it means that you must find out what it is, and mend it or tell the user."""
from __future__ import annotations

import re
import subprocess
import sys
from concurrent.futures import ThreadPoolExecutor

import balance
import build
import listen
import look
import mix
import plan
import takes
import tools


def decodes(film, path: str) -> tuple[bool, str]:
    said = subprocess.run([tools.program("ffmpeg"), "-v", "error", "-i", path, "-f", "null", "-"], capture_output=True, text=True).stderr
    return not said, f"decodes from beginning to end {said[:300]}"


def lasts(film, path: str) -> tuple[bool, str]:
    seconds = tools.duration(path)
    return abs(seconds - film.END) < 0.2, f"{seconds:.2f} s long, planned {film.END}"


def words(film, path: str) -> tuple[bool, str]:
    """Does one still understand every word, and do the children hear their names?"""
    heard, wanted = listen.transcript(path), plan.script(film, tools.load("scenes", film.HERE).SCENES)
    score, missing = takes.understood(wanted, heard), takes.names_missing(heard)
    return score >= 0.80 and not missing, f"words {score:.2f} alike (0.80 or more), names not heard: {', '.join(missing) or 'none'}\n        heard: {tools.unnamed(heard)}"


def loud(film, path: str) -> tuple[bool, str]:
    said = tools.ffmpeg("-i", path, "-vn", "-af", "ebur128=peak=true:framelog=verbose", "-f", "null", "-")
    level, peak = (float(re.findall(rf"{what}:\s+(-?[\d.]+)", said)[-1]) for what in ("I", "Peak"))
    return abs(level - mix.LOUDNESS) <= 1.5 and peak <= -1, f"loudness {level} LUFS (wanted {mix.LOUDNESS:g}), loudest point {peak} dB"


def voice(film, path: str) -> tuple[bool, str]:
    least, at, _ = balance.compare(film, build.joined(path))
    return least >= 10, f"her voice is at least {least} dB above the music (10 or more); least at {at:.2f} s"


def smooth(film, path: str) -> tuple[bool, str]:
    found = listen.clicks(listen.jumps(tools.samples(path, listen.FULL)))
    return not found, f"clicks at: {found or 'none'}"


def dark(film, path: str) -> tuple[bool, str]:
    """Black or frozen pictures, apart from the first and the last second."""
    said = tools.ffmpeg("-i", path, "-an", "-vf", "blackdetect=d=0.2:pix_th=0.08,freezedetect=n=-55dB:d=0.4", "-f", "null", "-")
    found = [(what, float(at)) for what, at in re.findall(r"(black|freeze)_start: ?([\d.]+)", said)]
    odd = [f"{what} {at:.1f}" for what, at in found if 1 < at < film.END - 1]
    return not odd, f"black or frozen pictures at: {', '.join(odd) or 'none'}"


def silent(film, path: str) -> tuple[bool, str]:
    said = tools.ffmpeg("-i", path, "-vn", "-af", "silencedetect=n=-50dB:d=0.7", "-f", "null", "-")
    odd = [at for at in map(float, re.findall(r"silence_start: (-?[\d.]+)", said)) if 1 < at < film.END - 1]
    return not odd, f"complete silence at: {odd or 'none'}"


CHECKS = (decodes, lasts, words, loud, voice, smooth, dark, silent)


def main(path: str) -> None:
    film = tools.load("edit")
    with ThreadPoolExecutor(len(CHECKS) + 2) as pool:
        film_sheets, change_sheets = pool.submit(look.film, path), pool.submit(look.changes, film, path)
        found = pool.map(lambda check: check(film, path), CHECKS)
        print("\n".join(f"{'ok  ' if ok else 'LOOK'}   {text}" for ok, text in found))
        print("Now look at every one of these:", *film_sheets.result(), *change_sheets.result(), sep="\n       ")


if __name__ == "__main__":
    main(sys.argv[1])
