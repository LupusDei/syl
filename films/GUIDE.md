# How to make a film of Syl

For an agent who has never made one. Everything here was learned on six finished films. Follow it from top to bottom, and the seventh will be as good.

A film is an upright animated story of about 90 seconds (834x1112, 24 pictures a second, sound at −16 LUFS) for children of three to six. Syl greets them by name, tells a small story with her friends, and says goodbye by name. It costs about **120 credits** on Higgsfield. Nothing in it is filmed twice unless it has to be.

**You need:** this repository, a shell, and the Higgsfield connector: tools whose names end in `generate_video_batch`, `jobs_wait`, `media_upload`, `sandbox_exec` and so on. The part before that differs from machine to machine, and they may have to be loaded first (`ToolSearch`). If there are none, stop and tell the user: the connector is added at claude.ai under Settings, Connectors, and Claude Code has to be signed in with that account.

## The ten rules

1. **Say what it will cost before you spend anything, and ask before you go over it.** (Step 1)
2. **The children's names are private.** Write `{child1}` and `{child2}`. The real names go only into the words Syl speaks: never into git, a commit message, a file name, a title or the `context` of a tool call. (Step 12)
3. Most of the story is told off screen, in one cheap recording. Syl speaks on camera in two or three scenes. (Step 5)
4. Every scene: who is there, how many, one main action, what one hears. (Step 3)
5. Send a picture for everybody who is in a scene, and none that shows somebody who is not. (Step 3)
6. One take of every scene. Film again only what the edit cannot save. (Step 7)
7. Calm lines sound like Syl. Laughing or excited lines become a squeal. (Step 5)
8. Look at every take and at the whole film as picture sheets. The words can be checked by a program, the pictures only by you. (Steps 7 and 10)
9. No transition may touch a word. (Step 8)
10. You cannot hear. Say so, and name the seconds at which the user should listen. (Step 11)

## 0. Once on every machine

```bash
python3 films/kit/setup.py
```

It names everything that is missing and how to get it. `python3 films/kit/setup.py get` brings the private studio (names, voice samples, music, upload ids) and the speech model. That needs `gh auth login` with the account that owns the repository; ask the user to do that, never ask for a token. Then run the tests (a few seconds):

```bash
python3 films/kit/test.py
```

Without the studio everything still runs, but the films would greet the made-up children of `names.example.json`. Never film like that.

## 1. The order, and what it costs

Read the user's words twice and write down every single thing they ask for. Each of them has to be in the film. What they leave open you decide yourself: these films are a surprise for the children, and the user likes to be told rather than asked.

| For 90 seconds | Credits |
|---|---|
| About 15 scenes, together 95 to 100 seconds | 95–100 |
| New pictures, 4 to 6 orders | 5–9 |
| Off-screen voice, one recording, about 1,000 characters | 5–6 |
| Reserve: one scene and one line again | 7–8 |
| Music from the library | 0 |
| **Together** | **about 120** |

One second of film costs one credit, also when it ends up on the floor. New music costs 0.15 a second. For another length: order about a tenth more seconds than the film will have, and write about 110 words a minute. One minute costs about 80, two minutes about 155, four and a half about 350. As soon as `scenes.py` is filled in, `prompts.py` adds everything up.

Then say it in one message and start, for example: "It will be about … . I expect about 115 credits and will ask before I go over 120." The user once got a bill of 462 for 90 seconds, because nobody had said it before and because the narration had been filmed (120) and eleven scenes had been made twice for an effect (83). Both can be avoided.

`balance` says how many credits there are. Afterwards compare with the real cost: `transactions` with `size` 100 has a line for every job.

## 2. The story

Write it down before you draw anything: what one sees, what one hears, how long.

**The shape that works in 90 seconds** (the dogs film):

