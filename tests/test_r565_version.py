"""r5.65: the version strings agree, and the pages say what was and was not run.

The places r5.64 changed for its version (README badge and links, the showcase page docs/index.html and docs/app.js,
the version badge, the "适用版本" line of docs/tools.md and docs/usage.md, docs/versions.md, the package README, the
demo page) now say r5.65; the checks of those places moved here from tests/test_r564_version.py. The r5.65 notes the
release workflow publishes exist, are not a draft, carry no unfilled number, and say what the version did not fix
and did not verify, what happens when r5.64 scripts are run on r5.65 records, and which published r5.64 test cases
were changed. The published r5.64 notes keep every byte they were published with; what was learned afterwards (the
release itself, read from the release page on 2026-12-06) is in a dated addition below them. The r5.63 notes, with
the addition r5.64 made to them, are unchanged too. The pages that said "CI has not run this yet" for r5.64, that
the CI installs neither library, or that macOS is not in the CI keep those sentences and carry a dated r5.65 line.
How many tests the CI is expected to skip from r5.65 on is written down as an expectation and called unverified:
when this was written (2026-12-06) no runner had run r5.65. These say nothing about the writing.
"""
import hashlib
from pathlib import Path
import re
import sys
import unittest

sys.dont_write_bytecode = True

ROOT = Path(__file__).resolve().parents[1]
VERSION = "r5.65"
VERSION_ID = "2026-12-06-r5.65"
PREVIOUS = "r5.64"

# docs/releases/r5.64.md as published with r5.64 (commit b4a2009): its length in bytes and their sha256.
R564_NOTES_BYTES = 48284
R564_NOTES_SHA256 = "0879e176e0fa663f88cff14f56c6d6bb5ab0e3e60480bd3254c3bb71dc5efb70"
# docs/releases/r5.63.md as it stood when r5.64 was published: the r5.63 text and the addition r5.64 made, whole.
R563_NOTES_BYTES = 44088
R563_NOTES_SHA256 = "af8c078e91e60ac3a9f1abfe2e71263cb940e76940081cb813eae600cbe27b4b"
# What the release workflow published for r5.64 on 2026-12-06 (read from the release page that day).
R564_ROW = ("| **r5.64** | ZIP，2,232,033 字节，388 个条目；聊天核心版单文件 409,041 字节，完整版单文件 1,394,442 字节"
            "（2026-12-06 由发布工作流发布） |")
CHAPTER_GATE_SHA256 = "f4f0cf51d2d48af3f2ca704f7d0f9d3565f24c5d7953c40dca246c753949b0dd"


def read(path):
    return path.read_bytes().decode("utf-8")


