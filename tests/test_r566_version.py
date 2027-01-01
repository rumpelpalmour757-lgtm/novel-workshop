"""r5.66: the version strings agree, and the pages say what was and was not run.

The checks of the places that name the current version moved to tests/test_r567_version.py (r5.67).
The r5.66 notes the
release workflow publishes exist, are not a draft, carry no unfilled number, and say what the version did not fix, what
was not verified, what to take out before going back to r5.65, and which published r5.65 tests were changed. The r5.65
notes keep every byte they were published with; what was learned afterwards is in a dated addition below them. The pages
that said the macOS runner had not run yet keep those sentences and carry a dated r5.66 line. These say nothing about
the writing.
"""
import hashlib
from pathlib import Path
import re
import sys
import unittest

sys.dont_write_bytecode = True

ROOT = Path(__file__).resolve().parents[1]
VERSION = "r5.66"
VERSION_ID = "2026-12-23-r5.66"
PREVIOUS = "r5.65"
CHAPTER_GATE_SHA256 = "f4f0cf51d2d48af3f2ca704f7d0f9d3565f24c5d7953c40dca246c753949b0dd"
# docs/releases/r5.65.md as published with r5.65 (commit 315533d): its length in bytes and their sha256.
R565_NOTES_BYTES = 50964
R565_NOTES_SHA256 = "52368d444a4c11ef62665287b83f6f3be0949935f39ae92f40099b6411e32dd3"
# The two older notes as they stood when r5.65 was published, each with the addition the next version made.
OLDER_NOTES = {"r5.64": (51041, "80f9d738cb562deb2bff315da77aaf8a25a02b019d3e838a215950758b06309c"),
               "r5.63": (44088, "af8c078e91e60ac3a9f1abfe2e71263cb940e76940081cb813eae600cbe27b4b")}


def read(path):
    return path.read_bytes().decode("utf-8")


def section(text, heading):
    start = text.index(heading)
    end = text.find("\n## ", start + 1)
    return text[start:] if end < 0 else text[start:end]


class ReleaseNotes(unittest.TestCase):
    def setUp(self):
        self.notes = read(ROOT / "docs" / "releases" / f"{VERSION}.md")

    def test_the_notes_the_workflow_publishes(self):
        self.assertEqual(self.notes.splitlines()[0], f"# 小说写作工坊 {VERSION}")
        self.assertIn(f"版本号 `{VERSION_ID}`", self.notes)
        self.assertNotRegex(self.notes, r"整理中|草稿发布|发布说明草稿")
        self.assertNotIn("@@", self.notes, "a number in the notes was left unfilled")
        for heading in ("## 这一版做了什么", "## 状态卡、回写和视图", "## 字数和重复检查", "## 按章点风格卡", "## 交付物",
                        "## 上锁的文件没有改", "## 新旧脚本混用", "## 这一版没有修的", "## 哪些没有验证",
                        "## r5.65 已经发布的测试用例改了哪些", "## 文档补记", "## 没有做的对照", "## 这一版的测试说明",
                        "### CI 上跳过多少"):
            self.assertIn("\n" + heading + "\n", self.notes)
        for phrase in ("没有做 A/B 盲评", "测试通过不说明工坊写得更好", "不是独立评审",
                       "写这份说明时（2026-12-23），最后修的几处还没有在 CI 上跑过", "Windows、macOS 真机没有跑过，未验证",
                       "提交 `5e12bad` 2026-12-23 在 CI 的 `ubuntu-latest`、`windows-latest`、`macos-latest` 三支上",
                       "发布工作流只发布 `main` 上 CI 三支都通过的提交"):
            self.assertIn(phrase, self.notes)

    def test_nothing_is_said_to_be_the_authors_that_the_author_did_not_say(self):
        self.assertNotRegex(self.notes, r"作者 ?2026-12-23|作者定了|作者事先同意了|作者同意这一版")

    def test_no_locked_file_was_edited_and_the_notes_say_so(self):
        part = section(self.notes, "## 上锁的文件没有改")
        self.assertIn(CHAPTER_GATE_SHA256, part)
        self.assertIn("tests/test_r566_locks.py", part)
        self.assertEqual(hashlib.sha256((ROOT / "skills" / "novel-workshop" / "scripts" / "chapter_gate.py")
                                        .read_bytes()).hexdigest(), CHAPTER_GATE_SHA256)

    def test_the_way_back_is_told(self):
        part = section(self.notes, "## 新旧脚本混用")
        for phrase in ("先把本书风格卡配置里的 `chapters` 那一栏删掉（先另存一份）", "退出码 1", "退出码 2",
                       "回写过的账本 r5.65 照样读得出", "`accepted_by_author`"):
            self.assertIn(phrase, part)

    def test_what_is_not_fixed_and_not_verified_is_said(self):
        part = section(self.notes, "## 这一版没有修的")
        for phrase in ("`fact_guard.py` 只按 `aliases` 找人", "留给作者过目", "脚本核不出 `--author-said`", "重复检查查不出来的：分段重复的短句"):
            self.assertIn(phrase, part)
        part = section(self.notes, "## 哪些没有验证")
        for phrase in ("Windows、macOS 真机一次也没有跑过", "没有拿真实的书稿、账本用过这些工具", "没有试过，未验证", "没有验证"):
            self.assertIn(phrase, part)
        self.assertGreaterEqual(self.notes.count("未验证"), 5)

    def test_the_changed_r565_tests_are_named(self):
        part = section(self.notes, "## r5.65 已经发布的测试用例改了哪些")
        page = section(read(ROOT / "tests" / "README.md"), "## r5.66 新加的测试")
        for name in ("run_tests.py", "test_r522_deletion_places.py", "test_r523_gate_edges.py", "test_r551_knowledge_time.py",
                     "test_r52_review_repairs.py", "test_r59_review_repairs.py", "test_r565_version.py"):
            self.assertIn(name, part)
            self.assertIn(name, page)
        self.assertIn("留给作者过目", part)
        self.assertNotIn("\nclass VersionStrings", read(ROOT / "tests" / "test_r565_version.py"))