| Second | Beat | What for |
|---|---|---|
| 0–7 | Hello with a riddle: "guess who is always happy to see us?" | the names, a question, a surprise |
| 7–24 | Three quick introductions, the third one is the joke | everybody is known and loved |
| 24–40 | It turns: they are left alone. The music stops. They wait. "And wait. And wait." | a feeling a small child knows |
| 40–50 | Release: they are home! | the biggest joy right after the quiet |
| 50–69 | Three little gags, each with a twist | love, shown and not explained |
| 69–82 | One quiet, tender scene, then one sentence that says it all | "That is what loyal means." |
| 82–90 | Goodbye with a promise, and the running gag one last time | the names, and a laugh |

**The words**

- About 165 words for 90 seconds, and in no stretch of 15 seconds more than about 35 (the dogs film has 39 once, near the end, and that is the most). Sentences of three to nine words. A child of four knows every word.
- The words do not describe the picture. They leave the joke to it: "When it rains, Button keeps Cutesy Cute dry. And Button?" One sees her soaking wet. "All wet."
- Repeat, and change it the third time. Use sounds: woof, ding, shake, shake, shake.
- One lesson at most, one plain sentence, said once, after it has been lived.
- Numbers as words. No digits, no brand names, nothing frightening that is not comforted a few seconds later.
- The names only in the first and the last scene. In between the story belongs to every child.
- If you say something about the real world, look it up first.

**The pictures** (what this video model is good at)

- Bodies that say everything: ears that sink, a tail that stops, somebody who turns his back.
- One gag with two or three steps. Somebody is gone and comes back. Something is much too long, too heavy, too small.
- Animals that run, hug, lick, sleep. Weather. Sparkles. A slow camera. A look into the lens.

## 3. The scenes

```bash
python3 films/kit/new.py brave-little-boat "Syl and the Brave Little Boat"
cd films/brave-little-boat
```

makes a folder with `scenes.py` and `edit.py`. Fill in `scenes.py`: every field is explained there. [`loyal-dogs/scenes.py`](loyal-dogs/scenes.py) is a whole film that worked; take its sentences wherever they fit. [`CAST.md`](CAST.md) says who is who, and `kit/cast.py` which pictures there are. Then:

```bash
python3 ../kit/prompts.py            # checks the rules, prints the cost of the whole film
python3 ../kit/prompts.py show 4     # one prompt as the model reads it (only the names are hidden)
python3 ../kit/plan.py               # a first draft of edit.py, before anything is filmed: does every line fit its scene?
```

The kit puts the parts of a prompt together in the order that works: what every picture shows, "keep them as they are", how many of each there are, the action, the words or "Nobody speaks", the sounds, "No background music", the style. You write only the action, the sounds, the line and how it is said.

For the draft in `edit.py` guess the length of the off-screen lines: 0.4 seconds a word, and the pauses.

**How to write the action**

- Begin with "One continuous shot", its mood, and the place: "One continuous, funny shot in the clouds from {CN}, seen exactly from the side."
- Say where the camera is and what it does. "The camera stands still" is a good default.
- Say where everybody is **in the picture**, and how large. Keep Cool Jacker on the left and Cutesy Cute on the right.
- Then what happens, in order: At first … Then … Right after her question … At the end …
- End with who is not there: "Nobody else is there." or "There is always only one spider and only one dog."
- 100 to 170 words, whether the scene has five seconds or nine. Longer ones lose something on the way.

**What works, with an example in `loyal-dogs/scenes.py`**

| You want | Write it like this | Scene |
|---|---|---|
| Syl speaks to the children | framed like {DUO}, from the waist up, facing the viewer; calm line; a small surprise during it | 1, 15 |
| An exact beginning | make a picture of it, then "opens exactly on the scene in {SOCKS} and keeps it" | 7, 14 |
| Syl without her friends | send `SOLO`, "nobody sits on her shoulders" | 9, 13 |
| Narration over Syl | "Her lips stay closed the whole time." | 13 |
| Seen through the children's eyes | "seen through the eyes of someone who is just coming home" | 5, 8 |
| Something is too long | side view, still camera, it comes in at one edge and does not end | 4 |
| Gone and back again | he walks behind a cloud hill and steps out again; "always only one spider" | 10 |
| Two together | a picture of the two side by side fixes their sizes | 3, 11 |
| The scene ends on a transition | he licks right across the lens; the edit covers it with the colour of a tongue | 8, 15 |

