# Syl and the Loyal Dogs

Syl, Cutesy Cute and Cool Jacker have dogs: Comet, Button and Noodle. The dogs wait at the window, are beside themselves with joy when their friends come home, and stay at their side in rain, in tangles and at night. That is what loyal means.

- Length and cost: 90 seconds, 119 credits (expected: 112, limit: 120). Pictures 6.75 (most of them are in `../cast` now), off-screen voice 5.47, fifteen scenes 100, one scene again 6, one line again 0.80, music 0. `prompts.py` counts 99 seconds today, because the window was ordered with seven seconds first and with six the second time.
- Made again: the window (scene 6), because foggy breath had become smoke. The line in the hug (scene 9), because she squealed it an octave too high; it was recorded off screen and laid under the laughing picture.
- Mended in the edit (`REPAIRS` in `edit.py`): the names in the goodbye had run together, so they come from the hello. The big lick at the door got a sound. Noodle stands and wags a little longer, so that there is time for "very ... very ... long".
- Glitches that are still in it: at 0:39 Noodle's thin red collar turns into his full bandana, at 0:52 a cloud hill grows out of nothing, at 1:20 the little star glows beside the tip of Comet's tail and not at it.
- The names of the dogs were the agent's idea. The user kept them.

The scenes are in `scenes.py`, the edit in `edit.py`. `../GUIDE.md` explains how a film is made. To build this one again:

```bash
python3 films/kit/setup.py get              # once: names, voice, music
python3 films/kit/setup.py get loyal-dogs   # the raw clips, 106 MB
cd films/loyal-dogs
python3 ../kit/build.py out/film.mp4
python3 ../kit/verify.py out/film.mp4
```

The picture comes out the same, frame for frame.
