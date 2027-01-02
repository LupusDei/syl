"""Syl and the Loyal Dogs: the scenes, as the video model is told them, and the off-screen lines.
Everything here is data. ../kit/prompts.py checks it and turns it into requests; ../GUIDE.md explains every field."""

# Pictures that only this film needs: file, what the model is told about it, who can be seen in it
PICTURES = {
    "SOCKS": ("pictures/socks.jpg", "the exact opening picture: the dachshund Noodle lies behind a neat row of eight tiny knitted socks on the wooden doorstep in front of the blue door", "dachshund"),
    "SLEEP": ("pictures/sleep.jpg", "the exact opening picture: a big golden dog, a white unicorn, a fluffy black, white and brown puppy, a caramel-coloured dachshund and a small black spider asleep in one cosy heap in front of the cloud cottage", "golden dog puppy dachshund unicorn spider"),
}

SCENES = [
    {"n": 1, "name": "hello", "seconds": 8, "who": "Syl, unicorn, spider, golden dog", "pictures": "DUO GREET FACE UNI CJ COMET",
     "action": "One continuous shot {SKY}, framed like {DUO}. {SYL} She is seen from the waist up, facing the viewer. "
               "The tiny black spider stands on her shoulder on the left side of the picture, the tiny white unicorn stands on her shoulder on the right side. "
               "Syl leans a little towards the viewer, with a secret, happy smile, and speaks. "
               "Right after her question the big golden head of {COMET} pops up from below, at the bottom of the picture in front of her, and gives her chin one big, happy lick. "
               "She laughs, lays one arm around the dog's neck, looks at the viewer again and says her last two words. "
               "The spider and the unicorn stay on her shoulders, look at the dog and bounce with joy. {MUTE}",
     "sounds": "a gentle shimmer of starlight, happy panting, one big wet lick",
     "line": "{child1}, {child2}, guess who is always happy to see us? Our dogs!", "how": "warm, playful and a little secretive, {EASY} with a smile in it"},
    {"n": 2, "name": "comet", "seconds": 5, "who": "golden dog", "pictures": "HOUSE COMET",
     "action": "One continuous, joyful shot in soft slow motion. In the background, small and far away, stands the cloud cottage from {HOUSE}. "
               "The big golden dog from {COMET} gallops over the soft white clouds straight towards us, his ears and his long golden fur fly in the wind, and his tongue hangs out happily. "
               "The little star of light at the tip of his tail leaves a long, glowing trail of golden sparkles in the air behind him, like a comet. "
               "He comes closer and closer, stops right in front of us, large in the picture, sits down and tilts his head with a loving smile. Nobody else is there.",
     "sounds": "big soft paws on cloud, happy panting, a fine golden sparkle, one friendly bark",
     "line": "", "how": ""},
    {"n": 3, "name": "button", "seconds": 5, "who": "unicorn, puppy", "pictures": "UB UNI BUTTON",
     "action": "One continuous, sweet and funny shot in the clouds from {UB}. "
               "The white unicorn on the left and the fluffy puppy on the right trot side by side towards us, in exactly the same step, both with their little noses held up high, like two tiny princesses in a parade. "
               "They stop, large in the picture, look at each other, and both wiggle their little bottoms and tails at the same time, in exactly the same way. "
               "Then the puppy gives the unicorn one quick lick on the cheek, and the unicorn squeezes her eyes shut with joy. Nobody else is there.",
     "sounds": "tiny hooves and tiny paws on soft cloud, one small high puppy bark, one happy little whinny",
     "line": "", "how": ""},
    {"n": 4, "name": "noodle", "seconds": 6, "who": "spider, dachshund", "pictures": "CN CJ NOODLE",
     "action": "One continuous, funny shot in the clouds from {CN}, seen exactly from the side. The camera stands still, low above the cloud. "
               "At first only soft clouds are there. "
               "Then a long black nose comes in from the left edge of the picture, then the happy face and the red bandana of the dachshund. "
               "He walks slowly from the left to the right on his very short legs. "
               "The black spider rides on his back like a proud cowboy and waves at us with one front leg. And then comes more dog, and more dog, and still more dog: "
               "his body is much longer than usual, like one very long noodle, and it takes a funny long time until his two back legs and his thin, wagging tail arrive at the very end. "
               "He has only four legs. Nobody else is there.",
     "sounds": "quick little pattering paws, cheerful panting, one small deep bark",
     "line": "", "how": ""},
    {"n": 5, "name": "faces", "seconds": 6, "who": "golden dog, puppy, dachshund", "pictures": "HOUSE DOGS COMET BUTTON NOODLE",
     "action": "One continuous shot, seen through the eyes of someone who is just leaving home: "
               "the camera looks back at the cloud cottage from {HOUSE} and glides slowly, slowly backwards, away from it. "
               "On the wooden doorstep, in front of the closed blue door, the three dogs from {DOGS} sit side by side and look straight at us: "
               "the small fluffy puppy from {BUTTON} on the left, the big golden dog from {COMET} in the middle, the dachshund from {NOODLE} on the right. "
               "They are large in the picture. At first their tails still wag. Then they understand that we are leaving. "
               "Their tails stop, their ears sink down, all three tilt their heads to the same side, and their eyes become very big, round and sad, in a sweet and funny way. "
               "They stay on the doorstep. Nobody else is there.",
     "sounds": "a soft night breeze, tails that drum on wood and then stop, one tiny long whimper",
     "line": "", "how": ""},
    {"n": 6, "name": "window", "seconds": 6, "who": "golden dog, puppy, dachshund", "pictures": "HOUSE DOGS COMET BUTTON NOODLE",
     "action": "One continuous, quiet shot at night. "
               "We look from outside straight at the big round window of the cottage from {HOUSE}, so close that the window fills the picture. "
               "It is one big round pane of glass without bars, in a round wooden frame. "
               "Behind the glass, in warm golden light, the three dogs from {DOGS} press their noses flat against the window and look out with big, longing eyes: "
               "the big golden head of {COMET} in the middle, the small fluffy puppy from {BUTTON} on the left, and the dachshund from {NOODLE} on the right, both with their front paws up on the window sill inside. "
               "The glass and the air stay perfectly clear the whole time. The camera stands almost still. "
               "Slowly all three look to the left at the same time, then all three look to the right at the same time. Nobody comes. "
               "Then their ears sink down, and they look sad. Nobody else is there.",
     "sounds": "a soft wind, a clock that ticks slowly inside, one long, sad dog sound, one tiny whimper",
     "line": "", "how": ""},
    {"n": 7, "name": "socks", "seconds": 6, "who": "dachshund", "pictures": "SOCKS NOODLE",
     "action": "One continuous, quiet and tender shot that opens exactly on the scene in {SOCKS} and keeps it: "
               "the blue door, the wooden doorstep, the dachshund, who looks exactly as in {NOODLE}, and the neat row of eight tiny knitted socks in front of him. "
               "The camera moves very slowly a little closer. "
               "The dog sniffs softly at the socks, closes his eyes for a moment, because they smell of his best friend, sighs so deeply that his whole body rises and sinks, and then looks up at us again with big, longing eyes. "
               "All eight socks lie still in their places the whole time. Nobody else is there.",
     "sounds": "two soft sniffs, one long, deep dog sigh, a quiet night breeze",
     "line": "", "how": ""},
    {"n": 8, "name": "home", "seconds": 7, "who": "golden dog, puppy, dachshund", "pictures": "HOUSE DOGS COMET BUTTON NOODLE",
     "action": "One continuous shot that begins quietly and then explodes with joy, seen through the eyes of someone who is just coming home. "
               "The camera stands still, close to the ground, in front of the cottage from {HOUSE}. "
               "The three dogs from {DOGS} lie sadly side by side on the wooden doorstep in front of the blue door. "
               "After one second all three lift their heads and their ears shoot up: they see us! "
               "They jump up and race towards us over the soft clouds as fast as they can, with flying ears, and wag so hard that their whole bodies wiggle: "
               "the big golden dog from {COMET} in front, with golden sparkles flying from his tail, the small fluffy puppy from {BUTTON} and the dachshund from {NOODLE} right beside him. "
               "White fluff puffs up behind them. "
               "At the end the happy face of the golden dog fills the whole picture, and he licks right across the camera with his big wet tongue. "
               "Nobody else is there.",
     "sounds": "one quiet second, then happy barking of three dogs, fast paws, joyful panting, one big wet lick",
     "line": "", "how": ""},
    {"n": 9, "name": "hug", "seconds": 6, "who": "Syl, golden dog", "pictures": "FACE SOLO HOUSE COMET",
     "action": "One continuous, joyful shot on the soft white clouds, with the cottage from {HOUSE} small in the background. "
               "{SYL} She kneels in the clouds, seen from the front and from the waist up, and nobody sits on her shoulders. "
               "The big golden dog from {COMET} jumps into her open arms from the right side of the picture and puts his front paws on her shoulder. "
               "He licks her cheek again and again and wags his tail so wildly that golden sparkles fly through the air all around them. "
               "She laughs with her whole heart, hugs him tightly, rubs the thick fur of his neck with both hands and speaks to him, cheek to cheek. "
               "Her face stays easy to see. {MUTE}",
     "sounds": "happy panting, wet little licks, one joyful bark, fine golden sparkles",
     "line": "Yes, yes! I missed you, too!", "how": "laughing and overjoyed, but still {EASY}, never shouting"},
    {"n": 10, "name": "minute", "seconds": 8, "who": "spider, dachshund", "pictures": "CN CJ NOODLE",
     "action": "One continuous, funny shot in the clouds from {CN}. In the middle of the picture there is a small round cloud hill. "
               "The black spider stands on the left in front of it, next to the dachshund from {NOODLE}. "
               "The spider waves good-bye with one front leg, walks around the cloud hill and disappears completely behind it. "
               "Now the dachshund sits there all alone, large in the picture: "
               "his ears sink down, his eyes become big and wet, and he looks as sad as if his friend had gone away for ever. "
               "About three seconds after he left, the spider steps out again from behind the same hill and waves. The dachshund's eyes grow huge. "
               "He leaps high into the air with joy, dances around the spider, wags his whole long body and licks him all over, so that the spider laughs and his black fuzz stands up wet in all directions. "
               "There is always only one spider and only one dog.",
     "sounds": "tiny pattering feet that go away, a quiet second with one tiny whimper, then joyful barking, fast little paws and many wet licks",
     "line": "", "how": ""},
    {"n": 11, "name": "rain", "seconds": 6, "who": "unicorn, puppy", "pictures": "UB UNI BUTTON",
     "action": "One continuous, funny and tender shot in the clouds from {UB}. One small dark rain cloud floats right above the two, and thick rain pours down on them. "
               "On the left stands the white unicorn, on the right stands the fluffy puppy. "
               "The puppy holds the handle of a small pink umbrella between her teeth and holds it over the unicorn only. "
               "The unicorn stands completely dry under the umbrella. The puppy herself stands outside in the pouring rain: "
               "her fluffy fur is soaking wet and hangs down, water drips from her nose and from her ears, and still she wags her wet little tail and looks happy and proud. "
               "The unicorn looks at her, deeply touched, steps closer and lays one wing around her. Nobody else is there.",
     "sounds": "rain that drums on a small umbrella, dripping water, a wet little tail that splashes, one happy little yip",
     "line": "", "how": ""},
    {"n": 12, "name": "web", "seconds": 7, "who": "spider, dachshund", "pictures": "CN CJ NOODLE",
     "action": "One continuous, funny shot in the clouds from {CN}. "
               "Between two tall white clouds hangs one big, shining silver spider web that fills the picture, under the deep blue night sky. "
               "At the top of the web the black spider climbs up easily with his eight legs. "
               "Below him, in the middle of the web, hangs the dachshund from {NOODLE}, who wanted to follow him: "
               "he is completely tangled up in the silver threads and hangs upside down on his back like in a hammock, his four short legs stick out in four different directions, and his long ears hang down. "
               "But he beams up at his friend with his tongue hanging out, and he wags his tail so happily that the whole web swings and bounces. "
               "The spider stops, looks down at him, taps one front leg against his own forehead, as if to say oh no, and then smiles at him with love. "
               "Nobody else is there.",
     "sounds": "silver threads that creak and bounce like soft springs, a tail that taps against the threads, cheerful panting",
     "line": "", "how": ""},
    {"n": 13, "name": "stay", "seconds": 8, "who": "Syl, golden dog", "pictures": "FACE SOLO COMET",
     "action": "One continuous, very quiet and tender shot on a soft white cloud under a deep blue night sky full of stars. "
               "{SYL} She sits on the cloud, seen from the front and from the waist up. Nobody sits on her shoulders. "
               "She looks up at the stars far away, full of longing, and one small, shining tear runs down her cheek. "
               "Then the big golden dog from {COMET} comes slowly from the right side, sits down very close beside her and gently lays his big head on her shoulder. "
               "She looks at him, puts one arm around him, leans her cheek against his soft golden head and closes her eyes, and a small, comforted smile comes to her closed lips. "
               "They stay like this. Her lips stay closed the whole time. Nobody else is there.",
     "sounds": "a soft night wind, quiet paws on cloud, one deep, warm dog breath",
     "line": "", "how": ""},
    {"n": 14, "name": "sleep", "seconds": 6, "who": "golden dog, puppy, dachshund, unicorn, spider", "pictures": "SLEEP",
     "action": "One continuous, very calm shot that opens exactly on the scene in {SLEEP} and keeps it. The five friends sleep. They breathe slowly and deeply: "
               "the big golden dog rises and sinks softly, and the unicorn, the puppy, the dachshund and the spider rise and sink with him. "
               "One ear of the golden dog twitches in his dream, and the puppy snuggles a little closer. "
               "The little star of light at the tip of the golden tail glows softly, now a little brighter, now a little darker, like a night-light. "
               "The camera moves very slowly a little closer. All eyes stay closed. Nobody else is there.",
     "sounds": "slow, sleepy breaths, one tiny snore, a very soft shimmer of light",
     "line": "", "how": ""},
    {"n": 15, "name": "bye", "seconds": 9, "who": "Syl, unicorn, spider, golden dog", "pictures": "DUO GREET FACE UNI CJ COMET",
     "action": "One continuous shot {SKY}, framed like {DUO}. {SYL} She is seen from the waist up, facing the viewer. "
               "The tiny black spider sits on her shoulder on the left side of the picture, the tiny white unicorn stands on her shoulder on the right side. "
               "The big golden dog from {COMET} sits close beside her at the bottom right of the picture, his head as high as her chest, and she has laid one arm around him. "
               "He looks up at her with love. Syl looks at the viewer and speaks, warmly. "
               "While she says her last sentence, the dog begins to wag his tail wildly, and golden sparkles fly all around them. "
               "After her last word she laughs and gives the viewer a happy little wave with her free hand, and the dog leans forward and licks right across the camera with his big tongue, like a kiss. "
               "{MUTE}",
     "sounds": "a gentle shimmer of starlight, a tail that drums happily, fine golden sparkles, one big wet lick",
     "line": "{child1}. {child2}. When I come home to you, I will be this happy, too!", "how": "warm, happy and full of love, {EASY}, with a smile in it, never shouting"},
]