**What goes wrong, and what to write instead**

| It happens | So |
|---|---|
| A second spider, a second wizard | the kit counts everybody; do not send two pictures of one figure in different clothes |
| The unicorn sits there although she should not | she is in the picture of Syl that you sent; send `SOLO` |
| Animals or a silent Syl move their lips with the narration | never put narration into the scene; "All mouths stay closed" |
| Breath on glass becomes smoke | "The glass and the air stay perfectly clear the whole time" |
| A small new thing gets lost in a wide shot | show it large, alone, or give it a picture |
| Hands turn into human skin or paddles | send `HAND`, say "glowing pale blue-white skin, midnight-blue velvet sleeves" |
| Somebody changes clothes or shape and one sees the change | cover it: a cocoon, a cloud of sparkles, a flash of light, and say on which word it bursts |
| More than three equal things to count | make an opening picture in which they are already right |
| The first word is cut off | the kit asks for one quiet second before she speaks; leave it in |
| They walk away and never get farther | cut earlier, or let the camera glide |
| Feathers on the unicorn, round cheeks on the wolf | their marks are in `kit/cast.py`; repeat them in the action |
| Letters, numbers, signs in the picture | never ask for any; put them in with the edit if you must |

**If a scene is refused** (status `nsfw` or `ip_detected`; the credits come back): do not reword it to slip past the filter. Change what happens, or do without, and tell the user. It happened with Syl in a dress made of galaxies while she was changing, and with Syl on the screen of a tablet.

## 4. New pictures

Everybody and everything that is seen more than once needs a picture; so does an exact opening. Look into `cast/` and `kit/cast.py` first: often it is there. Cutesy Cute and Cool Jacker have pages of their own, with their moods, costumes and clips, and with what goes wrong with them: [`cast/cutesy-cute`](cast/cutesy-cute/README.md), [`cast/cool-jacker`](cast/cool-jacker/README.md).

Write the order into `ORDERS` in `scenes.py` ([`loyal-dogs/scenes.py`](loyal-dogs/scenes.py) has one), with the short names of the pictures it should look at in `references`. Then

```bash
python3 ../kit/prompts.py pictures       # or: pictures 2
```

prints everything for `generate_image_batch`, upload ids included.

- The prompt calls the references "reference picture 1", "reference picture 2" …, in the order in which `references` names them. Send known figures along, so that they stay themselves.
- `use_case`: `characters` for figures, `film_story` for an opening picture with figures, `edit` to change a picture, `places` for empty places. 1.5 credits each, places 0.75.
- A single picture that was just made needs no upload before it is used: enter its job id in the film's `ids.json` (`{"BOAT": "<job id>"}`). A sheet has to be cut and uploaded first.
- Four figures on one sheet, or two upright halves in one picture of 3:2, cost the same as one. `picture.py` cuts them apart.
- Ask for the same style in the same words: "Polished, softly glowing 3D animated family-film style". [`PICTURES.md`](PICTURES.md) has whole prompts that worked: figures, things, a place, two friends side by side, somebody taken out, a new look, a dress.
- Look at the result before you use it: legs, eyes, sizes, and that nobody is there twice.

```bash
python3 ../kit/transfer.py fetch sheet=<job id>                      # brings it to pictures/sheet.png
python3 ../kit/picture.py socks,sleep=pictures/sheet.png             # two halves as light JPEGs; boat=... for one picture, a,b,c,d=... for four
```

Enter them in `PICTURES` in `scenes.py`, then send them:

```bash
python3 ../kit/transfer.py wanted        # prints what to give to media_upload
python3 ../kit/transfer.py send          # after media_upload; sends the files and remembers their ids
```

and call `media_confirm` with what `send` prints. The big sheet itself does not belong into git; delete it when the parts are good.

## 5. Her voice

**Off screen** (most of the film): fill in `NARRATION` in `scenes.py`, all lines in one recording.

```bash
python3 ../kit/prompts.py narration
```

prints everything for `estimate_audio_cost`. Its answer has a `quote_ref`; `generate_audio_batch` with `{"requests": [{"index": 1, "params": {"ref": "quote:…"}}]}` orders exactly that. About 5 credits.

