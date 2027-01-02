"""Run every test of the kit and of the films, each file in its own process, side by side: python3 films/kit/test.py [part of a file name]
At the end it looks for private things in the files that git would publish (safe.py)."""
from __future__ import annotations

import glob
import os
import re
import subprocess
import sys
from concurrent.futures import ThreadPoolExecutor

import safe

FILMS = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))


def files(part: str) -> list[str]:
    places = ("kit/tests/test_*.py", "extras/**/test_*.py", "*/test_film.py")
    return sorted(f for place in places for f in glob.glob(os.path.join(FILMS, place), recursive=True) if part in f)


def summary(report: str) -> str:
    """The last lines of a report, and why tests were skipped."""
    why = sorted(set(re.findall(r"\.\.\. skipped ['\"](.*)['\"]", report)))
    return " ".join(report.strip().splitlines()[-3:]).replace("-", "").strip() + ("  because: " + "; ".join(why) if why else "")


def run(path: str) -> tuple[bool, str]:
    """(did all tests pass, what to print about them)"""
    done = subprocess.run([sys.executable, "-B", os.path.basename(path), "-v"], cwd=os.path.dirname(path), capture_output=True, text=True)
    failed = "\n".join(line for line in done.stderr.splitlines() if not line.endswith("... ok"))
    return done.returncode == 0, f"{os.path.relpath(path, FILMS)}: {failed if done.returncode else summary(done.stderr)}"


def main(part: str = "") -> int:
    with ThreadPoolExecutor(os.cpu_count()) as pool:
        found = list(pool.map(run, files(part)))
    print("\n".join(text for _, text in found))
    return int(bool(safe.main()) or not found or not all(passed for passed, _ in found))


if __name__ == "__main__":
    sys.exit(main(*sys.argv[1:]))
