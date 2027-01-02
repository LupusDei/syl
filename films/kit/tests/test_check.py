"""The looking and checking half of the kit: sheets, takes, the last inspection."""
import os
import subprocess
import tempfile
import unittest
from unittest import mock

import context
import build
import look
import mix
import repair
import takes
import tools
import verify

CHILDREN = [{"spoken": "Mee-ra", "heard": ["Mira", "Meera"]}, {"spoken": "Al", "heard": ["Al"]}]


class Sheets(unittest.TestCase):
    def test_every_arrival_is_looked_at(self):
        self.assertEqual(look.moments(context.film().TABLE), [(2, 4.0, 2 / 24), (3, 8.0, 0.75)])

    def test_the_look_starts_before_and_ends_after_the_transition(self):
        t = look.times(4.4, 0.6)
        self.assertEqual((len(t), t[0], t[-1]), (6, 4.3, 5.1))

    def test_a_sheet_has_room_for_every_picture(self):
        self.assertEqual([look.grid(n, 8) for n in (1, 8, 9, 16)], ["8x1", "8x1", "8x2", "8x2"])

    def test_a_long_film_gets_several_sheets(self):
        with mock.patch.object(tools, "duration", return_value=90.4), mock.patch.object(look, "sheet", side_effect=lambda path, out, a, b, n, *_: (out, a, b, n)):
            self.assertEqual(look.film("f.mp4"), [("out/film-1.jpg", 0, 40, 40), ("out/film-2.jpg", 40, 80, 40), ("out/film-3.jpg", 80, 90, 10)])


    def test_the_rows_of_a_sheet_say_where_they_begin(self):
        self.assertEqual(look.rows(2.5, 0.5, 9, 4), "a picture every 0.50 s, 4 in a row; the rows begin at 2.50, 4.50, 6.50 s")


@unittest.skipUnless(tools.has("ffmpeg"), "needs ffmpeg")
class Pictures(unittest.TestCase):
    """With a real clip of four seconds that gets a little brighter with every picture and starts again after each second."""
    def setUp(self):
        folder = tempfile.TemporaryDirectory()
        self.addCleanup(folder.cleanup)
        self.clip, self.sheet = os.path.join(folder.name, "clip.mkv"), os.path.join(folder.name, "sheet.png")

    def film(self, brightness: str) -> None:
        tools.ffmpeg("-f", "lavfi", "-i", f"color=black:s=48x64:r=24:d=4,format=gray,geq=lum='{brightness}'", "-c:v", "ffv1", self.clip)

    def test_every_picture_of_a_sheet_shows_exactly_its_second(self):
        self.film("2*N")
        look.sheet(self.clip, self.sheet, 1.0, 4.0, 6, 3, 48)
        raw = subprocess.run([tools.program("ffmpeg"), "-v", "error", "-i", self.sheet, "-vf", "scale=3:2:flags=area,format=gray", "-f", "rawvideo", "-"], capture_output=True, check=True).stdout
        for shown, second in zip(raw, (1.0, 1.5, 2.0, 2.5, 3.0, 3.5)):
            self.assertAlmostEqual(shown / 2 / 24, second, delta=0.05)

    def test_the_moment_from_which_a_movement_can_run_once_more_is_found(self):
        self.film("8*mod(N\\,24)")
        self.assertEqual([round(second, 2) for second, _ in look.twins(self.clip, 3.5)[:3]], [0.5, 1.5, 2.5])


