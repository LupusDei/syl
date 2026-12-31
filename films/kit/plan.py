"""The edit of a film: turns the tables in its edit.py into exact cuts, and shows where every word and moment lands.

python3 ../kit/plan.py        from the folder of a film. Before the clips are there it checks a draft, with the lengths in LENGTH"""
from __future__ import annotations

import math
import os

import join
import levels
import repair
import tools
from tools import FPS

OPENING, CLOSING = 0.5, 0.45    # seconds in which a film rises out of black and sinks back into it, if it does not say otherwise
RING = 0.06                     # seconds a sentence sounds on after its last word, so that the fade never touches the word


def frame(second: float) -> int:
    return round(second * FPS)


def stamp(frames: int) -> float:
    """A time that is never later than the frame it means."""
    return math.floor(frames / FPS * 1000 + 1e-6) / 1000


def soft(row: tuple) -> int:
    """Frames a transition lasts. A cut lasts two: it reads as a cut, but the sound does not click."""
    return 2 if row[3] == "cut" else frame(row[4])


def stops(film) -> list[int]:
    """The frame at which each shot has completely gone."""
    return [frame(r[0]) + soft(r) for r in film.TABLE[1:]] + [frame(film.END)]


def length(film, take: str) -> float:
    """Seconds of picture in a take: counted in the clip or, as long as that is not here, from the film's LENGTH table."""
    path, known = tools.clip(film, f"{take}.mp4"), getattr(film, "LENGTH", {})
    if os.path.exists(path):
        return tools.pictures(path) / FPS
    if take not in known:
        raise SystemExit(f"{take}.mp4 is not in clips/, and LENGTH in edit.py does not say how long it is.")
    return known[take]


def shot(film, row: tuple, stop: int) -> dict:
    """One shot for join.py. If the take is too short, its last picture stands still for the rest (tail)."""
    first, wanted = frame(row[2]), stop - frame(row[0])
    there = min(wanted, frame(length(film, row[1])) - first)
    out = {"file": tools.clip(film, f"{row[1]}.mp4"), "start": stamp(first), "end": stamp(first + there), "gain": levels.take_gain(film, row[1], length(film, row[1]))}
    out.update({"tail": stamp(wanted - there)} if wanted > there else {})
    return {**out, "enter": row[3]} if row[3] not in (None, "cut", "fade") else out


def begins(film) -> dict[str, float]:
    """{take: film second at which it is first seen}"""
    return {row[1]: row[0] for row in reversed(film.TABLE)}


def when(film, place) -> float:
    """A place in the film: a second, the name of a moment, a take (where its shot begins), or (one of these, seconds later)."""
    if isinstance(place, tuple):
        return round(when(film, place[0]) + place[1], 3)
    if not isinstance(place, str):
        return place
    at = moment(film, place) if place in film.MOMENTS else begins(film).get(place)
    if at is None:
        raise SystemExit(f"{place} is neither a take nor a moment that is in the film, but something in the tables hangs on it.")
    return at


def overlays(film) -> list[dict]:
    """Everything laid over the joined sound: Syl's off-screen sentences, each at the same level, and the effects."""
    said = [{"file": tools.clip(film, f"{take}_m.wav"), "start": a, "end": round(b + RING, 2), "at": when(film, at),
             "gain": levels.sentence_gain(film, f"{take}_m.wav", a, b, words)} for at, take, a, b, words in film.OVER]
    return said + [{"file": tools.media(film, "fx", name), "start": a, "end": b, "at": when(film, at), "gain": gain} for at, name, a, b, gain in film.EFFECTS]


def build(film) -> dict:
    return {"shots": [shot(film, r, s) for r, s in zip(film.TABLE, stops(film))], "fades": [stamp(soft(r)) for r in film.TABLE[1:]], "voices": overlays(film)}


def on_film(film, take: str, second: float) -> float | None:
    """Film second at which a moment of a take is seen, or None if that moment was cut out."""
    for row, stop in zip(film.TABLE, stops(film)):
        at = row[0] + second - row[2]
        if row[1] == take and row[0] <= at <= stop / FPS:
            return round(at, 2)
    return None


def moment(film, name: str) -> float | None:
    return on_film(film, *film.MOMENTS[name])


def spoken(film) -> list[tuple[float, float]]:
    """Every sentence Syl says on camera, in film time."""
    return [(on_film(film, t, a), on_film(film, t, b)) for t, a, b in film.SPOKEN]


def voices(film) -> list[tuple[float, float]]:
    """Every sentence she says off screen, in film time."""
    return [(when(film, at), round(when(film, at) + b - a, 2)) for at, _, a, b, _ in film.OVER]


def on_camera(film, scenes: list[dict]) -> list[tuple[float, str]]:
    """The lines that she is seen saying, each with the second at which its scene begins."""
    at = {take.split("_")[0]: second for take, second in begins(film).items()}
    return [(at[f"s{s['n']}"], s["line"]) for s in scenes if s["line"]]


