"""What the models are told: checks the scenes in scenes.py and turns them into requests.

python3 ../kit/prompts.py                       checks every rule below and prints the cost of the whole film
python3 ../kit/prompts.py show 4                one prompt as the video model reads it, except that the names are hidden
python3 ../kit/prompts.py write b1.json 1 2 3   the requests for these scenes, for generate_video_batch: out/b1.json, and out/b1.zip to send it
python3 ../kit/prompts.py pictures 1            the requests for the pictures in ORDERS, all or some, for generate_image_batch
python3 ../kit/prompts.py narration             the request for the off-screen lines, for estimate_audio_cost and generate_audio"""
from __future__ import annotations

import json
import os
import re
import sys
import zipfile

import cast
import tools

MODEL, SPEECH = "muse_video_2_0", "seed_audio_1_5"
MOST_REFERENCES = 9             # pictures and voice samples together; more has never been needed
WORDS_PER_SECOND = 34 / 15      # faster than this she gabbles
VOICE_COST = 0.0053             # credits for every character of the whole request
PICTURE_COST = {"places": 0.75}     # credits; every other picture costs 1.5, also a sheet of two or four
ABOUT = "for a gentle children's story film."       # every tool wants to know what a request is for; never with a name in it


def looks(film) -> dict:
    """Every picture the film may use: the cast, and the film's own from PICTURES."""
    return {**cast.CAST, **getattr(film, "PICTURES", {})}


def known_ids(film) -> dict:
    """Upload ids by name: of the cast and of the voice (private/ids.json), and of the film's own pictures (ids.json)."""
    found = {}
    for path in (os.path.join(tools.PRIVATE, "ids.json"), os.path.join(film.HERE, "ids.json")):
        if os.path.exists(path):
            with open(path) as file:
                found.update(json.load(file))
    return found


def upload_id(film, name: str) -> str:
    try:
        return known_ids(film)[name]
    except KeyError:
        raise SystemExit(f"{name} has not been uploaded yet. Run: python3 ../kit/transfer.py wanted") from None


def pictures(refs: list[str]) -> dict:
    """@Image names for the pictures of a scene, in the order they are sent."""
    return {r: f"@Image{i}" for i, r in enumerate(refs, 1)}


def listed(names: list[str]) -> str:
    return names[0] if len(names) == 1 else ", ".join(names[:-1]) + " and " + names[-1]


def people(scene: dict) -> list[str]:
    return scene["who"].split(", ")


def count(who: list[str]) -> str:
    """How many of each there are. Without this the model likes to add a second spider."""
    return "There is " + listed([f"only one {w}" for w in who]) + "."


def speech(scene: dict) -> str:
    """What is said, in Syl's own voice; or the order to stay quiet."""
    if not scene["line"]:
        return "Nobody speaks. No voice, no narration, no words."
    who = listed([f"@Audio{i}" for i in range(1, len(cast.VOICE) + 1)])
    how = scene["how"].format(**cast.WORDS)
    return (f"{who} are {len(cast.VOICE)} recordings of Syl's own voice. After one quiet second Syl speaks in exactly the voice from {who}, "
            f"with the same pitch, tone and brightness, {how}: \"{tools.said(scene['line'])}\" "
            "She stays at the natural, comfortable pitch of the recordings, never higher and never squeaky. Only Syl speaks.")


def prompt(film, scene: dict) -> str:
    """Pictures, head count, action, words, sounds, style: always in this order."""
    refs = scene["pictures"].split()
    shown = ". ".join(f"{at} shows {looks(film)[r][1]}" for r, at in pictures(refs).items()) + "."
    action = scene["action"].format(**cast.WORDS, **pictures(refs))
    return f"{shown} {cast.KEEP} {count(people(scene))}\n\n{action}\n\n{speech(scene)}\n\nSound effects: {scene['sounds']}. No background music. {cast.STYLE}"


def request(film, scene: dict) -> dict:
    """One entry for generate_video_batch."""
    media = [{"value": upload_id(film, r), "role": "image_references"} for r in scene["pictures"].split()]
    media += [{"value": upload_id(film, v), "role": "audio_references"} for v in cast.VOICE if scene["line"]]
    return {"index": scene["n"], "params": {"model": MODEL, "mode": "generate", "duration": scene["seconds"], "aspect_ratio": "3:4", "prompt": prompt(film, scene), "medias": media}}


def narration(film) -> str:
    """The off-screen lines for one recording: directions first, then every line in quotation marks."""
    return "\n".join([cast.READING, *(f'{how}: "{tools.said(line)}"' if how else f'"{tools.said(line)}"' for how, line in film.NARRATION)])


def orders(film) -> list[tuple[int, dict]]:
    """The pictures that are drawn for this film, numbered from 1."""
    return list(enumerate(getattr(film, "ORDERS", []), 1))


