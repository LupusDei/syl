import json
import os
import tempfile
import unittest
from unittest import mock

import context
import cast
import prompts
import tools
import transfer

UPLOADS = [{"upload_url": "u1", "media_id": "m1", "content_type": "image/jpeg", "instructions": "curl --data-binary '@a.jpg' 'u1'"},
           {"upload_url": "u2", "media_id": "m2", "content_type": "audio/mpeg", "instructions": "curl --data-binary '@b.mp3' 'u2'"}]


def line(answer) -> str:
    """One line of a session's record."""
    return json.dumps({"message": {"content": [{"type": "tool_result", "content": answer}]}})


class Records(unittest.TestCase):
    def setUp(self):
        self.folder = tempfile.TemporaryDirectory()
        self.addCleanup(self.folder.cleanup)

    def record(self, name: str, *lines: str) -> str:
        path = os.path.join(self.folder.name, name)
        with open(path, "w") as file:
            file.write("\n".join(lines) + "\n")
        return path

    def test_both_ways_of_storing_an_answer_are_read_and_everything_else_is_skipped(self):
        body = json.dumps({"uploads": UPLOADS})
        path = self.record("a.jsonl", line(body), line([{"type": "text", "text": body}]), line("about uploads"), json.dumps({"message": {"content": "uploads"}}), "uploads, but no JSON")
        self.assertEqual(transfer.answers(path, "uploads"), [UPLOADS] * 2)

    def test_a_file_with_nothing_but_the_answer_works_too_in_one_line_or_in_many(self):
        for indent in (None, 2):
            self.assertEqual(transfer.answers(self.record("answer.json", json.dumps({"uploads": UPLOADS}, indent=indent)), "uploads"), [UPLOADS])

    def test_the_newest_addresses_for_all_names_are_taken(self):
        old, new = ([{**u, "media_id": f"{u['media_id']} {age}"} for u in UPLOADS] for age in ("old", "new"))
        path = self.record("a.jsonl", line(json.dumps({"uploads": old})), line(json.dumps({"uploads": new})), line(json.dumps({"uploads": UPLOADS[:1]})))
        with mock.patch.object(transfer, "records", return_value=[path]):
            self.assertEqual(transfer.places({"a.jpg", "b.mp3"})["a.jpg"], ("u1", "m1 new", "image/jpeg"))
            with self.assertRaises(SystemExit):
                transfer.places({"c.jpg"})

    def test_only_finished_jobs_have_a_result(self):
        path = self.record("a.jsonl", line(json.dumps({"jobs": [{"job_id": "a", "result_url": "https://x/a.mp4"}, {"job_id": "b", "status": "in_progress"}]})))
        with mock.patch.object(transfer, "records", return_value=[path]):
            self.assertEqual(transfer.results({"a"}), {"a": "https://x/a.mp4"})
            with self.assertRaisesRegex(SystemExit, "b"):
                transfer.results({"a", "b"})

    def test_a_scene_is_known_by_the_index_it_was_sent_with(self):
        jobs = [{"index": 6, "job_id": "old", "type": "video", "result_url": "https://x/old.mp4"}, {"index": 6, "job_id": "new", "type": "video", "result_url": "https://x/new.mp4"},
                {"index": 1, "job_id": "p", "type": "image", "result_url": "https://x/p.png"}, {"index": 7, "job_id": "q", "type": "video", "status": "in_progress"}]
        path = self.record("a.jsonl", *(line(json.dumps({"jobs": [job]})) for job in jobs))
        self.assertEqual(transfer.seen(path, ""), [("", 6, "https://x/old.mp4"), ("", 6, "https://x/new.mp4")])
        with mock.patch.object(transfer, "records", return_value=[path]):
            self.assertEqual(transfer.filmed(""), {6: ["https://x/old.mp4", "https://x/new.mp4"]})

    def test_the_scenes_of_another_film_made_in_the_same_session_are_left_alone(self):
        def shot(address, **more):
            return json.dumps({"sessionId": "s", **more, **json.loads(line(json.dumps({"jobs": [{"index": 3, "type": "video", "result_url": address}]})))})
        path = self.record("a.jsonl", shot("https://x/other.mp4", timestamp="2026-12-30T10:00:00.000Z"), shot("https://x/copy.mp4", type="api-request-blob"))
        film = context.film(HERE=self.folder.name)
        with self.assertRaisesRegex(SystemExit, "prompts.py write"):
            transfer.started(film)
        os.makedirs(os.path.join(self.folder.name, "out"))
        os.utime(self.record("out/b1.json"), (1798628400, 1798628400))                            # 2026-12-30 11:00 UTC
        since = transfer.started(film)
        self.assertEqual((since[:19], transfer.seen(path, since)), ("2026-12-30T11:00:00", []))
        mine = self.record("b.jsonl", shot("https://x/mine.mp4", timestamp="2026-12-30T11:05:00.000Z"))
        self.assertEqual(transfer.seen(mine, since), [("2026-12-30T11:05:00.000Z", 3, "https://x/mine.mp4")])

    def test_a_take_is_as_old_as_its_first_mention_whether_the_session_or_a_helper_filmed_it(self):
        found = {"main": [("10:00", 1, "one"), ("10:00", 6, "old"), ("12:00", 6, "old")], "helper": [("11:00", 6, "new"), ("11:00", 7, "seven")]}
        with mock.patch.object(transfer, "records", return_value=["helper", "main"]), mock.patch.object(transfer, "seen", side_effect=lambda path, since: found[path]):
            with mock.patch.dict(os.environ, {"CLAUDE_CODE_SESSION_ID": "main"}):
                self.assertEqual(transfer.filmed(""), {1: ["one"], 6: ["old", "new"], 7: ["seven"]})
            with mock.patch.dict(os.environ, clear=True):                                            # not known whose records these are: never mix them
                self.assertEqual(transfer.filmed(""), {6: ["new"], 7: ["seven"]})

    def test_only_records_of_the_last_day_are_read_the_newest_first(self):
        os.makedirs(os.path.join(self.folder.name, "projects", "x"))
        paths = [self.record(os.path.join("projects", "x", f"{n}.jsonl"), "{}") for n in ("old", "young", "youngest")]
        for path, age in zip(paths, (3 * transfer.DAY, 600, 5)):
            os.utime(path, (transfer.time.time() - age,) * 2)
        with mock.patch.dict(os.environ, {"CLAUDE_CONFIG_DIR": self.folder.name}):
            os.environ.pop("CLAUDE_CODE_SESSION_ID", None)
            self.assertEqual(transfer.records(), [paths[2], paths[1]])

    def test_only_this_session_and_its_helpers_are_read_because_another_one_may_be_filming_too(self):
        os.makedirs(os.path.join(self.folder.name, "projects", "x", "mine", "subagents"))
        mine, helper, _ = (self.record(os.path.join("projects", "x", name), "{}") for name in ("mine.jsonl", "mine/subagents/agent.jsonl", "other.jsonl"))
        with mock.patch.dict(os.environ, {"CLAUDE_CONFIG_DIR": self.folder.name, "CLAUDE_CODE_SESSION_ID": "mine"}):
            self.assertEqual(set(transfer.records()), {mine, helper})

    def test_a_named_record_is_the_only_one(self):
        with mock.patch.dict(os.environ, {"SYL_RECORD": "answer.json"}):
            self.assertEqual(transfer.records(), ["answer.json"])


