"""r5.66: the version strings agree, and the pages say what was and was not run.

The places that name the current version (README badge, the showcase page docs/index.html and docs/app.js, the version
badge, the "适用版本" line of docs/tools.md and docs/usage.md, docs/versions.md, the package README, the demo page) say
r5.66; the checks of those places moved here from tests/test_r565_version.py. The download links of the README and the
showcase page name no version: main is ahead of the releases from a merge until the next release, and a link to files
that are not out yet is a 404. They give the last published version, and both pages say so. The r5.66 notes the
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
RELEASES = "https://github.com/rumpelpalmour757-lgtm/novel-workshop/releases"
# Files the last release (r5.66) has under a name without a version, read from its page on 2026-12-23. A file that only
# the next release will have is a 404 behind a button until then, so its name is added here after that release.
IN_THE_LAST_RELEASE = {"portable-novel-workshop.md", "portable-novel-workshop-full.md",
                       "portable-style-cards-directions.md"}
CHAPTER_GATE_SHA256 = "f4f0cf51d2d48af3f2ca704f7d0f9d3565f24c5d7953c40dca246c753949b0dd"
# docs/releases/r5.65.md as published with r5.65 (commit 315533d): its length in bytes and their sha256.
R565_NOTES_BYTES = 50964
R565_NOTES_SHA256 = "52368d444a4c11ef62665287b83f6f3be0949935f39ae92f40099b6411e32dd3"
# The two older notes as they stood when r5.65 was published, each with the addition the next version made.
OLDER_NOTES = {"r5.64": (51041, "80f9d738cb562deb2bff315da77aaf8a25a02b019d3e838a215950758b06309c"),
               "r5.63": (44088, "af8c078e91e60ac3a9f1abfe2e71263cb940e76940081cb813eae600cbe27b4b")}
# What the release workflow published for r5.66, r5.65 and r5.64 (read from the release pages).
R566_ROW = ("| **r5.66**（当前版） | ZIP，2,268,683 字节，391 个条目；聊天核心版单文件 409,591 字节，完整版单文件 1,410,886 字节"
            "（2026-12-23 由发布工作流发布） |")
R565_ROW = ("| **r5.65** | ZIP，2,234,827 字节，388 个条目；聊天核心版单文件 409,041 字节，完整版单文件 1,394,442 字节"
            "（2026-12-06 由发布工作流发布） |")
R564_ROW = ("| **r5.64** | ZIP，2,232,033 字节，388 个条目；聊天核心版单文件 409,041 字节，完整版单文件 1,394,442 字节"
            "（2026-12-06 由发布工作流发布） |")


def read(path):
    return path.read_bytes().decode("utf-8")


def section(text, heading):
    start = text.index(heading)
    end = text.find("\n## ", start + 1)
    return text[start:] if end < 0 else text[start:end]


def released_under_one_name():
    """The files the next release will carry under the same name; the ZIP has the version in its name."""
    listed = re.findall(r"for name in (.+?); do", read(ROOT / ".github" / "workflows" / "release.yml"))
    assert len(listed) == 1, f"release.yml: expected one 'for name in ...; do' list of files, found {listed}"
    return {name for name in listed[0].split() if "$TAG" not in name}


class VersionStrings(unittest.TestCase):
    def check_downloads(self, text, after_the_link, expected):
        """Every link to the releases with the button it belongs to; none names a version."""
        link = re.escape(RELEASES) + r'(/latest(?:/download/[^"]+)?)?"'
        self.assertEqual(re.findall(link + after_the_link, text), expected)
        self.assertEqual(text.count(RELEASES), len(expected))
        names = {target.rsplit("/", 1)[1] for target, _ in expected if "/download/" in target}
        self.assertLessEqual(names, IN_THE_LAST_RELEASE & released_under_one_name())
        # A link that needs the tag (blob/r5.66/..., archive/refs/tags/r5.66.zip) is a 404 until that release is out;
        # the notes in docs/releases/ are there before it.
        self.assertNotRegex(text, r'(?:href="|\]\()[^")]*r5\.\d+(?![\d.]*\.md)')
        self.assertIn("最新已发布的版本", text)
        self.assertIn("可能比已发布的版本新", text)

    def test_readme_badge_and_downloads(self):
        text = read(ROOT / "README.md")
        self.assertIn(f'alt="版本 {VERSION}"', text)
        self.check_downloads(text, r'><img src="docs/images/home/([a-z]+)\.svg"', [
            ("/latest/download/portable-novel-workshop.md", "portable"),
            ("/latest", "package"),  # the ZIP has the version in its name: the button opens the page it is on
        ])

    def test_badge_svg(self):
        text = read(ROOT / "docs" / "images" / "home" / "badge-version.svg")
        self.assertIn(f">{VERSION}<", text)
        self.assertIn(f"版本 {VERSION}", text)
        self.assertNotIn(PREVIOUS, text)

    def test_showcase_page(self):
        html = read(ROOT / "docs" / "index.html")
        app = read(ROOT / "docs" / "app.js")
        self.assertIn(f'RELEASE_VERSION = "{VERSION}"', app)
        self.assertIn(f"novel-workshop-commercial-{VERSION}.zip", app)
        self.assertNotRegex(app, r"novel-workshop-commercial-r5\.6[012345]\.zip")
        self.assertIn(f"<title>小说写作工坊 {VERSION}", html)
        self.check_downloads(html, r"[^>]*>([^<]*)</a>", [
            ("/latest/download/portable-novel-workshop.md", "下载便携核心版（最新发布版）"),
            ("/latest", "到最新发布页下载完整包 ZIP"),
            ("/latest/download/portable-novel-workshop.md", "下载便携核心 Markdown"),
            ("/latest/download/portable-style-cards-directions.md", "下载纯方向风格卡"),
            ("/latest/download/portable-novel-workshop-full.md", "下载完整版单文件（约 1.4 MB）"),
            ("/latest", "到最新发布页下载完整包 ZIP"),
            ("", "查看全部发布版本"),
        ])
        self.assertNotIn("/releases", app)
        # A command that names a script names one the release package has: tools/ is not in it.
        for page in (app, read(ROOT / "docs" / "longform-team-workflow.md")):
            commands = re.findall(r"python3? ([\w./-]+\.py)", page)
            self.assertIn("skills/novel-workshop/scripts/check_chapter_handoff.py", commands)
            for script in commands:
                self.assertRegex(script, r"^(install\.py|skills/.+)$")
                self.assertTrue((ROOT / script).is_file(), script)
        self.assertIn(f'<div class="stat-val">{VERSION}</div>', html)
        # the date beside the version in the first stat box is the one in the version id
        self.assertEqual(re.findall(r"本页介绍的版本（([0-9-]+)）", html), [VERSION_ID[:10]])
        self.assertNotIn("当前公开版", html)

    def test_the_showcase_page_no_longer_says_the_ci_leaves_macos_out(self):
        # The r5.65 sentences stay as written on 2026-12-06; each is followed by what happened since.
        app = read(ROOT / "docs" / "app.js")
        self.assertNotIn("CI 不跑 macOS", app)
        self.assertIn("macos-latest 运行器，写这一句时（2026-12-06）它还没有跑过，未验证", app)
        self.assertIn("托管运行器不是 macOS 实机", app)
        self.assertIn("（r5.66 补，2026-12-23：r5.65 的提交 2026-12-06 在 GitHub 托管的 Linux、Windows、macOS 三种运行器上都跑完了，结果通过；macOS 实机照旧未验证。）", app)
        html = read(ROOT / "docs" / "index.html")
        self.assertIn("macOS 未验证（r5.65 配了 macOS 运行器，2026-12-06 还没跑过）", html)
        self.assertEqual(html.count("r5.66 补（2026-12-23）：r5.65 在三种运行器上都跑过、通过；真机未验证"), 1)
        self.assertEqual(html.count("（r5.66 补，2026-12-23："), 3)
        self.assertIn("在 CI 的 Windows、macOS 运行器上跑过，这一支也在里面，通过；真机照旧未验证。）</td>", html)

    def test_applicable_version_lines(self):
        for rel in ("docs/tools.md", "docs/usage.md"):
            with self.subTest(page=rel):
                self.assertIn(f"适用版本 `{VERSION_ID}`", read(ROOT / rel))

    def test_versions_page(self):
        text = read(ROOT / "docs" / "versions.md")
        self.assertIn(f"版本号：`{VERSION_ID}`", text)
        self.assertIn(R566_ROW, text)
        self.assertEqual(text.count("（当前版）"), 1)
        self.assertIn(f"新来的直接用 {VERSION}，想用 r5.65 或更早的", text)
        # r5.65 moved down to a history row and has the figures of what was published
        self.assertLess(text.index(R566_ROW), text.index(R565_ROW))
        self.assertLess(text.index(R565_ROW), text.index(R564_ROW))
        for older in ("| **r5.63** | ZIP，2,227,889 字节", "| **r5.62** | ZIP，2,223,888 字节", "| **r5.61** | ZIP，2,168,413 字节"):
            self.assertIn(older, text)
        self.assertLess(text.index("### r5.66 改了什么"), text.index("### r5.65 改了什么"))
        changed = text[text.index("### r5.66 改了什么"):text.index("### r5.65 改了什么")]
        for phrase in ("上锁的文件一个没有改", CHAPTER_GATE_SHA256, "tests/test_r566_locks.py", "releases/r5.66.md#新旧脚本混用",
                       "最后修的几处还没有在 CI 上跑过", "提交 `5e12bad` 在 CI 的 Linux、Windows、macOS 三支上都跑过，通过",
                       "Windows、macOS 真机未验证", "先把这一栏删掉（先另存一份）", "`chapter_state.py card`",
                       "`chapter_state.py commit`", "`chapter_state.py views`", "`chapter_stats.py`", "`dialogue_lines.py`"):
            self.assertIn(phrase, changed)
        # The r5.65 sentences that said "not run yet" stay, each with a dated line after it.
        r565 = text[text.index("### r5.65 改了什么"):text.index("### r5.64 改了什么")]
        for phrase in ("上锁的文件一个没有改", CHAPTER_GATE_SHA256, "tests/test_r565_locks.py", "作者 2026-12-06 定了这一版做下面前五件事",
                       "只是 GitHub 托管的运行器；macOS 真机、Windows 真机未验证"):  # checked in r5.65, on the section as published
            self.assertIn(phrase, r565)
        self.assertIn("还没有在 CI 上跑过，Windows、macOS 两支都未验证。（r5.66 补，2026-12-23：", r565)
        self.assertIn("过不过未验证。（r5.66 补，2026-12-23：2026-12-06 都跑了，通过。）", r565)

    def test_the_package_readme(self):
        text = read(ROOT / "tools" / "package" / "README.md")
        self.assertIn(f"`{VERSION}`", text)
        self.assertIn(f"`{VERSION_ID}`", text)

    def test_the_demo_page_says_it_was_not_rerun(self):
        text = read(ROOT / "demo" / "README.md")
        self.assertIn("r5.61、r5.62、r5.63、r5.64、r5.65、r5.66 没有拿新版重跑这些演示", text)
        self.assertIn("在 r5.66 下是否照样成立未验证", text)
        self.assertIn("r5.66 改了第 1 节用的 `dialogue_lines.py` 和第 6 节用的 `style_cards.py`", text)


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
