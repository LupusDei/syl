# The loom: webs, threads and light over finished scenes

Made for *Cool Jacker's Web of Time*. It joins finished scenes and draws on them. macOS only (it is written in Swift and needs `swiftc`, which comes with Xcode).

```bash
cd films/extras/loom
python3 weave.py example.json ../out/look.png 40 78     # single pictures, to look at
python3 weave.py example.json ../out/woven.mp4          # the whole plan, without sound
```

The example uses clips of the dogs film; `python3 films/kit/setup.py get loyal-dogs` brings them.

The result is a silent clip. To use it in a film, give it a sound and treat it like any other take:

```bash
ffmpeg -i woven.mp4 -i clips/s2_a.mp4 -map 0:v -map 1:a -c:v copy -c:a aac -b:a 256k clips/s2_w.mp4
```

## The plan

Seconds are seconds of the woven clip. Places are given as if the picture were 720 wide and 960 high, from its top left corner. Paths are seen from the folder of the plan.

| In the plan | |
|---|---|
| `seconds` | length of the result |
| `opening`, `closing` | seconds in which it comes out of black and goes back (0) |
| `width`, `height`, `fps` | 720, 960, 24 |

**`shots`**, one after the other. While two overlap, the second one arrives.

| | |
|---|---|
| `file`, `start`, `last` | a scene, the second at which it begins, and its last picture (after that it stands still) |
| `at`, `until` | when it is seen |
| `pace` | 2 plays it twice as fast |
| `enter` | how it arrives: `kind` `"web"` (a web grows from `x`, `y` and carries the new scene in it), `"flash"` (through the light of a firework) or `"fade"`; `seconds`; `gold` true or false. `fromX`, `fromY`: from here somebody throws the thread, 0.38 s before |
| `thread`, `paint` | the same scene made of glowing thread (see below), and the light that turns it into the real one: `at`, `seconds`, `way` 0 to 3 (a ribbon of light, upwards or downwards, from the left or the right). With `x` and `y` the light bursts out of that point instead |
| `inset` | another clip on a screen in this scene, and a camera that moves back from it: `file`, `start`, `x`, `y`, `w`, `h`, `lean`, `near`, `from`, `to`, `back`, `end` |

**`labels`**: digits made of thread. `text`, `from`, `to`, `x` (middle), `y` (top), `height`, `gold`, and `line` true if they hang on a thread from edge to edge. Digits only. Put a year where nobody's face is.

## A scene made of thread

`generate_video_batch` can turn a finished scene into thread, in perfect step with the original. It costs the seconds of the scene once more, so do it for one or two scenes and not for eleven.

```json
{"index": 4, "params": {"model": "muse_video_2_0", "mode": "video_edit", "duration": 8, "aspect_ratio": "3:4",
  "medias": [{"value": "<job id of the scene>", "role": "video_references"}], "prompt": "…"}}
```

This prompt worked eleven times out of eleven, in silver for the past and in gold for the future:

> Edit this video. Turn the whole moving picture into a weaving of glowing silver spider thread. Every figure, every thing and every outline is now drawn only with fine, shining, silver-white threads, like delicate glowing embroidery in a spider's web. Between the threads there is only a deep midnight-blue night sky with a few tiny stars. A few long, fine web threads run from the picture to its edges. There are no other colours, only silver-white and midnight blue. Everything stays in exactly the same place and has exactly the same size as in the original video in every single frame: the same framing, the same camera movement, the same figures and the same movements. No text, letters or numbers. No sound.

## Tests

`python3 -m unittest test_weave` for the driver; with `SYL_LOOM=1` in front it also builds the loom and runs its own tests.
