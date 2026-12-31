import unittest
from unittest import mock

import context
import balance
import levels
import tone
import tools
import verify


class Gains(unittest.TestCase):
    def report(self, mean, peak):
        return mock.patch.object(levels, "report", return_value=f"mean_volume: {mean} dB max_volume: {peak} dB")

    def test_every_sentence_reaches_the_level_of_the_voice(self):
        with self.report(-20.0, -9.0):
            self.assertEqual(levels.sentence_gain(context.film(), "vo_a_m.wav", 0, 1, "This is Comet."), levels.VOICE + 20)
            self.assertEqual(levels.sentence_gain(context.film(LIFT={"we're home!": 1.0}), "vo_a_m.wav", 0, 1, "we're home!"), levels.VOICE + 21)

    def test_a_loud_moment_keeps_a_sentence_from_getting_too_loud(self):
        with self.report(-30.0, -6.0):
            self.assertEqual(levels.sentence_gain(context.film(), "vo_a_m.wav", 0, 1, "This is Comet."), levels.PEAK + 6)

    def test_long_sentences_count_more_on_camera(self):
        film = context.film(SPOKEN=[("s1_a", 0, 3), ("s1_a", 5, 6), ("s2_a", 5, 6)])
        with mock.patch.object(levels, "level", side_effect=lambda path, a, b: -10.0 if a == 0 else -30.0):
            self.assertEqual(levels.take_gain(film, "s1_a", 6), round(levels.VOICE + 15, 1))

    def test_a_scene_without_words_is_levelled_by_itself_unless_the_film_says_how(self):
        with mock.patch.object(levels, "level", return_value=-30.0):
            self.assertEqual(levels.take_gain(context.film(), "s2_a", 6), levels.QUIET + 30)
            self.assertEqual(levels.take_gain(context.film(SCENE={"s2_a": 4}), "s2_a", 6), 4)

    def test_a_scene_that_was_filmed_almost_silent_is_not_blown_up_to_noise(self):
        with mock.patch.object(levels, "level", return_value=-62.0):
            self.assertEqual(levels.take_gain(context.film(), "s2_a", 6), levels.MOST)
            self.assertEqual(levels.take_gain(context.film(SPOKEN=[("s2_a", 1, 2)]), "s2_a", 6), levels.VOICE + 62)       # a whisper is still wanted

    def test_a_sentence_that_still_sounds_where_it_is_cut_is_found(self):
        film = context.film(OVER=[(5.0, "vo_a", 10.0, 11.5, "Eight socks."), (7.0, "vo_a", 0.03, 1.0, "Oh.")])
        with mock.patch.object(tools, "ffmpeg", side_effect=lambda *a: f"mean_volume: {-30 if a[1] == '11.5' else -60} dB"):
            self.assertEqual(levels.clipped(film), ["not quiet yet where it is cut: Eight socks. (end)"])


class Balance(unittest.TestCase):
    def test_the_sentence_that_is_hardest_to_understand_is_named(self):
        self.assertEqual(balance.weakest([(1.0, 2.0), (32.95, 33.7), (40.0, 42.0)], [-19, -17, -20], [-36, -30, -38]), (13, 32.95))

    def test_the_inspection_says_where_to_listen(self):
        with mock.patch.object(balance, "compare", return_value=(8.4, 32.95, "")), mock.patch.object(verify.build, "joined", return_value=""):
            self.assertEqual(verify.voice(None, "f.mp4"), (False, "her voice is at least 8.4 dB above the music (10 or more); least at 32.95 s"))

    def test_quiet_stretches_lie_between_the_sentences(self):
        self.assertEqual(balance.quiet([(5, 6), (1, 2), (6.1, 7)], 10), [(0.0, 1), (2, 5), (7, 10)])


class Tone(unittest.TestCase):
    def test_her_voice_is_grouped_by_recording_before_and_after(self):
        film = context.film()
        groups = tone.groups(film)
        self.assertEqual(set(groups), {"on camera", "vo_a", "vo_a_m"})
        self.assertEqual(groups["vo_a_m"], [("vo_a_m.wav", 10.0, 11.5)])

    def test_a_recording_without_a_correction_is_copied_as_it_is(self):
        self.assertIn("anull", tone.command(context.film(), "vo_a"))
        self.assertIn("equalizer=f=2300", " ".join(tone.command(context.film(TONE={"vo_a": "equalizer=f=2300"}), "vo_a")))

    def test_the_table_has_a_line_for_every_group(self):
        with mock.patch.object(tone, "colour", return_value=[-1.0] * len(tone.BANDS)):
            self.assertEqual([line.split()[0] for line in tone.table(context.film()).splitlines()], ["Hz", "on", "vo_a", "vo_a_m"])


if __name__ == "__main__":
    unittest.main()