def section(text, heading):
    start = text.index(heading)
    end = text.find("\n## ", start + 1)
    return text[start:] if end < 0 else text[start:end]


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
        self.assertNotIn(PREVIOUS, text)

    def test_showcase_page(self):
        html = read(ROOT / "docs" / "index.html")
        app = read(ROOT / "docs" / "app.js")
        self.assertIn(f'RELEASE_VERSION = "{VERSION}"', app)
        self.assertIn(f"novel-workshop-commercial-{VERSION}.zip", app)
        self.assertNotRegex(app, r"novel-workshop-commercial-r5\.6[01234]\.zip")
        self.assertIn(f"<title>小说写作工坊 {VERSION}", html)
        self.assertIn(f"releases/download/{VERSION}/portable-novel-workshop-full.md", html)
        self.assertNotIn(f"releases/download/{PREVIOUS}/", html)
        self.assertNotIn(f"releases/tag/{PREVIOUS}", html)
        self.assertIn(f'<div class="stat-val">{VERSION}</div>', html)
        # the date beside the version in the first stat box is the one in the version id
        self.assertEqual(re.findall(r"当前公开版（([0-9-]+)）", html), [VERSION_ID[:10]])

    def test_the_showcase_page_no_longer_says_the_ci_leaves_macos_out(self):
        # True up to r5.64. From r5.65 the CI has a macOS runner; what stays unverified is said with its date.
        app = read(ROOT / "docs" / "app.js")
        self.assertNotIn("CI 不跑 macOS", app)
        self.assertIn("macos-latest 运行器，写这一句时（2026-12-06）它还没有跑过，未验证", app)
        self.assertIn("托管运行器不是 macOS 实机", app)
        html = read(ROOT / "docs" / "index.html")
        self.assertIn("macOS 未验证（r5.65 配了 macOS 运行器，2026-12-06 还没跑过）", html)

    def test_applicable_version_lines(self):
        for rel in ("docs/tools.md", "docs/usage.md"):
            with self.subTest(page=rel):
                self.assertIn(f"适用版本 `{VERSION_ID}`", read(ROOT / rel))

    def test_versions_page(self):
        text = read(ROOT / "docs" / "versions.md")
        self.assertIn(f"版本号：`{VERSION_ID}`", text)
        self.assertIn(f"| **{VERSION}**（当前版） |", text)
        self.assertEqual(text.count("（当前版）"), 1)
        self.assertIn(f"新来的直接用 {VERSION}，想用 r5.64 或更早的", text)  # third review round: it still said r5.64
        # r5.64 moved down to a history row and has the figures of what was published
        self.assertIn(R564_ROW, text)
        self.assertIn("| **r5.63** | ZIP，2,227,889 字节", text)
        self.assertIn("| **r5.62** | ZIP，2,223,888 字节", text)
        self.assertIn("| **r5.61** | ZIP，2,168,413 字节", text)
        self.assertLess(text.index(f"| **{VERSION}**（当前版） |"), text.index(R564_ROW))
        self.assertIn("### r5.65 改了什么", text)
        self.assertLess(text.index("### r5.65 改了什么"), text.index("### r5.64 改了什么"))
        changed = text[text.index("### r5.65 改了什么"):text.index("### r5.64 改了什么")]
        self.assertIn("上锁的文件一个没有改", changed)
        self.assertIn(CHAPTER_GATE_SHA256, changed)
        self.assertIn("tests/test_r565_locks.py", changed)
        self.assertIn("作者 2026-12-06 定了这一版做下面前五件事", changed)
        self.assertIn("还没有在 CI 上跑过，Windows、macOS 两支都未验证", changed)
        self.assertIn("只是 GitHub 托管的运行器；macOS 真机、Windows 真机未验证", changed)
        self.assertIn("releases/r5.65.md#新旧脚本混用", changed)

    def test_the_package_readme(self):
        text = read(ROOT / "tools" / "package" / "README.md")
        self.assertIn(f"`{VERSION}`", text)
        self.assertIn(f"`{VERSION_ID}`", text)

    def test_the_demo_page_says_it_was_not_rerun(self):
        text = read(ROOT / "demo" / "README.md")
        self.assertIn("r5.61、r5.62、r5.63、r5.64、r5.65 没有拿新版重跑这些演示", text)
        self.assertIn("在 r5.65 下是否照样成立未验证", text)


