"""Send files to Higgsfield and bring finished results back, without copying long addresses by hand.

python3 ../kit/transfer.py wanted                         pictures and voice samples that scenes.py needs and that have no upload id yet
python3 ../kit/transfer.py send                           after media_upload was called with that list: sends them and remembers their ids
python3 ../kit/transfer.py send b1.zip=out/b1.zip         the same for any other file: the name given to media_upload = the file here
python3 ../kit/transfer.py takes a                        every finished scene of this film as clips/s<number>_a.mp4, if it is not here yet
python3 ../kit/transfer.py takes b 6 11                   the new takes of these scenes as s6_b.mp4 and s11_b.mp4; says so if they are not finished
python3 ../kit/transfer.py fetch vo_a=<job id> boat=...   any other result: sounds into clips/, pictures into pictures/

media_upload answers with an address of 1,500 characters for every file, and jobs_wait with the address of every result.
Claude Code keeps both in its record of the session, and this program reads them there; the newest answer wins.
With another agent, save the answer of the tool in a file and name it: SYL_RECORD=answer.json python3 ../kit/transfer.py send
A film that was begun in another session of Claude Code: SYL_RECORD=~/.claude/projects/<folder>/<session>.jsonl"""
from __future__ import annotations

import glob
import json
import os
import re
import sys
import time
from concurrent.futures import ThreadPoolExecutor
from datetime import datetime, timezone
from itertools import chain
from operator import itemgetter

import cast
import prompts
import tools

DAY = 24 * 60 * 60              # an upload address is good for one day, too
NOTES = os.path.join("clips", "takes.json")      # which clip came from which address
KINDS = {".jpg": "image/jpeg", ".jpeg": "image/jpeg", ".png": "image/png", ".mp3": "audio/mpeg", ".wav": "audio/wav", ".mp4": "video/mp4", ".zip": "application/zip"}


def young(*patterns: str) -> list[str]:
    """Records of sessions that were written to within the last day, newest first."""
    home = os.environ.get("CLAUDE_CONFIG_DIR", os.path.expanduser("~/.claude"))
    written = {path: os.path.getmtime(path) for pattern in patterns for path in glob.glob(os.path.join(home, "projects", pattern), recursive=True)}
    return sorted((p for p, at in written.items() if time.time() - at < DAY), key=written.get, reverse=True)


def records() -> list[str]:
    """Where the answers of the tools can be found, newest first. Only this session and its helpers: another one may be making another film."""
    if "SYL_RECORD" in os.environ:
        return [os.path.expanduser(os.environ["SYL_RECORD"])]
    session = os.environ.get("CLAUDE_CODE_SESSION_ID")
    return young(f"*/{session}.jsonl", f"*/{session}/**/*.jsonl") if session else young("**/*.jsonl")


def parsed(text: str) -> dict:
    """A piece of JSON, or nothing if it is something else."""
    try:
        found = json.loads(text)
    except ValueError:
        return {}
    return found if isinstance(found, dict) else {}


def content(line: str) -> list[dict]:
    """The results of tools in one line of a record."""
    found = (parsed(line).get("message") or {}).get("content")
    return [part for part in found if part.get("type") == "tool_result"] if isinstance(found, list) else []


def texts(result: dict) -> list[str]:
    """The text of one result, however it was stored."""
    c = result.get("content") or []
    return [c] if isinstance(c, str) else [p.get("text", "") for p in c]


def one_line(text: str) -> list[str]:
    """An answer that was saved by hand may go over many lines; here it becomes one."""
    whole = parsed(text)
    return [json.dumps(whole)] if whole else text.splitlines()


def lines_with(path: str, word: str) -> list[str]:
    """The lines of a session's record, or of a saved answer, in which a word occurs."""
    with open(path, errors="replace") as file:
        lines = file if path.endswith(".jsonl") else one_line(file.read())
        return [line for line in lines if word in line]


def replies(line: str) -> list[dict]:
    """Every answer of a tool in one line of a record. A line that is itself such an answer works too."""
    return [parsed(text) for result in content(line) for text in texts(result)] or [parsed(line)]


def counts(line: str, since: str) -> bool:
    """Does this line hold an answer that was given after a certain time? Sessions also keep copies of old answers, without a time: they never count.
    An answer that was saved by hand is no line of a session and always counts."""
    found = parsed(line)
    return "sessionId" not in found or found.get("timestamp", "") > since


def dated(path: str, word: str, since: str = "") -> list[tuple]:
    """(when, that part of an answer of a tool that has this name), oldest first."""
    return [(parsed(line).get("timestamp", ""), reply[word]) for line in lines_with(path, word) if counts(line, since) for reply in replies(line) if word in reply]


def answers(path: str, word: str) -> list:
    return [part for _, part in dated(path, word)]


