"""Mend a take without filming it again. The table REPAIRS in edit.py names every new clip and what it is made of:

    "s8_r": {"picture": "s8_a.mp4", "seconds": 7.0, "sound": [(file, from, to, placed at, dB, filter), ...]}
        the picture of a take with a newly mixed sound: her voice from another recording, a noise borrowed from another scene
    "s4_r": {"picture": "s4_a.mp4", "again": (125, 143)}
        a take whose last frames are played once backwards and once more forwards, when somebody should stand and wag a little longer.
        Its own sound ends there. Never where something falls or drifts: rain would rise. Use a second row in TABLE for that (GUIDE.md, step 8)

Repaired takes are always called s<number>_r. Every other letter is a take that was filmed and paid for, and is never written over.

python3 ../kit/repair.py      makes them all; build.py does it too, when something has changed"""
from __future__ import annotations

import os
from concurrent.futures import ThreadPoolExecutor

import tone
import tools
from tools import FPS

FADE = 0.03


def strand(i: int, piece: tuple) -> str:
    """One sound: cut out, coloured, faded by 30 ms at both ends and put in its place."""
    _, a, b, at, gain, *colour = piece
    return (f"[{i}:a]aformat=sample_rates=48000:channel_layouts=stereo,atrim={a}:{b},asetpts=PTS-STARTPTS,{colour[0] if colour else 'anull'},volume={gain}dB,"
            f"afade=t=in:d={FADE},afade=t=out:st={b - a - FADE:.3f}:d={FADE},adelay={round(at * 1000)}:all=1[p{i}]")


def new_sound(film, picture: str, pieces: list[tuple], seconds: float, made: str) -> list[str]:
    """The picture of one clip with a newly mixed sound."""
    inputs = [x for p in pieces for x in ("-i", tools.clip(film, p[0]))]
    names = "".join(f"[p{i}]" for i in range(len(pieces)))
    graph = ";".join([strand(i, p) for i, p in enumerate(pieces)] + [f"{names}amix=inputs={len(pieces)}:normalize=0:duration=longest,apad=whole_dur={seconds},atrim=0:{seconds}[a]"])
    return [tools.program("ffmpeg"), "-v", "error", "-y", *inputs, "-i", tools.clip(film, picture), "-filter_complex", graph, "-map", f"{len(pieces)}:v", "-map", "[a]",
            "-c:v", "copy", "-c:a", "aac", "-b:a", "256k", "-t", str(seconds), tools.clip(film, made)]


def longer(film, picture: str, again: tuple[int, int], made: str) -> list[str]:
    """The same clip, whose last moment is played backwards and forwards once more; the sound ends in quiet."""
    a, b = again
    extra = 2 * (b - a) / FPS
    graph = (f"[0:v]split=3[x][y][z];[y]trim=start_frame={a}:end_frame={b},setpts=PTS-STARTPTS,reverse[back];[z]trim=start_frame={a + 1}:end_frame={b + 1},setpts=PTS-STARTPTS[on];"
             f"[x]setpts=PTS-STARTPTS[all];[all][back][on]concat=n=3:v=1:a=0,fps={FPS}[v];[0:a]afade=t=out:st={(b + 1) / FPS - 0.3:.3f}:d=0.3,apad=pad_dur={extra:.3f}[a]")
    return [tools.program("ffmpeg"), "-v", "error", "-y", "-i", tools.clip(film, picture), "-filter_complex", graph, "-map", "[v]", "-map", "[a]", "-t", f"{(b + 1) / FPS + extra:.3f}",
            "-c:v", "libx264", "-preset", "veryfast", "-crf", "10", "-pix_fmt", "yuv420p", "-c:a", "aac", "-b:a", "256k", tools.clip(film, made)]


def command(film, take: str) -> list[str]:
    what = film.REPAIRS[take]
    if "again" in what:
        return longer(film, what["picture"], what["again"], f"{take}.mp4")
    return new_sound(film, what["picture"], what["sound"], what["seconds"], f"{take}.mp4")


def sources(film, take: str) -> list[str]:
    """Every file that a repaired take is made of, and the table itself."""
    what = film.REPAIRS[take]
    files = {what["picture"], *(piece[0] for piece in what.get("sound", []))}
    return [tools.clip(film, f) for f in sorted(files)] + [film.__file__]


def mend(film) -> list[str]:
    """Make every repaired take that is not up to date; returns their names."""
    todo = [take for take in getattr(film, "REPAIRS", {}) if not tools.newer(tools.clip(film, f"{take}.mp4"), sources(film, take))]
    with ThreadPoolExecutor(4) as pool:
        list(pool.map(lambda take: tools.run(command(film, take)), todo))
    return todo


def filmed(film) -> list[str]:
    """Takes that come from the video model: all that the table names, except the repaired ones."""
    return [tools.clip(film, f"{row[1]}.mp4") for row in film.TABLE if row[1] not in getattr(film, "REPAIRS", {})]


def needed(film) -> list[str]:
    """Every file that has to be there before the film can be cut."""
    recorded = [tools.clip(film, f"{take}.wav") for take in tone.recordings(film)]
    return filmed(film) + recorded + [path for take in getattr(film, "REPAIRS", {}) for path in sources(film, take)]


def missing(film) -> list[str]:
    """What has to be there and is not."""
    return sorted({os.path.relpath(path, film.HERE) for path in needed(film) if not os.path.exists(path)})


def where_from(film) -> str:
    """How one gets the clips of a film."""
    return f"A new film: make them first (GUIDE.md, steps 5 to 7). A finished one: python3 {os.path.join(tools.KIT, 'setup.py')} get {os.path.basename(film.HERE)}"


def complete(film) -> None:
    """Stop with a plain sentence if clips are missing."""
    lost = missing(film)
    if lost:
        raise SystemExit(f"Not here yet: {', '.join(lost)}\n{where_from(film)}")


def rightly_named(film) -> None:
    """What the video model made is never written over: it costs credits, and it may be there only once."""
    wrong = [take for take in getattr(film, "REPAIRS", {}) if not take.endswith("_r")]
    if wrong:
        raise SystemExit(f"{', '.join(wrong)} could overwrite a take that was filmed. Repaired takes are called s<number>_r.")


def prepare(film) -> None:
    """Everything the edit is measured on: repaired takes, and recordings in the colour of her voice on camera."""
    rightly_named(film)
    complete(film)
    mend(film)
    for take in tone.recordings(film):
        if not tools.newer(tools.clip(film, f"{take}_m.wav"), [tools.clip(film, f"{take}.wav"), film.__file__]):
            tools.run(tone.command(film, take))


if __name__ == "__main__":
    print("written:", " ".join(mend(tools.load("edit"))) or "nothing, all repaired takes are up to date")