class ReleaseNotes(unittest.TestCase):
    def setUp(self):
        self.notes = read(ROOT / "docs" / "releases" / f"{VERSION}.md")

    def test_the_notes_the_workflow_publishes(self):
        self.assertEqual(self.notes.splitlines()[0], f"# 小说写作工坊 {VERSION}")
        self.assertIn(f"版本号 `{VERSION_ID}`", self.notes)
        self.assertNotRegex(self.notes, r"整理中|发布说明草稿")
        self.assertNotIn("@@", self.notes, "a number in the notes was left unfilled")
        for heading in ("## 这一版做了什么", "## 交付物", "## 上锁的文件没有改", "## 新旧脚本混用", "## 这一版没有修的",
                        "## 哪些没有验证", "## 没有做的对照", "## 这一版的测试说明"):
            self.assertIn("\n" + heading + "\n", self.notes)
        self.assertIn("没有做 A/B 盲评", self.notes)
        self.assertIn("测试通过不说明工坊写得更好", self.notes)
        self.assertIn("不是独立评审", self.notes)
        self.assertIn("作者 2026-12-06 定了这一版做五件事", self.notes)

    def test_each_of_the_five_things_has_its_section(self):
        for heading in ("## 两份记录同时归档，不再互相换掉归档文件", "## Windows 上长编号被拒绝时，也是那句普通的话",
                        "## CI 装上 Pillow 和 PyYAML", "## CI 加了 macOS 运行器",
                        "### 预期 CI 跳过多少（写这份说明时未验证）", "## r5.64 已经发布的测试用例改了哪些", "## 文档补记"):
            self.assertIn("\n" + heading + "\n", self.notes)
        for word in ("`archive-chapters`", "`learning-history/`", "`invalid_event`", "`[Errno 22] Invalid argument`",
                     "`python -m pip install pillow pyyaml`", "`macos-latest`", "`TMPDIR`"):
            self.assertIn(word, self.notes)

    def test_no_locked_file_was_edited_and_the_notes_say_so(self):
        part = section(self.notes, "## 上锁的文件没有改")
        self.assertIn(CHAPTER_GATE_SHA256, part)
        self.assertIn("tests/test_r565_locks.py", part)
        self.assertIn("安装器 `install.py` 不装进这样的路径", part)
        self.assertEqual(hashlib.sha256((ROOT / "skills" / "novel-workshop" / "scripts" / "chapter_gate.py")
                                        .read_bytes()).hexdigest(), CHAPTER_GATE_SHA256)

    def test_the_archive_change_is_described_with_what_it_does_not_cover(self):
        part = section(self.notes, "## 两份记录同时归档，不再互相换掉归档文件")
        for phrase in ("硬链接", "没有给归档目录另加锁，目录里也不留锁文件", "`_platform_io.py` 没有改",
                       "两个进程的退出码都是 0", "只在 Linux 上看过，Windows、macOS 上未验证",
                       "从进程外面真的杀进程，这一版没有做", "这一处只在两边都是 r5.65 的脚本时才管用"):
            self.assertIn(phrase, part)
        # the rates are given per round of 40, for r5.64's scripts and for this version, in both writers' runs
        self.assertEqual(len(re.findall(r"\| r5\.64 发布的脚本，写(?:代码|说明)的这一轮 \| 40 次里 \d+ 次", part)), 2)
        self.assertEqual(len(re.findall(r"\| 这一版，写(?:代码|说明)的这一轮 \| 40 次里 0 次", part)), 2)

    def test_the_windows_words_are_called_a_stand_in(self):
        part = section(self.notes, "## Windows 上长编号被拒绝时，也是那句普通的话")
        for phrase in ("只在长度说得通的时候", "超过 255 个字符", "到了 260 个字符", "错误码照旧是 `invalid_event`",
                       "Windows 上的这些报法不是在 Windows 上看到的", "是替身，不是 Windows",
                       "写这份说明时（2026-12-06）未验证", "逐字节比，一个没变", "两种结果都不跳过"):
            self.assertIn(phrase, part)

    def test_the_ci_changes_say_what_has_not_run(self):
        libs = section(self.notes, "## CI 装上 Pillow 和 PyYAML")
        for phrase in ("不钉版本", "在 Windows 和 macOS 上一次没有跑过", "这只是读，不是跑",
                       "没有为了防着它们失败去加跳过或者放松断言", "发布工作流跑整套时不带 `-v`"):
            self.assertIn(phrase, libs)
        mac = section(self.notes, "## CI 加了 macOS 运行器")
        for phrase in ("这只是 GitHub 托管的运行器，不是 macOS 真机；macOS 真机、Windows 真机都没有跑过，未验证",
                       "macOS 这一支一次也没有跑过", "Linked destination is not supported", "46 项失败",
                       "`install.py` 没有改，测试没有改", "这一步不在作者定的五件事里", "留给作者过目",
                       "`/tmp`、`/var`、`/etc` 下面会被拒绝", "没有在 macOS 上试过，未验证"):
            self.assertIn(phrase, mac)

    def test_running_old_scripts_on_new_records_is_described(self):
        part = section(self.notes, "## 新旧脚本混用")
        for phrase in ("记录的写法没有变", "两版写出来的归档文件逐字节相同",
                       "只要有一边是 r5.64 或更早的脚本，空当就还在", "吃亏的是用新脚本的那一份",
                       "要么两边都用 r5.65", "打出来的还是系统的原话", "r5.63 和更早的脚本", "算推断"):
            self.assertIn(phrase, part)
        self.assertRegex(part, r"用这一版归档的那一份有 8 次有章读不出，用 r5\.64 归档的那一份 0 次；写说明的这一轮分别是 \d+ 次和 \d+ 次")
        for rel in ("docs/versions.md",):
            with self.subTest(page=rel):
                self.assertIn("releases/r5.65.md#新旧脚本混用", read(ROOT / rel))

    def test_what_is_not_fixed_is_said(self):
        part = section(self.notes, "## 这一版没有修的")
        for phrase in ("有一边用旧脚本时，两份记录同时归档的空当还在", "临时文件不删", "留下一个空的 `learning-history/` 目录",
                       "打出来的还是系统的原话", "不收硬链接的目录", "macOS 上安装器不装进 `/tmp`、`/var` 下面",
                       "是绕开的，不是修好的", "两份记录同时 `compact`", "不带 `-v`", "没有放回去的命令",
                       "什么情况挡住归档也没有改", "`--keep-recent` 按编号顺序留章"):
            self.assertIn(phrase, part)

    def test_what_was_not_run_is_called_unverified(self):
        part = section(self.notes, "## 哪些没有验证")
        for phrase in ("Windows、macOS 上什么都没有跑过", "写这份说明时（2026-12-06）", "都没有在 CI 上跑过",
                       "发布工作流那时也还没有为 r5.65 派发过", "照文档写的，没有跑过", "只在 Linux 上看过",
                       "CI 装的库不钉版本", "是照 Linux 上的顶替推的", "是算出来的，不是读出来的",
                       "真实用户的记录没有试过", "这一版没有重跑"):
            self.assertIn(phrase, part)
        self.assertGreaterEqual(self.notes.count("未验证"), 15)
        self.assertRegex(self.notes, r"写这份说明时（2026-12-06）这一版的改动还没有在 CI 上跑过，Windows、macOS 两支都未验证")

    def test_the_changed_r564_cases_are_named(self):
        part = section(self.notes, "## r5.64 已经发布的测试用例改了哪些")
        self.assertIn("作者 2026-12-06 事先同意了", part)
        self.assertEqual(part.count("留给作者过目") + part.count("同样没有事先同意"), 2)
        readme = read(ROOT / "tests" / "README.md")
        for name in ("test_a_name_the_file_system_refuses_ends_in_plain_words",
                     "test_the_ci_commands_print_every_test_and_install_nothing", "test_the_ci_commands_print_every_test",
                     "test_readme_badge_and_downloads", "test_badge_svg", "test_showcase_page",
                     "test_applicable_version_lines", "test_versions_page", "test_the_package_readme",
                     "test_the_demo_page_says_it_was_not_rerun"):
            self.assertIn(name, readme)
        for name in ("test_a_name_the_file_system_refuses_ends_in_plain_words",
                     "test_the_ci_commands_print_every_test_and_install_nothing"):
            self.assertIn(name, part)
        self.assertIn("r5.64 已经发布的测试里改了下面这些", readme)
        self.assertEqual(readme.count("作者没有事先同意"), 2)
        # the cases the pages name are where the pages say they are
        self.assertIn("def test_a_name_the_file_system_refuses_ends_in_plain_words(",
                      read(ROOT / "tests" / "test_r564_archive_generations.py"))
        r564 = read(ROOT / "tests" / "test_r564_version.py")
        self.assertIn("def test_the_ci_commands_print_every_test(self)", r564)
        self.assertNotIn("\nclass VersionStrings", r564)


