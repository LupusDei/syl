"""The transitions are looked at for real: ffmpeg draws single pictures of them, and their points are compared with what they should be."""
import itertools
import math
import subprocess
import unittest

import context  # noqa: F401
import join
import tools


def picture(expression: str, middle: float) -> bytes:
    """One frame of a transition from black to white, halfway or wherever asked (720x960, brightness only).
    At one frame a second only the wanted frame is computed: the transition is placed so that second 1 is the moment asked for."""
    source = "s=720x960:r=1:d=3"
    return subprocess.run([tools.program("ffmpeg"), "-v", "error", "-f", "lavfi", "-i", f"color=black:{source}", "-f", "lavfi", "-i", f"color=white:{source}",
                           "-filter_complex", f"[0]settb=1/1000[a];[1]settb=1/1000[b];[a][b]xfade=transition={expression}:duration=1:offset={1 - middle:.3f},trim=start_frame=1:end_frame=2,format=gray", "-frames:v", "1", "-f", "rawvideo", "-"], check=True, capture_output=True).stdout


class Timeline(unittest.TestCase):
    SHOTS = [{"file": "a", "start": 1.0, "end": 5.0}, {"file": "b", "start": 0.0, "end": 3.0, "tail": 0.5, "enter": "star"}]

    def test_length_counts_the_held_frame(self):
        self.assertEqual(join.lengths(self.SHOTS), [4.0, 3.5])

    def test_transition_overlaps_both_shots(self):
        self.assertEqual(join.offsets([4.0, 3.5], [0.5]), [3.5]); self.assertEqual(join.total([4.0, 3.5], [0.5]), 7.0)

    def test_named_and_plain_transitions(self):
        self.assertTrue(join.enter(self.SHOTS[1]).startswith("custom:")); self.assertEqual(join.enter(self.SHOTS[0]), "fade")
        self.assertEqual(join.enter({"enter": "wipeleft"}), "wipeleft")

    def test_command_has_one_input_per_shot_and_voice(self):
        voices = [{"file": "v", "start": 1.0, "end": 2.0, "at": 3.25, "gain": 1.5}]
        cmd = join.command(self.SHOTS, [0.5], voices, "out.mp4")
        self.assertEqual(cmd.count("-i"), 3); self.assertIn("adelay=3250:all=1", " ".join(cmd)); self.assertIn("amix=inputs=2", " ".join(cmd))

    def test_silence_at_the_end_of_a_take_is_never_endless(self):
        """A plain apad once kept ffmpeg running for ever; the padding must name its length."""
        text = join.heard(1, self.SHOTS[1], 3.5)
        self.assertIn("apad=whole_dur=3.500,atrim=0:3.500", text)
        self.assertNotIn("apad,", text)

    def test_picture_and_sound_die_away_together(self):
        text = " ".join(join.command(self.SHOTS, [0.5], [], "out.mp4", fade_out=0.8))
        self.assertIn("fade=t=out:st=6.2:d=0.8[vend]", text); self.assertIn("afade=t=out:st=6.2:d=0.8[aend]", text)

    def test_the_sound_can_be_made_without_the_picture(self):
        full, quick = (" ".join(join.command(self.SHOTS, [0.5], [], "out.mp4", black=b)) for b in (False, True))
        self.assertIn("xfade", full); self.assertNotIn("xfade", quick); self.assertIn("color=black", quick)
        self.assertEqual(*(t[t.index("acrossfade"):t.index("[ax1]")] for t in (full, quick)))

    def test_ending_can_open_from_black(self):
        self.assertIn("fade=t=in", join.ending("v", 10, 1, 0.5)); self.assertNotIn("fade=t=in", join.ending("v", 10, 1))


