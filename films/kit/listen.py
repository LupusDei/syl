"""Listen without ears: what is said, where, how high, and what else happens in a sound.

python3 ../kit/listen.py words file ...            what is said
python3 ../kit/listen.py lines file [floor]        every stretch of speech with its words: from, to, words. For OVER and SPOKEN in edit.py.
                                                   floor: dB below which nothing counts as speech (found by itself if left out)
python3 ../kit/listen.py pitch file [from to]      the middle of the voice in Hz, stretch by stretch. Syl: about 200; above 300 she squeals
python3 ../kit/listen.py curve file from to        loudness every 50 ms: where exactly a word ends, a bark begins
python3 ../kit/listen.py hits file from to [dB]    sudden rises: barks, knocks, notes
python3 ../kit/listen.py music file                loudness of a piece of music, two numbers a second
python3 ../kit/listen.py beat file bpm             where the bars of a piece of music begin
python3 ../kit/listen.py chords file [from to every]   the chord in every second of a piece (or every so many): leave a piece on its home chord
python3 ../kit/listen.py clicks file               sudden jumps in a finished sound that one hears as a click"""
from __future__ import annotations

import difflib
import math
import os
import re
import statistics
import sys
import tempfile
from operator import mul

import tools

RATE, BLOCK = 16000, 320        # for speech: blocks of twenty milliseconds
FINE, STEP = 24000, 1200        # for curves: fifty milliseconds
FULL, SHORT = 48000, 480        # for clicks: ten milliseconds
SLOW = 8000                     # for pitch and chords
VOICE = "highpass=f=130,lowpass=f=7000"
PACE = 14.0                                     # letters a second, as she reads
NOTES = "C C# D D# E F F# G G# A A# B".split()
CHORDS = {NOTES[root] + kind: [(root + step) % 12 for step in steps] for root in range(12) for kind, steps in (("", (0, 4, 7)), ("m", (0, 3, 7)))}
APART, BROKEN, INSIDE = 0.3, 0.4, 0.4           # what counts against a guess in share_out; tried out on a film whose table was made by hand


# ---- words -----------------------------------------------------------------------------------------------------------

def seconds(stamp: str) -> float:
    """00:01:02.500 -> 62.5"""
    hours, minutes, rest = stamp.split(":")
    return int(hours) * 3600 + int(minutes) * 60 + float(rest.replace(",", "."))


def pieces(report: str) -> list[tuple[float, float, str]]:
    """whisper-cli's lines "[from --> to]  text" as (from, to, text)."""
    found = re.findall(r"^\[(\S+) --> (\S+)\][ \t]*(.*?)[ \t]*$", report, re.M)
    return [(seconds(a), seconds(b), text) for a, b, text in found if text]


def heard_by_whisper(wav: str, single: bool) -> list[tuple[float, float, str]]:
    """Always with time stamps: without them (-nt) whisper-cli silently leaves out whole sentences."""
    words = ["-ml", "1", "-sow"] if single else []
    return pieces(tools.run([tools.program("whisper-cli"), "-m", tools.model(), "-f", wav, "-np", *words]).stdout)


def heard_by_faster_whisper(wav: str, single: bool) -> list[tuple[float, float, str]]:
    """The same with the Python package faster-whisper, for machines without whisper-cli."""
    from faster_whisper import WhisperModel
    found, _ = WhisperModel("base.en", compute_type="int8").transcribe(wav, word_timestamps=single, condition_on_previous_text=False)
    if single:
        return [(w.start, w.end, w.word.strip()) for sentence in found for w in sentence.words]
    return [(s.start, s.end, s.text.strip()) for s in found]


def recognise(path: str, single: bool = False) -> list[tuple[float, float, str]]:
    """What is said: (from, to, sentence), or word by word."""
    listener = heard_by_whisper if tools.has("whisper-cli") else heard_by_faster_whisper
    with tempfile.TemporaryDirectory() as folder:
        wav = os.path.join(folder, "voice.wav")
        tools.ffmpeg("-i", path, "-vn", "-ar", str(RATE), "-ac", "1", wav)
        return listener(wav, single)


def transcript(path: str) -> str:
    return " ".join(text for _, _, text in recognise(path))


# ---- where she speaks ------------------------------------------------------------------------------------------------

def loudness(x, rate: int = RATE, block: int = BLOCK) -> list[float]:
    """Level of every block in dB below full scale."""
    return [10 * math.log10(sum(map(mul, x[i:i + block], x[i:i + block])) / block / 32768 ** 2 + 1e-9) for i in range(0, len(x) - block + 1, block)]


