import json
import os
import shutil
import subprocess
import sys
import tempfile
import unittest
from unittest import mock

import weave

SWIFT = shutil.which("swiftc")
LIVE = "SYL_LOOM" in os.environ         # building the program takes half a minute, so it is only tried on request


class Plan(unittest.TestCase):
    def test_what_is_nearly_always_the_same_can_be_left_out(self):
        with mock.patch.object(weave.tools, "program", return_value="ffmpeg"):
            plan = weave.complete({"seconds": 2, "shots": [], "width": 834})
        self.assertEqual((plan["fps"], plan["width"], plan["height"], plan["labels"], plan["ffmpeg"]), (24, 834, 960, [], "ffmpeg"))

    def test_the_pieces_cover_every_picture_once(self):
        self.assertEqual(weave.slices(10, 3), [(0, 3), (3, 7), (7, 10)])
        self.assertEqual(weave.slices(2, 6), [(0, 1), (1, 2)])

    def test_the_example_is_a_whole_plan(self):
        with open(os.path.join(weave.LOOM, "example.json")) as file:
            plan = json.load(file)
        needed = {"file", "start", "last", "at", "until"}
        self.assertTrue(all(needed <= set(shot) for shot in plan["shots"]))
        self.assertEqual(max(shot["until"] for shot in plan["shots"]), plan["seconds"])

    def test_a_mistake_in_the_plan_is_told_in_the_words_of_the_loom(self):
        with mock.patch.object(weave, "weaver", return_value=sys.executable), self.assertRaisesRegex(SystemExit, "The loom stopped"):
            weave.draw(".", "-c", "raise ValueError('no such scene')")


@unittest.skipUnless(SWIFT and LIVE, "set SYL_LOOM=1 on a Mac to build the loom and run its own tests")
class Loom(unittest.TestCase):
    def test_the_tests_of_the_loom_itself(self):
        with tempfile.TemporaryDirectory() as place:
            built = os.path.join(place, "tests")
            subprocess.run([SWIFT, "-O", "-o", built, os.path.join(weave.LOOM, "loom.swift"), os.path.join(weave.LOOM, "tests", "main.swift")], check=True, capture_output=True)
            done = subprocess.run([built], capture_output=True, text=True)
        self.assertEqual((done.returncode, "all OK" in done.stdout), (0, True), done.stdout)


if __name__ == "__main__":
    unittest.main()