- The whole text is paid for, directions too. One or two words before a line are enough: "Slowly", "Tenderly".
- No "amused", "excited", "laughing": her voice jumps up. If a line must be happy, ask for "a quiet smile".
- Write pauses as "..." and full stops. Then you can cut the sentence there and spread it over the picture.

Fetch it as `vo_a` (step 6) and check it:

```bash
python3 ../kit/listen.py words clips/vo_a.wav     # is every line there? It sometimes skips one: order that line alone
python3 ../kit/listen.py pitch clips/vo_a.wav     # about 200 Hz. If half of it is above 290, order it again, calmer
python3 ../kit/tone.py                            # as soon as there are scenes with her voice: usually 2 to 8 kHz are 3 to 5 dB too strong
```

`TONE` in `loyal-dogs/edit.py` has a correction that fits this voice model.

**On camera**: the kit sends her voice samples and the sentence that makes the model use them. You only choose words that stay calm. "Yes, yes! I missed you, too!" came out an octave too high; it was recorded off screen instead and laid under the laughing picture (`REPAIRS` in `loyal-dogs/edit.py`, `s9_r`).

## 6. Filming

The model is `muse_video_2_0`: 4 to 30 whole seconds, with sound, 720x960, up to 20 pictures and 5 voice samples as references (more than nine together was never needed). At most eight jobs may run at once. A scene takes one to two minutes.

```bash
python3 ../kit/prompts.py write b1.json 1 2 3 4 5 6 7 8
```

writes `out/b1.json` and `out/b1.zip`. The requests are long, so do not copy them by hand:

1. `media_upload` with `{"files": [{"filename": "b1.zip", "content_type": "application/zip"}]}`
2. `python3 ../kit/transfer.py send b1.zip=out/b1.zip`
3. `media_confirm` as it says. The answer of `media_upload` also has the `url` of the file.
4. `sandbox_exec`: `mkdir -p ~/film && cd ~/film && curl -sfo b1.zip '<url>' && python3 -m zipfile -e b1.zip .`
5. `generate_video_batch` with `{"requests": {"ref": "sandbox:~/film/b1.json#/requests"}, "context": "First eight scenes of a gentle children's film."}`
6. `jobs_wait` with the `wait_args` of the answer, again and again, until all are completed. It waits 15 seconds at most. The offer to call `show_generations` can be ignored: it only draws a panel for the user.
7. `python3 ../kit/transfer.py takes a` brings every finished scene home as `clips/s1_a.mp4`, `clips/s2_a.mp4`, …

If an answer has `unlim_choice` instead of jobs, nothing was ordered: it asks with which balance to pay. That is the user's decision.

Start the second batch as soon as places are free. Without `sandbox_exec`, give the contents of `out/b1.json` to `generate_video_batch` directly.

Order the narration first and film while it is being made: the edit needs both. `transfer.py fetch vo_a=<job id>` brings single results.

## 7. Looking at the takes

```bash
python3 ../kit/takes.py clips/s*_a.mp4
```

checks words, names, pitch and length, finds words in scenes in which nobody should speak, and makes a sheet of every take, two pictures a second. **Read every sheet** and compare it with what you asked for: Who is there? How many legs, hands, tails? Same face, same collar, same sizes as before? What appears out of nothing? Note the second at which things happen; you need them for the edit. The first picture of a sheet shows exactly its first second, and the output says at which second every row begins. `look.py part clips/s4_a.mp4 2.5 4` shows a doubtful moment large.

A name counts as heard if the recogniser writes one of the spellings in `names.json`. If a take is clearly right and written in a new way, add that spelling. Never lower the limits.

Before you film a scene again (its seconds cost the same again), ask what the edit can do: begin later, end earlier, cover it with a wipe, play a second at another place, borrow a sound. Film again when the story is not told, somebody is wrong or doubled, or something is ugly or frightening. Change what you wrote; the same words bring the same mistake. Write it into a new file (`prompts.py write b3.json 6`), send that like the others, then `transfer.py takes b 6`. It says so if the new take is not finished yet.

