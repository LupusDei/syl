"""TITLE OF THE FILM: the scenes, as the video model is told them, and the off-screen lines.

Three scenes to begin with; a film of 90 seconds has about fifteen, 5 to 9 seconds long (../GUIDE.md, steps 2 and 3).
python3 ../kit/prompts.py checks every rule and says what the film will cost."""

# Pictures that only this film needs: file, what the model is told about it, who can be seen in it.
# Everybody and every place that comes back from film to film is already in ../kit/cast.py.
PICTURES = {
    # "BOAT": ("pictures/boat.jpg", "the little red wooden boat with its white sail", ""),
}

# n         the number of the scene; its takes are called s1_a, s1_b ...
# seconds   whole seconds, 4 to 30. One second costs one credit.
# who       everybody who is seen, with the words of the third column in cast.py. Nobody else gets into the picture.
# pictures  names from cast.py or PICTURES. The first ones count most. At most nine, voice samples included.
# action    what happens, in order, one main action. {DUO} becomes the number of that picture; {SYL}, {SKY}, {MUTE}, {EASY} are fixed sentences.
# sounds    what one hears besides words. The model makes the sounds itself; music comes later.
# line      what Syl says on camera, or nothing. {child1} and {child2} only here, only in the first and the last scene.
# how       how she says it. Calm lines sound like her; laughing or excited ones become a squeal.
SCENES = [
    {"n": 1, "name": "hello", "seconds": 8, "who": "Syl, unicorn, spider", "pictures": "DUO GREET FACE UNI CJ",
     "action": "One continuous shot {SKY}, framed like {DUO}. {SYL} She is seen from the waist up, facing the viewer. "
               "The tiny black spider sits on her shoulder on the left side of the picture, the tiny white unicorn stands on her shoulder on the right side. "
               "Syl leans a little towards the viewer with a happy smile and speaks. The spider and the unicorn look at her and bounce with joy. {MUTE}",
     "sounds": "a gentle shimmer of starlight",
     "line": "{child1}, {child2}, guess what the three of us found today?", "how": "warm and playful, {EASY} with a smile in it"},
    {"n": 2, "name": "found", "seconds": 6, "who": "unicorn, spider", "pictures": "CLOUDS UNI CJ",
     "action": "One continuous, funny shot in the cloud playground from {CLOUDS}. The white unicorn and the black spider stand on the left and the right of a small round cloud hill. "
               "Something under the cloud moves. Both jump back, look at each other with huge eyes, and then lean forward very slowly, side by side. Nobody else is there.",
     "sounds": "soft cloud, one small surprised squeak, a tiny whinny",
     "line": "", "how": ""},
    {"n": 3, "name": "bye", "seconds": 8, "who": "Syl, unicorn, spider", "pictures": "DUO GREET FACE UNI CJ",
     "action": "One continuous shot {SKY}, framed like {DUO}. {SYL} She is seen from the waist up, facing the viewer. "
               "The tiny black spider sits on her shoulder on the left side of the picture, the tiny white unicorn stands on her shoulder on the right side. "
               "Syl looks at the viewer with love and speaks. After her last word she gives a small wave, and the spider waves one front leg, too. {MUTE}",
     "sounds": "a gentle shimmer of starlight",
     "line": "{child1}. {child2}. Next time I will take you with me.", "how": "warm and full of love, {EASY}"},
]

# Pictures that have to be drawn for this film, in the order in which they are needed (../GUIDE.md, step 4; ../PICTURES.md has prompts that worked).
# makes: the files in pictures/ that are cut out of the result, one, two or four. references: pictures that are sent along, by their short names.
ORDERS = [
    # {"makes": "boat", "use_case": "film_story", "aspect_ratio": "3:4", "references": "CLOUDS", "prompt": "One picture for a gentle children's film. ..."},
]

# Off screen, all in one recording: a direction (or nothing), and the line. This is how most of the story is told.
NARRATION = [
    ("", "We were playing in the clouds."),
    ("Slowly", "And then... something moved."),
]
