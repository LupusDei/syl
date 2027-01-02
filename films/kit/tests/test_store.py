"""The private shelf, the set-up, a new film, and keeping a finished one."""
import hashlib
import json
import os
import subprocess
import tempfile
import unittest
import zipfile
from unittest import mock

import context
import complexity
import keep
import listen
import new
import picture
import safe
import setup
import store
import test
import tools


class Folder(unittest.TestCase):
    def setUp(self):
        folder = tempfile.TemporaryDirectory()
        self.addCleanup(folder.cleanup)
        self.folder = os.path.realpath(folder.name)

    def write(self, name: str, text: str = "x") -> str:
        path = os.path.join(self.folder, name)
        os.makedirs(os.path.dirname(path), exist_ok=True)
        with open(path, "w") as file:
            file.write(text)
        return path

    def read(self, name: str) -> str:
        with open(os.path.join(self.folder, name)) as file:
            return file.read()


class Shelf(Folder):
    def test_nothing_is_added_once_the_shelf_is_public(self):
        with mock.patch.object(store, "contents", return_value={"isDraft": False, "assets": []}), mock.patch.object(store, "gh") as gh:
            with self.assertRaisesRegex(SystemExit, "public"):
                store.upload("film.mp4")
        gh.assert_not_called()

    def test_a_private_shelf_takes_files(self):
        with mock.patch.object(store, "contents", return_value={"isDraft": True, "assets": []}), mock.patch.object(store, "gh") as gh:
            store.upload("film.mp4")
        self.assertEqual(gh.call_args[0], ("release", "upload", store.SHELF, "film.mp4", "--clobber"))

    def test_an_archive_comes_back_as_it_was(self):
        for name in ("studio/names.json", "studio/voice/a.mp3", "studio/ggml-base.en.bin", "studio/films/x.mp4"):
            self.write(name, name)
        studio = os.path.join(self.folder, "studio")
        members = store.files(studio, store.STUDIO_PARTS)
        self.assertEqual(members, ["names.json", "voice/a.mp3"])
        packed = store.pack(studio, members, os.path.join(self.folder, "studio.zip"))
        with mock.patch.object(store, "fetch", return_value=packed):
            self.assertEqual(store.unpack("studio.zip", os.path.join(self.folder, "back")), 2)
        self.assertEqual(self.read("back/voice/a.mp3"), "studio/voice/a.mp3")

    def test_the_newer_file_wins_wherever_it_is(self):
        """Two machines share the studio: one adds a name, the other an id."""
        day = 1798628400
        for name, here, there in (("ids.json", 0, 60), ("names.json", 60, 0), ("music/a.mp3", 0, 0)):
            os.utime(self.write(f"here/{name}", "here"), (day + here,) * 2)
            os.utime(self.write(f"there/{name}", "there"), (day + there,) * 2)
        packed = store.pack(os.path.join(self.folder, "there"), ["ids.json", "names.json", "music/a.mp3"], os.path.join(self.folder, "studio.zip"))
        with mock.patch.object(store, "fetch", return_value=packed):
            self.assertEqual(store.unpack("studio.zip", os.path.join(self.folder, "here")), 1)
            self.assertEqual(store.unpack("studio.zip", os.path.join(self.folder, "here")), 0)
        self.assertEqual([self.read(f"here/{n}") for n in ("ids.json", "names.json", "music/a.mp3")], ["there", "here", "here"])

    def test_the_studio_is_brought_up_to_date_before_it_is_sent(self):
        self.write("ids.json")
        self.write("making-of/old/shots.json")
        with mock.patch.object(tools, "PRIVATE", self.folder), mock.patch.object(store, "refresh_studio") as refresh:
            packed = store.pack_studio(self.folder)
        refresh.assert_called_once()
        with zipfile.ZipFile(packed) as archive:
            self.assertEqual(archive.namelist(), ["ids.json"])

    def test_an_archive_that_wants_to_write_elsewhere_is_refused(self):
        bad = os.path.join(self.folder, "bad.zip")
        with zipfile.ZipFile(bad, "w") as archive:
            archive.writestr("../outside.txt", "x")
        with mock.patch.object(store, "fetch", return_value=bad), self.assertRaisesRegex(SystemExit, "outside"):
            store.unpack("bad.zip", os.path.join(self.folder, "back"))
        self.assertFalse(os.path.exists(os.path.join(self.folder, "outside.txt")))

    def test_without_the_right_account_one_is_told_to_sign_in(self):
        with mock.patch.object(tools, "program", return_value="gh"), mock.patch("subprocess.run", return_value=mock.Mock(returncode=1, stderr="release not found")), self.assertRaisesRegex(SystemExit, "gh auth login"):
            store.contents()


