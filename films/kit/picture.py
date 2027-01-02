"""New pictures: cut a sheet apart and save it light, without the hidden notes that a generator writes into its files.

python3 ../kit/picture.py boat=pictures/boat.png             one picture: pictures/boat.jpg
python3 ../kit/picture.py socks,sleep=pictures/sheet.png     two halves of a 3:2 picture, left and right: two upright pictures for the price of one
python3 ../kit/picture.py a,b,c,d=pictures/sheet.png         a sheet of two by two: upper left, upper right, lower left, lower right"""
from __future__ import annotations

import os
import sys

import tools

LARGEST = 2000          # pixels of the longer side; the video model makes 960 of it


def part(i: int, parts: int) -> str:
    """ffmpeg's crop for one part of a sheet: 1, 2 side by side, or 4 in two rows."""
    columns, rows = {1: (1, 1), 2: (2, 1), 4: (2, 2)}[parts]
    return f"crop=iw/{columns}:ih/{rows}:{i % columns}*iw/{columns}:{i // columns}*ih/{rows}"


def smaller() -> str:
    return f"scale='if(gte(iw,ih),min(iw,{LARGEST}),-2)':'if(gte(iw,ih),-2,min(ih,{LARGEST}))'"


def save(names: list[str], sheet: str) -> list[str]:
    """The parts of a sheet as JPEGs beside it."""
    if len(names) not in (1, 2, 4):
        raise SystemExit("A sheet has one, two or four pictures.")
    made = [os.path.join(os.path.dirname(sheet), f"{name}.jpg") for name in names]
    for i, path in enumerate(made):
        tools.ffmpeg("-i", sheet, "-vf", f"{part(i, len(names))},{smaller()}", "-map_metadata", "-1", "-frames:v", "1", "-q:v", "2", path)
    return made


def main(*orders: str) -> None:
    for order in orders:
        names, sheet = order.split("=", 1)
        for path in save(names.split(","), sheet):
            print(path, tools.probe(path, "stream=width,height").replace(",", "x"))


if __name__ == "__main__":
    main(*sys.argv[1:])