Small glitches may stay. This model has them, the user knows it and wants to hear about each of them.

## 8. The edit

Everything is in the tables of `edit.py`. [`loyal-dogs/edit.py`](loyal-dogs/edit.py) uses all of them.

```bash
python3 ../kit/listen.py lines clips/vo_a.wav     # rows for OVER, only the place in the film is missing
python3 ../kit/listen.py lines clips/s1_a.mp4     # rows for SPOKEN
python3 ../kit/listen.py curve clips/s1_a.mp4 4 6 # every 50 ms: where exactly does the word end, the bark begin?
python3 ../kit/listen.py hits clips/s2_a.mp4 0 5  # barks, knocks, claps
python3 ../kit/plan.py                            # what is wrong, and at which second every line lands
python3 ../kit/build.py out/film.mp4 sound        # only the sound, in seconds: out/film-sound.mp4
python3 ../kit/build.py out/film.mp4              # the film, in half a minute
```

The rows that `lines` prints are cut at the pauses. Join two if a pause lies inside a sentence, drop the ones without words (a bark, a breath), and look at the ends with `curve`.

- `TABLE`: which take when, from which of its seconds, and how it comes in. Four to seven seconds a scene. A take may stand there more than once.
- `SPOKEN`: her words on camera. The kit checks that none is cut and that she is seen before she is heard, and brings them to the level of all the others.
- `OVER`: her words off screen. Cut sentences apart and give every half its own place: `("s12_a", 0.17)` is 0.17 seconds after that scene begins. Then the line stays with its scene when you move things around. Effects and music can hang on scenes and moments in the same way. An off-screen line may run on over a cut or a soft fade; her words on camera never touch a change of any kind.
- `MOMENTS`: what happens when. Name what matters; the music and your tests hold on to these names.
- `MUSIC`, `EFFECTS`, `SCENE` (dB for the own sounds of a scene), `LIFT`, `TONE`, `REPAIRS`: when you need them.

**Rhythm**

- Word and sight answer each other. "This is Comet." Woof! "He is my best friend." What she names is already there, by a quarter of a second.
- After a joke, half a second to a second of nothing.
- The big moments fall exactly on a beat of the music: the paw print where the piece opens up, the last beat before the silence on "we have to go out", its return on the leap. (120 beats a minute: every half second.) The other changes follow the words and the picture.
- The tempo may change where the music is silent. The dogs film goes from 120 to 68 there, and back again.
- A sentence ends after its last "s", not at its last loud moment. `plan.py` complains if it is cut.

**How a scene comes in**

| | When |
|---|---|
| `cut` | the default, and always for comedy |
| `fade` 0.4–0.5 s | quiet scenes, time passes |
| `paw`, `star`, `starburst` 0.6–0.75 s | a new chapter, twice in a film at most, with `light.wav` under it |
| `lick` 0.3 s | after a lick across the lens; its middle must be the moment when the tongue covers it |
| `starlight` 0.4 s, `violet` | back to Syl, magic |
| `dip` 0.5–0.8 s | between two scenes of the same person. A dissolve would give her four eyes |

New ones are formulas in `kit/join.py`. Do not use `st()` and `ld()` in them: ffmpeg's threads share that memory, and the picture gets speckles.

**Repairs** (`REPAIRS`, explained in `kit/repair.py`): a new sound for a take, a word borrowed from another scene, a last moment played back and forth once more so that somebody wags a little longer. The two names in a goodbye like to run together ("I love …"); take them from the hello, with a pause between them. If she pauses too long on camera, do not cut inside the shot, or her face jumps: let these pictures run twice as fast (ffmpeg: `setpts=0.5*PTS`, `atempo=2`) and save the result as a clip of its own. A repaired take is always called `s4_r`: every other letter is a take that was filmed and paid for, and the kit never writes over those.

## 9. Music

[`MUSIC.md`](MUSIC.md) lists the library with every tempo, key and turning point. Take it from there; it is free and already matched.