def slots(uploads: list[dict]) -> dict:
    """{file name: (address to send it to, media id, kind of file)}"""
    return {re.search(r"@([^']+)'", u["instructions"]).group(1): (u["upload_url"], u["media_id"], u["content_type"]) for u in uploads}


def places(names: set) -> dict:
    """The newest upload addresses for all of these names."""
    for path in records():
        for found in map(slots, reversed(list(answers(path, "uploads")))):
            if names <= set(found):
                return found
    raise SystemExit(f"No answer of media_upload mentions {', '.join(sorted(names))}. Call media_upload with these file names first.")


def finished(path: str) -> dict:
    """{job id: address of its result} from one record"""
    return {j["job_id"]: j["result_url"] for found in answers(path, "jobs") for j in found if j.get("result_url")}


def started(film) -> str:
    """When the first requests of this film were written. Older results belong to another film, whose scenes have the same numbers."""
    written = [os.path.getmtime(p) for p in glob.glob(os.path.join(film.HERE, "out", "*.json"))]
    if not written:
        raise SystemExit("No requests of this film are in out/. Write them first: python3 ../kit/prompts.py write b1.json 1 2 3")
    return datetime.fromtimestamp(min(written), timezone.utc).isoformat()


def seen(path: str, since: str) -> list[tuple[str, int, str]]:
    """(when, number of the scene, address) of every finished take that an answer in one record mentions. The number is the index that the request was sent with."""
    return [(when, j["index"], j["result_url"]) for when, jobs in dated(path, "jobs", since) for j in jobs if j.get("result_url") and j.get("type") == "video"]


def mentions(since: str) -> list[tuple[str, int, str]]:
    """The same from every record of this session and of its helpers, in the order of time.
    If nobody knows whose the records are, they are not mixed: then only the newest one with takes in it counts."""
    found = list(filter(None, (seen(path, since) for path in records())))
    ours = found if "CLAUDE_CODE_SESSION_ID" in os.environ else found[:1]
    return sorted(chain.from_iterable(ours), key=itemgetter(0))


def filmed(since: str) -> dict[int, list[str]]:
    """{number of the scene: the addresses of its takes, oldest first}. A take is as old as its first mention: jobs_wait may repeat an old one later."""
    out = {}
    for _, n, address in mentions(since):
        out.setdefault(n, {})[address] = None
    return {n: list(takes) for n, takes in out.items()}


def results(jobs: set) -> dict:
    """The same from as many records as it takes to find all of these jobs."""
    out = {}
    for path in records() if jobs else []:
        out = {**finished(path), **out}
        if jobs <= set(out):
            break
    if jobs - set(out):
        raise SystemExit(f"No finished result for {', '.join(sorted(jobs - set(out)))}. Ask jobs_wait until it says completed.")
    return out


def file_of(film, name: str) -> tuple[str, str]:
    """(where a picture or voice sample lies, which list of ids it belongs to)"""
    if name in cast.VOICE or name == cast.VOICE_LONG:
        return os.path.join(tools.PRIVATE, name), os.path.join(tools.PRIVATE, "ids.json")
    if name in cast.CAST:
        return os.path.join(tools.FILMS, cast.CAST[name][0]), os.path.join(tools.PRIVATE, "ids.json")
    return os.path.join(film.HERE, film.PICTURES[name][0]), os.path.join(film.HERE, "ids.json")


def missing(film) -> dict:
    """{file name: name in the tables} of everything the scenes need that has no upload id."""
    used = [r for s in film.SCENES for r in s["pictures"].split()] + (cast.VOICE + [cast.VOICE_LONG])
    ids = prompts.known_ids(film)
    return {os.path.basename(file_of(film, n)[0]): n for n in dict.fromkeys(used) if n not in ids}


def remember(path: str, name: str, media: str) -> None:
    """Add one id to a list of ids."""
    known = {}
    if os.path.exists(path):
        with open(path) as file:
            known = json.load(file)
    with open(path, "w") as file:
        json.dump({**known, name: media}, file, indent=1, sort_keys=True)


def put(path: str, place: tuple) -> str:
    """Send one file; returns what the server answered, 200 if all is well."""
    address, _, kind = place
    return tools.run([tools.program("curl"), "-s", "-o", os.devnull, "-w", "%{http_code}", "-X", "PUT", "-H", f"Content-Type: {kind}", "-H", "If-None-Match: *",
                      "--data-binary", f"@{path}", address]).stdout


def wanted() -> None:
    todo = missing(tools.load("scenes"))
    print(json.dumps({"files": [{"filename": f, "content_type": KINDS[os.path.splitext(f)[1]]} for f in todo]}) if todo else "everything has been uploaded")


def arrived(name: str, path: str, place: tuple) -> bool:
    """Send one file and say how it went."""
    code = put(path, place)
    print(f"{name}  {place[1]}  " + ("sent" if code == "200" else f"NOT sent, the server answered {code}"))
    return code == "200"