class Takes(unittest.TestCase):
    def test_a_clip_that_is_not_there_is_named_before_anything_is_measured(self):
        self.assertEqual(takes.here([__file__]), [__file__])
        with self.assertRaisesRegex(SystemExit, "Not here: clips/s6_a.mp4"):
            takes.here([__file__, "clips/s6_a.mp4"])
        with self.assertRaisesRegex(SystemExit, "Name the clips"):
            takes.here([])

    def setUp(self):
        patch = mock.patch.object(tools, "children", return_value=CHILDREN)
        patch.start()
        self.addCleanup(patch.stop)

    def test_small_numbers_and_hyphens_do_not_count_as_other_words(self):
        self.assertEqual(takes.alike("Eight socks, twenty-one dogs!", "8 socks twenty one dogs"), 1.0)

    def test_a_short_name_is_not_found_inside_another_word(self):
        self.assertEqual(takes.names_missing("Meera, all of the metal"), ["child2"])
        self.assertEqual(takes.names_missing("Mira! Al! Hello."), [])

    def test_a_take_with_other_words_or_without_a_name_is_reported(self):
        named = context.scene(line="{child1}, {child2}, look who is here!")
        self.assertEqual(takes.wrong_words(named, "Mira, Al, look who is here!"), [])
        self.assertIn("name not heard clearly: child2", takes.wrong_words(named, "Mira and all, look who is here!"))
        self.assertIn("other words", takes.wrong_words(named, "Mira, Al, bananas are yellow and sweet")[0])

    def test_a_name_that_was_heard_counts_as_said_however_it_is_spelled(self):
        self.assertEqual(takes.understood("{child1}, {child2}, look who is here!", "Meera, Al! Look who is here."), 1.0)
        self.assertLess(takes.understood("{child1}, {child2}, look who is here!", "Mirror, owl! Look who is here."), 0.8)

    def test_noises_are_fine_in_a_silent_scene_but_words_are_not(self):
        silent = context.scene(line="")
        for noise in ("", "(barking)", "[MUSIC PLAYING] (dog panting)", "♪♪", "*sighs*", "Woof! Woof!", "(panting) Aw."):
            self.assertEqual(takes.wrong_words(silent, noise), [], noise)
        self.assertIn("Hello there", takes.wrong_words(silent, "(barking) Hello there.")[0])

    def test_the_number_in_the_file_name_is_the_number_of_the_scene(self):
        film = context.film(SCENES=[context.scene(n=1), context.scene(n=12, name="web")])
        self.assertEqual(takes.scene_of(film, "clips/s12_b.mp4")["name"], "web")

    def test_the_report_asks_for_another_take_when_she_squeals_or_the_length_is_wrong(self):
        film = context.film(SCENES=[context.scene(line="Hello there.", seconds=8)])
        with mock.patch.object(takes.listen, "transcript", return_value="Hello there."), mock.patch.object(tools, "pictures", return_value=144), \
                mock.patch.object(takes, "height", return_value=(380, "380 Hz")), mock.patch.object(look, "take", return_value="out/look-s1_a.jpg"):
            text = takes.check(film, "clips/s1_a.mp4")
        for part in ("AGAIN?", "she squeals: 380 Hz", "6.00 s instead of 8", "look at out/look-s1_a.jpg"):
            self.assertIn(part, text)

    def test_no_report_shows_a_name(self):
        """What a tool prints ends up in answers, notes and files."""
        film = context.film(SCENES=[context.scene(line="{child1}, {child2}, hello there!", seconds=6)])
        said = "Mira, Al, hello there! This is Comet."
        with mock.patch.object(takes.listen, "transcript", return_value=said), mock.patch.object(tools, "pictures", return_value=144), mock.patch.object(takes, "height", return_value=(200, "200 Hz")), \
                mock.patch.object(look, "take", return_value=""), mock.patch.object(tools, "load", return_value=film), mock.patch("builtins.print") as printed:
            takes.listen.show_words("clips/s1_a.mp4")
            reports = [takes.check(film, "clips/s1_a.mp4"), verify.words(context.film(), "f.mp4")[1], printed.call_args[0][0]]
        for report in reports:
            self.assertIn("{child1}, {child2}, hello there!", report)
            self.assertNotIn("Mira", report)


