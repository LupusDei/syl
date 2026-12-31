"""One music bed for the whole film, cut from pieces of the library. The table MUSIC in edit.py says which:

    file, from, to, this second of the piece = this place in the film, dB louder, seconds to fade in, seconds to fade out

A place is a second, the name of a moment, a take, or (one of these, seconds later).
python3 ../kit/bed.py        writes out/bed.wav and shows where music plays"""
from __future__ import annotations

import levels
import plan
import tools

LEVEL = -10.0           # mean level in dB that every section is brought to, before mix.py turns the bed down


def begins(film, piece: tuple) -> float:
    """Film second at which a section begins."""
    return round(plan.when(film, piece[4]) - piece[3] + piece[1], 3)


def ends(film, piece: tuple) -> float:
    return round(plan.when(film, piece[4]) - piece[3] + piece[2], 3)


def gaps(film, longest: float = 0.0) -> list[tuple[float, float]]:
    """Stretches of film with no music at all, longer than asked."""
    out, reached = [], 0.0
    for a, b in sorted((begins(film, p), ends(film, p)) for p in film.MUSIC):
        if a - reached > longest:
            out.append((round(reached, 2), round(a, 2)))
        reached = max(reached, b)
    return out + ([(round(reached, 2), film.END)] if film.END - reached > longest else [])


def gain(film, piece: tuple) -> float:
    """dB that bring a section to the common level, plus what the table asks for."""
    heard = tools.ffmpeg("-ss", str(piece[1]), "-to", str(piece[2]), "-i", tools.media(film, "music", piece[0]), "-af", "volumedetect", "-f", "null", "-")
    return round(LEVEL - levels.mean_volume(heard) + piece[5], 1)


def strand(i: int, piece: tuple, start: float, louder: float) -> str:
    """One section: cut out, levelled, faded in and out, and moved to its place in the film."""
    a, b, rise, sink = piece[1], piece[2], piece[6], piece[7]
    late = max(0.0, -start)                     # a section that would begin before the film loses its first moments
    return (f"[{i}:a]aformat=sample_rates=48000:channel_layouts=stereo,atrim={a + late:.3f}:{b},asetpts=PTS-STARTPTS,volume={louder}dB,"
            f"afade=t=in:d={rise}:curve=tri,afade=t=out:st={b - a - late - sink:.3f}:d={sink}:curve=tri,adelay={round((start + late) * 1000)}:all=1[p{i}]")


def held(seconds: float, fade: float = 2.5, most: float = 6.0) -> str:
    """mix.py fades every bed out over its last 2.5 seconds, also a last note that should still be heard. This lifts the bed by as much, up to six times."""
    return f"volume='if(gt(t,{seconds - fade:.3f}),{fade}/max({fade / most:.4f},{seconds}-t),1)':eval=frame"


def command(film, gains: list[float], out: str) -> list[str]:
    inputs = [x for p in film.MUSIC for x in ("-i", tools.media(film, "music", p[0]))]
    parts = [strand(i, p, begins(film, p), g) for i, (p, g) in enumerate(zip(film.MUSIC, gains))]
    names = "".join(f"[p{i}]" for i in range(len(film.MUSIC)))
    parts.append(f"{names}amix=inputs={len(film.MUSIC)}:normalize=0:duration=longest,apad=whole_dur={film.END},atrim=0:{film.END},{held(film.END)}[bed]")
    return [tools.program("ffmpeg"), "-v", "error", "-y", *inputs, "-filter_complex", ";".join(parts), "-map", "[bed]", "-t", str(film.END), "-c:a", "pcm_f32le", out]


def main() -> None:
    film = tools.load("edit")
    gains = [gain(film, p) for p in film.MUSIC]
    tools.run(command(film, gains, tools.out(film, "bed.wav")))
    print("no music at:", gaps(film, 0.1) or "never")
    print("\n".join(f"{p[0]:12s} {begins(film, p):7.2f} to {ends(film, p):6.2f}  {g:+.1f} dB" for p, g in zip(film.MUSIC, gains)))


if __name__ == "__main__":
    main()
