# The music library

22 pieces made for the first films. They are free to use again, and they fit together: every piece of a group has exactly the same tempo, so that the beat never stumbles when one bar follows another. The files are in the private studio (`private/music`, brought by `python3 films/kit/setup.py get`).

Where the bars begin: at `first bar + n × length of a bar`. Cut music on a bar line, and let a new scene or an important word fall on a beat.

## Stories: 68 beats a minute, a bar is 3.529 s, bars begin at about 0.1 s

| File | Length | Key | What happens (seconds) |
|---|---|---|---|
| `bed_a.mp3` | 97 | D major | The theme of the series: harp, celesta, a little flute. 0 tender, 22 wistful and wintry, 35 hopeful, 70 wide and adventurous, 63.7 to 91.4 good for a goodbye, **last chord 91.85** |
| `m1.mp3` | 52 | A minor | 0 to 7 cold and lonely, 13.5 sneaky, 22 to 28 comic mischief, 38.9 sorry for itself, with a whining clarinet |
| `m2_even.mp3` | 42 | D major | 4.2 to 14.2 tender and wise, 20.6 a golden rise, **last chord about 34** |
| `m3.mp3` | 38 | B major | 0 to 15 tiptoe and scuffle, **15.9 a magical chord**, 21.3 a friendly chase, 28.3 a big landing |
| `m4.mp3` | 90 | B minor to D major | silent to 3.5, then one lonely flute to 14, 16.6 hope, 31.9 soaring flight, 42 to 52 a village dance, 60 calm and proud, 69.2 to 89.5 a sunrise ending |

## Play: 120 beats a minute, a bar is 2 s, bars begin at 0.05 s

| File | Length | Key | What happens (seconds) |
|---|---|---|---|
| `a.mp3` | 96 | C major | cheerful all through, a little softer 0 to 8, last chord 88.7 |
| `b.mp3` | 96 | G major | softer 0 to 8, **opens up at 8.05**, new parts at 24.05, 40 and 64.05, **last chord 94.05**. The music of the dogs film |
| `hello.mp3` | 40 | C major | very quiet and sparse to 16, then livelier |
| `cool.mp3` | 40 | A minor | walking bass and finger snaps for the coolest spider in the stars |
| `twirl.mp3` | 32 | C major | whispers to 16, harp sweeps from 16, last chord 28 |
| `party.mp3` | 28 | C major | the whole band, last chord 24 |

## Time travel: 120 beats a minute, C major, bars begin at 0.05 s

20 seconds each: `clock` (ticking, magical), `colony` (fife and drum, 1776), `train` (banjo and steam, 1869), `rag` (ragtime piano), `flight` (rising strings), `march` (warm gospel organ), `moon` (weightless), `web` (bouncy computer bleeps), `wonder` (what comes next?), and `future` with 24. `clock`, `moon`, `web` and `wonder` fade out after 16.

`auld.mp3` (38): Auld Lang Syne, played by [`extras/auld_lang_syne.py`](extras/auld_lang_syne.py). A music box from 2.05, the whole band from 18.05, last chord 34.05.

## Where a piece is at home

You cannot hear when a passage ends in mid-air, but you can look it up. A passage sounds finished if its last chord is the home chord, and a new one begins well there. Everywhere else fade it out under a sound or a word, or cut from one piece to the next on a bar line. Measured with `listen.py chords`; the seconds are the beginnings of bars.

| File | Chords |
|---|---|
| `b.mp3` | rests on G from beginning to end: it can be left on any beat, and any bar follows any other |
| `a.mp3` | C, G, F, G, two seconds each, again and again. At home at 0.05, 8.05, 16.05, 24.05, 32.05, then from 56.05 on every 8 seconds, and at the end |
| `hello.mp3` | C, C, D minor, G. At home at 0.05, 8.05, 16.05, 24.05 |
| `party.mp3` | C, G, A minor, F. At home at 0.05, 8.05, 16.05, 24.05 |
| `twirl.mp3` | rests on C |
| `bed_a.mp3` | wanders. At home (D) at 28.3, 46.0, 60.1, 63.6, 70.7, 84.8, 88.3 and 91.9 |
| `m1.mp3` | rests on A minor; C at 42.5, F at 28.3 |
| `m2_even.mp3` | home (D) from 28.3 to the end |
| `m3.mp3` | B and E in turn, seven seconds for both. At home at 7.2, 14.2, 21.3, 28.3 |
| `m4.mp3` | B minor, E minor, A, D, G, in rounds. At home (D) from 24.8, from 53.0, and from 81.3 to the end |

## Effects (`private/fx`)

`light.wav` a soft shimmer for magic and for wipes · `ding.wav` one bright bell · `rise.wav` something grows · `web.wav` a quick silver thread · `bang.wav` a soft firework.

## Making new music

Ask first whether the library has it. New music costs 0.15 credits a second, a 90-second bed about 13.

- `generate_audio_batch` with `model: "elevenlabs_music_v2_5"`, `use_case: "music_bed"`, `duration` in seconds, `force_instrumental: true`.
- Name the tempo exactly and once: "Exactly 120 beats per minute, 4/4 time, one steady beat from the first second to the last, C major. It starts at once on the first beat. Instrumental: no singing, no voices, no humming, no whistling, no sound effects."
- Describe instruments, mood and what changes at which second. It follows such times within a few seconds, so measure the result: `listen.py beat file 120` finds the bars, `listen.py music file` shows where it gets louder. Hand claps on two and four can fool `beat` by one beat.
- It does **not** play known melodies, even when it says so. Three tries at Auld Lang Syne were wrong. Play them note by note instead (`extras/auld_lang_syne.py`), and only tunes that are free to use.