def picture_request(film, n: int, order: dict) -> dict:
    """One entry for generate_image_batch. The prompt calls the references "reference picture 1, 2 ..." in the order in which they are sent."""
    media = [{"value": upload_id(film, r), "role": "image_references"} for r in order["references"].split()]
    return {"index": n, "params": {"model": "auto", "use_case": order["use_case"], "aspect_ratio": order["aspect_ratio"], "resolution": "2k", "prompt": order["prompt"], "medias": media}}


# ---- the rules -------------------------------------------------------------------------------------------------------

def failed(rules: list[tuple]) -> list[str]:
    """What is wrong, for every rule that is not kept: (is it kept?, what is wrong)"""
    return [why for ok, why in rules if not ok]


def strange(words, known) -> str:
    """Those of the words that nobody knows."""
    return ", ".join(w for w in words if w not in known)


def named(text: str) -> bool:
    """Is a child's name written out in it?"""
    names = [name for child in tools.children() for name in (child["spoken"], *child["heard"])]
    return any(re.search(rf"\b{re.escape(name)}\b", text) for name in names)


def unknown(film, s: dict) -> list[str]:
    """Pictures that nobody has described."""
    return [f"unknown picture {r}" for r in s["pictures"].split() if r not in looks(film)]


def strangers(film, s: dict) -> list[str]:
    """Whoever is in a picture gets into the scene, wanted or not."""
    shown = {r: looks(film)[r][2] for r in s["pictures"].split()}
    here = s["who"].lower()
    return [f"{r} shows {word}, who is not in this scene" for r, who in shown.items() for word in who.split() if word not in here]


def unseen(film, s: dict) -> list[str]:
    """Somebody without a picture looks different in every scene."""
    shown = " ".join(looks(film)[r][2] for r in s["pictures"].split())
    return [f"no picture shows {w}" for w in people(s) if w.lower() not in shown]


def half_hidden(film, s: dict) -> list[str]:
    """Some pictures of Syl also show the unicorn at the edge, and the model would put her into the film."""
    refs = s["pictures"].split()
    also = sorted(cast.ALSO_UNICORN.intersection(refs))
    if not also or "unicorn" in s["who"]:
        return []
    return failed([("SOLO" in refs, f"{', '.join(also)} also shows the unicorn: send SOLO with it"), ("nobody sits" in s["action"].lower(), "say that nobody sits on Syl's shoulders")])


def placeholders(film, s: dict) -> list[str]:
    known = {*cast.WORDS, *s["pictures"].split()}
    return [f"{{{name}}} in the action is not among the pictures of this scene" for name in re.findall(r"{(\w+)}", s["action"]) if name not in known]


def amounts(film, s: dict) -> list[str]:
    """Limits of the video model and of a small child's ear."""
    line = tools.said(s["line"])
    spoken, sent = len(line.split()), len(s["pictures"].split()) + len(cast.VOICE) * bool(line)
    rules = [(isinstance(s["seconds"], int) and 4 <= s["seconds"] <= 30, "seconds must be a whole number from 4 to 30"),
             (sent <= MOST_REFERENCES, f"{sent} pictures and voice samples; {MOST_REFERENCES} are the most ever tried"),
             (spoken <= WORDS_PER_SECOND * s["seconds"], f"{spoken} words are too many for {s['seconds']} seconds"),
             (not re.search(r"\d", line), "write numbers as words")]
    return failed(rules)


def quiet(film, s: dict) -> list[str]:
    """In a scene with narration laid over it her lips would move along."""
    silent = "Syl" in s["who"] and not s["line"]
    return ["Syl is seen but does not speak: say that her lips stay closed the whole time"] if silent and "closed" not in s["action"] else []


def private(film, s: dict) -> list[str]:
    """The children's names belong into the spoken words and nowhere else."""
    told = " ".join([s["name"], s["action"], s["sounds"], s["how"]])
    return ["write {child1} and {child2} only in the line that is spoken"] * ("{child" in told) + ["a child's name is written out: use {child1}"] * named(f"{told} {s['line']}")


RULES = (strangers, unseen, half_hidden, placeholders, amounts, quiet, private)


def wrong(film, s: dict) -> list[str]:
    """Every rule that one scene breaks. The other rules need to know its pictures, so that one comes first."""
    return unknown(film, s) or [why for rule in RULES for why in rule(film, s)]


def broken(film) -> list[str]:
    """Every rule that the film breaks."""
    return [f"scene {s['n']} {s['name']}: {why}" for s in film.SCENES for why in wrong(film, s)] + bookends(film) + [f"off-screen {why}" for why in unspeakable(film)] + misordered(film)


def bookends(film) -> list[str]:
    """She greets the children by name at the beginning and at the end; in between the story belongs to every child."""
    greeted = [s["n"] for s in film.SCENES if "{child" in s["line"]]
    ends = [film.SCENES[0]["n"], film.SCENES[-1]["n"]]
    return [] if greeted == ends else [f"the children's names are in scenes {greeted}; they belong into the first and the last scene, {ends}"]