class Star(unittest.TestCase):
    def test_tips_and_notches(self):
        self.assertAlmostEqual(join.reach(0), 1.0); self.assertAlmostEqual(join.reach(math.pi / 5), 0.5); self.assertAlmostEqual(join.reach(2 * math.pi / 5), 1.0)

    def test_star_grows_from_the_middle(self):
        frame = picture(join.star(), 0.5)
        self.assertGreater(frame[480 * 720 + 360], 240)          # the new picture in the middle
        self.assertLess(frame[5 * 720 + 5], 15)                  # still the old one in the corner

    def test_no_speckles(self):
        """Away from the outline every point shows purely the old or purely the new picture."""
        frame, half = picture(join.star(), 0.5), 0.25 * 1290
        wrong = 0
        for y in range(0, 960, 4):
            for x in range(0, 720, 4):
                depth = half * join.reach(math.atan2(x - 360, 480 - y) + 0.3) - math.hypot(x - 360, y - 480)
                if abs(depth) > 40:                             # a frame early or late moves the edge a little
                    wrong += (frame[y * 720 + x] > 128) != (depth > 0)
        self.assertEqual(wrong, 0)

    def test_new_picture_fills_everything_at_the_end(self):
        frame = picture(join.star(), 0.96)
        self.assertGreater(min(frame[5 * 720 + 5], frame[955 * 720 + 715], frame[480 * 720 + 360]), 240)

    def test_a_star_can_grow_anywhere_and_still_fills_everything(self):
        early, late = picture(join.NAMED["starburst"], 0.35), picture(join.NAMED["starburst"], 0.94)
        self.assertGreater(early[int(0.71 * 960) * 720 + int(0.52 * 720)], 240)     # the new picture appears low in the middle
        self.assertLess(early[100 * 720 + 360], 15)                                 # and not yet at the top
        self.assertGreater(min(late[5 * 720 + 5], late[5 * 720 + 715], late[955 * 720 + 5], late[955 * 720 + 715]), 240)

    def test_flash_is_flat_in_the_middle(self):
        for flash in ("violet", "lick"):
            frame = picture(join.NAMED[flash], 0.5)
            self.assertLess(max(frame) - min(frame), 4)


def inside(pad: tuple, x: float, y: float) -> float:
    """Pixels inside one oval of the paw, worked out again without ffmpeg."""
    mx, my, a, b, lean = pad
    u, v = abs(x) - mx * 475, y - my * 475
    return min(a, b) * (475 - math.hypot((u * math.cos(lean) + v * math.sin(lean)) / a, (v * math.cos(lean) - u * math.sin(lean)) / b))


def clear_points() -> dict:
    """{point: brightness it should have} for every fourth point that lies clearly inside or outside the paw"""
    depth = {(x, y): max(inside(pad, x - 360, y - 576) for pad in join.PADS) for y, x in itertools.product(range(0, 960, 4), range(0, 720, 4))}
    return {point: 255 * (d > 0) for point, d in depth.items() if abs(d) > 14}


class Paw(unittest.TestCase):
    """The big pad sits in the middle at 60 % of the height; halfway through, one paw unit is 475 pixels."""
    @classmethod
    def setUpClass(cls):
        cls.half = picture(join.paw(lean=0.0), 0.5)

    def shade(self, x: float, y: float) -> int:
        """Brightness at a point given in paw units from the middle of the big pad."""
        return self.half[round(576 + y * 475) * 720 + round(360 + x * 475)]

    def test_the_pad_and_four_toes_show_the_new_picture(self):
        for x, y in ((0, 0), (0.6, -0.44), (-0.6, -0.44), (0.23, -0.78), (-0.23, -0.78)):
            self.assertGreater(self.shade(x, y), 240, (x, y))

    def test_between_the_toes_it_is_still_the_old_picture(self):
        for x, y in ((0, -0.55), (0.5, -0.82), (-0.5, -0.82), (0, -1.1), (0, 0.6)):
            self.assertLess(self.shade(x, y), 15, (x, y))

    def test_every_point_away_from_the_outline_shows_purely_the_old_or_the_new_picture(self):
        self.assertEqual([(x, y) for (x, y), shade in clear_points().items() if self.half[y * 720 + x] != shade], [])

    def test_the_outline_glows(self):
        self.assertTrue(180 < self.shade(0, 0.42) < 230, self.shade(0, 0.42))

    def test_the_new_picture_fills_everything_at_the_end(self):
        frame = picture(join.NAMED["paw"], 13 / 14)              # the last of the 14 frames it lasts in the film
        self.assertGreater(min(frame[5 * 720 + 5], frame[5 * 720 + 715], frame[955 * 720 + 5], frame[955 * 720 + 715], frame[480 * 720 + 360]), 240)


if __name__ == "__main__":
    unittest.main()