def floor(loud: list[float]) -> float:
    """What still counts as speech: 26 dB under the loud parts, but always clearly above the quiet ones."""
    ranked = sorted(loud)
    voice, silence = ranked[int(len(ranked) * 0.9)], ranked[int(len(ranked) * 0.1)]
    return max(voice - 26, min(silence + 8, voice - 10))


def groups(blocks: list[int], pause: float) -> list[list[int]]:
    """Neighbouring blocks together, as first and last; a pause no longer than asked does not split them."""
    out = []
    for i in blocks:
        if out and i - out[-1][1] <= pause:
            out[-1][1] = i + 1
        else:
            out.append([i, i + 1])
    return out


def stretches(loud: list[float], least_loud: float, pause: float = 0.16, least: float = 0.08) -> list[tuple[float, float]]:
    """Seconds at which parts above the floor begin and end; short pauses do not count, and neither do clicks."""
    step = BLOCK / RATE
    blocks = [i for i, level in enumerate(loud) if level >= least_loud]
    return [(round(a * step, 2), round(b * step, 2)) for a, b in groups(blocks, pause / step) if (b - a) * step >= least]


def plain(text: str) -> list[str]:
    """The bare words, for comparing."""
    return re.findall(r"[a-z0-9']+", text.lower().replace("-", " "))


def pairs(script: list[str], heard: list[str]) -> dict[int, int]:
    """{place in the script: place in what was heard} for every word that is in both."""
    a, b = (["".join(plain(w)) for w in words] for words in (script, heard))
    blocks = difflib.SequenceMatcher(None, a, b, autojunk=False).get_matching_blocks()
    return {block.a + i: block.b + i for block in blocks for i in range(block.size)}


def timed(script: str, heard: list[tuple[float, float, str]]) -> list[tuple[float, float, str]]:
    """The words of the script, each with the time of the word that was heard in its place; a word that was not heard gets the time of the one before it."""
    words = script.split()
    known = pairs(words, [w for _, _, w in heard])
    out, last = [], (0.0, 0.0)
    for i, word in enumerate(words):
        last = heard[known[i]][:2] if i in known else last
        out.append((*last, word))
    return out


def misfit(words: list[tuple[float, float, str]], part: tuple[float, float]) -> float:
    """How badly these words fill a stretch of speech: too long or too short for it, far from where they were heard,
    broken off without a comma, or with the end of a sentence in the middle."""
    a, b = part
    if not words:                           # a bark or a breath may stay without words, but not a long stretch of voice
        return 0.2 + 1.5 * (b - a)
    apart = abs(words[0][0] - a) + abs(words[-1][1] - b)
    wanted = sum(len(w) for _, _, w in words) / PACE
    ends = [w[-1] in ".!?" for _, _, w in words[:-1]]
    return abs(wanted - (b - a)) + APART * apart + BROKEN * (words[-1][2][-1] not in ".,!?;:") + INSIDE * sum(ends)


def dealt(words: list[tuple[float, float, str]], part: tuple[float, float], best: dict, upto: int) -> tuple[float, list[int]]:
    """The cheapest way to have used the first `upto` words when this stretch is over: (cost, where the words were cut)"""
    return min((cost + misfit(words[used:upto], part), [*cuts, upto]) for used, (cost, cuts) in best.items() if used <= upto)


def share_out(words: list[tuple[float, float, str]], parts: list[tuple[float, float]], most: int = 20) -> list[str]:
    """Which words were said in which stretch of speech. The recogniser's own word times are too loose for that (up to half a second),
    so the words are dealt out in their order in the way that fits the lengths of the stretches and the commas best."""
    best = {0: (0.0, [0])}
    for part in parts:
        best = {k: dealt(words, part, best, k) for k in range(min(best), min(max(best) + most, len(words)) + 1)}
    cuts = best[max(best)][1]
    return [" ".join(w for _, _, w in words[a:b]) for a, b in zip(cuts, cuts[1:])]


def rung_out(loud: list[float], part: tuple[float, float], least_loud: float, longest: float = 0.3) -> tuple[float, float]:
    """A stretch with its soft edges: a little before it, and after it until a last "s" has really ended."""
    step, end = BLOCK / RATE, round(part[1] * RATE / BLOCK)
    last = next((i for i in range(end, min(end + round(longest / step), len(loud))) if loud[i] < least_loud - 12), end)
    return max(0.0, round(part[0] - 0.04, 2)), round(last * step, 2)


def speech(path: str, least_loud: float | None = None) -> list[tuple[float, float]]:
    loud = loudness(tools.samples(path, RATE, filters=VOICE))
    least = floor(loud) if least_loud is None else least_loud
    return [rung_out(loud, part, least) for part in stretches(loud, least)]


