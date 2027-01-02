import unittest
from unittest import mock

import context
import join
import levels
import plan


def quiet(test):
    """No sound is measured: every gain is 1."""
    for what in ("take_gain", "sentence_gain"):
        patch = mock.patch.object(levels, what, return_value=1.0)
        patch.start()
        test.addCleanup(patch.stop)


class Shots(unittest.TestCase):
    def setUp(self):
        quiet(self)
        self.film = context.film()

    def test_a_stamp_is_never_later_than_its_frame(self):
        for n in range(0, 2200, 7):
            self.assertLessEqual(plan.stamp(n), n / 24 + 1e-9)
            self.assertGreater(plan.stamp(n), n / 24 - 0.0011)

    def test_every_shot_lasts_until_the_next_one_has_fully_arrived(self):
        self.assertEqual(plan.stops(self.film), [4 * 24 + 2, 8 * 24 + 18, 12 * 24])
        first = plan.shot(self.film, self.film.TABLE[0], plan.stops(self.film)[0])
        self.assertAlmostEqual(first["end"] - first["start"], 98 / 24, delta=0.002)

    def test_a_short_take_stands_still_at_its_end(self):
        self.assertNotIn("tail", plan.shot(self.film, (0.0, "s3_a", 3.0, "cut", 0.0), 48))
        self.assertAlmostEqual(plan.shot(self.film, (0.0, "s3_a", 3.0, "cut", 0.0), 54)["tail"], 0.25, delta=0.002)

    def test_ways_in_are_passed_on_except_the_plain_ones(self):
        self.assertEqual([plan.shot(self.film, row, 300).get("enter") for row in self.film.TABLE], [None, None, "paw"])
        self.assertEqual(plan.shot(self.film, (0.0, "s3_a", 0.0, "wipeleft", 0.5), 300)["enter"], "wipeleft")

    def test_the_planned_length_is_the_length_of_the_joined_film(self):
        cut = plan.build(self.film)
        self.assertAlmostEqual(join.total(join.lengths(cut["shots"]), cut["fades"]), self.film.END, delta=0.05)

    def test_the_length_of_a_take_is_counted_in_the_clip_whatever_the_table_says(self):
        with mock.patch("os.path.exists", return_value=True), mock.patch.object(plan.tools, "pictures", return_value=120) as counted:
            self.assertEqual(plan.length(context.film(LENGTH={"s9_a": 8}), "s9_a"), 5.0)
        self.assertEqual(counted.call_args[0][0], "/film/clips/s9_a.mp4")

    def test_without_the_clip_the_table_counts(self):
        self.assertEqual(plan.length(context.film(LENGTH={"s9_a": 8}), "s9_a"), 8)
        with self.assertRaisesRegex(SystemExit, "s9_a.mp4 is not in clips/"):
            plan.length(context.film(LENGTH={}), "s9_a")


class Places(unittest.TestCase):
    def setUp(self):
        self.film = context.film()

    def test_moments_are_found_on_the_film_or_reported_as_cut_out(self):
        self.assertEqual(plan.on_film(self.film, "s2_a", 3.5), 6.5)
        self.assertIsNone(plan.on_film(self.film, "s2_a", 0.5))

    def test_a_place_is_a_second_a_moment_a_take_or_a_little_later(self):
        self.assertEqual([plan.when(self.film, p) for p in (2.5, "the bark", "s3_a", ("the bark", 0.25), ("s3_a", -1))], [2.5, 5.0, 8.0, 5.25, 7.0])

    def test_a_line_is_found_by_some_of_its_words(self):
        self.assertEqual(plan.hears(self.film, "is Comet"), 5.0)
        with self.assertRaisesRegex(SystemExit, "No off-screen line says 'is Button'"):
            plan.hears(self.film, "is Button")

    def test_a_place_that_is_not_in_the_film_is_named(self):
        with self.assertRaisesRegex(SystemExit, "s9_a is neither a take nor a moment"):
            plan.when(self.film, ("s9_a", 0.5))
        with mock.patch.dict(self.film.MOMENTS, {"the bark": ("s2_a", 99.0)}), self.assertRaisesRegex(SystemExit, "the bark is neither"):
            plan.when(self.film, ("the bark", 0.25))

    def test_effects_and_sentences_are_laid_over_the_film(self):
        quiet(self)
        said, effect = plan.overlays(context.film(EFFECTS=[("the bark", "light.wav", 0.0, 2.2, -13.0)]))
        self.assertEqual((said["at"], said["end"], said["file"]), (5.0, 11.56, "/film/clips/vo_a_m.wav"))
        self.assertEqual((effect["at"], effect["gain"]), (5.0, -13.0))

    def test_the_script_is_everything_in_the_order_in_which_one_hears_it(self):
        scenes = [context.scene(n=1, line="Hello!"), context.scene(n=3, line="Goodbye!")]
        self.assertEqual(plan.script(self.film, scenes), "Hello! This is Comet. Goodbye!")


