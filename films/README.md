# Syl's films

Small animated films in which Syl and her two friends tell a story to children who are waiting for her. They are upright, made for a phone, and everything in them was made with this folder: a story, a video model, one recorded voice, a small library of music, and the tools that cut it all together.

| | | |
|:--:|:--:|:--:|
| ![](posters/dragon-and-wolf.jpg) | ![](posters/sun-lantern.jpg) | ![](posters/dress-up.jpg) |
| **1. The Dragon and the Wolf** (1:31)<br>A dragon raises a lost young wolf. | **2. The Wolf and the Sun Lantern** (4:39)<br>He masters his pain and brings back the light. | **3. Dress-up in the Stars** (1:31)<br>Rainbow manes, a spider of bricks, a cupcake dress. |
| ![](posters/web-of-time.jpg) | ![](posters/golden-rule.jpg) | ![](posters/loyal-dogs.jpg) |
| **4. Cool Jacker's Web of Time** (1:31)<br>From 1776 to 2042 on one thread. | **5. Syl and the Golden Rule** (1:31)<br>A sister, a brother, and one toy car. | **6. Syl and the Loyal Dogs** (1:30)<br>Who is always happy to see us? |

## Where the films are

Not in the files of this repository, because the repository is public and Syl says the names of real children aloud in every film. (The short clips on the pages of Cutesy Cute and Cool Jacker are here: nobody speaks in them.) They lie in a **draft release** called *Syl films*. Only people who may write to this repository can see it, when they are signed in.

- In the browser: open [Releases](https://github.com/LupusDei/syl/releases) and look for *Syl films*, marked as a draft.
- On a computer: `python3 films/kit/setup.py get films` puts them into `films/private/films` (`get syl-loyal-dogs.mp4` only one of them, `list` shows what there is).

**Never press "Publish release" on it.** That one click would show everything in it to the whole world.

## Make a new one, on any machine

1. Install Claude Code, Python 3.9 or newer, `git`, `gh`, `ffmpeg` and `whisper-cpp`. On a Mac: `brew install gh ffmpeg whisper-cpp`.
2. Sign in to GitHub with the owner's account and get the repository:

   ```bash
   gh auth login
   gh repo clone LupusDei/syl
   ```

3. Sign in to Claude Code with the Claude account that has the Higgsfield connector (not with an API key: then connectors are left out). `/mcp` shows whether Higgsfield is there.
4. Start Claude Code in the folder `syl` and say what you want:

   > Make a new Syl film, 90 seconds: …

The agent finds [`GUIDE.md`](GUIDE.md) by itself, fetches the names, the voice and the music, tells you what the film will cost, and starts. 90 seconds cost about 120 Higgsfield credits.

## What is where

| | |
|---|---|
| [`GUIDE.md`](GUIDE.md) | how a film is made, step by step, with everything that was learned |
| [`CAST.md`](CAST.md), [`cast/`](cast/) | who is who, what has been told so far, and the reference pictures |
| [`cast/cutesy-cute/`](cast/cutesy-cute/README.md), [`cast/cool-jacker/`](cast/cool-jacker/README.md) | a page for each of Syl's two friends: looks, moods, costumes, clips |
| [`PICTURES.md`](PICTURES.md) | prompts for new pictures that worked, word for word |
| [`MUSIC.md`](MUSIC.md) | the music library |
| [`kit/`](kit/) | the tools; every one says at its top what it does |
| [`loyal-dogs/`](loyal-dogs/) | film 6 as a complete example: scenes, edit, tests |
| [`template/`](template/) | what a new film starts from |
| [`extras/`](extras/) | webs and light drawn over a film, and a program that plays a known tune |
| `private/` | names, voice, music, films. Only on your machines, never in git |