def unspeakable(film) -> list[str]:
    """Off-screen lines that the speech model may read wrongly, or that belong on camera."""
    out = []
    for n, (how, line) in enumerate(film.NARRATION, 1):
        out += [f"line {n}: write numbers as words"] * bool(re.search(r"\d", tools.said(line)))
        out += [f"line {n}: the children's names belong on camera, into the first and the last scene"] * ("{child" in line or named(f"{how} {line}"))
    return out


def ill_ordered(film, order: dict, own: set[str]) -> list[str]:
    """Every mistake in one order for a picture. "makes" names the files that picture.py cuts out of it."""
    parts = order["makes"].split(",")
    unmade, unknown_ = strange(parts, own), strange(order["references"].split(), looks(film))
    return failed([(len(parts) in (1, 2, 4), f"{len(parts)} parts; picture.py cuts a sheet into two or four"), (not unmade, f"PICTURES has no {unmade}"),
                   (not unknown_, f"unknown reference {unknown_}"), (not named(order["prompt"]), "a child's name is written out in the prompt")])


def never_ordered(film, files: dict[str, str]) -> list[str]:
    """Pictures that are not there and that no order makes."""
    made = ",".join(order["makes"] for _, order in orders(film)).split(",")
    lost = [word for word, path in files.items() if tools.name(path) not in made and not os.path.exists(os.path.join(film.HERE, path))]
    return [f"a picture is not there, and nobody has ordered it: {', '.join(lost)}"] * bool(lost)


def misordered(film) -> list[str]:
    """What is wrong with the orders for pictures, and which pictures nobody has ordered."""
    files = {word: entry[0] for word, entry in getattr(film, "PICTURES", {}).items()}
    own = set(map(tools.name, files.values()))
    return [f"order {n}: {why}" for n, order in orders(film) for why in ill_ordered(film, order, own)] + never_ordered(film, files)


# ---- the cost --------------------------------------------------------------------------------------------------------

def credits(film, wanted: list[int] | None = None) -> int:
    """The video model takes one credit for every second."""
    return sum(s["seconds"] for s in film.SCENES if wanted is None or s["n"] in wanted)


def cost(film) -> str:
    """What the whole film will cost. The user wants to know it before anything is ordered."""
    voice, drawn = VOICE_COST * len(narration(film)), sum(PICTURE_COST.get(order["use_case"], 1.5) for _, order in orders(film))
    whole = credits(film) + voice + drawn
    return (f"{len(film.SCENES)} scenes, {credits(film)} seconds = {credits(film)} credits; the off-screen voice about {voice:.1f}; new pictures {drawn:g}; "
            f"together about {round(whole)}, with some retakes up to {round(1.15 * whole)}")


# ---- what one asks for on the command line ---------------------------------------------------------------------------

def show(film, n: str) -> None:
    """One prompt to read. The names stay hidden: what a tool prints ends up in answers, notes and files."""
    print(tools.unnamed(next(prompt(film, s) for s in film.SCENES if s["n"] == int(n))))


def write(film, name: str, *numbers: str) -> None:
    """The requests for some scenes, or for all: as they are, and packed for the way to the cloud workspace."""
    wanted = list(map(int, numbers)) or [s["n"] for s in film.SCENES]
    requests = json.dumps({"requests": [request(film, s) for s in film.SCENES if s["n"] in wanted]}, ensure_ascii=False)
    path = tools.out(film, name)
    with open(path, "w") as file:
        file.write(requests)
    with zipfile.ZipFile(path.replace(".json", ".zip"), "w", zipfile.ZIP_DEFLATED) as packed:
        packed.write(path, name)
    print(f"out/{name} and {name.replace('.json', '.zip')}: scenes {wanted}, {credits(film, wanted)} credits")


def ask_narration(film) -> None:
    params = {"model": SPEECH, "use_case": "voiceover", "prompt": narration(film), "medias": [{"value": upload_id(film, cast.VOICE_LONG), "role": "audio_references"}]}
    print(json.dumps({"context": f"The storyteller's off-screen lines {ABOUT}", "params": params}, indent=1, ensure_ascii=False))


def ask_pictures(film, *numbers: str) -> None:
    wanted = list(map(int, numbers)) or [n for n, _ in orders(film)]
    requests = [picture_request(film, n, order) for n, order in orders(film) if n in wanted]
    print(json.dumps({"context": f"Reference pictures {ABOUT}", "requests": requests}, indent=1, ensure_ascii=False))


def check(film) -> None:
    print("\n".join(broken(film)) or "every rule is kept")
    print(cost(film))


if __name__ == "__main__":
    what, *rest = sys.argv[1:] or ["check"]
    {"check": check, "show": show, "write": write, "pictures": ask_pictures, "narration": ask_narration}[what](tools.load("scenes"), *rest)