def script_of(path: str) -> str:
    """What should be said in a file: the line of a scene for s<number>_..., else the whole narration. Nothing outside a film's folder.
    The names stay hidden in it, as {child1} and {child2}."""
    if not os.path.exists("scenes.py"):
        return ""
    film, scene = tools.load("scenes"), re.match(r"s(\d+)_", os.path.basename(path))
    lines = {str(s["n"]): s["line"] for s in film.SCENES}
    line = lines.get(scene.group(1), "") if scene else " ".join(line for _, line in film.NARRATION)
    return line.replace("...", ",")


def told(path: str) -> list[tuple[float, float, str]]:
    """The words of a recording with their rough times: spelled as in the script, if it is the script that was read."""
    heard, script = [(a, b, tools.unnamed(word)) for a, b, word in recognise(path, single=True)], script_of(path)
    alike = difflib.SequenceMatcher(None, plain(script), plain(" ".join(w for _, _, w in heard)), autojunk=False).ratio()
    return timed(script, heard) if script and alike > 0.6 else heard


# ---- how high --------------------------------------------------------------------------------------------------------

def repeats(x, lag: int, n: int) -> float:
    """How much a sound is like itself a little later: 1 is exactly the same."""
    now, later = x[:n], x[lag:lag + n]
    return sum(map(mul, now, later)) / math.sqrt(sum(map(mul, now, now)) * sum(map(mul, later, later)) + 1)


def first_peak(values: list[float]) -> int:
    """The first place that is higher than its neighbours and nearly as high as the highest of all."""
    good = 0.93 * max(values)
    return next(i for i, v in enumerate(values) if v > good and v == max(values[max(i - 1, 0):i + 2]))


