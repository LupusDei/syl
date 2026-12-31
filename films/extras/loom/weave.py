"""Draws over finished scenes: a web that opens the next scene, a thread that somebody throws, a ribbon of light that turns thread into a living picture,
years made of thread. It joins the scenes, too. macOS only, because it needs swiftc. README.md explains the plan.

python3 weave.py plan.json woven.mp4            the whole plan, without sound
python3 weave.py plan.json look.png 48 96       single pictures to look at: look-48.png, look-96.png"""
from __future__ import annotations

import json
import os
import subprocess
import sys
import tempfile
from concurrent.futures import ThreadPoolExecutor

LOOM = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, os.path.join(LOOM, "..", "..", "kit"))
import tools  # noqa: E402

SOURCES = [os.path.join(LOOM, "loom.swift"), os.path.join(LOOM, "main.swift")]
WEAVER = os.path.join(LOOM, "..", "out", "weaver")
PARTS = 6                                               # so many pieces are drawn at the same time


def weaver() -> str:
    """The program, built again whenever its source has changed."""
    os.makedirs(os.path.dirname(WEAVER), exist_ok=True)
    if not tools.newer(WEAVER, SOURCES):
        tools.run([tools.program("swiftc"), "-O", "-o", WEAVER, *SOURCES])
    return os.path.abspath(WEAVER)


def complete(plan: dict) -> dict:
    """The plan with everything that is nearly always the same."""
    usual = dict(fps=tools.FPS, width=tools.WIDTH, height=tools.HEIGHT, opening=0, closing=0, labels=[], ffmpeg=tools.program("ffmpeg"))
    return {**usual, **plan}


def slices(frames: int, parts: int) -> list[tuple[int, int]]:
    """Cut a film into equal runs of pictures."""
    edges = [round(frames * i / parts) for i in range(parts + 1)]
    return [(a, b) for a, b in zip(edges, edges[1:]) if b > a]


def draw(folder: str, *arguments: str) -> None:
    """Run the program in the folder of the plan, because the paths in the plan are seen from there."""
    done = subprocess.run([weaver(), *arguments], cwd=folder, capture_output=True, text=True)
    if done.returncode:
        raise SystemExit(f"The loom stopped:\n{done.stderr[-1500:]}")


def film(folder: str, plan: str, frames: int, out: str, place: str) -> None:
    """Every piece is drawn by its own process; they are joined without packing the pictures a second time."""
    weaver()
    runs = [(os.path.join(place, f"part{i}.mp4"), str(a), str(b)) for i, (a, b) in enumerate(slices(frames, PARTS))]
    with ThreadPoolExecutor(PARTS) as pool:
        list(pool.map(lambda run: draw(folder, plan, *run), runs))
    names = os.path.join(place, "parts.txt")
    with open(names, "w") as file:
        file.write("".join(f"file '{name}'\n" for name, _, _ in runs))
    tools.ffmpeg("-f", "concat", "-safe", "0", "-i", names, "-c", "copy", out)


def main(path: str, out: str, *frames: str) -> None:
    with open(path) as file:
        plan = complete(json.load(file))
    with tempfile.TemporaryDirectory() as place:
        full, folder, out = os.path.join(place, "plan.json"), os.path.dirname(os.path.abspath(path)), os.path.abspath(out)
        with open(full, "w") as file:
            json.dump(plan, file)
        if out.endswith(".png"):
            draw(folder, full, out, *frames)
        else:
            film(folder, full, round(plan["seconds"] * plan["fps"]), out, place)
    print(out)


if __name__ == "__main__":
    main(*sys.argv[1:])