# Off screen, in one recording: a direction (or nothing), and the line
NARRATION = [
    ("", "This is Comet. He is my best friend."),
    ("", "This is Button. Cutesy Cute's best friend."),
    ("", "And this is Noodle. Cool Jacker's best friend."),
    ("Slowly", "He is very... very... long."),
    ("", "But sometimes we have to go out."),
    ("", "And oh, look at those faces."),
    ("", "They miss us so much."),
    ("", "They wait at the window. And wait. And wait."),
    ("", "Noodle keeps Cool Jacker's socks warm. All eight of them."),
    ("", "And then... we're home!"),
    ("", "They do that every time. Even if we were only gone for... one minute."),
    ("", "When it rains, Button keeps Cutesy Cute dry."),
    ("", "And Button? All wet."),
    ("", "Where Cool Jacker goes, Noodle goes, too. Even up a web."),
    ("", "Oh, Noodle."),
    ("Tenderly", "And when I miss you, Comet doesn't say a word. He just stays."),
    ("", "That is what loyal means. Always, always by your side."),
]

# The pictures above, as they were ordered from the picture model (../PICTURES.md has more prompts that worked).
# makes: the files that ../kit/picture.py cuts out of the sheet. references: what is sent along; the prompt counts it in this order.
ORDERS = [
    {"makes": "socks,sleep", "use_case": "film_story", "aspect_ratio": "3:2", "references": "DOGS HOUSE UNI CJ",
     "prompt": "Two separate pictures for a gentle children's film, side by side in one image. "
               "Each of them is an upright picture that fills exactly one half; they meet in the middle in one straight edge without any border line.\n\n"
               "Reference picture 1 shows three dogs: "
               "Comet, the very big, fluffy golden dog with the blue collar and the golden star, whose tail tip glows; Button, the small, round, fluffy black, white and brown puppy with the pink collar; and Noodle, the long, low, caramel-coloured dachshund with the red bandana. "
               "Reference picture 2 shows their home, the cloud cottage with the blue door and the round window. "
               "Reference picture 3 shows Cutesy Cute, one tiny white unicorn with a short white mane and small leathery bat-like wings, from four sides. "
               "Reference picture 4 shows Cool Jacker, one tiny fuzzy black spider with two very large round white cartoon eyes and eight slim legs, in four poses. "
               "Keep everybody and the cottage exactly as in the reference pictures, but do not copy the poses or the plain backgrounds.\n\n"
               "Left picture: night, on the wide wooden doorstep in front of the closed blue door of the cottage, seen close and a little from above. "
               "Noodle, the long dachshund, lies there curled up, large in the picture, behind one neat row of tiny knitted socks. "
               "There are exactly eight tiny socks, lying side by side with small gaps between them, each in one colour, from left to right: "
               "red, orange, yellow, green, turquoise, blue, purple, pink. All eight socks are complete and easy to count. "
               "Noodle rests his chin on the doorstep right behind the row of socks and looks up at us with big, sad, longing eyes. Only Noodle is there: no other dog, no spider, no unicorn.\n\n"
               "Right picture: night, on the soft white cloud in front of the cottage, whose round window glows warm and golden in the background. "
               "All five friends sleep together in one cosy heap, large in the picture. Comet, the big golden dog, lies curled up and sleeps. "
               "The white unicorn and the puppy Button sleep side by side against his warm belly, and the unicorn has laid one wing over the puppy. "
               "Noodle sleeps in front of Comet's paws, and the small black spider sleeps on Noodle's back. "
               "The softly glowing tip of Comet's big feathery tail curls around in front of them like a little golden night-light. All five have their eyes closed and smile a little. "
               "Exactly these five: three dogs, one unicorn and one spider.\n\n"
               "Polished, softly glowing 3D animated family-film style, rich in detail, like frames of a big animated movie. No text, no letters, no numbers, no signs, no logos, no border."},
]
