"""The folders of Cutesy Cute and Cool Jacker: their pages show everything that lies in them, and no link leads nowhere."""
import glob
import os
import re
import unittest
from urllib.parse import unquote

import context

LINK = re.compile(r"\]\((?!https?:|mailto:|#)([^)\s]+)\)")
PRIVATE = os.path.join(context.FILMS, "private") + os.sep


def text(page: str) -> str:
    with open(page, encoding="utf-8") as file:
        return file.read()


def links(page: str) -> set[str]:
    """Every file that a page shows or links to."""
    here = os.path.dirname(page)
    return {os.path.normpath(os.path.join(here, unquote(link.split("#")[0]))) for link in LINK.findall(text(page))}


def found(pattern: str) -> set[str]:
    return set(glob.glob(os.path.join(context.FILMS, pattern), recursive=True))


class Pages(unittest.TestCase):
    def test_both_friends_have_a_page_with_pictures_and_clips(self):
        for who in ("cutesy-cute", "cool-jacker"):
            with self.subTest(who):
                self.assertTrue(found(f"cast/{who}/README.md"))
                self.assertGreater(len(found(f"cast/{who}/images/*.jpg")), 3)
                self.assertGreater(len(found(f"cast/{who}/videos/*.mp4")), 3)

    def test_a_page_shows_everything_that_lies_in_its_folder(self):
        for page in found("cast/*/README.md"):
            lying = found(f"cast/{os.path.basename(os.path.dirname(page))}/*/*")
            self.assertEqual(sorted(lying - links(page)), [])

    def test_at_most_two_pictures_stand_side_by_side_because_three_are_too_small_on_a_phone(self):
        for page in found("cast/*/README.md"):
            self.assertEqual([row[:80] for row in text(page).splitlines() if row.startswith("|") and row.count("![") > 2], [])

    def test_every_link_in_every_page_leads_somewhere(self):
        for page in found("**/*.md"):
            if not page.startswith(PRIVATE):
                with self.subTest(os.path.relpath(page, context.FILMS)):
                    self.assertEqual([link for link in links(page) if not os.path.exists(link)], [])


class Clips(unittest.TestCase):
    def test_every_clip_has_a_moving_preview_for_people_and_a_strip_of_pictures_for_agents(self):
        for clip in found("cast/*/videos/*.mp4"):
            for ending in ("webp", "jpg"):
                self.assertTrue(os.path.exists(clip[:-3] + ending), clip[:-3] + ending)

    def test_clips_stay_small_because_git_keeps_them_for_ever(self):
        self.assertEqual([clip for clip in found("cast/**/*.mp4") if os.path.getsize(clip) > 2e6], [])


if __name__ == "__main__":
    unittest.main()