class SetUp(Folder):
    def test_what_is_missing_is_named_with_the_way_to_get_it(self):
        self.assertEqual(setup.line(False, "gh", "brew install gh"), "MISSING  gh   ->  brew install gh")
        with mock.patch.object(setup, "look", return_value=[(True, "a", ""), (False, "b", "get b")]), mock.patch("builtins.print"):
            self.assertEqual(setup.report(), 1)
        with mock.patch.object(setup, "look", return_value=[(True, "a", "")]), mock.patch("builtins.print"):
            self.assertEqual(setup.report(), 0)

    def test_every_system_gets_its_own_hint(self):
        with mock.patch("platform.system", return_value="Darwin"):
            self.assertEqual([setup.hint(p) for p in ("ffprobe", "whisper-cli")], ["brew install ffmpeg", "brew install whisper-cpp"])
        with mock.patch("platform.system", return_value="Linux"):
            self.assertEqual([setup.hint(p) for p in ("ffprobe", "whisper-cli")], ["sudo apt-get install ffmpeg", "pip install faster-whisper"])

    def test_without_the_private_names_the_example_is_used_and_the_check_says_so(self):
        with mock.patch.object(tools, "PRIVATE", self.folder):
            self.assertEqual(tools.said("{child1} and {child2}"), "Mee-ra and Thee-oh")
            self.assertIn((False, "the children's names", setup.GET), setup.studio())
            self.write("names.json", json.dumps([{"spoken": "One", "heard": []}, {"spoken": "Two", "heard": []}]))
            self.assertEqual(tools.said("{child1} and {child2}"), "One and Two")
            self.assertIn((True, "the children's names", setup.GET), setup.studio())


    def test_a_speech_model_with_other_contents_is_not_used(self):
        with mock.patch.object(tools, "PRIVATE", self.folder), mock.patch.object(tools, "program", return_value="curl"), \
                mock.patch.object(tools, "run", side_effect=lambda command: self.write(tools.MODEL, "something else")):
            with self.assertRaisesRegex(SystemExit, "not the one it should be"):
                setup.get_model()
            with mock.patch.object(setup, "MODEL_SUM", hashlib.sha256(b"something else").hexdigest()):
                self.assertEqual(setup.get_model(), "speech model: 14 bytes")

    def test_everything_on_the_shelf_can_be_fetched_by_the_name_that_list_shows(self):
        with mock.patch.object(store, "names", return_value={"golden-rule-making-of.zip": 1, "sources.zip": 1, "syl-golden-rule.mp4": 1}):
            self.assertEqual([setup.archive(what) for what in ("golden-rule", "sources")], ["golden-rule-making-of.zip", "sources.zip"])
            with self.assertRaisesRegex(SystemExit, "There is no brave-boat on the private shelf"):
                setup.archive("brave-boat")

    def test_one_finished_film_can_be_fetched_alone(self):
        with mock.patch.object(store, "names", return_value={"syl-golden-rule.mp4": 1}), mock.patch.object(store, "fetch", side_effect=lambda name, folder: name) as fetch:
            self.assertEqual(setup.bring("syl-golden-rule.mp4"), "syl-golden-rule.mp4")
            with self.assertRaisesRegex(SystemExit, "There is no syl-brave-boat.mp4 on the private shelf"):
                setup.bring("syl-brave-boat.mp4")
        self.assertEqual(fetch.call_args[0][1], os.path.join(tools.PRIVATE, "films"))

    def test_sizes_are_shown_as_other_programs_show_them(self):
        self.assertEqual(tools.megabytes(100_800_000), "100.8 MB")

    def test_old_films_are_unpacked_where_git_does_not_look(self):
        self.write("loyal-dogs/edit.py")
        with mock.patch.object(tools, "FILMS", self.folder), mock.patch.object(tools, "PRIVATE", os.path.join(self.folder, "private")):
            self.assertEqual(setup.home("loyal-dogs"), os.path.join(self.folder, "loyal-dogs"))
            self.assertEqual(setup.home("golden-rule"), os.path.join(self.folder, "private", "making-of", "golden-rule"))


