"""Two versions of a film side by side. The clips are real, but tiny."""
import os
import tempfile
import unittest

import context
import same
import tools


def moving(start: int, pictures: int) -> str:
    """A clip that gets brighter with every picture, from some brightness on."""
    return f"color=black:s=48x64:r=24:d={pictures / 24},format=gray,geq=lum='{start}+N'"


@unittest.skipUnless(tools.has("ffmpeg"), "needs ffmpeg")
class Same(unittest.TestCase):
    def setUp(self):
        folder = tempfile.TemporaryDirectory()
        self.addCleanup(folder.cleanup)
        self.folder = folder.name

    def film(self, name: str, *parts: tuple[int, int], tone: int = 440, volume: float = 0.2) -> str:
        path, inputs = os.path.join(self.folder, name), [x for part in parts for x in ("-f", "lavfi", "-i", moving(*part))]
        seconds = sum(pictures for _, pictures in parts) / 24
        joined = "".join(f"[{i}:v]" for i in range(len(parts))) + f"concat=n={len(parts)}:v=1:a=0[v]"
        tools.ffmpeg(*inputs, "-f", "lavfi", "-i", f"aevalsrc='{volume}*sin(2*PI*{tone}*t)*(1+sin(2*PI*t*t))':s=48000:d={seconds}", "-filter_complex", joined, "-map", "[v]", "-map", f"{len(parts)}:a", "-c:v", "ffv1", "-c:a", "pcm_s16le", path)
        return path

    def test_a_film_is_the_same_as_itself(self):
        path = self.film("a.mkv", (0, 48))
        self.assertEqual(same.report(path, path), "the picture is the same from beginning to end (2.00 s)\nthe sound is the same")

    def test_a_scene_that_became_longer_is_found(self):
        old, new = self.film("a.mkv", (0, 48), (100, 48)), self.film("b.mkv", (0, 48), (200, 12), (100, 48))
        self.assertEqual(same.pictures(same.look.tiny(old), same.look.tiny(new)), "the picture differs from 2.00 s on; from 2.00 s of the first film (2.50 s of the second) to the end it is the same again")

    def test_a_scene_that_was_exchanged_is_found(self):
        old, new = self.film("a.mkv", (0, 24), (100, 24), (30, 24)), self.film("b.mkv", (0, 24), (180, 24), (30, 24))
        self.assertIn("from 1.00 s on; from 2.00 s of the first film (2.00 s of the second)", same.report(old, new))

    def test_another_sound_is_noticed_and_a_slightly_louder_one_measured(self):
        old = self.film("a.mkv", (0, 48))
        self.assertIn("the sound differs from 0.0 s on", same.report(old, self.film("b.mkv", (0, 48), tone=620)))
        self.assertIn("the sound is the same, only 0.8 dB louder", same.report(old, self.film("c.mkv", (0, 48), volume=0.22)))


if __name__ == "__main__":
    unittest.main()
