"""Look at a take or a film as sheets of still pictures: an agent can read a picture, but not a film. Always read the sheets that this makes.

python3 ../kit/look.py take clips/s4_a.mp4 ...            two pictures a second of every take: out/look-s4_a.jpg
python3 ../kit/look.py part clips/s4_a.mp4 2.5 4 12       twelve pictures of one part, larger, for a closer look: out/part-s4_a-2.5.jpg
python3 ../kit/look.py film out/film.mp4                  one picture a second of the whole film: out/film-1.jpg ...
python3 ../kit/look.py changes out/film.mp4               six pictures around every change of scene: out/changes-1.jpg ...
python3 ../kit/look.py loop clips/s4_a.mp4 5.75           earlier moments that look like this one: from there the take can run once more
python3 ../kit/look.py poster out/film.mp4 12.5           one picture of the film for films/README.md: ../posters/<film>.jpg

The first picture of a sheet shows exactly its first second; every command says at which seconds the rows begin."""
from __future__ import annotations

import math
import os
import subprocess
import sys
from concurrent.futures import ThreadPoolExecutor

import plan
import tools
from tools import FPS

ROWS = 6                        # changes of scene on one sheet


def grid(pictures: int, columns: int) -> str:
    return f"{columns}x{math.ceil(pictures / columns)}"


def rows(start: float, step: float, pictures: int, columns: int) -> str:
    """What one has to know to read a second off a sheet."""
    return f"a picture every {step:.2f} s, {columns} in a row; the rows begin at " + ", ".join(f"{start + step * i:.2f}" for i in range(0, pictures, columns)) + " s"


def sheet(path: str, out: str, start: float, end: float, pictures: int, columns: int, width: int) -> str:
    """Evenly spaced pictures from one part of a clip in one image, the first one exactly at the start. Returns its name and how to read it.
    (Without round=up ffmpeg shows every picture up to half a step late.)"""
    step = (end - start) / pictures
    tools.ffmpeg("-ss", str(start), "-t", f"{end - start:.3f}", "-i", path, "-vf", f"fps={1 / step:.5f}:round=up,scale={width}:-2,tile={grid(pictures, columns)}", "-frames:v", "1", "-q:v", "3", out)
    return f"{out}  ({rows(start, step, pictures, columns)})"


def take(path: str) -> str:
    """Two pictures a second, eight in a row."""
    seconds = tools.pictures(path) / FPS
    return sheet(path, os.path.join("out", f"look-{tools.name(path)}.jpg"), 0, seconds, round(seconds * 2), 8, 240)


def part(path: str, start: str, end: str, pictures: str = "12") -> str:
    return sheet(path, os.path.join("out", f"part-{tools.name(path)}-{start}.jpg"), float(start), float(end), int(pictures), 4, 480)


def film(path: str, page: int = 40) -> list[str]:
    """One picture a second, forty on a sheet, ten in a row: the first picture of row 3 on sheet 2 is second 60."""
    seconds = int(tools.duration(path))
    starts = range(0, seconds, page)
    with ThreadPoolExecutor(3) as pool:
        return list(pool.map(lambda i: sheet(path, os.path.join("out", f"film-{i // page + 1}.jpg"), i, min(i + page, seconds), min(page, seconds - i), 10, 190), starts))


def tiny(path: str, width: int = 45, height: int = 60) -> list[bytes]:
    """Every picture of a clip, small and grey: enough to see how alike two of them are."""
    raw = subprocess.run([tools.program("ffmpeg"), "-v", "error", "-i", path, "-vf", f"scale={width}:{height},format=gray", "-f", "rawvideo", "-"], capture_output=True, check=True).stdout
    return [raw[i:i + width * height] for i in range(0, len(raw), width * height)]


def apart(a: bytes, b: bytes) -> float:
    """Mean difference of two pictures, 0 to 255."""
    return sum(abs(x - y) for x, y in zip(a, b)) / len(a)


