"""r5.67: the version strings agree, and the novel auto loop is gone.

The checks of the places that name the current version moved here from tests/test_r566_version.py. The published r5.66
notes keep their bytes. These say nothing about the writing.
"""
import hashlib
from pathlib import Path
import re
import sys
import unittest

sys.dont_write_bytecode = True

ROOT = Path(__file__).resolve().parents[1]
VERSION = "r5.67"
VERSION_ID = "2027-01-01-r5.67"
PREVIOUS = "r5.66"
RELEASES = "https://github.com/rumpelpalmour757-lgtm/novel-workshop/releases"
# Files the last release (r5.66) has under a name without a version, read from its page on 2026-12-23. A file that only
# the next release will have is a 404 behind a button until then, so its name is added here after that release.
IN_THE_LAST_RELEASE = {"portable-novel-workshop.md", "portable-novel-workshop-full.md",
                       "portable-style-cards-directions.md"}
CHAPTER_GATE_SHA256 = "f4f0cf51d2d48af3f2ca704f7d0f9d3565f24c5d7953c40dca246c753949b0dd"
# docs/releases/r5.66.md as published with r5.66 (commit db5fea9): its length in bytes and their sha256.
R566_NOTES_BYTES = 19425
R566_NOTES_SHA256 = "472c94ec4121ba101d8034cb6f0d9b278368a3b8874003d2ac5d1decf34266cc"
# What the release workflow published for r5.66, r5.65 and r5.64 (read from the release pages).
R566_ROW = ("| **r5.66** | ZIP，2,268,683 字节，391 个条目；聊天核心版单文件 409,591 字节，完整版单文件 1,410,886 字节"
            "（2026-12-23 由发布工作流发布） |")
R565_ROW = ("| **r5.65** | ZIP，2,234,827 字节，388 个条目；聊天核心版单文件 409,041 字节，完整版单文件 1,394,442 字节"
            "（2026-12-06 由发布工作流发布） |")
R564_ROW = ("| **r5.64** | ZIP，2,232,033 字节，388 个条目；聊天核心版单文件 409,041 字节，完整版单文件 1,394,442 字节"
            "（2026-12-06 由发布工作流发布） |")


def read(path):
    return path.read_bytes().decode("utf-8")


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
        self.assertNotRegex(app, r"novel-workshop-commercial-r5\.6[0-6]\.zip")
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
        self.assertIn("| **r5.67**（当前版） |", text)
        self.assertIn(R566_ROW, text)
        self.assertEqual(text.count("（当前版）"), 1)
        self.assertIn(f"新来的直接用 {VERSION}，想用 r5.66 或更早的", text)
        self.assertLess(text.index("| **r5.67**（当前版） |"), text.index(R566_ROW))
        self.assertLess(text.index("### r5.67 改了什么"), text.index("### r5.66 改了什么"))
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
        self.assertIn("r5.61、r5.62、r5.63、r5.64、r5.65、r5.66、r5.67 没有拿新版重跑这些演示", text)
        self.assertIn("在 r5.67 下是否照样成立未验证", text)
        self.assertIn("r5.66 改了第 1 节用的 `dialogue_lines.py` 和第 6 节用的 `style_cards.py`", text)


class TheNotes(unittest.TestCase):
    def test_the_notes_the_workflow_publishes(self):
        notes = read(ROOT / "docs" / "releases" / f"{VERSION}.md")
        self.assertEqual(notes.splitlines()[0], f"# 小说写作工坊 {VERSION}")
        for phrase in (f"版本号 `{VERSION_ID}`", "没有随任何一版发布过", "上锁的文件一个没有改", "没有做 A/B 盲评", "未验证"):
            self.assertIn(phrase, notes)

    def test_the_published_r566_notes_keep_their_bytes(self):
        data = (ROOT / "docs" / "releases" / f"{PREVIOUS}.md").read_bytes()[:R566_NOTES_BYTES]
        self.assertEqual(hashlib.sha256(data).hexdigest(), R566_NOTES_SHA256)


class TheAutoLoopIsGone(unittest.TestCase):
    def test_no_file_and_no_link_is_left(self):
        for rel in ("optional/novel-auto-loop", "docs/auto-loop.md", "tools/build_auto_loop.py"):
            self.assertFalse((ROOT / rel).exists(), rel)
        for rel in ("README.md", "docs/usage.md", "docs/longform-team-workflow.md", "optional/README.md"):
            self.assertNotIn("auto-loop", read(ROOT / rel), rel)


if __name__ == "__main__":
    unittest.main()
