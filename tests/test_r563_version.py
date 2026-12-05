"""r5.63: the release notes r5.63 published, and the pages say what was and was not run.

The places that name the current version (README badge and links, the showcase page docs/index.html and docs/app.js,
the version badge, the "适用版本" line of docs/tools.md and docs/usage.md, docs/versions.md) were checked here for
r5.63; from r5.64 on tests/test_r564_version.py checks them. The r5.63 notes the release workflow published exist,
are not a draft, carry no unfilled number, and say what the version did not fix and did not verify. The published
r5.62 notes keep every byte they were published with; what was learned afterwards is in a dated addition below them,
and the pages that said "CI has not run this yet" for r5.62 carry a dated r5.63 line. These say nothing about the
writing.
"""
import hashlib
from pathlib import Path
import sys
import unittest

sys.dont_write_bytecode = True

ROOT = Path(__file__).resolve().parents[1]
VERSION = "r5.63"
VERSION_ID = "2026-12-04-r5.63"
PREVIOUS = "r5.62"

# docs/releases/r5.62.md as published with r5.62 (commit 101d948): its length in bytes and their sha256.
R562_NOTES_BYTES = 22920
R562_NOTES_SHA256 = "78a7257da624af85d96b1de4f19dcba78a37464e4ffd4b0f3ec38d8fd087ee4a"


def read(path):
    return path.read_bytes().decode("utf-8")


def outside_review(notes):
    """The notes without the section that tells what the earlier drafts said."""
    review = notes.index("## 复核以后改的")
    return notes[:review] + notes[notes.index("\n## ", review + 1):]


# r5.64: the checks that the README badge and links, the showcase page, the version badge, the "适用版本" lines,
# docs/versions.md and the package README name the current version moved to tests/test_r564_version.py, which reads
# them for r5.64. What stays here is what r5.63 published: its notes, the r5.62 notes it added to, and the dated
# r5.63 lines on the living pages. The r5.63 notes themselves are pinned byte for byte in tests/test_r564_version.py;
# what was learned after their release is in a dated addition below them.


