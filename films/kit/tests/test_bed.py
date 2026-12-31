import re
import unittest
from unittest import mock

import context
import bed
import levels
import tools

TWO = [("a.mp3", 0.0, 10.0, 0.0, 1.0, 0.0, 0.5, 1.0), ("b.mp3", 4.0, 12.0, 5.0, "the bark", 2.0, 1.0, 2.0)]


class Bed(unittest.TestCase):
    def setUp(self):
        self.film = context.film(MUSIC=TWO, END=30.5)

    def test_a_piece_sits_so_that_its_chosen_second_is_on_time(self):
        self.assertEqual((bed.begins(self.film, TWO[1]), bed.ends(self.film, TWO[1])), (4.0, 12.0))

    def test_gaps_are_found_and_short_ones_can_be_ignored(self):
        self.assertEqual(bed.gaps(self.film), [(0.0, 1.0), (12.0, 30.5)])
        self.assertEqual(bed.gaps(self.film, longest=1.5), [(12.0, 30.5)])

    def test_strand_waits_for_its_moment_and_fades_at_its_end(self):
        s = bed.strand(1, TWO[1], 12.0, 5.0)
        for part in ("atrim=4.000:12.0", "afade=t=out:st=6.000:d=2.0", "adelay=12000:all=1[p1]", "volume=5.0dB"):
            self.assertIn(part, s)

    def test_a_section_that_would_begin_before_the_film_loses_its_first_moments(self):
        s = bed.strand(0, TWO[1], -1.5, 0.0)
        for part in ("atrim=5.500:12.0", "afade=t=out:st=4.500:d=2.0", "adelay=0:all=1"):
            self.assertIn(part, s)

    def test_every_section_is_brought_to_the_common_level(self):
        with mock.patch.object(tools, "ffmpeg", return_value="mean_volume: -25.0 dB"):
            self.assertEqual(bed.gain(self.film, TWO[1]), bed.LEVEL + 25.0 + 2.0)

    def test_command_mixes_every_piece_once_and_never_runs_for_ever(self):
        cmd = bed.command(self.film, [0, 0], "bed.wav")
        self.assertEqual([c.split("/")[-1] for c in cmd if "/music/" in c], ["a.mp3", "b.mp3"])
        graph = cmd[cmd.index("-filter_complex") + 1]
        self.assertIn("[p0][p1]amix=inputs=2:normalize=0", graph)
        self.assertIn("apad=whole_dur=30.5,atrim=0:30.5,volume=", graph)
        self.assertEqual(cmd[cmd.index("-t") + 1], "30.5")

    def test_the_last_note_keeps_its_level_although_the_mix_fades_the_bed(self):
        """A steady tone, lifted here and then faded as mix.py does it, is as loud one second before the end as in the middle."""
        said = tools.ffmpeg("-f", "lavfi", "-i", "sine=d=6", "-af", f"{bed.held(6.0)},afade=t=out:st=3.5:d=2.5,asplit=2[a][b];[a]atrim=2:2.5,volumedetect,anullsink;[b]atrim=5:5.5,volumedetect", "-f", "null", "-")
        middle, late = [float(x) for x in re.findall(r"mean_volume: (-?[\d.]+)", said)]
        self.assertAlmostEqual(middle, late, delta=0.3)

    def test_levels_are_read_from_the_report(self):
        said = "x mean_volume: -20.0 dB\n y max_volume: -6.0 dB"
        self.assertEqual((levels.mean_volume(said), levels.max_volume(said)), (-20.0, -6.0))


if __name__ == "__main__":
    unittest.main()
