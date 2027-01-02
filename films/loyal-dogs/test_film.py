"""Syl and the Loyal Dogs: does the edit tell the story? Runs without the clips (one test needs them): python3 test_film.py"""
import os
import re
import sys
import unittest
from unittest import mock

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, os.path.join(HERE, "..", "kit"))
import bed  # noqa: E402
import levels  # noqa: E402
import plan  # noqa: E402
import prompts  # noqa: E402
import tools  # noqa: E402

FILM, SCENES = tools.load("edit", HERE), tools.load("scenes", HERE)


def moment(name: str) -> float:
    return plan.moment(FILM, name)


def starts(line: str) -> float:
    return next(plan.when(FILM, at) for at, *_, words in FILM.OVER if words == line)


def finishes(line: str) -> float:
    return next(plan.when(FILM, at) + b - a for at, _, a, b, words in FILM.OVER if words == line)


class Scenes(unittest.TestCase):
    def test_every_scene_keeps_the_rules(self):
        self.assertEqual(prompts.broken(SCENES), [])

    def test_it_stays_cheap(self):
        self.assertLessEqual(prompts.credits(SCENES), 100)

    def test_the_dogs_names_are_never_spoken_on_camera(self):
        """So that a dog can still get another name: that changes only the cheap off-screen lines."""
        for s in SCENES.SCENES:
            self.assertNotRegex(s["line"], "Comet|Button|Noodle")

    def test_every_dog_is_loved(self):
        for dog in ("golden dog", "puppy", "dachshund"):
            self.assertGreaterEqual(sum(dog in s["who"] for s in SCENES.SCENES), 5, dog)

    def test_every_recorded_line_is_in_the_film(self):
        said = " ".join(words for *_, words in FILM.OVER)
        self.assertEqual(re.findall(r"[a-z']+", said.lower()), re.findall(r"[a-z']+", " ".join(line for _, line in SCENES.NARRATION).lower()))


class Edit(unittest.TestCase):
    def test_it_lasts_about_ninety_seconds_and_has_no_mistakes(self):
        self.assertLess(FILM.END, 91)
        self.assertEqual(plan.problems(FILM), [])

    def test_a_picture_stands_still_only_while_the_next_one_is_already_covering_it(self):
        with mock.patch.object(levels, "take_gain", return_value=0.0), mock.patch.object(levels, "sentence_gain", return_value=0.0):
            cut = plan.build(FILM)
        for held, fade in zip(cut["shots"], [*cut["fades"], 0]):
            self.assertLessEqual(held.get("tail", 0), fade / 3, held["file"])

    def test_words_and_noises_answer_each_other(self):
        """This is Comet. - WOOF - He is my best friend.   we're home! - WOOF   one minute. - and he leaps"""
        for before, noise, after in (("This is Comet.", "Comet barks", "He is my best friend."), ("Cool Jacker's best friend.", "Noodle barks", "He is very,"),
                                     ("They wait at the window.", "a whine", "And wait."), ("we're home!", "first bark", "They do that every time."),
                                     ("one minute.", "the leap", "When it rains,"), ("Even up a web.", "the forehead", "Oh, Noodle.")):
            self.assertTrue(starts(before) < moment(noise) < starts(after), noise)
        for line, noise in (("This is Comet.", "Comet barks"), ("Cool Jacker's best friend.", "Noodle barks"), ("They wait at the window.", "a whine"), ("we're home!", "first bark"), ("one minute.", "the leap")):
            self.assertLess(finishes(line), moment(noise) + 0.02, line)

    def test_what_she_names_is_already_there(self):
        for line, sight in (("Noodle.", "a nose"), ("Cool Jacker's best friend.", "the spider is seen"), ("look at those faces.", "faces fall"), ("one minute.", "he is back"), ("Comet doesn't say a word.", "Comet comes")):
            self.assertLess(moment(sight), starts(line), line)

    def test_the_tongue_covers_the_lens_in_the_middle_of_its_transition(self):
        row = next(r for r in FILM.TABLE if r[3] == "lick")
        self.assertAlmostEqual(row[0] + row[4] / 2, moment("the lens is licked"), delta=0.05)

    def test_the_last_lick_is_seen_before_the_picture_goes(self):
        self.assertLess(moment("last lick"), FILM.END - FILM.CLOSING)

    @unittest.skipUnless(os.path.exists(tools.clip(FILM, "vo_a.wav")), "needs the recording: python3 ../kit/setup.py get loyal-dogs")
    def test_every_sentence_has_ended_before_it_is_faded_out_and_starts_from_quiet(self):
        self.assertEqual(levels.clipped(FILM), [])


class Music(unittest.TestCase):
    def test_it_is_silent_only_when_they_go_out_and_while_the_spider_is_gone(self):
        out, gone = bed.gaps(FILM, 0.6)
        self.assertTrue(plan.when(FILM, "s5_a") < out[0] < out[1] < moment("faces fall") + 0.2, out)
        self.assertAlmostEqual(gone[0], moment("the spider is gone"), delta=0.1)
        self.assertAlmostEqual(gone[1], moment("the leap"), delta=0.1)

    def test_the_paw_print_falls_on_the_bar_in_which_the_music_opens_up(self):
        opens = bed.begins(FILM, FILM.MUSIC[0]) + 8.05 - FILM.MUSIC[0][1]
        paw = FILM.TABLE[1]
        self.assertTrue(paw[0] < opens < paw[0] + paw[4], opens)

    def test_no_passage_is_heard_twice(self):
        for a in FILM.MUSIC:
            for b in FILM.MUSIC:
                self.assertFalse(a is not b and a[0] == b[0] and a[1] < b[1] < a[2] - 0.6, (a, b))

    def test_the_last_chord_still_sounds_when_the_picture_goes(self):
        self.assertGreater(bed.ends(FILM, FILM.MUSIC[-1]), FILM.END)


if __name__ == "__main__":
    unittest.main()
