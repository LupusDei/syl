import json
import os
import re
import tempfile
import unittest
import zipfile
from unittest import mock

import context
import cast
import prompts
import tools

EXAMPLE = [{"spoken": "Mee-ra", "heard": ["Mira"]}, {"spoken": "Thee-oh", "heard": ["Theo"]}]


class Case(unittest.TestCase):
    def setUp(self):
        for patch in (mock.patch.object(tools, "children", return_value=EXAMPLE), mock.patch.object(prompts, "upload_id", side_effect=lambda film, name: f"id of {name}")):
            patch.start()
            self.addCleanup(patch.stop)

    def film(self, *scenes, **tables):
        return context.film(SCENES=list(scenes) or [context.scene()], NARRATION=[("", "This is Comet."), ("Slowly", "{child1}.")], **tables)

    def wrong(self, **fields):
        return " | ".join(prompts.wrong(self.film(), context.scene(**fields)))


class Prompts(Case):
    def test_pictures_are_numbered_in_the_order_in_which_they_are_sent(self):
        text = prompts.prompt(self.film(), context.scene())
        self.assertTrue(text.startswith("@Image1 shows Syl, the glowing starlight woman"))
        self.assertIn("framed like @Image1", text)
        self.assertIn("@Image3 shows Cool Jacker", text)
        self.assertNotRegex(text, r"[{}]")

    def test_names_are_put_into_the_spoken_line(self):
        self.assertIn('"Mee-ra, Thee-oh, hello!"', prompts.prompt(self.film(), context.scene()))

    def test_voice_samples_are_sent_only_when_she_speaks(self):
        loud, silent = (prompts.request(self.film(), context.scene(line=line)) for line in ("Hello!", ""))
        kinds = [[m["role"] for m in r["params"]["medias"]].count("audio_references") for r in (loud, silent)]
        self.assertEqual(kinds, [len(cast.VOICE), 0])
        self.assertIn("Nobody speaks", silent["params"]["prompt"])
        self.assertIn("@Audio1, @Audio2 and @Audio3 are 3 recordings of Syl's own voice", loud["params"]["prompt"])

    def test_a_request_asks_for_an_upright_picture_and_the_length_of_the_scene(self):
        params = prompts.request(self.film(), context.scene(seconds=7))["params"]
        self.assertEqual((params["model"], params["duration"], params["aspect_ratio"], params["mode"]), ("muse_video_2_0", 7, "3:4", "generate"))

    def test_counting(self):
        self.assertEqual(prompts.count(["puppy"]), "There is only one puppy.")
        self.assertEqual(prompts.count(["Syl", "spider", "golden dog"]), "There is only one Syl, only one spider and only one golden dog.")

    def test_a_film_can_bring_its_own_pictures(self):
        film = self.film(PICTURES={"SOCKS": ("pictures/socks.jpg", "eight tiny socks", "dachshund")})
        self.assertIn("@Image1 shows eight tiny socks.", prompts.prompt(film, context.scene(who="dachshund", pictures="SOCKS", action="The scene in {SOCKS}.", line="")))

    def test_the_narration_is_one_request_with_a_line_for_every_line(self):
        text = prompts.narration(self.film())
        self.assertEqual(text.splitlines()[1:], ['"This is Comet."', 'Slowly: "Mee-ra."'])

    def test_requests_are_written_for_the_scenes_asked_for_and_packed(self):
        with tempfile.TemporaryDirectory() as folder, mock.patch.object(tools, "out", return_value=f"{folder}/b1.json"), mock.patch("builtins.print") as said:
            prompts.write(self.film(context.scene(n=1), context.scene(n=2, seconds=5), context.scene(n=3)), "b1.json", "2")
            with zipfile.ZipFile(f"{folder}/b1.zip") as packed:
                written = json.loads(packed.read("b1.json"))
        self.assertEqual([r["index"] for r in written["requests"]], [2])
        self.assertIn("5 credits", said.call_args[0][0])

    def test_no_empty_file_is_left_when_a_picture_has_not_been_uploaded(self):
        missing = mock.patch.object(prompts, "upload_id", side_effect=SystemExit("DUO has not been uploaded yet"))
        with tempfile.TemporaryDirectory() as folder, mock.patch.object(tools, "out", return_value=f"{folder}/b1.json"), missing:
            with self.assertRaises(SystemExit):
                prompts.write(self.film(context.scene(n=1)), "b1.json")
            self.assertEqual(os.listdir(folder), [])

    def test_a_prompt_is_shown_without_the_names_but_sent_with_them(self):
        with mock.patch("builtins.print") as said:
            prompts.show(self.film(context.scene()), "1")
        self.assertIn('"{child1}, {child2}, hello!"', said.call_args[0][0])
        self.assertIn("Mee-ra, Thee-oh, hello!", prompts.request(self.film(context.scene()), context.scene())["params"]["prompt"])


