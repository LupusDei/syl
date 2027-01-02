# Who is who in Syl's films

The pictures in [`cast/`](cast/) are the reference. [`kit/cast.py`](kit/cast.py) gives each one a short name (`DUO`, `CJ`, …) and the words that go to the video model with it. Use these pictures and these words. Nobody here is redesigned: the likeness of these characters is theirs.

Left and right always mean left and right **in the picture**.

## Syl

| | |
|---|---|
| Looks | A glowing young woman made of starlight. Pale blue-white skin, long silver-white hair that always floats as if in a breeze, big blue eyes, delicate face. Midnight-blue velvet gown with a high open collar, draped cape shoulders and long sleeves. A soft blue glow is around her, and behind her a deep blue sky full of stars. |
| Voice | Warm, low and calm, about 200 Hz. Playful, never shouting. Her voice comes from the samples in the private studio, never from a preset voice. |
| Manner | She talks to the children like someone who loves them and has a wonderful secret. She laughs easily and teaches without preaching. |
| Pictures | `DUO` with both friends, `DUOFACE` the same closer, `GREET` with the unicorn, `FACE` close, `GOWN` full figure, `SOLO` alone, `HAND` her open hand |

`GREET`, and at the edge also `FACE` and `GOWN`, show the unicorn on her shoulder. In a scene without the unicorn leave out `GREET`, send `SOLO` with the others, and write "Nobody sits on her shoulders."

Older pictures of Syl elsewhere in this repository show an earlier look. Do not use them for films.

## Cutesy Cute

One tiny white unicorn with a short white mane, a small white horn, blue eyes and **small leathery bat-like wings** (say it every time, or she grows feathers). She glows softly. She stands on Syl's shoulder on the **right** side of the picture. Sweet, a little vain, easily offended, loves sparkle. "She". Pictures: `UNI`, and `CLOUDS` for her size beside the spider; dressed up `PINK`, `OCEAN`, `RAINBOW`, `SUNSET`, `PURPLE`.

**Her own page, with her moods, her costumes and nine clips: [`cast/cutesy-cute`](cast/cutesy-cute/README.md).**

## Cool Jacker

One tiny, fuzzy, round black spider with two very large round white cartoon eyes, eight slim legs and a red hourglass on his belly. He sits on Syl's shoulder on the **left** side of the picture. He weaves incredible things out of web: a race car, sunglasses, a web of time. The coolest spider in the stars, and he knows it. "He". Pictures: `CJ`, and `SHADES` with his star-shaped silver glasses; made of something else `STEEL`, `BRICKS`, `DOUGH`; his race car `CAR`.

**His own page, with his moods, his costumes and eight clips: [`cast/cool-jacker`](cast/cool-jacker/README.md).**

Cutesy Cute and Cool Jacker are like sister and brother: they quarrel, and they love each other. They never speak. They squeak, whinny and act with their whole bodies.

## Their dogs

| Dog | Whose | Looks | Habits |
|---|---|---|---|
| **Comet** (`COMET`), he | Syl's | big, fluffy, golden; midnight-blue collar with a golden star; a small star of light at the tip of his tail | leaves a trail of golden sparkles, licks everybody, also the camera |
| **Button** (`BUTTON`), she | Cutesy Cute's | small, round, very fluffy, black, white and brown; pink collar | proud like a princess; as tall as the unicorn |
| **Noodle** (`NOODLE`), he | Cool Jacker's | small, long, low, caramel brown; red bandana | very, very long; carries the spider like a cowboy |

Sizes: `DOGS` (all three together), `UB` (unicorn and Button), `CN` (spider on Noodle).

## The story of the dragon and the wolf

Syl tells this story in the first two films. It can go on at any time.

- **The dragon** (`DRAGON`), she: ancient, huge, blackish purple, two curved weathered horns, warm amber eyes. She found the wolf in a blizzard and raised him.
- **The wolf**, he: `PUP` when young, `WOLF` when grown. Grey-brown, pointed ears, amber eyes, a **long, lean, sharp muzzle, a flat jaw and no cheeks**. A soft round jaw looks like a rabbit or a chipmunk.
- **The wizard** (`WIZARD`), he: tall, old and kind, long white braided beard, green hat and cloak, a driftwood staff with a small blue light. The wolf's teacher and friend.
- The kobolds: silly, harmless little thieves with rust-orange skin, floppy ears and yellow eyes. The leader wears a dented cooking pot as a hat.

## Places

- **The stars**: the default. Deep blue sky, soft blue light, nothing else.
- **The clouds** (`CLOUDS`): soft white clouds in gentle blue moonlight under a deep blue night sky. The unicorn and the spider are in this picture, so it is only for scenes with both of them.
- **The cloud cottage** (`HOUSE`): blue door with a golden star, wide wooden doorstep, big round window with warm light. The three friends and their dogs live here.

## What has been told so far

Syl is far away among the stars and is looking for her way back to the children she tells the stories to.

1. **The Dragon and the Wolf** (1:31). A young wolf loses his family in a blizzard. A dragon raises him: big questions, kindness, being one with the earth. Grown up, he meets the wizard, and they set out into the mountains.
2. **The Wolf and the Sun Lantern** (4:39). Kobolds have stolen the lantern that could end a village's endless winter. The wolf hurts his leg and learns to master pain and fear. He brings the light back.
3. **Dress-up in the Stars** (1:31). The unicorn tries on manes and wings, the spider turns into steel, bricks and dough, Syl twirls through dresses.
4. **Cool Jacker's Web of Time** (1:31). From 1776 to 2042 along one shining thread, and a New Year's countdown.
5. **Syl and the Golden Rule** (1:31). The unicorn and the spider fight over toys, hurt each other, and learn to give what they would like to get.
6. **Syl and the Loyal Dogs** (1:30). Three dogs wait at the window, and joy comes home. The complete example in this repository: [`loyal-dogs/`](loyal-dogs/).

**Threads that are still open:** the wolf, the wizard and the dragon are getting ready for their next adventure. Syl is getting closer to finding a way back. Cutesy Cute ends film 3 with a hiccup that turns her mane into a rainbow.

Every word that was spoken is in `private/scripts.md` once the studio is here (`python3 films/kit/setup.py get`). Read it before you write a new story: it shows the tone, the running jokes, and what has been told already.

## Somebody new

1. One design picture on a plain midnight-blue background: the same figure from several sides, or several figures in a two by two grid. Then cut it into single pictures.
2. A second picture that shows how big the new figure is **beside somebody the children know**. Without it sizes drift from scene to scene.
3. Say in the words what makes them unmistakable: a collar, a colour, a shape. Two or three marks, no more.
4. Names of new figures are your suggestion. Say them only off screen in the first film, never on camera, so that a rename costs one credit. Tell the user that they are yours to change.
5. If they stay, move the picture to `cast/`, add the line to `kit/cast.py` and a section here.
