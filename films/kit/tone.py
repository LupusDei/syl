"""Is her off-screen voice as bright or as dark as her voice on camera?

python3 ../kit/tone.py        prints the level of every band against the whole voice, in dB: on camera, recorded, and corrected
The correction is an ffmpeg filter for every recording, in TONE in edit.py. build.py applies it (clips/vo_a_m.wav).
Take away about two thirds of the difference, so that she keeps her own sound. So far it was always the same: 2 to 8 kHz were 3 to 5 dB too strong."""
from __future__ import annotations

from concurrent.futures import ThreadPoolExecutor

import join
import levels
import tools

BANDS = [(100, 200), (200, 400), (400, 800), (800, 1600), (1600, 3200), (3200, 6400), (6400, 12000)]


def recordings(film) -> list[str]:
    """Every narration recording that the film uses."""
    return list(dict.fromkeys(row[1] for row in film.OVER))


def command(film, take: str) -> list[str]:
    """A copy of one recording in the colour of her voice on camera."""
    colour = getattr(film, "TONE", {}).get(take, "anull")
    return [tools.program("ffmpeg"), "-v", "error", "-y", "-i", tools.clip(film, f"{take}.wav"), "-af", colour, tools.clip(film, f"{take}_m.wav")]


def groups(film) -> dict[str, list[tuple[str, float, float]]]:
    """Every stretch of speech: on camera, and off screen by recording, before and after the correction."""
    out = {"on camera": [(f"{t}.mp4", a, b) for t, a, b in film.SPOKEN]}
    for end in ("", "_m"):
        for _, take, a, b, _ in film.OVER:
            out.setdefault(take + end, []).append((f"{take}{end}.wav", a, b))
    return out


def within(band: tuple[int, int] | None) -> str:
    """A filter that lets only one band through."""
    return f",highpass=f={band[0]},highpass=f={band[0]},lowpass=f={band[1]},lowpass=f={band[1]}" if band else ""


def report(film, parts: list[tuple[str, float, float]], band: tuple[int, int] | None) -> str:
    """ffmpeg's volume report for all parts one after the other, each first brought to the same level."""
    pieces = [{"file": tools.clip(film, f), "start": a, "end": b} for f, a, b in parts]
    same = "".join(f"[{i}:a]aformat=sample_rates=48000:channel_layouts=mono,volume={-20 - levels.level(p['file'], p['start'], p['end']):.1f}dB[s{i}];" for i, p in enumerate(pieces))
    names = "".join(f"[s{i}]" for i in range(len(parts)))
    return tools.ffmpeg(*join.cut_inputs(pieces), "-filter_complex", f"{same}{names}concat=n={len(parts)}:v=0:a=1{within(band)},volumedetect", "-f", "null", "-")


def colour(film, parts: list[tuple[str, float, float]]) -> list[float]:
    """Level of every band against the whole voice."""
    with ThreadPoolExecutor(8) as pool:
        whole, *bands = pool.map(lambda band: levels.mean_volume(report(film, parts, band)), [None, *BANDS])
    return [round(b - whole, 1) for b in bands]


def table(film) -> str:
    """One line for every group, one column for every band."""
    rows = {"Hz": [f"{a}-{b}" for a, b in BANDS], **{name: colour(film, parts) for name, parts in groups(film).items() if parts}}
    return "\n".join(f"{name:10s}" + " ".join(map("{!s:>11}".format, row)) for name, row in rows.items())


def main() -> None:
    film = tools.load("edit")
    for take in recordings(film):
        tools.run(command(film, take))
    print(table(film))


if __name__ == "__main__":
    main()