class WhatR565Published(unittest.TestCase):
    def test_the_published_r565_notes_keep_their_bytes(self):
        data = (ROOT / "docs" / "releases" / f"{PREVIOUS}.md").read_bytes()
        self.assertEqual(hashlib.sha256(data[:R565_NOTES_BYTES]).hexdigest(), R565_NOTES_SHA256,
                         "the text published with r5.65 was changed; what is learned later goes below it")
        added = data[R565_NOTES_BYTES:].decode("utf-8")
        self.assertTrue(added.startswith("\n## 2026-12-23 补：这一版发布了\n"))
        for phrase in ("提交 `315533d` 2026-12-06 在 CI 的 `ubuntu-latest`、`windows-latest`、`macos-latest` 三支上", "都是 2356 项，跳过 15、32、43 项",
                       "跳过 9、26、37 项", "2026-12-06（13:57 UTC）", "2,234,827 字节、388 个条目", "1,394,442 字节", "409,041 字节",
                       "106,367 字节", "照同一页上的 `SHA256SUMS.txt` 核对过，都对得上", "原话留着", "不会跟着这一段变",
                       "macOS、Windows 真机照旧没有跑过，未验证", "[r5.66 的发布说明](r5.66.md)"):
            self.assertIn(phrase, added)
        self.assertEqual(added.count("\n## "), 1)  # one dated section, nothing else

    def test_the_older_notes_keep_their_bytes(self):
        for version, (size, digest) in OLDER_NOTES.items():
            with self.subTest(notes=version):
                data = (ROOT / "docs" / "releases" / f"{version}.md").read_bytes()
                self.assertEqual((len(data), hashlib.sha256(data).hexdigest()), (size, digest))

    def test_pages_that_said_ci_had_not_run_carry_a_dated_line(self):
        for rel, kept, count in (
                ("docs/tools.md", "r5.65 的改动写这一句时还没有在 CI 上跑过，Windows、macOS 两支都未验证。）", 2),
                ("docs/tools.md", "写这一句时还没有跑过，未验证；它是托管的运行器，macOS 真机照旧没有跑过。）", 1),
                ("docs/tools.md", "都没有在 Windows 上跑过，CI 的 Windows、macOS 两支写这一句时未验证，真机未验证。）", 1),
                ("docs/tools.md", "缺少 fcntl 重跑过，还没有在 Windows 上重跑。", 1),
                ("docs/modules.md", "\n- Windows 和 macOS 上没有跑过。", 1),
                ("docs/index.html", "仅在 Linux 实测（含 Python 3.9.25 与 3.13.17）。", 1),
                ("docs/usage.md", "它不是 macOS 真机，macOS、Windows 桌面真机照旧未验证。）", 1)):
            with self.subTest(page=rel, sentence=kept):
                text = read(ROOT / rel)
                self.assertEqual(text.count(kept), count)
                start = 0
                for _ in range(count):
                    at = text.index(kept, start) + len(kept)
                    self.assertTrue(text[at:].startswith("（r5.66 补，2026-12-23："))
                    start = at


class WhatTheCISkipped(unittest.TestCase):
    def test_the_two_pages_give_the_same_numbers_read_from_the_logs(self):
        rows = []
        for rel, heading in ((f"docs/releases/{VERSION}.md", "### CI 上跳过多少"),
                             ("tests/README.md", "## r5.66 新加的测试")):
            part = section(read(ROOT / rel), heading)
            self.assertIn("提交 `5e12bad` 2026-12-23 在 CI 上实际跳过的数，从日志里读的", part)
            self.assertIn("以日志为准", part)
            found = [re.findall(row, part) for row in (
                r"\| 本机（Linux，实际跑的） \| 跳过 (\d+) 项 \| 跳过 (\d+) 项 \|", r"\| CI `ubuntu-latest`（提交 `5e12bad`，实际跑的） \| 跳过 (\d+) 项 \| 跳过 (\d+) 项 \|",
                r"\| CI `windows-latest`（提交 `5e12bad`，实际跑的） \| 跳过 (\d+) 项 \| 跳过 (\d+) 项 \|", r"\| CI `macos-latest`（提交 `5e12bad`，实际跑的） \| 跳过 (\d+) 项 \| 跳过 (\d+) 项 \|")]
            self.assertEqual([len(f) for f in found], [1, 1, 1, 1], rel)
            rows.append([tuple(map(int, f[0])) for f in found])
        self.assertEqual(rows[0], rows[1])
        local, ubuntu, windows, macos = rows[0]
        self.assertEqual(ubuntu, local)
        # r5.65 on the runners: Windows 17 more than Linux, macOS 28 more; r5.66 adds five that need POSIX modes or owners.
        self.assertEqual(windows, (local[0] + 22, local[1] + 22))
        self.assertEqual(macos, (local[0] + 28, local[1] + 28))
        self.assertEqual(local[0] - local[1], 5)  # six run only against a package, one only on the repository


if __name__ == "__main__":
    unittest.main()