- One bed for the whole film, cut from two or three pieces of the same tempo. Never the same passage twice.
- Silence is the strongest sound: stop the music when they are left alone, and let it burst in again with the joy. On a beat, on the picture.
- The last chord falls on the last gag or on the last word, and rings out.
- End a passage where the piece is at home ("Where a piece is at home" in `MUSIC.md`; `listen.py chords` for new music), or let a sound or a word cover its end.
- The theme `bed_a.mp3` for the tender moment near the end ties the films together.
- The kit keeps the music under the voice. If `verify.py` measures less than 10 dB between them, make that section quieter, not the voice louder. `balance.py out/film.mp4` shows the distance for every sentence.

## 10. The last inspection

```bash
python3 ../kit/verify.py out/film.mp4
```

measures everything a machine can measure and makes two kinds of sheets: one picture a second of the whole film, and six pictures around every change of scene. **Read all of them.** `LOOK` means that you have to find out: a "click" is usually a hard consonant (`listen.py curve` shows it), a black picture may be your own `dip`. At a `cut` two pictures show both scenes at once; that is how the kit cuts, and nobody sees it.

Then watch the film in your mind from the beginning, as a child of four, and as the user who asked for it: Is everything there that they asked for? Is every joke understood without the words? Does anything come too fast? Mend it now. Then write tests for what matters in this story (`test_film.py`; the dogs film shows how), and run `python3 films/kit/test.py`.

## 11. Handing it over

1. Send the film itself (`SendUserFile`, if there is such a tool), not only its place. `python3 ../kit/mix.py out/film.mp4` prints the file to send: the film, or a lighter copy if it is larger than 29 MB.
2. Tell the user, in this order and in plain words: what it is, what it cost against what you said, every glitch with its second, what you invented yourself (names above all), and that nobody has listened to it, with the two or three seconds at which they should.
3. Fill in the film's `README.md`. `python3 ../kit/look.py poster out/film.mp4 12.5` makes its small picture; put it into the table in [`README.md`](README.md). Add the story to "What has been told so far" in `CAST.md`, and what you learned to this guide. If somebody new will come back, see "Somebody new" there.
4. Run `python3 ../kit/test.py` once more: its last line says whether anything private is in the files that git would publish. Commit `scenes.py`, `edit.py`, `test_film.py`, `README.md`, the poster and the light pictures by name, never with `git add -A`. Ask before you push.
5. Add the script to `private/scripts.md`. Then `python3 ../kit/keep.py out/film.mp4` puts the film, its raw clips and the renewed studio on the private shelf, for every other machine.

So far no film had a beads issue. If you think that one is needed, ask the user.

## 12. Private things

This repository is public. Syl says the names of real children aloud in every film.

- Films, raw clips, names, voice samples and music live in `films/private/`, `films/*/clips/` and in a **draft** release called `syl-films`. Git ignores the folders; never force-add them. A draft can be seen only by people who may write to the repository. **Never publish it**, and never make a copy of its files somewhere public.
- In every text write `{child1}`, `{child2}` or "the children". `python3 films/kit/safe.py` looks for names, account numbers and hidden notes in pictures; it cannot look into commit messages.
- The web addresses of results and uploads contain the user's account number. Nobody can guess them, but they are not locked either: whoever has one can see the clip, or read the names in `b1.zip`. Never pass one on, and never commit one, nor `ids.json`.
- Pictures that contain a real person or a screenshot of the user's phone stay out of git.

## 13. Changing a finished film

"Make the rain in the dogs film a second longer." Most wishes like this cost nothing: everything that was filmed is kept.

```bash
python3 films/kit/setup.py get loyal-dogs                # its raw clips
python3 films/kit/setup.py get syl-loyal-dogs.mp4        # the finished film, to compare
cd films/loyal-dogs
python3 ../kit/build.py out/film.mp4                     # first unchanged
python3 ../kit/same.py ../private/films/syl-loyal-dogs.mp4 out/film.mp4
```

If `same.py` says that picture and sound are the same, this machine has everything, and every later difference is yours. Now change the tables, build, and compare again: `same.py` names the second from which on the picture differs, and from which on it is the same again. Only your scene should lie in between. Then do the whole of step 10.

