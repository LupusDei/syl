"""TITLE OF THE FILM: the edit. All times are seconds; film seconds unless it says otherwise.

Fill it in when the takes are there (../GUIDE.md, steps 6 and 7). python3 ../kit/plan.py shows what is still wrong, ../kit/build.py makes the film.
../loyal-dogs/edit.py is a finished example with every table in use."""

END = 20.0                      # length of the film

#   film second  take   from second  way in    seconds the way in lasts
TABLE = [                       # ways in: None for the first scene, "cut", "fade", and the names in NAMED in ../kit/join.py
    (0.0,   "s1_a", 0.0, None,        0.0),
    (7.5,   "s2_a", 0.0, "fade",      0.4),
    (13.0,  "s3_a", 0.0, "starlight", 0.4),
]

# Seconds of every take, as ordered: for planning and testing before the clips are there. As soon as they are, the kit counts for itself.
LENGTH = {"s1_a": 8, "s2_a": 6, "s3_a": 8}

# What Syl says on camera: take, first and last second of the words in the take (python3 ../kit/listen.py lines clips/s1_a.mp4)
SPOKEN = [("s1_a", 1.0, 4.5), ("s3_a", 1.0, 5.0)]

#   place in the film: a scene and seconds after it begins   recording  from  to    words (python3 ../kit/listen.py lines clips/vo_a.wav)
OVER = [
    (("s2_a", 0.4), "vo_a", 0.0, 1.8, "We were playing in the clouds."),
    (("s2_a", 2.9), "vo_a", 3.0, 4.9, "And then... something moved."),
]

# What happens when: take, second in the take. The music can hold on to these names.
MOMENTS = {"the cloud moves": ("s2_a", 2.0)}

#   file   from   to    this second of the piece = this place in the film (a second, a moment, a take)   louder  in   out
MUSIC = [
    ("b.mp3", 0.45, 7.95, 0.45, 0.0, 0.0, 0.05, 0.3),
]

EFFECTS = []                    # (place in the film, file, from, to, dB), for example ("the cloud moves", "ding.wav", 0.0, 1.5, -13.0)