class WhatR564Published(unittest.TestCase):
    def test_the_published_r564_notes_keep_their_bytes(self):
        data = (ROOT / "docs" / "releases" / f"{PREVIOUS}.md").read_bytes()
        self.assertEqual(hashlib.sha256(data[:R564_NOTES_BYTES]).hexdigest(), R564_NOTES_SHA256,
                         "the text published with r5.64 was changed; what is learned later goes below it")
        added = data[R564_NOTES_BYTES:].decode("utf-8")
        self.assertTrue(added.startswith("\n## 2026-12-06 补：这一版发布了\n"))
        for phrase in ("2026-12-06（03:06 UTC）从提交 `b4a2009` 发布了 r5.64", "2,232,033 字节、388 个条目",
                       "1,394,442 字节", "409,041 字节", "106,367 字节", "照同一页上的 `SHA256SUMS.txt` 核对",
                       "都对得上", "`ubuntu-latest`、`windows-latest` 两支上（Python 3.12）跑完了，结果通过",
                       "跳过 83，查包 2293 项、跳过 77", "跳过 102，查包 2293 项、跳过 96", "原话留着",
                       "不会跟着这一段变", "macOS、Windows 真机照旧没有跑过，未验证", "[r5.65 的发布说明](r5.65.md)"):
            self.assertIn(phrase, added)
        self.assertNotIn("@@", added)
        self.assertEqual(added.count("\n## "), 1)  # one dated section, nothing else

    def test_the_r563_notes_and_the_addition_r564_made_keep_their_bytes(self):
        data = (ROOT / "docs" / "releases" / "r5.63.md").read_bytes()
        self.assertEqual(len(data), R563_NOTES_BYTES)
        self.assertEqual(hashlib.sha256(data).hexdigest(), R563_NOTES_SHA256)

    def test_pages_that_said_ci_had_not_run_carry_a_dated_line(self):
        # The r5.64 sentences stay as written; a line dated r5.65 after them says what happened since.
        for rel, kept, count in (
                ("docs/tools.md", "r5.64 的改动写这一句时还没有在 CI 上跑过，未验证。）", 2),
                ("docs/tools.md", "r5.64 的改动还没有在 CI 上跑过，Windows 一支未验证；Windows 真机、macOS 仍未验证。）", 1),
                ("docs/tools.md", "macOS 不在 CI 里，没有跑过；Windows 桌面真机（包括 Windows 11）没有跑过，未验证。", 1),
                ("docs/tools.md", "macOS 和不分大小写的文件系统也没有跑过（r5.56）。", 1),
                ("tests/README.md", "见“CI 上实际跳过的”。）", 1),
                ("tests/README.md", "其余全过。r5.64 的改动还没有在 CI 上跑过，未验证。\n", 1),
                ("tests/README.md", "CI 自己的日志要等带 `-v` 的命令在 GitHub 上跑过才有逐项的原因，现在未验证。", 1),
                ("tests/README.md", "r5.64 新加的测试在 Windows 上会不会另有跳过的（比如文件名长度那几项），没有跑过，未验证。", 1),
                ("tests/README.md", "工作流里没有装库的步骤（装了的话这一页“CI 上实际跳过的”要跟着改）。", 1)):
            with self.subTest(page=rel, sentence=kept):
                text = read(ROOT / rel)
                self.assertEqual(text.count(kept), count)
                start = 0
                for _ in range(count):
                    at = text.index(kept, start)
                    self.assertRegex(text[at:at + len(kept) + 60], r"r5\.65 补")
                    start = at + len(kept)
        # Until the CI has run r5.65, each page says that it has not.
        for rel in ("docs/tools.md", "tests/README.md", "docs/versions.md"):
            with self.subTest(page=rel):
                self.assertRegex(read(ROOT / rel), r"(r5\.65 |这一版)的改动[^。]*还没有在 CI 上跑过，Windows、macOS 两支都未验证")

    def test_the_sentence_on_the_versions_page_carries_a_dated_line(self):
        text = read(ROOT / "docs" / "versions.md")
        kept = "写明 CI 实际跳过多少项、哪几组在 CI 里没有跑过；CI 的两条测试命令加了 `-v`。"
        self.assertEqual(text.count(kept), 1)
        self.assertTrue(text[text.index(kept) + len(kept):].startswith("（r5.65 补，2026-12-06："))

    def test_the_tests_page_keeps_what_r564_wrote_about_the_ci(self):
        # The section r5.64 wrote stays (tests/test_r564_version.py reads it); what r5.65 changed is a section of
        # its own after it.
        text = read(ROOT / "tests" / "README.md")
        self.assertLess(text.index("\n## CI 上实际跳过的（r5.64 写）\n"), text.index("\n## CI 里装了什么、预期跳过多少（r5.65 写）\n"))
        self.assertLess(text.index("\n## CI 里装了什么、预期跳过多少（r5.65 写）\n"), text.index("\n## r5.62 新加的测试\n"))
        self.assertLess(text.index("\n## r5.64 新加的测试（归档、压缩、学成案例）\n"),
                        text.index("\n## r5.65 新加的测试（两份记录同时归档、长编号、CI）\n"))