def script(film, scenes: list[dict]) -> str:
    """Everything that is said, in the order in which one hears it."""
    off_screen = [(when(film, at), words) for at, _, _, _, words in film.OVER]
    return " ".join(words for _, words in sorted(on_camera(film, scenes) + off_screen))


def clashes(sentences: list[tuple[float, float]]) -> list[tuple]:
    """Sentences that begin before the one before them has ended."""
    row = sorted(sentences)
    return [(x, y) for x, y in zip(row, row[1:]) if y[0] < x[1]]


def arriving(film, second: float) -> bool:
    """Is a transition still going on, so that one would hear her before seeing her?"""
    return any(row[0] < second < row[0] + soft(row) / FPS - 0.1 for row in film.TABLE[1:])


def lost(film) -> list[str]:
    """Moments that the music or the tests hold on to, but that were cut out of the film."""
    return [name for name in film.MOMENTS if moment(film, name) is None]


def unsaid(film) -> list[tuple]:
    """Sentences on camera that were cut off or cut out."""
    return [row for row, at in zip(film.SPOKEN, spoken(film)) if None in at]


def unseen(film, seen: list[tuple[float, float]]) -> list[tuple]:
    """Words on camera that begin while the picture before them is still going away."""
    return [s for s in seen if arriving(film, s[0])]


def too_late(film, said: list[tuple[float, float]]) -> list[tuple]:
    return [s for s in said if s[1] > film.END]


def hears(film, words: str) -> float:
    """The second at which the off-screen line with these words begins."""
    for row in film.OVER:
        if words in row[4]:
            return when(film, row[0])
    raise SystemExit(f"No off-screen line says {words!r}.")


def frozen(film) -> list[str]:
    """Takes that end before the next picture begins to cover them, and for how long one would see a still."""
    ends = [frame(row[0]) - frame(row[2]) + frame(length(film, row[1])) for row in film.TABLE]
    nexts = [frame(row[0]) for row in film.TABLE[1:]] + [frame(film.END) - frame(getattr(film, "CLOSING", CLOSING))]
    return [f"{row[1]} for {(then - end) / FPS:.1f} s" for row, end, then in zip(film.TABLE, ends, nexts) if then - end > 2]


def problems(film) -> list[str]:
    """What is wrong with the tables; an empty list is what one wants."""
    seen = [s for s in spoken(film) if None not in s]
    said = seen + voices(film)
    found = {"moments that were cut out": lost(film), "words that were cut off": unsaid(film), "sentences on top of each other": clashes(said),
             "spoken before she is seen": unseen(film, seen), "spoken after the end": too_late(film, said), "a still picture, because the take has no more": frozen(film)}
    return [f"{what}: {which}" for what, which in found.items() if which]


def standing(cut: dict) -> str:
    """Scenes whose last picture has to stand still for a while."""
    return ", ".join(f"{tools.name(s['file'])} {s['tail']} s" for s in cut["shots"] if "tail" in s) or "none"


def seen_at(film, second: float) -> str:
    """The take that is on the screen."""
    return [row[1] for row in film.TABLE if row[0] <= second][-1]


def landing(film) -> str:
    """Every sentence with the seconds at which one hears it, and the scene that is seen when it begins."""
    said = [(a, b, "(on camera)") for a, b in spoken(film) if None not in (a, b)] + [(*at, row[4]) for at, row in zip(voices(film), film.OVER)]
    return "\n".join(f"{a:7.2f} to {b:6.2f}  {seen_at(film, a):6s} {words}" for a, b, words in sorted(said))


def timing(film) -> str:
    """What happens when; for this no clip has to be there."""
    return landing(film) + "\nmoments: " + "  ".join(f"{name} {moment(film, name)}" for name in film.MOMENTS)


def report(film, cut: dict) -> str:
    """The whole edit in a few lines."""
    scenes = "  ".join(f"{tools.name(s['file'])} {s['gain']:+.1f}" for s in cut["shots"])
    return "\n".join([
        f"film {join.total(join.lengths(cut['shots']), cut['fades'])} s   pictures that stand still while the next one arrives: {standing(cut)}", timing(film),
        f"dB for the scenes: {scenes}", f"dB for the off-screen lines and effects: {[v['gain'] for v in cut['voices']]}"])


def main() -> None:
    film = tools.load("edit")
    lost = repair.missing(film)
    if lost:
        print(f"A draft: {len(lost)} clips are not here yet, so their lengths come from LENGTH, and nothing is measured. {repair.where_from(film)}\n{timing(film)}")
    else:
        repair.prepare(film)
        print(report(film, build(film)))
    print("\n".join(problems(film) + ([] if lost else levels.clipped(film))) or "no problems")


if __name__ == "__main__":
    main()
