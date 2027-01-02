"""Syl and the Loyal Dogs: the edit. All times are seconds; film seconds unless it says otherwise.
Everything here is data. ../kit/build.py turns it into the film."""

END, CLOSING = 90.4, 0.45       # length of the film; seconds in which the last picture sinks into black

#   film second  take   from second  way in    seconds the way in lasts
TABLE = [
    (0.00,  "s1_a",  0.35, None,     0.0),      # hello, and guess who
    (7.20,  "s2_a",  0.20, "paw",    0.60),     # this is Comet
    (11.90, "s3_a",  0.00, "cut",    0.0),      # this is Button
    (16.25, "s4_r",  0.00, "cut",    0.0),      # and this is ... Noodle
    (23.65, "s5_a",  0.00, "cut",    0.0),      # we have to go out
    (29.10, "s6_b",  0.00, "fade",   0.40),     # they wait at the window
    (34.70, "s7_a",  0.50, "fade",   0.40),     # eight warm socks
    (39.95, "s8_r",  0.40, "cut",    0.0),      # we're home
    (45.65, "s9_r",  0.00, "lick",   0.30),     # I missed you, too
    (50.15, "s10_a", 0.00, "cut",    0.0),      # gone for one minute
    (57.05, "s11_a", 0.00, "paw",    0.60),     # the umbrella
    (62.95, "s12_a", 0.00, "cut",    0.0),      # up the web
    (69.25, "s13_a", 0.00, "fade",   0.50),     # he just stays
    (76.25, "s14_a", 0.00, "fade",   0.50),     # always by your side
    (81.75, "s15_r", 0.35, "starlight", 0.40),  # goodbye
]

# Seconds of every take: only so that the tests run without the clips. As soon as they are there, the kit counts for itself.
LENGTH = {"s1_a": 8, "s2_a": 5, "s3_a": 5, "s4_r": 7.5, "s5_a": 6, "s6_b": 6, "s7_a": 6, "s8_r": 7, "s9_r": 6, "s10_a": 8,
          "s11_a": 6, "s12_a": 7, "s13_a": 8, "s14_a": 6, "s15_r": 9}

# What Syl says on camera: take, first and last second of the words in the take
SPOKEN = [
    ("s1_a", 0.85, 1.98), ("s1_a", 2.54, 4.84), ("s1_a", 6.78, 7.62), ("s9_r", 0.92, 1.44), ("s9_r", 1.85, 2.92), ("s9_r", 3.00, 4.21),
    ("s15_r", 0.68, 1.20), ("s15_r", 1.52, 2.05), ("s15_r", 2.24, 5.22)]