class Rules(Case):
    def test_a_good_scene_breaks_none(self):
        self.assertEqual(self.wrong(), "")

    def test_somebody_in_a_picture_who_is_not_in_the_scene(self):
        self.assertIn("DUO shows spider, who is not in this scene", self.wrong(who="Syl, unicorn"))

    def test_somebody_in_the_scene_whom_no_picture_shows(self):
        self.assertIn("no picture shows golden dog", self.wrong(who="Syl, unicorn, spider, golden dog"))

    def test_an_unknown_picture_or_placeholder(self):
        self.assertEqual(self.wrong(pictures="DUO UNI CJ HORSE"), "unknown picture HORSE")
        self.assertIn("{COMET} in the action", self.wrong(action="{SYL} pets {COMET}"))

    def test_amounts(self):
        for why, fields in (("whole number", dict(seconds=3)), ("whole number", dict(seconds=4.5)), ("too many", dict(line="word " * 40)), ("numbers as words", dict(line="We have 8 socks.")),
                            ("most ever tried", dict(pictures="DUO UNI CJ GREET FACE DUOFACE SHADES"))):
            self.assertIn(why, self.wrong(**fields), fields)

    def test_her_lips_must_stay_closed_when_she_is_seen_but_does_not_speak(self):
        self.assertIn("lips stay closed", self.wrong(line=""))
        self.assertEqual(self.wrong(line="", action="{SYL} Her lips stay closed the whole time."), "")
        self.assertEqual(self.wrong(who="spider", pictures="CJ", line="", action="He waves."), "")

    def test_names_of_children_only_in_the_spoken_line_and_only_as_placeholders(self):
        self.assertIn("only in the line that is spoken", self.wrong(action="{SYL} waves at {child1}"))
        self.assertIn("written out", self.wrong(line="Mira, hello!"))
        self.assertIn("written out", self.wrong(sounds="Theo laughs"))
        self.assertEqual(self.wrong(sounds="a theorbo"), "")

    def test_the_children_are_greeted_first_and_last(self):
        named, other = context.scene(), context.scene(n=2, line="Hello!")
        self.assertEqual(prompts.bookends(self.film(named, other, context.scene(n=3))), [])
        self.assertIn("scenes [1]", prompts.bookends(self.film(named, other))[0])

    def test_the_cost_is_one_credit_a_second(self):
        film = self.film(context.scene(n=1, seconds=8), context.scene(n=2, seconds=5))
        self.assertEqual((prompts.credits(film), prompts.credits(film, [2])), (13, 5))

    def test_the_whole_cost_is_known_before_anything_is_ordered(self):
        """The voice is paid for by the length of the request: 1,026 characters cost 5.47 credits."""
        film = self.film(context.scene(seconds=90), ORDERS=[order(), order(use_case="places")])
        with mock.patch.object(prompts, "narration", return_value="x" * 1026):
            self.assertEqual(prompts.cost(film), "1 scenes, 90 seconds = 90 credits; the off-screen voice about 5.4; new pictures 2.25; together about 98, with some retakes up to 112")

    def test_a_picture_of_syl_that_also_shows_the_unicorn(self):
        alone = dict(who="Syl", action="{SYL} Nobody sits on her shoulders.", line="Hello!")
        self.assertIn("FACE also shows the unicorn", self.wrong(pictures="FACE", **alone))
        self.assertEqual(self.wrong(pictures="FACE SOLO", **alone), "")
        self.assertIn("nobody sits on Syl's shoulders", self.wrong(pictures="FACE SOLO", **{**alone, "action": "{SYL}"}))

    def test_off_screen_lines_without_numerals_and_without_names(self):
        for why, lines in (("line 2: write numbers as words", [("", "One."), ("", "All 8 of them.")]), ("line 1: the children's names", [("", "{child1}, look!")]), ("line 1: the children's names", [("Like Theo", "Look!")])):
            self.assertEqual([found[:len(why)] for found in prompts.unspeakable(context.film(NARRATION=lines))], [why])
        self.assertEqual(prompts.unspeakable(context.film(NARRATION=[("Slowly", "One, two.")])), [])


