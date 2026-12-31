"""How loud things are, and by how much each has to change."""
from __future__ import annotations

import re
from concurrent.futures import ThreadPoolExecutor
from functools import cache

import tools

VOICE = -16.0           # mean level in dB that every sentence of Syl's is brought to
PEAK = -0.5             # her loudest moment never gets above this; on camera she reaches about -1.5 herself
QUIET = -27.0           # mean level of a scene in which nobody speaks, if the film does not ask for something else (SCENE)
MOST = 14.0             # such a scene is never raised by more: one that was filmed almost silent has only noise to offer


def mean_volume(report: str) -> float:
    return float(re.search(r"mean_volume: (-?[\d.]+) dB", report).group(1))


def max_volume(report: str) -> float:
    return float(re.search(r"max_volume: (-?[\d.]+) dB", report).group(1))


@cache
def report(path: str, a: float, b: float) -> str:
    """ffmpeg's volume report for a part of a file, voice range only."""
    return tools.ffmpeg("-ss", str(a), "-t", str(round(b - a, 3)), "-i", path, "-vn", "-af", "highpass=f=150,lowpass=f=6000,volumedetect", "-f", "null", "-")


def level(path: str, a: float, b: float) -> float:
    """Mean level in dB of a part of a file."""
    return mean_volume(report(path, a, b))


def edges(row: tuple) -> list[tuple[str, float, str]]:
    """Where an off-screen sentence is cut out of its recording: (recording, second, what it is)"""
    _, take, a, b, words = row
    return [(take, start, f"not quiet yet where it is cut: {words} ({where})") for start, where in ((round(a - 0.06, 3), "beginning"), (b, "end")) if start >= 0]


def clipped(film, loudest: float = -42.0) -> list[str]:
    """Off-screen sentences that are not yet quiet where they are cut: a word would lose its beginning or its last "s"."""
    def heard(edge: tuple) -> float:
        return mean_volume(tools.ffmpeg("-ss", str(edge[1]), "-t", "0.06", "-i", tools.clip(film, f"{edge[0]}.wav"), "-af", "volumedetect", "-f", "null", "-"))
    cuts = [edge for row in film.OVER for edge in edges(row)]
    with ThreadPoolExecutor(8) as pool:
        return [edge[2] for edge, loud in zip(cuts, pool.map(heard, cuts)) if loud > loudest]


def average(path: str, parts: list[tuple[float, float]]) -> float:
    """Level of several parts of a file together; long ones count more."""
    return sum(level(path, a, b) * (b - a) for a, b in parts) / sum(b - a for a, b in parts)


def take_gain(film, take: str, seconds: float) -> float:
    """dB for a whole take. Where Syl speaks, her sentences together reach the level of the voice.
    A scene without words gets what the film asks for in SCENE, or else is brought to QUIET."""
    if take in getattr(film, "SCENE", {}):
        return film.SCENE[take]
    path, said = tools.clip(film, f"{take}.mp4"), [(a, b) for t, a, b in film.SPOKEN if t == take]
    if said:
        return round(VOICE - average(path, said), 1)
    return round(min(QUIET - level(path, 0.0, seconds), MOST), 1)


def sentence_gain(film, recording: str, a: float, b: float, words: str) -> float:
    """dB that bring one off-screen sentence to the level of the voice, but its loudest moment never above PEAK."""
    heard = report(tools.clip(film, recording), a, b)
    return round(min(VOICE - mean_volume(heard) + getattr(film, "LIFT", {}).get(words, 0), PEAK - max_volume(heard)), 1)
