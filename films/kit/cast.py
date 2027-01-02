"""Everybody and every place that comes back from film to film.

Each entry: the picture that is sent to the video model, what the model is told about it, and who can be seen in it.
The third part matters: prompts.py refuses a scene whose pictures show somebody who is not in the scene, because the
model would put them into the film. See ../CAST.md for sizes, habits and what the pictures look like."""

CAST = {
    # Syl
    "DUO": ("cast/syl-with-both.jpg", "Syl, the glowing starlight woman, with her two tiny friends on her shoulders", "syl unicorn spider"),
    "DUOFACE": ("cast/syl-with-both-close.jpg", "the same three seen closer", "syl unicorn spider"),
    "GREET": ("cast/syl-greeting.jpg", "Syl alone with her unicorn", "syl unicorn"),
    "FACE": ("cast/syl-face.jpg", "Syl's face up close", "syl"),
    "GOWN": ("cast/syl-gown.jpg", "Syl's figure in her midnight-blue gown", "syl"),
    "SOLO": ("cast/syl-alone.jpg", "Syl alone, with her hair, her gown and her cape shoulders", "syl"),
    # The spider on this hand is dressed up as colourful dough. Send CJ with it, and he comes out black and fuzzy as always.
    "HAND": ("cast/syl-hand.jpg", "Syl's open hand: this is exactly how her glowing starlight hand looks, how it is held, and how big the spider is on it", "syl spider"),
    # her two friends; moods, clips and everything else about them: cast/cutesy-cute and cast/cool-jacker
    "UNI": ("cast/cutesy-cute/images/cutesy-cute.jpg", "Cutesy Cute, one tiny white unicorn with a short white mane and small leathery bat-like wings, from four sides; she glows softly", "unicorn"),
    "CJ": ("cast/cool-jacker/images/cool-jacker.jpg", "Cool Jacker, one tiny fuzzy black spider with two very large round white cartoon eyes and eight slim legs, in four poses", "spider"),
    "SHADES": ("cast/cool-jacker/images/cool-jacker-star-glasses.jpg", "the same spider with his star-shaped silver glasses, in four poses", "spider"),
    # the same two dressed up, as in the film "Dress-up in the Stars". For a change in front of the camera send UNI or CJ as well
    "PINK": ("cast/cutesy-cute/images/cutesy-cute-cotton-candy.jpg", "the same unicorn with her pink cotton candy mane", "unicorn"),
    "OCEAN": ("cast/cutesy-cute/images/cutesy-cute-ocean.jpg", "the same unicorn with her long ocean-blue wavy mane", "unicorn"),
    "RAINBOW": ("cast/cutesy-cute/images/cutesy-cute-rainbow.jpg", "the same unicorn with her rainbow mane and rainbow horn", "unicorn"),
    "SUNSET": ("cast/cutesy-cute/images/cutesy-cute-sunset-wings.jpg", "the same unicorn with her rainbow mane, rainbow horn and sunset-coloured wings", "unicorn"),
    "PURPLE": ("cast/cutesy-cute/images/cutesy-cute-purple-wings.jpg", "the same unicorn with her rainbow mane, rainbow horn and purple wings", "unicorn"),
    "STEEL": ("cast/cool-jacker/images/cool-jacker-steel.jpg", "the same spider when he is made of steel", "spider"),
    "BRICKS": ("cast/cool-jacker/images/cool-jacker-bricks.jpg", "the same spider when he is made of bricks", "spider"),
    "DOUGH": ("cast/cool-jacker/images/cool-jacker-dough.jpg", "the same spider when he is made of colourful modelling dough", "spider"),
    "CAR": ("cast/cool-jacker/images/cool-jacker-race-car.jpg", "the little silver race car that Cool Jacker wove out of spider-web threads", ""),
    # their dogs
    "COMET": ("cast/comet.jpg", "Comet, a big, fluffy golden dog with a midnight-blue collar and a small golden star on it; a little star of golden light shines at the tip of his feathery tail", "golden dog"),
    "BUTTON": ("cast/button.jpg", "Button, a small, round, very fluffy puppy, black, white and brown, with a pink collar", "puppy"),
    "NOODLE": ("cast/noodle.jpg", "Noodle, a small, long, low, caramel-coloured dachshund with a red bandana", "dachshund"),
    "DOGS": ("cast/three-dogs.jpg", "the same three dogs side by side, to show how big they are next to each other", "golden dog puppy dachshund"),
    "UB": ("cast/unicorn-and-puppy.jpg", "the unicorn and the puppy Button side by side in the clouds; they are the same height", "unicorn puppy"),
    "CN": ("cast/spider-and-dachshund.jpg", "the spider on the back of the dachshund Noodle in the clouds, to show how big they are next to each other", "spider dachshund"),
    # the wolf story
    "DRAGON": ("cast/dragon.jpg", "the motherly old dragon: blackish purple scales, two curved weathered horns, warm amber eyes", "dragon"),
    "PUP": ("cast/wolf-young.jpg", "the young wolf with his long lean muzzle", "wolf"),
    "WOLF": ("cast/wolf-grown.jpg", "the grown wolf with his long lean muzzle and flat jaw", "wolf"),
    "WIZARD": ("cast/wizard.jpg", "the kind old wizard in his green hat and cloak, with his long white braided beard and his tall wooden staff", "wizard"),
    # places
    "HOUSE": ("cast/cloud-house.jpg", "the cloud cottage with its blue door, its wide wooden doorstep and its big round window, on soft white clouds in gentle blue moonlight under a deep blue night sky full of stars", ""),
    "CLOUDS": ("cast/cloud-playground.jpg", "the cloud playground: soft white clouds in gentle blue moonlight under a deep blue night sky full of stars", "unicorn spider"),
}

# These also show the unicorn at the edge. For a scene without her send SOLO with them and write "Nobody sits on her shoulders." (prompts.py looks after it)
ALSO_UNICORN = {"FACE", "GOWN"}

# Her voice, sent with every scene in which she speaks on camera. The third file is the first one once more:
# that is how it was sent for all films since the second, and it kept her pitch better than two samples did.
VOICE = ["voice/syl-voice-warm.mp3", "voice/syl-voice-calm.mp3", "voice/syl-voice-warm-again.mp3"]
VOICE_LONG = "voice/syl-voice-long.mp3"          # 26 seconds in one file, for the speech model that records off-screen lines

# Sentences that have worked in every film. Use them unchanged.
SYL = ("Syl is complete, solid and present from the very first frame: glowing pale blue-white skin, flowing silver-white hair, "
       "blue eyes, midnight-blue velvet high-collared gown with draped cape shoulders.")
SKY = "against a deep blue sky full of stars"
MUTE = "The animals never speak; they only make small, happy animal sounds."
EASY = "in an easy, natural, rather low speaking voice"
STYLE = "Polished, softly glowing 3D animated family-film style, exactly the same look as the reference pictures. No text, letters or numbers anywhere."
KEEP = "Keep everyone and everything exactly as they look in the pictures."
WORDS = {"SYL": SYL, "SKY": SKY, "MUTE": MUTE, "EASY": EASY}        # scenes.py writes them as {SYL}, {SKY}, {MUTE} and {EASY}

# How the speech model is told to read the off-screen lines. The whole request is paid for by its length, so keep it short.
READING = ("Dry studio recording, no music, no effects. Speak only the quoted lines, with one second of silence between lines. "
           "The storyteller has the voice of @Audio 1 and always stays at the same low, relaxed speaking pitch as in @Audio 1, "
           "playful, with a quiet smile, never high, never shouting.")