def deliver(files: dict) -> dict:
    """Send {name given to media_upload: file here}; returns {name: media id} of those that arrived."""
    if not files:
        raise SystemExit("There is nothing to send.")
    found = places(set(files))
    return {name: found[name][1] for name, path in files.items() if arrived(name, path, found[name])}


def send_pictures() -> dict:
    """Everything that `wanted` lists. Their ids are written into the lists of ids."""
    film = tools.load("scenes")
    names = missing(film)
    sent = deliver({f: file_of(film, n)[0] for f, n in names.items()})
    for f, media in sent.items():
        remember(file_of(film, names[f])[1], names[f], media)
    return sent


def by_type(sent: dict) -> dict[str, list[str]]:
    """media_confirm wants pictures, sounds, films and other files one kind at a time."""
    out = {}
    for name, media in sent.items():
        kind = KINDS[os.path.splitext(name)[1]].split("/")[0]
        out.setdefault(kind.replace("application", "file"), []).append(media)
    return out


def send(*pairs: str) -> None:
    """Named files, or else the pictures and voice samples that are still missing."""
    sent = deliver(dict(p.split("=", 1) for p in pairs)) if pairs else send_pictures()
    for kind, ids in by_type(sent).items():
        print("Now call media_confirm with", json.dumps({"type": kind, "media_ids": ids}))


def bring(address: str, base: str) -> str:
    """Download one result; its own ending is kept."""
    path = base + os.path.splitext(address.split("?")[0])[1]
    os.makedirs(os.path.dirname(path), exist_ok=True)
    tools.run([tools.program("curl"), "-sS", "-f", "-o", path, address])
    return f"{path}  {os.path.getsize(path):,} bytes"


def folder(address: str) -> str:
    return "pictures" if address.split("?")[0].endswith((".png", ".jpg", ".jpeg", ".webp")) else "clips"


def download(address: dict) -> None:
    """{name: address of a result}, six at a time. For clips it is written down which one came from where."""
    with ThreadPoolExecutor(6) as pool:
        print("\n".join(pool.map(lambda name: bring(address[name], os.path.join(folder(address[name]), name)), address)) or "nothing new")
    for name in filter(lambda name: folder(address[name]) == "clips", address):
        remember(NOTES, name, address[name])


def fetch(*pairs: str) -> None:
    """name=job id, or name=address"""
    jobs = dict(p.split("=", 1) for p in pairs)
    known = results({j for j in jobs.values() if not j.startswith("http")})
    download({name: known.get(job, job) for name, job in jobs.items()})


def at_home() -> dict[str, str]:
    """{address: name} of every take that is here already."""
    if not os.path.exists(NOTES):
        return {}
    with open(NOTES) as file:
        return {address: name for name, address in json.load(file).items() if os.path.exists(f"clips/{name}.mp4")}


def choice(name: str, takes: list[str], have: dict[str, str]) -> list[str]:
    """The take for this name, if there is one: where it came from before, or else the newest one that is not here yet."""
    free = [address for address in takes if have.get(address, name) == name]
    return sorted(free, key=have.__contains__)[-1:]             # the order of time stays; the one that has this name already comes last


def chosen(letter: str, wanted: list[int], found: dict, have: dict) -> dict[int, str]:
    """{number of the scene: address} for all of these scenes that have such a take."""
    return {n: address for n in wanted for address in choice(f"s{n}_{letter}", found.get(n, []), have)}


def left_out(n: int, found: dict, have: dict) -> str:
    """Why a take that was asked for cannot be fetched."""
    why = f"nothing newer than {have[found[n][-1]]}, which is here already" if n in found else "no take is finished"
    return f"scene {n}: {why}. Ask jobs_wait until it says completed."


def complain(why: list[str]) -> None:
    """Stop with these sentences, if there are any."""
    if why:
        raise SystemExit("\n".join(why))


def lacking(letter: str, found: dict) -> list[int]:
    """Finished scenes of which no such take is here."""
    return [n for n in sorted(found) if not os.path.exists(f"clips/s{n}_{letter}.mp4")]


def takes(letter: str, *numbers: str) -> None:
    """The scenes of this film that are finished and not here yet. A take that is here under another letter is never saved as a new one."""
    complain(["s<number>_r is the name of repaired takes, and the kit writes over them. Call new ones a, b, c ..."] * (letter == "r"))
    found, have = filmed(started(tools.load("scenes"))), at_home()
    ready = chosen(letter, list(map(int, numbers)) or lacking(letter, found), found, have)
    download({f"s{n}_{letter}": address for n, address in ready.items()})
    complain([left_out(n, found, have) for n in map(int, numbers) if n not in ready])


if __name__ == "__main__":
    what, *rest = sys.argv[1:] or ["wanted"]
    {"wanted": wanted, "send": send, "takes": takes, "fetch": fetch}[what](*rest)
