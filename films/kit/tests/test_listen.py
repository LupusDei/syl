import math
import random
import unittest
from unittest import mock

import context
import listen


def tone(pitch: float, seconds: float, rate: int, loud: int = 9000) -> list[int]:
    """A sound with overtones, like a voice."""
    return [round(sum(loud / k * math.sin(2 * math.pi * pitch * k * i / rate) for k in (1, 2, 3))) for i in range(int(seconds * rate))]


class Words(unittest.TestCase):
    def test_the_report_of_the_recogniser_is_read(self):
        report = "\n[00:00:00.060 --> 00:00:00.880]   This\n[00:00:01.000 --> 00:00:01.100]   \n[00:01:02.500 --> 00:01:03.000]  is Comet.\n"
        self.assertEqual(listen.pieces(report), [(0.06, 0.88, "This"), (62.5, 63.0, "is Comet.")])

    def test_words_of_the_script_get_the_times_of_the_words_that_were_heard(self):
        heard = [(0.0, 0.2, "Mira,"), (0.5, 0.7, "hello"), (0.8, 1.0, "there.")]
        self.assertEqual(listen.timed("Mee-ra, hello there.", heard), [(0.0, 0.0, "Mee-ra,"), (0.5, 0.7, "hello"), (0.8, 1.0, "there.")])

    def test_words_are_dealt_out_by_length_and_commas_although_their_times_are_loose(self):
        """Measured in a real recording: the recogniser heard "He" and "long." half a second before she said them."""
        words = [(13.48, 13.55, "He"), (13.55, 14.22, "is"), (14.22, 15.72, "very,"), (15.72, 16.28, "very,"), (16.28, 17.2, "long."), (18.32, 18.38, "But"), (18.38, 18.42, "sometimes"),
                 (18.42, 18.62, "we"), (18.62, 19.2, "have"), (19.2, 19.23, "to"), (19.23, 19.46, "go"), (19.46, 20.44, "out.")]
        parts = [(14.02, 15.34), (15.66, 16.44), (16.86, 17.46), (18.52, 20.3)]
        self.assertEqual(listen.share_out(words, parts), ["He is very,", "very,", "long.", "But sometimes we have to go out."])

    def test_the_names_are_found_although_they_are_spelled_for_the_voice(self):
        heard = [(0.6, 1.1, "Mira,"), (1.4, 1.8, "Theo,"), (2.0, 2.4, "hello!")]
        with mock.patch.object(listen, "recognise", return_value=heard), mock.patch.object(listen, "script_of", return_value="{child1}, {child2}, hello!"), \
                mock.patch.object(listen.tools, "children", return_value=[{"spoken": "Mee-ra", "heard": ["Mira"]}, {"spoken": "Thee-oh", "heard": ["Theo"]}]):
            self.assertEqual(listen.told("s1_a.mp4"), [(0.6, 1.1, "{child1},"), (1.4, 1.8, "{child2},"), (2.0, 2.4, "hello!")])

    def test_a_short_noise_stays_without_words(self):
        self.assertEqual(listen.share_out([(1.0, 1.4, "Hello"), (1.4, 1.9, "there.")], [(0.0, 0.1), (1.0, 1.9)]), ["", "Hello there."])

    def test_the_script_is_used_only_if_it_was_read(self):
        heard = [(0.0, 0.5, "Hello"), (0.5, 1.0, "there")]
        with mock.patch.object(listen, "recognise", return_value=heard):
            with mock.patch.object(listen, "script_of", return_value="Hello, there!"):
                self.assertEqual([w for _, _, w in listen.told("s1_a.mp4")], ["Hello,", "there!"])
            with mock.patch.object(listen, "script_of", return_value="Something else entirely was planned."):
                self.assertEqual(listen.told("vo_b.wav"), heard)

    def test_the_script_of_a_file_is_the_line_of_its_scene_or_the_narration(self):
        film = context.film(SCENES=[context.scene(n=2, line="Hello...")], NARRATION=[("", "One."), ("Slowly", "Two.")])
        with mock.patch("os.path.exists", return_value=True), mock.patch.object(listen.tools, "load", return_value=film), mock.patch.object(listen.tools, "children", return_value=[]):
            self.assertEqual([listen.script_of(f) for f in ("clips/s2_a.mp4", "clips/vo_a.wav", "clips/s9_a.mp4")], ["Hello,", "One. Two.", ""])