def pitch_of(x, rate: int, low: int = 90, high: int = 500) -> float:
    """The pitch of one short piece of sound: how fast it repeats itself. 0 if it does not.
    A sound is as much like itself after two or three turns as after one, so the first good peak counts, not the highest."""
    n, first = len(x) - rate // low, rate // high
    alike = [repeats(x, lag, n) for lag in range(first, rate // low + 1)]
    return rate / (first + first_peak(alike)) if max(alike) > 0.6 else 0.0


def pitches(x, rate: int = SLOW) -> list[float]:
    """The pitch of every 20 ms that sounds like a voice."""
    window, step, loudest = rate // 25, rate // 50, max(map(abs, x), default=0)
    found = [pitch_of(x[i:i + window], rate) for i in range(0, len(x) - window, step) if max(map(abs, x[i:i + window])) > loudest / 12]
    return [p for p in found if p]


def middle(values: list[float]) -> str:
    """Median and usual range."""
    if len(values) < 5:
        return "no clear pitch"
    low, *_, high = statistics.quantiles(values, n=10)
    return f"{statistics.median(values):.0f} Hz ({low:.0f} to {high:.0f})"


# ---- noises and music ------------------------------------------------------------------------------------------------

def hits(loud: list[float], least: float, back: int = 4) -> list[tuple[int, float, float]]:
    """Blocks that are much louder than the quietest of the few blocks before them; only the first block of every rise."""
    out = []
    for i in range(back, len(loud)):
        rise = loud[i] - min(loud[i - back:i])
        if rise >= least and (not out or i - out[-1][0] > back):
            out.append((i, max(loud[i:i + back]), rise))
    return out


def first_beat(loud: list[float], every: float) -> int:
    """The block with which a regular beat (every so many blocks) begins, so that it falls on as many rises as possible."""
    rises = [max(0.0, b - a) for a, b in zip(loud, loud[1:])]
    strength = {start: sum(rises[round(start + k * every)] for k in range(int((len(rises) - start - 1) / every))) for start in range(int(every))}
    return max(strength, key=strength.get) + 1


def strength(x, hertz: float) -> float:
    """How much of one tone is in a sound (Goertzel's way of counting)."""
    turn, a, b = 2 * math.cos(2 * math.pi * hertz / SLOW), 0.0, 0.0
    for value in x:
        a, b = value + turn * a - b, a
    return math.sqrt(max(0.0, a * a + b * b - turn * a * b))


def twelve(x) -> list[float]:
    """How strong each of the twelve notes is, from G2 to E6, all octaves together."""
    out, soft = [0.0] * 12, [value * (0.5 - 0.5 * math.cos(2 * math.pi * i / len(x))) for i, value in enumerate(x)]
    for key in range(43, 89):
        out[key % 12] += strength(soft, 440 * 2 ** ((key - 69) / 12))
    return out


def fits(notes: list[float]) -> dict[str, float]:
    """How well every chord fits these twelve notes: 1 if nothing else sounds, 0 in silence."""
    whole = math.sqrt(3 * sum(n * n for n in notes)) or 1
    return {name: sum(notes[i] for i in which) / whole for name, which in CHORDS.items()}


def chord(notes: list[float]) -> str:
    """The chord that fits best; with a question mark if it does not fit well."""
    fit = fits(notes)
    best = max(fit, key=fit.get)
    if not fit[best]:
        return "-"
    return best if fit[best] > 0.8 else best + "?"


def jumps(x) -> list[int]:
    """The largest step between two neighbouring samples in every ten milliseconds."""
    return [max(abs(b - a) for a, b in zip(x[i:i + SHORT], x[i + 1:i + SHORT + 1])) for i in range(0, len(x) - SHORT - 1, SHORT)]


def sticks_out(steps: list[int], i: int, times: float, least: int) -> bool:
    """Does one block jump far more than the blocks just before and after it?"""
    around = steps[i - 6:i - 1] + steps[i + 2:i + 7]
    return steps[i] > least and steps[i] > times * (statistics.median(around) + 1)


def clicks(steps: list[int], times: float = 14, least: int = 2500) -> list[float]:
    """The second of every such jump. What follows within a twentieth of a second belongs to the same click."""
    out = []
    for i in range(6, len(steps) - 6):
        at = round(i * SHORT / FULL, 2)
        if sticks_out(steps, i, times, least) and (not out or at - out[-1] > 0.05):
            out.append(at)
    return out


# ---- what one asks for on the command line ---------------------------------------------------------------------------

def show_words(*paths: str) -> None:
    for path in paths:
        print(f"{tools.name(path)}: {tools.unnamed(transcript(path)) or 'nothing'}")


def show_lines(path: str, least_loud: str | None = None) -> None:
    parts, name = speech(path, None if least_loud is None else float(least_loud)), tools.name(path)
    for (a, b), words in zip(parts, share_out(told(path), parts) if parts else []):
        print(f'    (("s", 0.00), "{name}", {a:5.2f}, {b:5.2f}, "{words}"),' if path.endswith(".wav") else f'    ("{name}", {a:.2f}, {b:.2f}),      # {words}')


def show_pitch(path: str, a: str = "0", b: str | None = None) -> None:
    parts = [(float(a), float(b))] if b else speech(path)
    for start, end in parts:
        print(f"{start:6.2f} to {end:6.2f}  {middle(pitches(tools.samples(path, 8000, start, end, 'highpass=f=80,lowpass=f=1500')))}")


def show_curve(path: str, a: str, b: str) -> None:
    loud = loudness(tools.samples(path, FINE, float(a), float(b)), FINE, STEP)
    print(" ".join(f"{float(a) + i * STEP / FINE:.2f}:{db:.0f}" for i, db in enumerate(loud)))


def show_hits(path: str, a: str, b: str, least: str = "9") -> None:
    found = hits(loudness(tools.samples(path, RATE, float(a), float(b), VOICE)), float(least))
    print(" ".join(f"{float(a) + i * BLOCK / RATE:.2f}({level:.0f},+{rise:.0f})" for i, level, rise in found) or "none")


def show_music(path: str) -> None:
    loud, half = loudness(tools.samples(path, RATE)), RATE // BLOCK // 2
    print("second:loudest/quietest  ", "  ".join(f"{i / half / 2:.1f}:{max(loud[i:i + half]):.0f}/{min(loud[i:i + half]):.0f}" for i in range(0, len(loud), half)))


def show_beat(path: str, bpm: str) -> None:
    bar = 4 * 60 / float(bpm)
    print(f"a bar lasts {bar:.3f} s; the first one begins at {first_beat(loudness(tools.samples(path, RATE)), bar * RATE / BLOCK) * BLOCK / RATE:.2f} s")


def show_chords(path: str, a: str = "0", b: str | None = None, every: str = "1") -> None:
    x, step = tools.samples(path, SLOW, float(a), b and float(b)), round(float(every) * SLOW)
    print("  ".join(f"{float(a) + i / SLOW:.2f}:{chord(twelve(x[i:i + step]))}" for i in range(0, len(x) - step // 2, step)))


def show_clicks(path: str) -> None:
    print("possible clicks at:", clicks(jumps(tools.samples(path, FULL))) or "none")


if __name__ == "__main__":
    if len(sys.argv) < 3:
        raise SystemExit(__doc__)
    {"words": show_words, "lines": show_lines, "pitch": show_pitch, "curve": show_curve, "hits": show_hits, "music": show_music, "beat": show_beat, "chords": show_chords, "clicks": show_clicks}[sys.argv[1]](*sys.argv[2:])