class Inspection(unittest.TestCase):
    def test_loudness_and_peak(self):
        report = "Integrated loudness:\n    I:         {} LUFS\n  True peak:\n    Peak:       {} dBFS"
        for level, peak, good in ((-16.5, -1.8, True), (-19.0, -1.8, False), (-16.0, -0.2, False)):
            with mock.patch.object(tools, "ffmpeg", return_value=report.format(level, peak)):
                self.assertEqual(verify.loud(None, "f.mp4")[0], good)

    def test_black_or_frozen_pictures_count_only_in_the_middle_of_the_film(self):
        for at, good in ((0.0, True), (11.5, True), (5.0, False)):
            with mock.patch.object(tools, "ffmpeg", return_value=f"[blackdetect] black_start:{at} black_end:9"):
                self.assertEqual(verify.dark(context.film(), "f.mp4")[0], good)
        with mock.patch.object(tools, "ffmpeg", return_value="lavfi.freezedetect.freeze_start: 6.25"):
            self.assertEqual(verify.dark(context.film(), "f.mp4"), (False, "black or frozen pictures at: freeze 6.2"))

    def test_silence_is_reported(self):
        with mock.patch.object(tools, "ffmpeg", return_value="silence_start: 7.5\nsilence_start: 11.9"):
            self.assertEqual(verify.silent(context.film(), "f.mp4"), (False, "complete silence at: [7.5]"))

    def test_a_film_in_which_a_child_does_not_hear_its_name_is_not_ok(self):
        scenes = context.film(SCENES=[context.scene(line="Hello there.")])
        film = context.film(HERE="/film")
        with mock.patch.object(verify.listen, "transcript", return_value="Hello there. This is Comet."), mock.patch.object(tools, "load", return_value=scenes), \
                mock.patch.object(tools, "children", return_value=CHILDREN):
            good, text = verify.words(film, "f.mp4")
        self.assertFalse(good)
        self.assertIn("words 1.00 alike", text)
        self.assertIn("child1, child2", text)


class Mending(unittest.TestCase):
    def test_clips_that_are_missing_are_named_before_anything_is_built(self):
        film = context.film(REPAIRS={"s2_r": {"picture": "s2_z.mp4", "sound": [("s1_a.mp4", 0, 1, 0, 0)]}},
                            TABLE=[(0.0, "s1_a", 0.0, None, 0.0), (4.0, "s2_r", 1.0, "cut", 0.0), (8.0, "s3_a", 0.5, "paw", 0.75)])
        with self.assertRaises(SystemExit) as stop:
            repair.prepare(film)
        first, second = str(stop.exception).splitlines()
        self.assertEqual(first, "Not here yet: clips/s1_a.mp4, clips/s2_z.mp4, clips/s3_a.mp4, clips/vo_a.wav, edit.py")
        self.assertIn("setup.py get film", second)

    def test_a_repaired_take_can_never_overwrite_one_that_was_filmed(self):
        film = context.film(REPAIRS={"s2_r": {"picture": "s2_a.mp4", "again": (1, 2)}, "s9_b": {"picture": "s9_a.mp4", "again": (1, 2)}})
        with mock.patch.object(tools, "run") as run, self.assertRaisesRegex(SystemExit, "s9_b could overwrite"):
            repair.prepare(film)
        run.assert_not_called()

    def test_a_sound_is_cut_faded_and_put_in_its_place(self):
        s = repair.strand(2, ("a.wav", 1.0, 1.5, 2.25, -3.0))
        for part in ("[2:a]", "atrim=1.0:1.5", "anull", "volume=-3.0dB", "afade=t=out:st=0.470:d=0.03", "adelay=2250:all=1[p2]"):
            self.assertIn(part, s)
        self.assertIn("highpass=f=250", repair.strand(0, ("a.wav", 1.0, 1.5, 2.25, -3.0, "highpass=f=250")))

    def test_a_new_sound_keeps_the_picture_untouched_and_never_runs_for_ever(self):
        film = context.film(REPAIRS={"s1_r": {"picture": "s1_a.mp4", "seconds": 6.0, "sound": [("a.wav", 0, 1, 0, 0), ("b.wav", 0, 1, 1, 0)]}})
        c = repair.command(film, "s1_r")
        text = " ".join(c)
        self.assertIn("-map 2:v", text)
        self.assertIn("-c:v copy", text)
        self.assertIn("amix=inputs=2:normalize=0:duration=longest,apad=whole_dur=6.0,atrim=0:6.0[a]", text)
        self.assertEqual(c[c.index("-t") + 1], "6.0")
        self.assertEqual(repair.sources(film, "s1_r"), ["/film/clips/a.wav", "/film/clips/b.wav", "/film/clips/s1_a.mp4", "/film/edit.py"])

    def test_the_longer_clip_goes_back_and_forth_without_showing_a_frame_twice_in_a_row(self):
        text = " ".join(repair.command(context.film(REPAIRS={"s1_r": {"picture": "s1_a.mp4", "again": (127, 143)}}), "s1_r"))
        self.assertIn("trim=start_frame=127:end_frame=143,setpts=PTS-STARTPTS,reverse", text)      # frames 142 ... 127 after frame 143
        self.assertIn("trim=start_frame=128:end_frame=144", text)                                  # frames 128 ... 143 after frame 127
        self.assertIn("-t 7.333", text)

    def test_only_what_is_out_of_date_is_made_again(self):
        film = context.film(REPAIRS={"s1_r": {"picture": "s1_a.mp4", "again": (1, 2)}, "s2_r": {"picture": "s2_a.mp4", "again": (1, 2)}})
        with mock.patch.object(tools, "newer", side_effect=lambda made, sources: "s1_r" in made), mock.patch.object(tools, "run") as run:
            self.assertEqual(repair.mend(film), ["s2_r"])
        self.assertEqual(run.call_count, 1)