def twins(path: str, second: float, least: int = 6) -> list[tuple[float, float]]:
    """(earlier second, how different it looks) for moments that look like this one, the most alike first; at least a quarter of a second earlier."""
    pictures = tiny(path)
    here = min(plan.frame(second), len(pictures) - 1)
    far = [apart(one, pictures[here]) for one in pictures[:here - least + 1]]
    valleys = [i for i, d in enumerate(far) if d == min(far[max(i - 2, 0):i + 3])]
    return sorted(((round(i / FPS, 3), round(far[i], 1)) for i in valleys), key=lambda pair: pair[1])


def loop(path: str, second: str) -> str:
    return f"{path} at {second} s looks most like: " + ", ".join(f"{at:.2f} ({d})" for at, d in twins(path, float(second))[:6]) + "   (how different, 0 to 255; below about 3 one hardly sees the jump)"


def poster(path: str, second: str) -> str:
    """One picture of the film, light enough for git, without hidden notes."""
    out = os.path.join(tools.FILMS, "posters", f"{os.path.basename(os.getcwd())}.jpg")
    tools.ffmpeg("-ss", second, "-i", path, "-frames:v", "1", "-vf", "scale=360:480", "-q:v", "4", "-map_metadata", "-1", out)
    return out


def moments(table: list[tuple]) -> list[tuple[int, float, float]]:
    """(number of the shot that arrives, second it begins to appear, length of the transition)"""
    return [(i, r[0], plan.soft(r) / FPS) for i, r in enumerate(table[1:], 2)]


def times(start: float, length: float, pictures: int = 6) -> list[float]:
    """From just before the transition to just after it."""
    a, b = start - 0.1, start + length + 0.1
    return [round(a + (b - a) * k / (pictures - 1), 3) for k in range(pictures)]


def six_across(path: str, seconds: list[float], out: str) -> str:
    """The pictures at exactly these seconds in one image, six in a row."""
    inputs = [x for s in seconds for x in ("-ss", str(s), "-t", "0.2", "-i", path)]
    each = ";".join(f"[{i}:v]trim=end_frame=1,setpts=PTS-STARTPTS,scale=300:-2[p{i}]" for i in range(len(seconds)))
    names = "".join(f"[p{i}]" for i in range(len(seconds)))
    tools.ffmpeg(*inputs, "-filter_complex", f"{each};{names}concat=n={len(seconds)}:v=1,tile={grid(len(seconds), 6)}", "-frames:v", "1", "-q:v", "3", out)
    return out


def arrivals(path: str, page: int, shots: list[tuple]) -> str:
    """One sheet: a row of six pictures for every one of these scenes, from just before it comes to just after."""
    seconds = [s for _, start, length in shots for s in times(start, length)]
    return six_across(path, seconds, os.path.join("out", f"changes-{page}.jpg")) + "  (one row for each change: " + ", ".join(f"{start:.2f}" for _, start, _ in shots) + " s)"


def changes(edit, path: str) -> list[str]:
    """Every change of scene as a row of six pictures."""
    all_of_them = moments(edit.TABLE)
    pages = [all_of_them[i:i + ROWS] for i in range(0, len(all_of_them), ROWS)]
    with ThreadPoolExecutor(3) as pool:
        return list(pool.map(lambda job: arrivals(path, *job), enumerate(pages, 1)))


def show(what: str, *rest: str) -> list[str]:
    os.makedirs("out", exist_ok=True)
    return {"take": lambda: [take(p) for p in rest], "part": lambda: [part(*rest)], "film": lambda: film(*rest), "changes": lambda: changes(tools.load("edit"), *rest),
            "loop": lambda: [loop(*rest)], "poster": lambda: [poster(*rest)]}[what]()


if __name__ == "__main__":
    if len(sys.argv) < 3:
        raise SystemExit(__doc__)
    print("\n".join(show(*sys.argv[1:])))