class Takes(unittest.TestCase):
    def setUp(self):
        folder = tempfile.TemporaryDirectory()
        self.addCleanup(folder.cleanup)
        self.addCleanup(os.chdir, os.getcwd())
        os.chdir(folder.name)
        self.found = {5: ["five"], 6: ["six"]}
        for patch in (mock.patch.object(tools, "load", return_value=context.film()), mock.patch.object(transfer, "started", return_value=""), mock.patch.object(transfer, "filmed", side_effect=lambda since: self.found),
                      mock.patch.object(transfer, "bring", side_effect=self.bring), mock.patch("builtins.print")):
            patch.start()
            self.addCleanup(patch.stop)

    def bring(self, address: str, base: str) -> str:
        os.makedirs("clips", exist_ok=True)
        with open(f"{base}.mp4", "w") as file:
            file.write(address)
        return base

    def here(self) -> dict:
        out = {}
        for name in sorted(os.listdir("clips")):
            if name.endswith(".mp4"):
                with open(os.path.join("clips", name)) as file:
                    out[name[:-4]] = file.read()
        return out

    def test_only_what_is_not_here_yet_is_fetched(self):
        transfer.takes("a")
        self.found = {**self.found, 6: ["six", "six again"], 7: ["seven"]}
        transfer.takes("b")
        self.assertEqual(self.here(), {"s5_a": "five", "s6_a": "six", "s6_b": "six again", "s7_b": "seven"})

    def test_an_old_take_is_never_saved_as_the_new_one(self):
        transfer.takes("a")
        for number, why in (("6", "scene 6: nothing newer than s6_a"), ("9", "scene 9: no take is finished")):
            with self.assertRaisesRegex(SystemExit, why):
                transfer.takes("b", number)
        self.assertEqual(self.here(), {"s5_a": "five", "s6_a": "six"})

    def test_a_name_always_stands_for_the_same_take(self):
        transfer.takes("a")
        self.found[6] = ["six", "six again"]
        transfer.takes("a", "6")
        self.assertEqual((transfer.bring.call_count, self.here()["s6_a"]), (3, "six"))

    def test_a_take_that_was_fetched_by_its_job_is_known_too(self):
        with mock.patch.object(transfer, "results", return_value={"job": "six"}):
            transfer.fetch("s6_x=job")
        with self.assertRaisesRegex(SystemExit, "scene 6: nothing newer than s6_x"):
            transfer.takes("a", "6")

    def test_the_letter_of_repaired_takes_is_not_for_new_ones(self):
        with self.assertRaisesRegex(SystemExit, "repaired"):
            transfer.takes("r")