**A scene longer or shorter.** Move the scenes after it in `TABLE`, and `END`, by the same amount, in whole beats; lines, effects and music that hang on scenes move along. The piece of music that runs under the change needs its extra seconds, too, and still has to end on a beat.

**If the take has no more pictures**, let a movement that repeats run once more. `look.py loop clips/s11_a.mp4 5.75` finds the earlier moment that looks most like the last one. A second row of the same take in `TABLE` goes on from there, with a `fade` of 0.17 seconds. `again` in `REPAIRS` plays the last pictures backwards instead: good for a wagging tail, wrong where rain, snow or smoke falls, because it would rise; and the take's own sound ends there. Or film what happens next (step 14, "A scene that goes on").

**Another word** costs one credit: order that line alone, as `vo_b`, `vo_c` …, and cut it in.

**On the shelf** `keep.py` never replaces another version unasked. Ask the user whether to keep both (`keep.py out/film.mp4 longer`) or only the new one (`keep.py out/film.mp4 replace`). Git holds the newest tables of a film; the older ones are in its history.

Films 1 to 5 were made before this kit. `setup.py get golden-rule` puts everything they were made of into `private/making-of/golden-rule`, and the `README.md` there says how to build them.

## 14. For special occasions

**The same scene in another material.** A finished scene can be turned into glowing thread, gold or paper, in exactly the same movement: `mode: "video_edit"`, the job id of the scene as `video_references`, the same `duration`, and a prompt that begins "Edit this video. Turn the whole moving picture into …" and ends "Everything stays in exactly the same place and has exactly the same size as in the original video in every single frame." It costs the seconds again. Two scenes that are the same except for the material can be wiped into each other at any point.

**A scene that goes on.** `mode: "video_extend"` with the job id of a finished scene as `video_references` films what happens next, with the same figures in the same place, and returns only the new part. Good when a moment deserves more time than you ordered; look closely at the seam.

**Dressing up.** Make a sheet of the new look by editing the sheet of the old one, so that poses stay the same. Send both. Let the change happen inside something that covers it, on the word that names it. Syl changes best if a ribbon of light winds up around a dress that is complete at every moment, or if she already wears the new one in the first picture. Look at every single picture of the change.

**Drawing into the film.** Threads that run on a web, a ribbon of light, years that appear: [`extras/loom`](extras/loom/) draws them over a finished picture (Swift, macOS only). Do not lay an extra Cool Jacker on top: he is in nearly every scene, and then there are two of him.

**A tune that everybody knows.** Music models cannot play one. [`extras/auld_lang_syne.py`](extras/auld_lang_syne.py) plays it note by note, with a music box, bells and strings.

**Syl on a screen.** The picture model refuses her there. Film an empty screen, and put one of her own scenes on it in the edit.

**A long film** (four minutes and more): the same steps, in chapters of about one minute, each with its own piece of music on the same tempo. Draw one picture of every important scene first and show them to the user.

## 15. When something breaks

| | |
|---|---|
| ffmpeg never ends | somewhere a plain `apad,atrim`. Always `apad=whole_dur=N,atrim=0:N` and `-t N`. Stop it with `kill -9` and check that it is gone |
| "No answer of media_upload mentions …" | the names you gave to `media_upload` and to `transfer.py send` differ, or another program than Claude Code runs you: save the answer as a file and use `SYL_RECORD=answer.json` |
| An upload is answered with 403 | the address is older than a day, or the file was sent before. Call `media_upload` again |
| A result is not found | `jobs_wait` has to say `completed` in this session first. Filmed in another session: `SYL_RECORD=<its .jsonl under ~/.claude/projects>` in front of the command |
| A picture or voice id is not accepted | another Higgsfield account. Remove its line from `private/ids.json`, then `transfer.py wanted` and `send` |
| "Rate limit reached: max 8 concurrent jobs" | wait for one to end, send the rest again |
| whisper hears "Thank you for watching" | it invents that in silence. Look with `listen.py curve` whether there is a voice at all |
| Two takes of Syl sound different | compare `listen.py pitch`; within 190 to 230 Hz nobody notices |