class Problems(unittest.TestCase):
    def found(self, **tables):
        return " ".join(plan.problems(context.film(**tables)))

    def test_a_good_film_has_none(self):
        self.assertEqual(plan.problems(context.film()), [])

    def test_overlapping_sentences(self):
        self.assertEqual(plan.clashes([(3, 4), (0, 1), (0.5, 2)]), [((0, 1), (0.5, 2))])
        self.assertIn("on top of each other", self.found(OVER=[(1.5, "vo_a", 0.0, 1.0, "Oh.")]))

    def test_a_moment_or_a_word_that_was_cut_out(self):
        self.assertIn("moments that were cut out: ['the bark']", self.found(MOMENTS={"the bark": ("s2_a", 0.5)}))
        self.assertIn("words that were cut off", self.found(SPOKEN=[("s1_a", 3.0, 5.0)]))

    def test_words_before_she_is_seen(self):
        self.assertIn("before she is seen", self.found(SPOKEN=[("s3_a", 0.6, 1.5)]))
        self.assertEqual(self.found(SPOKEN=[("s3_a", 1.3, 1.9)]), "")

    def test_words_after_the_end(self):
        self.assertIn("after the end", self.found(OVER=[(11.5, "vo_a", 0.0, 1.0, "Oh.")]))

    def test_a_take_that_ends_before_the_next_scene_comes(self):
        self.assertIn("a still picture, because the take has no more: ['s1_a for 1.0 s']", self.found(LENGTH={"s1_a": 3, "s2_a": 6, "s3_a": 5}))
        self.assertIn("s3_a for 1.0 s", self.found(LENGTH={"s1_a": 6, "s2_a": 6, "s3_a": 3}))
        self.assertEqual(self.found(LENGTH={"s1_a": 6, "s2_a": 5.5, "s3_a": 5}), "")          # a quarter of a second under the paw print: nobody sees it

    def test_every_line_is_listed_with_its_second_and_its_scene(self):
        self.assertEqual(plan.landing(context.film()).splitlines(), ["   1.00 to   2.00  s1_a   (on camera)", "   5.00 to   6.50  s2_a   This is Comet."])

    def test_a_draft_can_be_checked_before_anything_is_filmed(self):
        with mock.patch.object(plan.tools, "load", return_value=context.film()), mock.patch("builtins.print") as said:
            plan.main()
        text = "\n".join(call[0][0] for call in said.call_args_list)
        for part in ("A draft: 4 clips are not here yet", "setup.py get film", "This is Comet.", "the bark 5.0", "no problems"):
            self.assertIn(part, text)

    def test_the_report_names_the_pictures_that_stand_still(self):
        self.assertEqual(plan.standing({"shots": [{"file": "a/s1_a.mp4", "tail": 0.5}, {"file": "a/s2_a.mp4"}]}), "s1_a 0.5 s")
        quiet(self)
        text = plan.report(context.film(), plan.build(context.film()))
        for part in ("film 12.0", "the bark 5.0", "s2_a +1.0"):
            self.assertIn(part, text)


if __name__ == "__main__":
    unittest.main()