class NewAndKept(Folder):
    def test_a_new_film_starts_with_its_title_and_every_file_of_the_template(self):
        with mock.patch.object(tools, "FILMS", self.folder):
            place = new.main("brave-little-boat", "Syl and the Brave Little Boat")
        self.assertEqual(sorted(os.listdir(place)), ["README.md", "clips", "edit.py", "pictures", "scenes.py", "test_film.py"])
        with open(os.path.join(place, "scenes.py")) as file:
            self.assertTrue(file.read().startswith('"""Syl and the Brave Little Boat'))

    def test_a_folder_name_with_other_letters_is_refused(self):
        for name in ("Boat", "a boat", "boat/../x", "-boat"):
            with self.assertRaises(SystemExit):
                new.main(name, "x")

    def test_what_the_kit_can_make_again_is_not_kept(self):
        for name in ("clips/s1_a.mp4", "clips/s1_b.mp4", "clips/vo_a.wav", "clips/vo_a_m.wav", "out/film.mp4", "scenes.py", "edit.py", "ids.json"):
            self.write(name)
        film = context.film(HERE=self.folder, REPAIRS={"s1_b": {"picture": "s1_a.mp4", "again": (1, 2)}})
        self.assertEqual(keep.material(film), ["clips/s1_a.mp4", "clips/vo_a.wav", "ids.json"])


class Keeping(Folder):
    """What happens to a film on the shelf when a film of the same name comes."""
    def setUp(self):
        super().setUp()
        self.path = self.write("out/film.mp4", "the new film")
        self.old = hashlib.sha256(b"the old film").hexdigest()

    def shelf_with(self, **files):
        return mock.patch.object(store, "contents", return_value={"isDraft": True, "assets": [{"name": name, "size": 1, "digest": f"sha256:{sum_}"} for name, sum_ in files.items()]})

    def test_another_version_is_never_replaced_unasked(self):
        with self.shelf_with(**{"syl-boat.mp4": self.old}):
            with self.assertRaisesRegex(SystemExit, "Another version .* syl-boat.mp4"):
                keep.name_for("boat", self.path)
            self.assertEqual(keep.name_for("boat", self.path, "longer"), "syl-boat-longer.mp4")
            self.assertEqual(keep.name_for("boat", self.path, "replace"), "syl-boat.mp4")
            with self.assertRaisesRegex(SystemExit, "small letters"):
                keep.name_for("boat", self.path, "../Longer")

    def test_the_same_film_or_a_new_one_goes_there_without_a_question(self):
        for there in ({}, {"syl-boat.mp4": hashlib.sha256(b"the new film").hexdigest()}):
            with self.shelf_with(**there):
                self.assertEqual(keep.name_for("boat", self.path), "syl-boat.mp4")

    def test_clips_that_another_machine_has_kept_stay_in_the_archive(self):
        self.write("clips/s1_b.mp4", "filmed here")
        with zipfile.ZipFile(os.path.join(self.folder, "there.zip"), "w") as archive:
            archive.writestr("clips/s1_a.mp4", "filmed there")
        with self.shelf_with(**{"boat-making-of.zip": self.old}), mock.patch.object(store, "fetch", return_value=os.path.join(self.folder, "there.zip")):
            packed = keep.clips(context.film(HERE=self.folder), "boat", self.folder)
        with zipfile.ZipFile(packed) as archive:
            self.assertEqual(archive.namelist(), ["clips/s1_a.mp4", "clips/s1_b.mp4"])