class Building(unittest.TestCase):
    def build(self, **options):
        """Every command that a build would run, as one text."""
        film = context.film(MUSIC=[("b.mp3", 0.0, 12.0, 0.0, 0.0, 0.0, 0.05, 0.5)], EFFECTS=[(4.0, "light.wav", 0.0, 2.2, -13.0)])
        with mock.patch.object(repair, "prepare"), mock.patch.object(tools, "run") as run, mock.patch.object(tools, "duration", return_value=12.0), mock.patch.object(build.bed, "gain", return_value=0), \
                mock.patch.object(tools, "out", side_effect=lambda film, name: f"/film/out/{name}"), mock.patch("builtins.open", mock.mock_open()), mock.patch("builtins.print"), \
                mock.patch.object(build.plan.levels, "take_gain", return_value=0.0), mock.patch.object(build.plan.levels, "sentence_gain", return_value=0.0):
            build.main(film, "out/film.mp4", **options)
        return " ".join(x for call in run.call_args_list for x in call[0][0])

    def test_the_film_opens_from_black_closes_softly_and_has_everything_in_it(self):
        text = self.build()
        for part in ("fade=t=in:st=0:d=0.5", "xfade", "/film/clips/vo_a_m.wav", "light.wav", "b.mp3", "out/film-joined.mp4", mix.DUCK, "loudnorm=I=-16:TP=-1.5", "-ar 48000"):
            self.assertIn(part, text)

    def test_the_quick_build_makes_only_the_sound(self):
        text = self.build(black=True)
        self.assertIn("color=black:s=720x960:r=24:d=12", text)
        self.assertNotIn("xfade", text)
        self.assertTrue(text.endswith("out/film-sound.mp4"))

    def test_a_film_with_a_mistake_in_its_tables_is_not_built(self):
        with mock.patch.object(repair, "prepare"), self.assertRaisesRegex(SystemExit, "cut out"):
            build.main(context.film(MOMENTS={"the bark": ("s2_a", 0.2)}), "out/film.mp4")

    def test_a_film_that_is_small_enough_is_sent_as_it_is(self):
        with mock.patch("os.path.getsize", return_value=100), mock.patch.object(tools, "run") as run:
            self.assertEqual(mix.light_copy("film.mp4", limit=100), "film.mp4")
        run.assert_not_called()
        with mock.patch("os.path.getsize", side_effect=[200, 150, 90]), mock.patch.object(tools, "run") as run:
            self.assertEqual(mix.light_copy("film.mp4", limit=100), "film-share.mp4")
        self.assertEqual(run.call_count, 2)


if __name__ == "__main__":
    unittest.main()