def order(**fields) -> dict:
    return {"makes": "socks,sleep", "use_case": "film_story", "aspect_ratio": "3:2", "references": "DOGS HOUSE", "prompt": "Two separate pictures ...", **fields}


class Orders(Case):
    """Pictures that are drawn for one film."""
    TWO = {"SOCKS": ("pictures/socks.jpg", "eight socks", ""), "SLEEP": ("pictures/sleep.jpg", "all asleep", "")}

    def broken(self, *orders, pictures=TWO):
        return " | ".join(prompts.misordered(context.film(PICTURES=pictures, ORDERS=list(orders), HERE=context.FILMS)))

    def test_the_references_are_sent_in_the_order_in_which_the_prompt_counts_them(self):
        with mock.patch("builtins.print") as said:
            prompts.ask_pictures(context.film(ORDERS=[order(), order(references="", use_case="characters")]), "1")
        asked = json.loads(said.call_args[0][0])
        self.assertEqual(sorted(asked), ["context", "requests"])
        self.assertEqual([(r["index"], r["params"]["use_case"], [m["value"] for m in r["params"]["medias"]]) for r in asked["requests"]], [(1, "film_story", ["id of DOGS", "id of HOUSE"])])

    def test_an_order_that_fits_its_pictures(self):
        self.assertEqual(self.broken(order()), "")

    def test_every_mistake_in_an_order_is_named(self):
        for why, one in (("order 1: 3 parts", order(makes="socks,sleep,socks")), ("order 1: PICTURES has no sock", order(makes="sock")), ("order 1: unknown reference HORSE", order(references="HORSE")),
                         ("order 1: a child's name", order(prompt="Mira's socks")), ("nobody has ordered it: SLEEP", order(makes="socks"))):
            self.assertIn(why, self.broken(one))


class TheCast(unittest.TestCase):
    def test_every_picture_is_there_and_described(self):
        for name, (path, words, _) in cast.CAST.items():
            with self.subTest(name):
                with open(f"{context.FILMS}/{path}", "rb") as file:
                    self.assertEqual(file.read(2), b"\xff\xd8")
                self.assertGreater(len(words), 15)

    def test_no_name_of_a_picture_is_also_a_fixed_sentence(self):
        self.assertFalse(set(cast.CAST) & set(cast.WORDS))

    def test_file_names_are_different_so_that_uploads_can_be_told_apart(self):
        names = [re.sub(".*/", "", path) for path, _, _ in cast.CAST.values()] + [re.sub(".*/", "", v) for v in cast.VOICE + [cast.VOICE_LONG]]
        self.assertEqual(len(names), len(set(names)))


if __name__ == "__main__":
    unittest.main()
