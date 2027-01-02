# Picture prompts that worked

Word for word, to copy and change. How to order pictures is step 4 of the [guide](GUIDE.md). They all have the same bones:

1. What the picture is, and how many there are of everything.
2. What each reference picture shows, and that it must stay exactly like that, but without its pose and background.
3. The picture itself: place, light, who stands where, how large, who is as big as whom.
4. Who is **not** there.
5. The style, and no letters.

## New figures, four on one sheet

`characters`, `1:1`, no references, 1.5 credits. The fourth picture shows all of them together: it fixes their sizes. Result: `cast/comet.jpg`, `button.jpg`, `noodle.jpg`, `three-dogs.jpg`.

```text
A design sheet for a gentle children's animated film: four separate pictures in a two by two grid, each on the same plain, softly lit midnight-blue background. It shows three different friendly dogs, each one complete from head to tail, large and centred in its own picture.

Top left: Comet, a very big, fluffy golden retriever with long, silky, warm golden fur, floppy ears, kind dark-brown eyes and a gentle, happy face. He wears a midnight-blue velvet collar with one small golden star. The tip of his big feathery tail glows like a little golden star and leaves a few golden sparkles in the air. He stands, seen from the front and a little from the side.
Top right: Button, a very small, round, extremely fluffy Bernese mountain dog puppy: black fur, white chest, white paws, a white stripe between the eyes, rust-brown cheeks and eyebrows, soft floppy ears and big shiny dark eyes. She wears a soft pink collar with one round pink button. She sits and looks at us.
Bottom left: Noodle, a small, very long and very low dachshund with smooth, light caramel-coloured fur, long floppy ears, very short legs, a thin tail, a long nose and funny, loving dark eyes. He wears a bright red bandana around his neck. He stands sideways, so that we see how long he is, and turns his face to us.
Bottom right: the same three dogs sit close together side by side and look at us, to show how big they are next to each other: Comet is very big, and Button and Noodle are so small that they only reach up to the top of his front legs.

Only the dogs. No other characters, no people, no hands. Polished, softly glowing 3D animated family-film style, rich in detail, like a frame of a big animated movie. No text, no letters, no numbers, no signs, no logos, no border lines.
```

## Things, whole and broken

`characters`, `1:1`, no references, 1.5 credits. From the film about the golden rule.

```text
A design sheet for a gentle children's animated film: four separate pictures in a two by two grid, each on the same plain, softly lit midnight-blue background, each toy large, complete and centred in its own picture, seen from the front and a little from above.

Top left: a toy star, plump and smooth with five rounded points, made of warm golden light that glows softly from inside. No face.
Top right: the same toy star, broken straight down the middle into two halves. The two halves lie side by side with a small gap between them. The break is a simple zigzag line. The light has gone out: both halves are dull grey-blue, like dark glass.
Bottom left: a super cool little toy race car, woven completely out of shining silver spider-web threads, so the web pattern is visible everywhere on the body. Open cockpit with one small seat, four big round wheels with spokes like a spider web, a small rear wing, two round headlights.
Bottom right: a small, round toy drum: bright shiny red sides, golden rims, golden cords in a zigzag around the side, a clean white drumhead. No drumsticks.

Only the toys. No characters, no hands, no people, no animals. Polished, softly glowing 3D animated family-film style, rich in detail, like a frame of a big animated movie. No text, no letters, no numbers, no signs, no logos, no border lines.
```

## A place

`places`, `3:4`, one reference (`cast/cloud-playground.jpg`), 0.75 credits. Nobody is in it, so nobody sneaks into the scenes that use it. Result: `cast/cloud-house.jpg`.

```text
One picture for a gentle children's film. Picture 1 shows a cloud playground: soft white clouds in gentle blue moonlight under a deep blue night sky full of stars. Keep exactly this place, this light and this style, but nobody is there any more: no spider and no unicorn.

The picture: on the soft white cloud stands one small, cosy, round cottage. Its thick walls and its round roof are made of soft, white, fluffy cloud, and it has a little crooked chimney. In the front wall, on the left, there is a wide wooden door with a round top, painted midnight blue, with one small golden star on it. The door is closed, and in front of it lies one low, wide wooden doorstep. In the front wall, on the right, there is one very big, round window, as big as the door, with a wooden frame and a wide window sill. Warm golden light shines out of the window onto the cloud. We see the whole cottage from the front, large in the picture, with empty soft cloud in front of it and starry sky above it.

Nobody is there: no people, no animals. Polished, softly glowing 3D animated family-film style, rich in detail, like one frame of a big animated movie. Upright picture. No text, no letters, no numbers, no signs, no logos, no border.
```

## Two opening pictures in one

