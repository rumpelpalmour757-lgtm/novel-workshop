#!/usr/bin/env python3
"""r5.56: the version is the same everywhere, and the release notes say what this release did.

r5.55 pinned its version in test_r555_package.py; from r5.56 on that file checks that the r5.55 entries stay in the
changelog and the verification notes as history, and the current version is pinned here, the same way.

The release notes are checked for what they must cover: the two things this release did (the author's correction
records back in the skill folder, assets/project-packs/_author/, travelling with the package; the default teacher
setting, one named model with the thinking level set to high, which r5.61 took out of the package), how to upgrade from r5.55 and from earlier releases,
where the records are after rolling back, and what was not verified. These tests only check that the notes say so;
they do not show that the records help, that the default teacher is a good choice, or that anything writes better.

r5.57: the current version is pinned in test_r557_package.py now, the same way. The tests here that pinned r5.56 as the
current version (on the five pages, in the manifest, in the newest changelog and verification entries) check instead
that the r5.56 entries stay where they were, below the newer ones, with what they said. Each looks its entry up by the
heading and fails when the heading is missing, so a renamed or dropped entry does not pass by finding nothing.

r5.62: r5.61 removed CHANGELOG.md, VERIFICATION.md and the version lines these tests read; what is left is the check
that a built package ships no records (tests/README.md says what was removed and why).
"""
import json
import os
from pathlib import Path
import re
import sys
import unittest

sys.dont_write_bytecode = True  # never leave __pycache__ inside the package under test
ROOT = Path(os.environ.get("NW_PACKAGE_ROOT", Path(__file__).resolve().parents[1]))
SKILL = ROOT / "skills" / "novel-workshop"
VERSION = "2026-11-14-r5.56"
TITLE = "小说写作工坊 r5.56"


def read(path):
    return (ROOT / path).read_text(encoding="utf-8")


def newest_entry(text):
    """The text of the first '## ' section of a changelog-like page, heading included."""
    parts = re.split(r"(?m)^(?=## )", text)
    return parts[1] if len(parts) > 1 else ""


def entry_for(text, version):
    """The '## ' section of a changelog-like page whose heading starts with version, heading included ("" if none)."""
    return next((part for part in re.split(r"(?m)^(?=## )", text)[1:] if part.startswith("## " + version)), "")


class Version(unittest.TestCase):
    # r5.62: Version.test_the_r556_records_stay_as_history removed; see tests/README.md.

    # r5.62: Version.test_the_r556_headings_do_not_call_it_a_candidate removed; see tests/README.md.

    def test_the_package_ships_no_records_and_the_single_file_expands_none(self):
        packs = SKILL / "assets" / "project-packs"
        self.assertEqual([p for p in packs.rglob("*") if p.is_file()] if packs.is_dir() else [], [])
        if not (ROOT / "PACKAGE-MANIFEST.json").is_file():  # r5.62: the repository has no manifest; only a built package
            self.skipTest("not an assembled release")
        manifest = json.loads(read("PACKAGE-MANIFEST.json"))
        self.assertEqual([p for p in manifest["files"] if "/assets/project-packs/" in p], [])
        single = read("portable-novel-workshop.md")
        # r5.62: the default single file is the chat-core one (r5.61), which does not embed the rule page; its opening
        # says so. Where the page is embedded (the full single file), the blank formats are there, fenced.
        embedded = "# 内嵌内容：references/author-preferences.md\n" in single
        if not embedded:
            opening = single.split("\n-----\n", 1)[0]
            self.assertIn("没有内嵌的说明页和模板", opening)
            self.assertIn("references/author-preferences.md", opening.split("没有内嵌的说明页和模板", 1)[1])
        for heading in ("# 作者改法累计：有效规则摘要\n", "# 作者改法累计：详细证据与变更历史\n"):
            # The blank formats are on the rule page, inside a fenced block; a record would stand on its own.
            if embedded:
                self.assertGreaterEqual(single.count("```text\n" + heading), 1, heading)
            self.assertEqual(single.count("\n" + heading), single.count("```text\n" + heading), heading)


# r5.62: ReleaseNotes removed; see tests/README.md.


if __name__ == "__main__":
    unittest.main()
