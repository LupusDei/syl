"""TITLE OF THE FILM: does the edit tell the story? Runs without the clips: python3 test_film.py"""
import os
import sys
import unittest

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, os.path.join(HERE, "..", "kit"))
import plan  # noqa: E402
import prompts  # noqa: E402
import tools  # noqa: E402

FILM, SCENES = tools.load("edit", HERE), tools.load("scenes", HERE)


class Film(unittest.TestCase):
    def test_every_scene_keeps_the_rules(self):
        self.assertEqual(prompts.broken(SCENES), [])

    def test_the_tables_have_no_mistakes(self):
        self.assertEqual(plan.problems(FILM), [])

    # What matters in this story, by its moments and its lines. Yours has others: put them here.
    def test_something_moves_before_she_says_so(self):
        self.assertLess(plan.when(FILM, "the cloud moves"), plan.hears(FILM, "something moved"))


if __name__ == "__main__":
    unittest.main()