`film_story`, `3:2`, four references, 1.5 credits. Two upright halves for the price of one; `picture.py` cuts them apart. References: the three dogs, the house, the unicorn, the spider. Result: `loyal-dogs/pictures/socks.jpg` and `sleep.jpg`. The socks had to be counted, so they were made right here before the camera moved.

The whole order stands in [`loyal-dogs/scenes.py`](loyal-dogs/scenes.py), table `ORDERS`: that is where the orders of your film go, too.

## Two friends side by side

`film_story`, `3:2`, four references, 1.5 credits. A picture like this keeps their sizes the same in every scene. Result: `cast/unicorn-and-puppy.jpg` and `spider-and-dachshund.jpg`.

```text
Two separate pictures for a gentle children's film, side by side in one image. Each of them is an upright picture that fills exactly one half; they meet in the middle in one straight edge without any border line.

Reference picture 1 shows Cutesy Cute, one tiny white unicorn with a short white mane and small leathery bat-like wings, from four sides. Reference picture 2 shows Cool Jacker, one tiny fuzzy black spider with two very large round white cartoon eyes and eight slim legs, in four poses. Reference picture 3 shows three dogs; we need only Button, the small, round, fluffy black, white and brown puppy with the pink collar, and Noodle, the long, low, caramel-coloured dachshund with the red bandana. Reference picture 4 shows the cloud playground: soft white clouds in gentle blue moonlight under a deep blue night sky full of stars. Keep everybody exactly as in the reference pictures, but do not copy the poses or the plain backgrounds.

Left picture: in the cloud playground the white unicorn and the fluffy puppy Button stand close together side by side, large and complete from head to feet, and look at us, both proud and happy. They are the same height: the puppy's head is as high as the unicorn's head. Only these two are there.

Right picture: in the cloud playground Noodle, the long dachshund, stands sideways, large and complete from nose to tail, with his face turned to us. The small black spider sits on his back like a proud rider on a horse and holds on to the red bandana with two of his front legs. The spider's round body is about as big as Noodle's head. Only these two are there.

Polished, softly glowing 3D animated family-film style, rich in detail, like frames of a big animated movie. No text, no letters, no numbers, no signs, no logos, no border.
```

## Take somebody out of a picture

`edit`, `3:4`, one reference, 1.5 credits. Result: `cast/syl-alone.jpg`.

```text
Edit this picture: remove the small white unicorn from her shoulder completely, with its wings, its tail and its horn. Where it stood, show her velvet cape shoulder, her flowing silver-white hair and the starry night sky behind her. Keep everything else exactly as it is: the same glowing starlight woman, the same face, the same smile, the same hair, the same raised hand, the same midnight-blue velvet gown with draped cape shoulders, the same light and the same stars. She is alone. No text.
```

## A new look for somebody

`edit`, `1:1`, one reference (the sheet of the old look), 1.5 credits. The poses stay the same, so the video model understands "before" and "after". All results: [Cutesy Cute](cast/cutesy-cute/README.md#dressed-up), [Cool Jacker](cast/cool-jacker/README.md#dressed-up). A new mane:

```text
Edit this picture. It shows the same tiny white unicorn four times. In all four pictures change only this: her mane is now very long, thick and wavy, in shining turquoise and deep ocean blue, flowing down like rolling waves with small white foamy curls at the tips, and the tuft at the end of her tail matches it. Keep everything else exactly the same in every picture: her white body, her face and big blue eyes, her white spiral horn, her small leathery bat-like wings, her poses, the backgrounds, the light and the framing. No text, letters or numbers.
```

A new material:

```text
Edit this picture. It shows the same tiny spider four times. In all four pictures change only this: he is now built completely of tiny red house bricks with pale grey mortar between them, like a little round brick wall that became a spider. His legs are stacked from tiny bricks too. No fur at all. Keep everything else exactly the same in every picture: his shape and size, his two very large round white cartoon eyes with big black pupils, his little smile, exactly eight legs, his poses, the silver thread, the web, the dark blue background, the light and the framing. No text, letters or numbers.
```

## A dress

`product`, `3:4`, no reference, 0.75 to 1.5 credits. The empty dress alone; the video model puts it on Syl by itself. A scene in which she changed into a dress made of galaxies was refused twice. It went through when she already wore the dress in the first frame.

```text
Costume design picture for a children's animated film. One single dress, seen from the front, floating upright in the air as if an invisible person wore it. No person, no mannequin, no hanger. It is a sunflower dress: a high collar and a fitted bodice in warm golden brown like the heart of a sunflower, short sleeves made of golden petals, a belt of small green leaves, and a very full skirt made of many layers of large, bright yellow sunflower petals. The skirt is wide and reaches the floor. The whole dress is visible from the collar to the hem, with some space all around it. Its edges glow softly like starlight. Background: a deep blue night sky full of tiny stars. Polished, softly glowing 3D animated family-film style. No text, letters or numbers.
```
