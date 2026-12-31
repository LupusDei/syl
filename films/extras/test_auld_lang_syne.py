import importlib.util
import unittest

READY = all(importlib.util.find_spec(name) for name in ("numpy", "scipy"))
if READY:
    import numpy as np

    import auld_lang_syne as auld


@unittest.skipUnless(READY, "needs numpy and scipy")
class Tune(unittest.TestCase):
    def test_both_halves_fill_eight_bars(self):
        """The pick-up note takes the last beat of the bar before it."""
        self.assertEqual((sum(b for _, b in auld.VERSE), sum(b for _, b in auld.CHORUS)), (32, 33))

    def test_pitches(self):
        self.assertAlmostEqual(auld.hertz("A4"), 440)
        self.assertAlmostEqual(auld.hertz("C5"), 523.25, places=1)

    def test_the_first_note_of_every_bar_fits_its_chord(self):
        for line in (auld.VERSE, auld.CHORUS):
            first = {at: note[0] for note, at, _ in auld.placed(line, -1)}
            for bar in range(8):
                chord = auld.chords(bar)[0][0]
                self.assertIn(first[4 * bar], auld.TRIAD[chord] + (("A",) if chord == "C" else ()), bar)

    def test_two_chords_share_a_bar(self):
        self.assertEqual(auld.chords(6), [("F", 0, 2), ("G", 2, 2)])

    def test_a_sound_begins_on_its_beat_and_is_cut_at_the_end(self):
        band = auld.Band(1)
        band.add("tune", np.ones(auld.RATE), 1, 2)
        track, begin = band.tracks["tune"], int(auld.second(1) * auld.RATE)
        self.assertEqual((track[begin - 1], track[begin], track[-1], len(track)), (0, 2, 2, auld.RATE))


if __name__ == "__main__":
    unittest.main()