#   place in the film: a scene and seconds after it begins (the line moves with its scene)   recording   from   to   words
OVER = [
    (("s2_a", 0.50), "vo_a",  0.04,  1.68, "This is Comet."),
    (("s2_a", 3.28), "vo_a",  2.30,  3.76, "He is my best friend."),
    (("s3_a", 0.25), "vo_a",  4.66,  6.02, "This is Button."),
    (("s3_a", 1.92), "vo_a",  6.50,  8.06, "Cutesy Cute's best friend."),
    (("s3_a", 4.02), "vo_a",  9.00,  9.78, "And this is"),
    (("s4_r", 0.67), "vo_a", 10.00, 10.78, "Noodle."),
    (("s4_r", 1.75), "vo_a", 11.44, 13.06, "Cool Jacker's best friend."),
    (("s4_r", 4.10), "vo_a", 14.04, 15.32, "He is very,"),
    (("s4_r", 5.67), "vo_a", 15.70, 16.44, "very"),
    (("s4_r", 6.72), "vo_a", 16.90, 17.46, "long."),
    (("s5_a", 0.30), "vo_a", 18.54, 20.32, "But sometimes we have to go out."),
    (("s5_a", 2.35), "vo_a", 20.94, 21.76, "And oh,"),
    (("s5_a", 3.37), "vo_a", 22.00, 23.56, "look at those faces."),
    (("s5_a", 5.20), "vo_a", 24.22, 25.92, "They miss us so much."),
    (("s6_b", 1.80), "vo_a", 26.76, 27.90, "They wait at the window."),
    (("s6_b", 3.85), "vo_a", 28.48, 29.24, "And wait."),
    (("s6_b", 4.85), "vo_a", 29.86, 30.62, "And wait."),
    (("s7_a", 0.45), "vo_a", 31.76, 34.00, "Noodle keeps Cool Jacker's socks warm."),
    (("s7_a", 3.05), "vo_a", 34.42, 35.34, "All eight of them."),
    (("s7_a", 4.45), "vo_a", 36.26, 36.82, "And then,"),
    (("s8_r", 0.43), "vo_a", 37.38, 38.16, "we're home!"),
    (("s10_a", 0.20), "vo_a", 38.92, 40.64, "They do that every time."),
    (("s10_a", 2.15), "vo_a", 41.32, 43.26, "Even if we were only gone for"),
    (("s10_a", 4.35), "vo_a", 43.78, 44.52, "one minute."),
    (("s11_a", 0.45), "vo_a", 45.74, 46.60, "When it rains,"),
    (("s11_a", 1.51), "vo_a", 46.96, 48.96, "Button keeps Cutesy Cute dry."),
    (("s11_a", 3.85), "vo_a", 49.66, 50.28, "And Button?"),
    (("s11_a", 4.85), "vo_a", 50.98, 51.88, "All wet."),
    (("s12_a", 0.17), "vo_a", 52.94, 54.30, "Where Cool Jacker goes,"),
    (("s12_a", 1.75), "vo_a", 54.58, 55.70, "Noodle goes, too."),
    (("s12_a", 3.10), "vo_a", 56.34, 57.40, "Even up a web."),
    (("s12_a", 4.55), "vo_a", 58.28, 59.62, "Oh, Noodle."),
    (("s13_a", 0.60), "vo_a", 60.78, 61.80, "And when I miss you,"),
    (("s13_a", 2.50), "vo_a", 62.44, 63.82, "Comet doesn't say a word."),
    (("s13_a", 5.10), "vo_a", 64.68, 65.70, "He just stays."),
    (("s14_a", 0.60), "vo_a", 67.04, 68.88, "That is what loyal means."),
    (("s14_a", 2.80), "vo_a", 69.76, 70.50, "Always,"),
    (("s14_a", 3.85), "vo_a", 70.94, 72.36, "always by your side."),
]

# What happens when: take, second in the take. The music and the tests hold on to these names.
MOMENTS = {
    "Comet barks": ("s2_a", 3.30), "she licks": ("s3_a", 3.50), "a nose": ("s4_r", 0.55), "the spider is seen": ("s4_r", 1.20), "Noodle barks": ("s4_r", 3.78), "faces fall": ("s5_a", 2.20),
    "a whine": ("s6_b", 3.10), "he looks up": ("s7_a", 4.60), "ears up": ("s8_r", 1.00), "first bark": ("s8_r", 1.68), "the lens is licked": ("s8_r", 6.25), "the spider is gone": ("s10_a", 1.65),
    "he is back": ("s10_a", 3.75), "the leap": ("s10_a", 5.15), "the wing": ("s11_a", 4.00), "the forehead": ("s12_a", 3.50), "Comet comes": ("s13_a", 1.70), "the embrace": ("s13_a", 5.50), "last lick": ("s15_r", 8.25)}