class ReleaseNotes(unittest.TestCase):
    def setUp(self):
        self.notes = read(ROOT / "docs" / "releases" / f"{VERSION}.md")

    def test_the_notes_the_workflow_publishes(self):
        self.assertEqual(self.notes.splitlines()[0], f"# 小说写作工坊 {VERSION}")
        self.assertIn(f"版本号 `{VERSION_ID}`", self.notes)
        self.assertNotRegex(self.notes, r"整理中|发布说明草稿")
        self.assertNotIn("@@", self.notes, "a number in the notes was left unfilled")
        for heading in ("## 上锁的 `chapter_gate.py` 改了四处", "## 这一版没有修的", "## 哪些没有验证",
                        "## 没有做的对照", "## 这一版的测试说明"):
            self.assertIn(heading, self.notes)
        self.assertIn("没有做 A/B 盲评", self.notes)
        self.assertIn("测试通过不说明工坊写得更好", self.notes)

    def test_each_change_has_its_section(self):
        for heading in ("## 教师回传的原文读不出时", "## 记录里的文件路径", "## 归档文件不再重名",
                        "## 压缩、归档不往存储目录外面写", "## 回传原文写成引用格式的不收", "## 测试和 CI 的两处",
                        "## 没有动的两处"):
            self.assertIn(heading, self.notes)

    def test_what_is_not_fixed_is_said(self):
        start = self.notes.index("## 这一版没有修的")
        part = self.notes[start:self.notes.index("\n## ", start + 1)]
        for phrase in ("已经被 r5.62 写坏的记录救不回来", "被盖掉的归档文件找不回来", "要自己把文件放回来",
                       "存储目录里的链接", "同一章归档两次"):
            self.assertIn(phrase, part)
        # A store r5.62 wrote and read that r5.63 does not read in full: said here and wherever a page says that
        # r5.62's records keep reading (the first draft said so without the exception).
        # The second review found the exception named too narrowly: a folder whose whole name is dots and spaces
        # is refused by the same rule, so every page names all three kinds, and none says "colon or backslash" alone.
        kinds = "名字带冒号、反斜杠，或者整个名字只有点和空格的自定义目录"
        self.assertIn(kinds, part)
        # What to do about the archived chapters of such a store was left to the author in the first drafts
        # ("这一条要作者定"); the author decided on 2026-12-04, and the notes now tell the decision and the steps.
        for phrase in ("要先把外置文件拷进默认目录才读得出", "按原来的文件名拷进存储目录下的 `learning-history/`",
                       "`missing_history`", "是作者 2026-12-04 定的", "记录不用改，也不要手改"):
            self.assertIn(phrase, part)
        for phrase in ("归档文件挪到哪里都不管用", "这一条要作者定。", "这一版没有替作者选", "r5.63 读不全"):
            self.assertNotIn(phrase, outside_review(self.notes))
        self.assertIn("作者定了以后改的（2026-12-04", self.notes)
        self.assertNotIn("默认目录和名字里没有这两种字符", self.notes)
        told = outside_review(self.notes)
        for rel, text in (("docs/versions.md", None), ("docs/tools.md", None), ("tests/README.md", None),
                          (f"docs/releases/{VERSION}.md", told)):
            with self.subTest(page=rel):
                text = read(ROOT / rel) if text is None else text
                self.assertIn(kinds, text)
                self.assertNotRegex(text, "名字(里)?带冒号(或|、)反斜杠的自定义目录")

    def test_what_was_not_run_is_called_unverified(self):
        start = self.notes.index("## 哪些没有验证")
        part = self.notes[start:self.notes.index("\n## ", start + 1)]
        for phrase in ("Windows、macOS 真机都没有跑过", "还没有在 CI 上跑过", "真实用户的记录没有试过"):
            self.assertIn(phrase, part)
        # written before the first commit, true then and not after it
        for phrase in ("分支没有推送", "改动还没有提交）"):
            self.assertNotIn(phrase, outside_review(self.notes))
        self.assertIn("提交 `ed0efba`，PR #25", part)
        self.assertIn("未验证", self.notes)


class WhatR562Published(unittest.TestCase):
    def test_the_published_r562_notes_keep_their_bytes(self):
        data = (ROOT / "docs" / "releases" / f"{PREVIOUS}.md").read_bytes()
        self.assertEqual(hashlib.sha256(data[:R562_NOTES_BYTES]).hexdigest(), R562_NOTES_SHA256,
                         "the text published with r5.62 was changed; what is learned later goes below it")
        self.assertTrue(data[R562_NOTES_BYTES:].decode("utf-8").startswith("\n## 补记（2026-12-04，r5.63 整理时加）\n"))

    def test_pages_that_said_ci_had_not_run_carry_a_dated_line(self):
        # The r5.62 sentences stay as written; a line dated r5.63 after them says what happened since.
        for rel, kept in (("docs/tools.md", "r5.62 这一套在 CI 上还没有跑过"),
                          ("docs/tools.md", "r5.62 的整套在 Windows 上没有跑过"),
                          ("tests/README.md", "r5.62 这一套在 CI 上还没有跑过，未验证"),
                          ("tests/README.md", "CI 上还没有跑过这一套（含查包那一步），未验证")):
            with self.subTest(page=rel, sentence=kept):
                text = read(ROOT / rel)
                self.assertIn(kept, text)
                after = text[text.index(kept):]
                self.assertIn("r5.63 补", after[:1200])
        # The first r5.63 commit ran in CI on 2026-12-04; the edit made after it had not when this was written,
        # and each page says so.
        for rel in ("docs/tools.md", "tests/README.md", f"docs/releases/{VERSION}.md"):
            with self.subTest(page=rel):
                self.assertRegex(read(ROOT / rel), r"r5\.63 [^。]*还没有在 CI 上跑|CI 上还没有跑过，未验证")


if __name__ == "__main__":
    unittest.main()
