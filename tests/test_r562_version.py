"""r5.62: the release notes r5.62 published.

r5.61 changed the version in the README badge and links, the showcase page (docs/index.html, docs/app.js), the
version badge, the "适用版本" line of docs/tools.md and docs/usage.md, and docs/versions.md. r5.62 checked here that
each of them said r5.62; those places name the current version, so from r5.63 on tests/test_r563_version.py checks
them. These check that the r5.62 release notes exist and are not marked as a draft, and that the r5.61 notes keep
their published text. They say nothing about the writing.
"""
from pathlib import Path
import re
import sys
import unittest

sys.dont_write_bytecode = True

ROOT = Path(__file__).resolve().parents[1]
VERSION = "r5.62"
VERSION_ID = "2026-12-03-r5.62"
PREVIOUS = "r5.61"


def read(path):
    return path.read_bytes().decode("utf-8")


# r5.63: the checks that the README badge and links, the showcase page, the version badge, the "适用版本" lines
# and docs/versions.md name the current version moved to tests/test_r563_version.py, which reads them for r5.63.
# What stays here is what r5.62 published: its notes and the r5.61 notes it left untouched.


class ReleaseNotes(unittest.TestCase):
    def test_the_notes_the_workflow_publishes(self):
        notes = read(ROOT / "docs" / "releases" / f"{VERSION}.md")
        first = notes.splitlines()[0]
        self.assertEqual(first, f"# 小说写作工坊 {VERSION}")
        self.assertIn(f"版本号 `{VERSION_ID}`", notes)
        self.assertNotRegex(notes, r"整理中|发布说明草稿")
        for heading in ("## 更正 r5.61 的发布说明", "## 默认教师的行为变化（r5.61 起）", "## 哪些没有验证",
                        "## 没有做的对照"):
            self.assertIn(heading, notes)
        self.assertIn("没有做 A/B 盲评", notes)
        self.assertIn("测试通过不说明工坊写得更好", notes)

    def test_the_published_r561_notes_keep_their_text(self):
        notes = read(ROOT / "docs" / "releases" / f"{PREVIOUS}.md")
        self.assertTrue(notes.startswith(f"# 小说写作工坊 {PREVIOUS}\n"))
        self.assertIn("版本号 `2026-12-01-r5.61`", notes)
        self.assertTrue(re.search(r"## 补记（2026-12-03", notes))


if __name__ == "__main__":
    unittest.main()