#   file          from    to     this second of the piece = this place in the film   louder  in    out    what happens there
MUSIC = [
    ("b.mp3",        0.45, 24.55, 24.05, "s5_a",                 0.0, 0.05, 0.45),      # happy; 8.05 = the paw print; the last beat falls on "we have to go out"
    ("m4.mp3",       3.45, 17.60,  3.60, ("faces fall", 0.15),  -2.0, 0.05, 0.60),      # a lonely flute at the window
    ("b.mp3",       64.00, 75.30, 64.05, "ears up",              1.0, 0.02, 0.15),      # home! It stops when the spider has gone ...
    ("b.mp3",       24.00, 38.55, 24.05, "the leap",            -0.5, 0.02, 0.45),      # ... and is back with the leap; rain; the web
    ("bed_a.mp3",    0.00, 12.50,  7.10, ("s14_a", 0.40),       -1.0, 0.10, 0.80),      # the lullaby of the first film: he just stays
    ("b.mp3",       86.00, 95.40, 94.05, "last lick",            1.0, 0.05, 0.50),      # goodbye; the last note falls on the last lick
]

#   place  effect    from  to   dB     a soft shimmer under both paw prints and the starlight, a little before they begin
EFFECTS = [(place, "light.wav", 0.0, 2.2, -13.0) for place in (("s2_a", -0.05), ("s11_a", -0.05), ("s15_r", -0.30))]

# dB for the scenes in which she is not seen talking (their own sounds: barks, paws, a whine, rain, snoring)
SCENE = {"s2_a": -3, "s3_a": 5, "s4_r": -3, "s5_a": 8, "s6_b": 6, "s7_a": 8, "s8_r": 2, "s10_a": 2, "s11_a": -4, "s12_a": 6, "s13_a": 9, "s14_a": 7}
LIFT = {"we're home!": 1.0, "And wait.": -1.5, "He just stays.": -1.5}      # words that may stand out a little, and words that stay soft
TONE = {"vo_a": "equalizer=f=2300:t=o:w=1.3:g=-2.2,equalizer=f=4600:t=o:w=1.0:g=-3"}

# Four takes were mended, nothing was filmed again (../kit/repair.py explains the table)
SOFT = "equalizer=f=2300:t=o:w=1.3:g=-4,equalizer=f=4600:t=o:w=1.0:g=-2.5,highshelf=f=7500:g=-2.5"      # one excited line: as soft as on camera
HOLE = (0.55, 2.14)     # taken out of the goodbye; the two names from the hello go there, with a longer pause between them
REPAIRS = {
    # Noodle stands and wags a little longer, so that there is time for "very ... very ... long"
    "s4_r": {"picture": "s4_a.mp4", "again": (125, 143)},
    # the big lick gets a sound: Comet's own, from the goodbye
    "s8_r": {"picture": "s8_a.mp4", "seconds": 7.0, "sound": [("s8_a.mp4", 0.00, 7.00, 0.00, 0.0), ("s15_a.mp4", 7.93, 8.33, 5.93, 9.0, "highpass=f=250")]},
    # "Yes, yes! I missed you, too!" at Syl's normal pitch instead of a squeal, with Comet's paws and panting under it
    "s9_r": {"picture": "s9_a.mp4", "seconds": 6.0, "sound": [
        ("vo_b.wav", 0.00, 0.52, 0.92, -3.0, SOFT), ("vo_b.wav", 1.04, 1.48, 1.85, 0.0, SOFT), ("vo_b.wav", 1.72, 2.22, 2.42, 0.0, SOFT), ("vo_b.wav", 2.82, 4.03, 3.00, 0.0, SOFT),
        ("s8_a.mp4", 1.66, 1.90, 0.42, -5.0), ("s2_a.mp4", 0.60, 3.20, 0.55, -5.0), ("s8_a.mp4", 3.00, 5.00, 3.60, -9.0)]},
    # both names clearly apart, borrowed from the hello, because in the goodbye they ran together
    "s15_r": {"picture": "s15_a.mp4", "seconds": 9.0, "sound": [
        ("s15_a.mp4", 0.00, 9.00, 0.00, 0.0, f"volume=0:enable='between(t,{HOLE[0]},{HOLE[1]})'"), ("s1_a.mp4", 0.80, 1.40, 0.62, 1.0), ("s1_a.mp4", 1.43, 2.06, 1.50, 1.0)]},
}
