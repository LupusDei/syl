"""Build the film: mend the takes, join them, lay Syl's off-screen sentences over them, then add the music.

python3 ../kit/build.py out/film.mp4          the film (about half a minute)
python3 ../kit/build.py out/film.mp4 sound    only its sound over a black picture, for measuring, in a few seconds: out/film-sound.mp4"""
from __future__ import annotations

import json
import sys
from concurrent.futures import ThreadPoolExecutor

import bed
import join
import mix
import plan
import repair
import tools


def joined(out: str) -> str:
    """Where the film without music is kept; verify.py needs it."""
    return out.replace(".mp4", "-joined.mp4")


def main(film, out: str, black: bool = False) -> None:
    """The black film gets a name of its own, so that nobody ever hands it over by mistake."""
    out = out.replace(".mp4", "-sound.mp4") if black else out
    repair.prepare(film)
    wrong = plan.problems(film)
    if wrong:
        raise SystemExit("Not built. First mend edit.py:\n" + "\n".join(wrong))
    cut, music = plan.build(film), tools.out(film, "bed.wav")
    with open(tools.out(film, "cut.json"), "w") as file:
        json.dump(cut, file, indent=1)
    opening, closing = getattr(film, "OPENING", plan.OPENING), getattr(film, "CLOSING", plan.CLOSING)
    jobs = [bed.command(film, [bed.gain(film, p) for p in film.MUSIC], music),
            join.command(cut["shots"], cut["fades"], cut["voices"], joined(out), fade_out=closing, opening=opening, black=black)]
    with ThreadPoolExecutor(2) as pool:
        list(pool.map(tools.run, jobs))
    tools.run(mix.command(joined(out), music, out))
    print(f"{out}  {tools.duration(out):.2f} s, planned {film.END}")


if __name__ == "__main__":
    main(tools.load("edit"), sys.argv[1], "sound" in sys.argv[2:])
