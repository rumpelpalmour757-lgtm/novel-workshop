"""r5.62: the version strings agree.

r5.61 changed the version in the README badge and links, the showcase page (docs/index.html, docs/app.js), the
version badge, the "适用版本" line of docs/tools.md and docs/usage.md, and docs/versions.md. These check that each of
them now says r5.62, that the release notes the release workflow publishes exist and are not marked as a draft, and that
the r5.61 notes keep their published text. They say nothing about the writing.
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


class VersionStrings(unittest.TestCase):
    def test_readme_badge_and_downloads(self):
        text = read(ROOT / "README.md")
        self.assertIn(f'alt="版本 {VERSION}"', text)
        self.assertIn(f"releases/download/{VERSION}/novel-workshop-commercial-{VERSION}.zip", text)
        self.assertIn(f"releases/download/{VERSION}/portable-novel-workshop.md", text)
        self.assertNotIn(f"releases/download/{PREVIOUS}/", text)

    def test_badge_svg(self):
        text = read(ROOT / "docs" / "images" / "home" / "badge-version.svg")
        self.assertIn(f">{VERSION}<", text)
        self.assertIn(f"版本 {VERSION}", text)

    def test_showcase_page(self):
        html = read(ROOT / "docs" / "index.html")
        app = read(ROOT / "docs" / "app.js")
        self.assertIn(f'RELEASE_VERSION = "{VERSION}"', app)
        self.assertIn(f"novel-workshop-commercial-{VERSION}.zip", app)
        self.assertNotRegex(app, r"novel-workshop-commercial-r5\.6[01]\.zip")
        self.assertIn(f"<title>小说写作工坊 {VERSION}", html)
        self.assertIn(f"releases/download/{VERSION}/portable-novel-workshop-full.md", html)
        self.assertNotIn(f"releases/download/{PREVIOUS}/", html)
        self.assertNotIn(f"releases/tag/{PREVIOUS}", html)

    def test_applicable_version_lines(self):
        for rel in ("docs/tools.md", "docs/usage.md"):
            with self.subTest(page=rel):
                self.assertIn(f"适用版本 `{VERSION_ID}`", read(ROOT / rel))

    def test_versions_page(self):
        text = read(ROOT / "docs" / "versions.md")
        self.assertIn(f"版本号：`{VERSION_ID}`", text)
        self.assertIn(f"| **{VERSION}**（当前版） |", text)
        self.assertIn(f"| **{PREVIOUS}** | ZIP，2,168,413 字节", text)
        self.assertEqual(text.count("（当前版）"), 1)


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
