---
name: syl-films
description: Make, change or rebuild an animated film of Syl with her friends Cutesy Cute and Cool Jacker, for children, on Higgsfield's Muse model. Use for "make a Syl film", "a new video with Syl", "the next story with the dragon and the wolf", "change the dogs film", "where are Syl's films", and for anything in the folder films/.
---

# Syl's films

Six films were made this way. Everything that was learned is in `films/`, and a new film should start from it, not from zero.

1. **Read `films/GUIDE.md` from the first line to the last before you do anything else.** Then `films/CAST.md` and `films/MUSIC.md`, and look through `films/loyal-dogs/scenes.py` and `edit.py`, the complete example.
2. Run `python3 films/kit/setup.py`. If something is missing, it says how to get it. Without the private studio, Syl would greet made-up children: do not film like that.
3. Follow the guide step by step. Tell the user the expected credits before you spend any, and ask before you go over them.

Three things that must never happen:

- The children's names, their voices or pictures, the films or the raw clips in git, in a commit message or in a file name. This repository is public. Write `{child1}` and `{child2}`. (The only clips in git are the short ones on the pages of Cutesy Cute and Cool Jacker: nobody speaks in them, and `films/kit/safe.py` listens to every one.)
- The draft release `syl-films` published.
- A film handed over without having looked at every second of it as pictures, or without saying that nobody has listened to it yet.

`docs/VIDEO.md` is about something else: the short loops of Syl for the app, made with Runway, in an earlier look.
