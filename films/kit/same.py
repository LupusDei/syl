"""Are two versions of a film the same? If not, where do they differ? For a film that was built again, or changed in one place.

python3 ../kit/same.py ../private/films/syl-loyal-dogs.mp4 out/film.mp4        first the old one, then the new one

Pictures are compared small and grey, sounds with their loudness evened out, so a film that another machine built counts as the same."""
from __future__ import annotations

import math
import sys
from operator import mul

import look
import tools

FPS = 24
DIFFERENT = 1.5             # mean difference of two pictures, 0 to 255; packing the same picture once more changes less
RATE, BLOCK = 8000, 4000    # half a second of sound


def alike(old: list[bytes], new: list[bytes]) -> int:
    """How many pictures from the beginning on look the same."""
    return next((i for i, (a, b) in enumerate(zip(old, new)) if look.apart(a, b) > DIFFERENT), min(len(old), len(new)))


def pictures(old: list[bytes], new: list[bytes]) -> str:
    head = alike(old, new)
    if head == max(len(old), len(new)):
        return f"the picture is the same from beginning to end ({head / FPS:.2f} s)"
    tail = min(alike(old[::-1], new[::-1]), min(len(old), len(new)) - head)
    again = f"; from {(len(old) - tail) / FPS:.2f} s of the first film ({(len(new) - tail) / FPS:.2f} s of the second) to the end it is the same again"
    return f"the picture differs from {head / FPS:.2f} s on" + (again if tail else "")


def times(x, y) -> float:
    return sum(map(mul, x, y))


def differs(x, y, gain: float) -> bool:
    """Is what remains of one piece of sound, after the other has been taken away, more than a little noise?"""
    rest = [a - gain * b for a, b in zip(x, y)]
    return math.sqrt(times(rest, rest) / len(x)) > 0.2 * math.sqrt(times(x, x) / len(x)) + 30


def louder(gain: float) -> str:
    """By how much the new sound has to be multiplied to be the old one, in words."""
    db = -20 * math.log10(gain)
    return f", only {abs(db):.1f} dB {'louder' if db > 0 else 'quieter'}" if abs(db) > 0.1 else ""


def differences(x, y, gain: float) -> list[float]:
    """The second of every half second in which the two sounds are not the same."""
    return [i / RATE for i in range(0, min(len(x), len(y)) - BLOCK + 1, BLOCK) if differs(x[i:i + BLOCK], y[i:i + BLOCK], gain)]


def sound(old: str, new: str, until: float) -> str:
    """The sound as far as the picture is the same; after a change the music lies elsewhere anyway."""
    x, y = (tools.samples(path, RATE, 0, max(until, 1.0)) for path in (old, new))
    gain = times(x, y) / (times(y, y) or 1) or 1.0
    wrong = differences(x, y, gain)
    return f"the sound differs from {wrong[0]:.1f} s on" if wrong else f"the sound is the same{louder(gain)}"


def report(old: str, new: str) -> str:
    a, b = look.tiny(old), look.tiny(new)
    head = alike(a, b)
    return f"{pictures(a, b)}\n{'up to there ' if head < max(len(a), len(b)) else ''}{sound(old, new, head / FPS)}"


if __name__ == "__main__":
    if len(sys.argv) != 3:
        raise SystemExit(__doc__)
    print(report(*sys.argv[1:]))