class Safe(Folder):
    def test_every_kind_of_private_thing_is_found_and_the_name_is_not_repeated(self):
        self.write("names.json", json.dumps([{"spoken": "Mee-ra", "heard": ["Mira"]}]))
        job, person = "-".join("0" * n for n in (8, 4, 4, 4, 12)), "user" + "_" + "a" * 27
        with mock.patch.object(tools, "PRIVATE", self.folder):
            for text, what in (("Hello Mira!", "a child's name"), (f"job {job}", "an upload or job id"), (f"https://x/{person}/a.mp4", "an account number"),
                               ("someone" + "@" + "example.com", "a mail address"), ("/" + "Users/somebody/films", "a folder of this machine")):
                self.assertEqual(safe.in_text(text), [what])
            self.assertEqual(safe.in_text("{child1}, a mirage, @Image1, films/private/names.json"), [])

    def test_pictures_are_searched_for_hidden_notes_and_file_names_for_names(self):
        picture_, named = os.path.join(self.folder, "a.jpg"), self.write("Mira.txt", "nothing")
        with open(picture_, "wb") as file:
            file.write(b"\xff\xd8\xff\xe1\x00\x10Exif\0\0 and more \xff")
        self.write("names.json", json.dumps([{"spoken": "Mee-ra", "heard": ["Mira"]}]))
        with mock.patch.object(tools, "PRIVATE", self.folder):
            self.assertEqual((safe.look_into(picture_), safe.look_into(named)), (["hidden notes"], ["a child's name"]))

    def spoken_in(self, streams: str, names: str = json.dumps([{"spoken": "Mee-ra", "heard": ["Mira"]}])) -> tuple[list[str], int]:
        """(what is private in a clip that says "Hello Mira!", how often it was listened to)"""
        film = os.path.join(self.folder, "a.mp4")
        with open(film, "wb") as file:
            file.write(b"\0\0\0\x18ftyp \xff")
        self.write("names.json", names)
        with mock.patch.object(tools, "PRIVATE", self.folder), mock.patch.object(tools, "probe", return_value=streams), mock.patch.object(listen, "transcript", return_value="Hello Mira!") as heard:
            return safe.look_into(film), heard.call_count

    def test_clips_are_listened_to_because_syl_says_the_names_aloud(self):
        self.assertEqual(self.spoken_in("video\naudio"), (["a child's name, said aloud"], 1))

    def test_a_clip_without_sound_says_nothing(self):
        self.assertEqual(self.spoken_in("video"), ([], 0))

    def test_without_the_real_names_nobody_pretends_to_have_looked_for_them(self):
        with mock.patch.object(tools, "PRIVATE", self.folder), mock.patch.object(safe, "published", return_value=[]), mock.patch("builtins.print") as said:
            self.assertEqual((safe.names(), safe.main()), ([], 0))
        self.assertIn("nobody looked for them", said.call_args[0][0])

    def test_names_turn_back_into_their_places(self):
        self.write("names.json", json.dumps([{"spoken": "Mee-ra", "heard": ["Mira", "Mirra"]}, {"spoken": "Thee-oh", "heard": ["Theo"]}]))
        with mock.patch.object(tools, "PRIVATE", self.folder):
            self.assertEqual(tools.unnamed("Mee-ra, Mirra and Theo saw a mirage."), "{child1}, {child1} and {child2} saw a mirage.")