class Sending(unittest.TestCase):
    def test_what_is_missing_is_everything_the_scenes_use_and_the_voice(self):
        film = context.film(SCENES=[context.scene(pictures="DUO SOCKS")], PICTURES={"SOCKS": ("pictures/socks.jpg", "", "")})
        with mock.patch.object(prompts, "known_ids", return_value={"DUO": "1", cast.VOICE[0]: "2"}):
            self.assertEqual(list(transfer.missing(film)), ["socks.jpg", "syl-voice-calm.mp3", "syl-voice-warm-again.mp3", "syl-voice-long.mp3"])

    def test_every_picture_has_its_file_and_its_list_of_ids(self):
        film = context.film(PICTURES={"SOCKS": ("pictures/socks.jpg", "", "")})
        self.assertEqual(transfer.file_of(film, "SOCKS"), ("/film/pictures/socks.jpg", "/film/ids.json"))
        self.assertEqual(transfer.file_of(film, "DUO")[1], os.path.join(tools.PRIVATE, "ids.json"))
        self.assertEqual(transfer.file_of(film, cast.VOICE_LONG)[0], os.path.join(tools.PRIVATE, cast.VOICE_LONG))

    def test_only_what_the_server_took_counts_as_sent(self):
        with mock.patch.object(transfer, "places", return_value=transfer.slots(UPLOADS)), mock.patch.object(transfer, "put", side_effect=["200", "403"]), mock.patch("builtins.print"):
            self.assertEqual(transfer.deliver({"a.jpg": "x/a.jpg", "b.mp3": "x/b.mp3"}), {"a.jpg": "m1"})
        with self.assertRaises(SystemExit):
            transfer.deliver({})

    def test_what_was_sent_is_confirmed_one_kind_at_a_time(self):
        self.assertEqual(transfer.by_type({"a.jpg": "1", "b.mp3": "2", "c.png": "3", "b1.zip": "4"}), {"image": ["1", "3"], "audio": ["2"], "file": ["4"]})

    def test_ids_are_added_to_the_list(self):
        with tempfile.TemporaryDirectory() as folder:
            path = os.path.join(folder, "ids.json")
            transfer.remember(path, "A", "1")
            transfer.remember(path, "B", "2")
            with open(path) as file:
                self.assertEqual(json.load(file), {"A": "1", "B": "2"})

    def test_a_result_keeps_its_ending_and_goes_to_its_folder(self):
        with mock.patch.object(tools, "run") as run, mock.patch("os.makedirs"), mock.patch("os.path.getsize", return_value=1):
            transfer.bring("https://x/abc.mp4?key=1", "clips/s1_a")
        self.assertIn("clips/s1_a.mp4", run.call_args[0][0])
        self.assertEqual([transfer.folder(a) for a in ("https://x/a.png?k", "https://x/a.wav")], ["pictures", "clips"])


if __name__ == "__main__":
    unittest.main()
