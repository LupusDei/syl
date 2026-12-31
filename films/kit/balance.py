"""How far Syl's voice stands above the music in every sentence, and what one hears in between.

python3 ../kit/balance.py out/film.mp4        dB; the sound without music against the music as mix.py lowers it"""
from __future__ import annotations

import sys
from concurrent.futures import ThreadPoolExecutor

import levels
import mix
import plan
import tools


def weakest(said: list[tuple[float, float]], voice: list[float], music: list[float]) -> tuple[float, float]:
    """(the smallest distance between voice and music in dB, the second at which that sentence begins)"""
    least, at = min((v - m, start) for (start, _), v, m in zip(said, voice, music))
    return round(least, 1), at


def quiet(sentences: list[tuple[float, float]], end: float, least: float = 0.4) -> list[tuple[float, float]]:
    """The stretches between sentences, where the music may come forward."""
    out, reached = [], 0.0
    for a, b in sorted(sentences):
        out += [(round(reached, 2), a)] if a - reached >= least else []
        reached = max(reached, b)
    return out + ([(reached, end)] if end - reached >= least else [])


def duck(joined: str, bed: str, out: str) -> str:
    """The bed exactly as mix.py lowers it under the voice."""
    tools.ffmpeg("-i", bed, "-i", joined, "-filter_complex", f"[0:a]{mix.BED}[b];[1:a]aformat=sample_rates=48000:channel_layouts=stereo[k];[b][k]{mix.DUCK}[out]", "-map", "[out]", out)
    return out


def measure(path: str, parts: list[tuple[float, float]]) -> list[float]:
    with ThreadPoolExecutor(8) as pool:
        return list(pool.map(lambda p: levels.level(path, *p), parts))


def compare(film, joined: str) -> tuple[float, float, str]:
    """(smallest lead of the voice, at which second, a report)"""
    ducked = duck(joined, tools.out(film, "bed.wav"), tools.out(film, "ducked.wav"))
    said = sorted(plan.spoken(film) + plan.voices(film))
    between = quiet(said, film.END)
    voice, music = measure(joined, said), measure(ducked, said)
    free, effects = measure(ducked, between), measure(joined, between)
    line = lambda parts, x, y: "  ".join(f"{a:.0f}s {v:.0f}/{m:.0f}" for (a, _), v, m in zip(parts, x, y))
    return *weakest(said, voice, music), f"voice/music while she speaks: {line(said, voice, music)}\nmusic/effects in between:     {line(between, free, effects)}"


if __name__ == "__main__":
    least, at, report = compare(tools.load("edit"), sys.argv[1].replace(".mp4", "-joined.mp4"))
    print(f"{report}\nsmallest lead of the voice: {least} dB at {at:.2f} s (10 or more is good)")