class Speech(unittest.TestCase):
    def test_speech_is_found_and_short_pauses_do_not_split_it(self):
        loud = [-80] * 10 + [-20] * 10 + [-80] * 5 + [-20] * 10 + [-80] * 20 + [-20] * 10 + [-80] * 10 + [-20] * 2
        self.assertEqual(listen.stretches(loud, -40), [(0.2, 0.7), (1.1, 1.3)])

    def test_a_soft_last_s_belongs_to_the_word(self):
        loud = [-80] * 10 + [-20] * 10 + [-45] * 5 + [-80] * 20
        self.assertEqual(listen.rung_out(loud, (0.2, 0.4), -40), (0.16, 0.5))

    def test_the_floor_lies_between_voice_and_silence(self):
        self.assertEqual(listen.floor([-80.0] * 50 + [-20.0] * 50), -46)
        self.assertEqual(listen.floor([-35.0] * 50 + [-20.0] * 50), -30)       # panting and wind all the time

    def test_level_of_a_full_tone_is_three_dB_under_full_scale(self):
        sine = [round(32767 * math.sin(i * 2 * math.pi * 500 / listen.RATE)) for i in range(listen.BLOCK * 3)]
        self.assertTrue(all(abs(x + 3.0) < 0.1 for x in listen.loudness(sine)))


class Pitch(unittest.TestCase):
    def test_her_own_voice_and_a_squeal_are_told_apart(self):
        for pitch in (120, 200, 230, 390):
            with self.subTest(pitch):
                found = listen.pitches(tone(pitch, 0.3, 8000))
                self.assertGreater(len(found), 5)
                self.assertTrue(all(abs(p - pitch) < pitch * 0.04 for p in found), found)

    def test_noise_has_no_pitch(self):
        chance = random.Random(1)
        self.assertEqual(listen.pitches([chance.randrange(-9000, 9000) for _ in range(4000)]), [])
        self.assertEqual(listen.middle([]), "no clear pitch")

    def test_the_usual_range_leaves_out_the_ends(self):
        self.assertEqual(listen.middle([float(x) for x in range(100, 201)]), "150 Hz (109 to 191)")


class Noises(unittest.TestCase):
    def test_a_hit_is_a_sudden_rise_and_counted_once(self):
        self.assertEqual([i for i, _, _ in listen.hits([-50] * 6 + [-20, -18, -25] + [-50] * 6 + [-30] * 4, 10)], [6, 15])

    def test_the_first_beat_is_found(self):
        loud = ([-60.0] * 7 + ([-10.0] * 3 + [-60.0] * 22) * 20)
        self.assertEqual(listen.first_beat(loud, 25), 7)

    def test_chords_are_named_whatever_the_octave(self):
        for name, notes in {"C": (130.8, 329.6, 784.0), "Am": (220.0, 261.6, 659.3), "F#": (185.0, 233.1, 554.4)}.items():
            x = [round(sum(5000 * math.sin(i * 2 * math.pi * f / listen.SLOW) for f in notes)) for i in range(listen.SLOW // 2)]
            self.assertEqual(listen.chord(listen.twelve(x)), name)
        self.assertEqual(listen.chord(listen.twelve([0] * 800)), "-")
        self.assertEqual(listen.chord([1.0] * 12)[-1], "?")

    def test_a_clean_tone_has_no_clicks_and_a_sudden_jump_is_found_at_its_second(self):
        x = [round(3000 * math.sin(i * 2 * math.pi * 220 / listen.FULL)) for i in range(listen.FULL)]
        self.assertEqual(listen.clicks(listen.jumps(x)), [])
        x[24000] = x[24300] = 20000                  # two jumps six milliseconds apart are one click
        found = listen.clicks(listen.jumps(x))
        self.assertEqual(len(found), 1)
        self.assertAlmostEqual(found[0], 0.5, delta=0.02)


if __name__ == "__main__":
    unittest.main()
