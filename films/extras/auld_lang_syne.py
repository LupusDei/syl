"""Auld Lang Syne (traditional, free for everybody), played note by note: first a music box alone, then bells, strings, plucked bass and sleigh bells.

Music models do not play tunes that everybody knows, not even when they say so. This program does. For another tune change the notes and chords below,
and take only tunes that are free to use. It needs numpy and scipy; the cloud workspace of Higgsfield has both.

python3 auld_lang_syne.py auld.wav        120 beats a minute, C major, the first beat at 0.05 s"""
from __future__ import annotations

import sys

import numpy as np
from scipy.io import wavfile
from scipy.signal import butter, fftconvolve, sosfilt

RATE, BEAT, FIRST = 48000, 0.5, 0.05
STEPS = dict(C=0, D=2, E=4, F=5, G=7, A=9, B=11)

# (note, beats): a pick-up note, then eight bars of the verse and eight bars of the chorus
VERSE = [("G4", 1), ("C5", 1.5), ("C5", .5), ("C5", 1), ("E5", 1), ("D5", 1.5), ("C5", .5), ("D5", 1), ("E5", 1),
         ("C5", 1.5), ("C5", .5), ("E5", 1), ("G5", 1), ("A5", 3),
         ("A5", 1), ("G5", 1.5), ("E5", .5), ("E5", 1), ("C5", 1), ("D5", 1.5), ("C5", .5), ("D5", 1), ("E5", 1),
         ("C5", 1.5), ("A4", .5), ("A4", 1), ("G4", 1), ("C5", 3)]
CHORUS = [("A5", 1), ("G5", 1.5), ("E5", .5), ("E5", 1), ("C5", 1), ("D5", 1.5), ("C5", .5), ("D5", 1), ("A5", 1),
          ("G5", 1.5), ("E5", .5), ("E5", 1), ("G5", 1), ("A5", 3),
          ("A5", 1), ("G5", 1.5), ("E5", .5), ("E5", 1), ("C5", 1), ("D5", 1.5), ("C5", .5), ("D5", 1), ("E5", 1),
          ("C5", 1.5), ("A4", .5), ("A4", 1), ("G4", 1), ("C5", 4)]
CHORDS = ["C", "G", "C", "F", "C", "G", "FG", "C"]          # one for every bar, or two that share it
TRIAD = dict(C=("C", "E", "G"), G=("G", "B", "D"), F=("F", "A", "C"))
VERSE_AT, CHORUS_AT, LAST_AT = 4, 36, 68                    # beats
PLACE = dict(tune=.5, harp=.32, strings=.6, bass=.5, bells=.72, drum=.5)        # 0 is the left ear, 1 the right


# ---------------------------------------------------------------- notes and time
def hertz(note: str) -> float:
    return 440.0 * 2 ** ((STEPS[note[0]] + 12 * int(note[-1]) - 57) / 12)


def second(beat: float) -> float:
    return FIRST + beat * BEAT


def placed(line: list, start: float) -> list[tuple]:
    """(note, the beat it begins on, its length in beats)"""
    out = []
    for note, beats in line:
        out.append((note, start, beats))
        start += beats
    return out


def chords(bar: int) -> list[tuple]:
    """(chord, its first beat in the bar, its beats)"""
    share = 4 / len(CHORDS[bar])
    return [(chord, i * share, share) for i, chord in enumerate(CHORDS[bar])]


# ---------------------------------------------------------------- instruments
def clock(seconds: float) -> np.ndarray:
    return np.arange(int(RATE * seconds)) / RATE


def tone(t: np.ndarray, f: float, fade: float) -> np.ndarray:
    return np.sin(2 * np.pi * f * t) * np.exp(-fade * t)


def music_box(f: float) -> np.ndarray:
    """A clear tone, quickly fading overtones and a tiny tick."""
    t = clock(1.8)
    return (tone(t, f, 3) + .38 * tone(t, 3.01 * f, 7) + .16 * tone(t, 5.42 * f, 14) + .10 * tone(t, 2 * f, 5)) * np.minimum(1, t / .002)


def bell(f: float, seconds: float = 3.0) -> np.ndarray:
    t = clock(seconds)
    parts = [(1, 1, 1.6), (2.0, .55, 2.2), (2.76, .35, 3.4), (4.07, .22, 5.0), (5.4, .14, 7.0), (.5, .3, 1.1)]
    return sum(loud * tone(t, times * f, fade) for times, loud, fade in parts) * np.minimum(1, t / .002)


def bow(t: np.ndarray, f: float, rng) -> np.ndarray:
    """One player: a rich tone with a little vibrato."""
    phase = 2 * np.pi * (f * t + .0016 * f / 5.3 * np.sin(2 * np.pi * 5.3 * t + rng.uniform(0, 6)) + rng.uniform())
    return sum(np.sin(k * phase) / k ** 1.35 for k in range(1, 13) if k * f < 9000)


def strings(f: float, seconds: float, rng) -> np.ndarray:
    """Six players, each a hair out of tune, soft at both ends."""
    t = np.arange(int(RATE * (seconds + .25))) / RATE
    together = sum(bow(t, f * 2 ** (cents / 1200), rng) for cents in (-9, -5, -2, 2, 5, 9))
    return together / 6 * np.clip(t / .09, 0, 1) * np.clip((seconds + .25 - t) / .25, 0, 1)