class WhatTheCIIsExpectedToSkip(unittest.TestCase):
    ROWS = (r"\| 本机（Linux，Python 3\.13，装了 (?:Pillow、PyYAML|PyYAML、Pillow)） \| 跳过 (\d+) 项 \| 跳过 (\d+) 项 \|",
            r"\| CI `ubuntu-latest`（预期，未验证） \| 跳过 (\d+) 项 \| 跳过 (\d+) 项 \|",
            r"\| CI `windows-latest`（预期，未验证） \| 跳过 (\d+) 项 \| 跳过 (\d+) 项 \|",
            r"\| CI `macos-latest`（预期，未验证） \| 跳过 (\d+) 项 \| 跳过 (\d+) 项 \|",
            r"\| 发布工作流（Linux，预期，未验证） \| 跳过 (\d+) 项 \| 跳过 (\d+) 项 \|")

    def numbers(self, text):
        found = []
        for row in self.ROWS:
            matches = re.findall(row, text)
            self.assertEqual(len(matches), 1, row)
            found.append(tuple(int(number) for number in matches[0]))
        return found

    def test_the_expectation_is_written_down_and_called_one(self):
        both = []
        for rel, heading in ((f"docs/releases/{VERSION}.md", "### 预期 CI 跳过多少（写这份说明时未验证）"),
                             ("tests/README.md", "## CI 里装了什么、预期跳过多少（r5.65 写）")):
            with self.subTest(page=rel):
                text = read(ROOT / rel)
                part = section(text, heading)
                self.assertNotIn("@@", text)
                self.assertIn("不是从日志里读的", part)
                self.assertIn("以日志为准", part)
                both.append(self.numbers(part))
        self.assertEqual(both[0], both[1])  # the two pages give the same numbers

    def test_the_rows_follow_from_the_local_run_the_way_the_page_says(self):
        local, ubuntu, windows, macos, release = self.numbers(
            section(read(ROOT / "tests" / "README.md"), "## CI 里装了什么、预期跳过多少（r5.65 写）"))
        self.assertEqual(ubuntu, local)   # with the two libraries installed the Linux runner skips what this did
        self.assertEqual(release, local)
        self.assertEqual(windows, (local[0] - 1 + 18, local[1] - 1 + 18))  # one Windows-only test; 18 Linux-only
        # Seven need Linux's /proc. Review, round 1: the draft said six and left out the test that uses
        # /proc/self/mem; it also left out the 21 entries that skip where 127.0.0.2 cannot be bound, which is
        # what a default macOS loopback is expected to do (not run there). The row gives both totals.
        self.assertEqual(macos, (local[0] + 7, local[1] + 7))
        for rel in ("tests/README.md", f"docs/releases/{VERSION}.md"):
            with self.subTest(page=rel):
                text = read(ROOT / rel)
                self.assertIn("运行器绑不上 `127.0.0.2` 的话再多 21 项，是 %d 项、查包 %d 项 |"
                              % (macos[0] + 21, macos[1] + 21), text)
                self.assertIn("`/proc/self/mem`", text)
                self.assertIn("11 个测试方法", text)
        self.assertEqual(local[0] - local[1], 6)                            # six run only against a package

    def test_the_counts_the_arithmetic_rests_on(self):
        # One test runs only on Windows, seven need Linux's /proc, eleven test methods need 127.0.0.2, and the
        # files of the 46 installer tests exist.
        teacher = read(ROOT / "tests" / "test_r563_teacher_return_text.py")
        self.assertEqual(teacher.count('Path("/proc/self/mem")'), 1)
        self.assertEqual(sum(text.count("/proc/") for text in (read(path) for path in (ROOT / "tests").glob("test_*.py")
                                                             if path.name != Path(__file__).name)), 2)
        hygiene = read(ROOT / "tests" / "test_r559_collect_hygiene.py")
        self.assertEqual(hygiene.count('Server(routes, ip="127.0.0.2")'), 1)
        self.assertIn('self.skipTest("127.0.0.2 cannot be served here', hygiene)
        long_names = read(ROOT / "tests" / "test_r565_long_names.py")
        self.assertEqual(long_names.count('@unittest.skipUnless(os.name == "nt"'), 1)
        portability = read(ROOT / "tests" / "test_portability.py")
        self.assertEqual(portability.count('@unittest.skipUnless(sys.platform.startswith("linux")'), 1)
        start = portability.index("class WindowsLikeLock")
        end = portability.find("\nclass ", start + 1)
        self.assertEqual(len(re.findall(r"\n    def test_", portability[start:end if end > 0 else None])), 6)
        readme = section(read(ROOT / "tests" / "README.md"), "## CI 里装了什么、预期跳过多少（r5.65 写）")
        for name in ("test_public_repo_gate.py", "test_r556_author_records.py", "test_r562_style_packs.py",
                     "test_r58_review_repairs.py", "test_r565_ci_workflow.py", "WindowsLikeLock",
                     "ADeepFolderOnWindows"):
            self.assertIn(name, readme)
            if name.endswith(".py"):
                self.assertTrue((ROOT / "tests" / name).is_file(), name)
        self.assertIn("class ADeepFolderOnWindows", long_names)
        self.assertIn("留给作者过目", readme)

    def test_what_the_r564_ci_logs_gave_is_written_down(self):
        # Read from the logs of commit b4a2009 on 2026-12-06: the numbers, and the names behind the "18".
        for rel in ("docs/releases/r5.64.md", "tests/README.md"):
            with self.subTest(page=rel):
                text = read(ROOT / rel)
                self.assertIn("只在 Windows 一支跳过的是 19 项", text)
                self.assertIn("Linux 一支跳过的 83 项 Windows 一支也都跳过", text)


if __name__ == "__main__":
    unittest.main()