class Pictures(Folder):
    def test_a_sheet_is_cut_into_its_parts_and_made_light(self):
        sheet = os.path.join(self.folder, "sheet.png")
        colours = "color=red:s=1500x1500,format=rgb24[a];color=blue:s=1500x1500,format=rgb24[b];[a][b]hstack"
        tools.ffmpeg("-f", "lavfi", "-i", colours, "-frames:v", "1", sheet)
        made = picture.save(["left", "right"], sheet)
        self.assertEqual([tools.probe(p, "stream=width,height") for p in made], ["1500,1500"] * 2)
        self.assertEqual([self.colour(p) for p in made], ["red", "blue"])
        self.assertEqual(tools.probe(picture.save(["whole"], sheet)[0], "stream=width,height"), "2000,1000")

    def colour(self, path: str) -> str:
        """Which of the three colours is strongest."""
        raw = subprocess.run([tools.program("ffmpeg"), "-v", "error", "-i", path, "-vf", "scale=1:1", "-f", "rawvideo", "-pix_fmt", "rgb24", "-"], capture_output=True, check=True).stdout
        return ("red", "green", "blue")[raw.index(max(raw))]

    def test_four_parts_in_two_rows(self):
        self.assertEqual([picture.part(i, 4) for i in (1, 2)], ["crop=iw/2:ih/2:1*iw/2:0*ih/2", "crop=iw/2:ih/2:0*iw/2:1*ih/2"])
        with self.assertRaises(SystemExit):
            picture.save(["a", "b", "c"], "sheet.png")


class Tools(Folder):
    def test_the_films_own_music_comes_before_the_shared_library(self):
        self.write("music/a.mp3")
        film = context.film(HERE=self.folder)
        self.assertEqual(tools.media(film, "music", "a.mp3"), os.path.join(self.folder, "music", "a.mp3"))
        self.assertEqual(tools.media(film, "music", "b.mp3"), os.path.join(tools.PRIVATE, "music", "b.mp3"))

    def test_a_file_is_up_to_date_only_if_it_is_younger_than_what_it_was_made_from(self):
        old, young = self.write("old"), self.write("young")
        os.utime(old, (1, 1))
        self.assertTrue(tools.newer(young, [old]))
        self.assertFalse(tools.newer(old, [young]))
        self.assertFalse(tools.newer(os.path.join(self.folder, "missing"), []))

    def test_a_missing_program_is_explained(self):
        with self.assertRaisesRegex(SystemExit, "setup.py"):
            tools.program("no-such-program")

    def test_the_report_of_a_test_file_says_what_was_skipped_and_why(self):
        report = "test_a (x.y) ... ok\ntest_b (x.y) ... skipped 'needs numpy'\ntest_c (x.y) ... skipped 'needs numpy'\n\n-----\nRan 3 tests in 0.1s\n\nOK (skipped=2)"
        self.assertEqual(test.summary(report), "Ran 3 tests in 0.1s  OK (skipped=2)  because: needs numpy")
        self.assertEqual(test.summary("test_a (x.y) ... ok\n\n-----\nRan 1 test in 0.1s\n\nOK"), "Ran 1 test in 0.1s  OK")

    def test_branches_are_counted(self):
        path = self.write("a.py", "def f(x):\n    if x and x > 1:\n        return [y for y in x if y]\n    return 0\n")
        self.assertEqual(complexity.functions(path), [(5, "a.py:f")])
        path = self.write("a.swift", '// if and while in words do not count\nfunc f(_ x: Int?) -> Int { if let y = x, y > 1 && y < 5 { return y }; return x ?? 0 }\n')
        self.assertEqual(complexity.functions(path), [(4, "a.swift:f")])


if __name__ == "__main__":
    unittest.main()