def pluck(f: float, seconds: float = 1.4) -> np.ndarray:
    t = clock(seconds)
    return sum(tone(t, k * f, 1.8 + 1.3 * k) / k ** 1.5 for k in range(1, 9)) * np.minimum(1, t / .003)


def sleigh_bells(rng) -> np.ndarray:
    t = clock(.22)
    noise = sosfilt(butter(4, [5200, 12000], "bandpass", fs=RATE, output="sos"), rng.standard_normal(len(t)))
    ring = sum(np.sin(2 * np.pi * f * t + p) for f, p in ((6100, 0), (7350, 1), (8420, 2)))
    return (noise + .5 * ring) * np.exp(-22 * t) * np.minimum(1, t / .004)


def drum() -> np.ndarray:
    t = clock(.35)
    return np.sin(2 * np.pi * (52 * t + 9 * (1 - np.exp(-28 * t)))) * np.exp(-11 * t) * np.minimum(1, t / .003)


def hall(x: np.ndarray, rng, wet: float = .2) -> np.ndarray:
    t = clock(1.7)
    echo = sosfilt(butter(2, [250, 6500], "bandpass", fs=RATE, output="sos"), rng.standard_normal(len(t))) * np.exp(-4.2 * t)
    return x + wet * fftconvolve(x, echo / np.sqrt((echo ** 2).sum()))[:len(x)]


# ---------------------------------------------------------------- the band
class Band:
    """One track for every instrument, and the same small differences between the players each time."""

    def __init__(self, seconds: float):
        self.tracks = {name: np.zeros(int(RATE * seconds)) for name in PLACE}
        self.rng = np.random.default_rng(2027)

    def add(self, name: str, sound: np.ndarray, beat: float, loud: float) -> None:
        track, a = self.tracks[name], int(round(second(beat) * RATE))
        b = min(len(track), a + len(sound))
        track[a:b] += loud * sound[:b - a]

    def harp(self, chord: str, at: float, beats: float) -> None:
        root, third, fifth = TRIAD[chord]
        for i in range(int(beats * 2)):
            self.add("harp", pluck(hertz((root + "3", fifth + "3", root + "4", third + "4")[i % 4])), at + i / 2, .16)

    def low(self, chord: str, at: float, beats: float) -> None:
        """Strings that hold the chord, and the bass."""
        root, third, fifth = TRIAD[chord]
        for note in (root + "3", third + "4", fifth + "4"):
            self.add("strings", strings(hertz(note), beats * BEAT, self.rng), at, .10)
        for i in range(int(beats / 2)):
            self.add("bass", pluck(hertz((root, fifth)[i % 2] + "2"), 1.2), at + 2 * i, .5)

    def rhythm(self, at: float) -> None:
        for i in range(4):
            self.add("bells", sleigh_bells(self.rng), at + i, .10)
            self.add("bells", sleigh_bells(self.rng), at + i + .5, .05)
        for i in (0, 2):
            self.add("drum", drum(), at + i, .45)

    def quiet_bar(self, bar: int, start: float) -> None:
        for chord, at, beats in chords(bar):
            self.harp(chord, start + at, beats)

    def full_bar(self, bar: int, start: float) -> None:
        for chord, at, beats in chords(bar):
            self.harp(chord, start + at, beats)
            self.low(chord, start + at, beats)
        self.rhythm(start)

    def verse(self) -> None:
        for note, at, _ in placed(VERSE, VERSE_AT - 1):
            self.add("tune", music_box(hertz(note) * 2), at, .5)
        for bar in range(8):
            self.quiet_bar(bar, VERSE_AT + 4 * bar)

    def chorus(self) -> None:
        for note, at, beats in placed(CHORUS, CHORUS_AT - 1):
            self.add("tune", music_box(hertz(note) * 2), at, .30)
            self.add("tune", bell(hertz(note)), at, .30)
            self.add("strings", strings(hertz(note), beats * BEAT, self.rng), at, .26)
        for bar in range(8):
            self.full_bar(bar, CHORUS_AT + 4 * bar)

    def last_chord(self) -> None:
        for note, loud in (("C3", .16), ("G3", .16), ("C4", .16), ("E4", .16), ("G4", .14), ("C5", .16)):
            self.add("strings", strings(hertz(note), 2.6, self.rng), LAST_AT, loud)
        for note in ("C5", "E5", "G5", "C6"):
            self.add("tune", bell(hertz(note), 4.5), LAST_AT, .28)
        self.add("bass", pluck(hertz("C2"), 2.5), LAST_AT, .6)
        self.add("drum", drum(), LAST_AT, .5)

    def ear(self, share, rng) -> np.ndarray:
        """What one ear hears: every instrument from its place, in a hall."""
        return hall(sum(x * share(np.pi / 2 * PLACE[name]) for name, x in self.tracks.items()), rng)


def play() -> np.ndarray:
    band, rng = Band(38), np.random.default_rng(7)
    band.verse()
    band.chorus()
    band.last_chord()
    both = np.stack([band.ear(np.cos, rng), band.ear(np.sin, rng)], 1)
    return both / np.abs(both).max() * .85


if __name__ == "__main__":
    music = play()
    wavfile.write(sys.argv[1], RATE, (music * 32767).astype(np.int16))
    print(sys.argv[1], round(len(music) / RATE, 2), "s")
