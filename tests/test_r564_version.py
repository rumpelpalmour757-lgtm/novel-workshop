"""r5.64: the version strings agree, and the pages say what was and was not run.

The places r5.63 changed for its version (README badge and links, the showcase page docs/index.html and docs/app.js,
the version badge, the "适用版本" line of docs/tools.md and docs/usage.md, docs/versions.md, the package README) now
say r5.64; the checks of those places moved here from tests/test_r563_version.py. The r5.64 notes the release workflow
publishes exist, are not a draft, carry no unfilled number, and say what the version did not fix, did not do and did
not verify, and what happens when r5.63 scripts are run on r5.64 records. The published r5.63 notes keep every byte
they were published with; what was learned afterwards is in a dated addition below them. The r5.62 notes, with the
addition r5.63 made to them, are unchanged too. The pages that said "CI has not run this yet" for r5.63 keep those
sentences and carry a dated r5.64 line. The number of tests CI skips is written down, and the two test commands of
the CI workflow print every test (-v). These say nothing about the writing.
"""
import hashlib
from pathlib import Path
import re
import sys
import unittest

sys.dont_write_bytecode = True

ROOT = Path(__file__).resolve().parents[1]
VERSION = "r5.64"
VERSION_ID = "2026-12-05-r5.64"
PREVIOUS = "r5.63"

# docs/releases/r5.63.md as published with r5.63 (commit 64011f7): its length in bytes and their sha256.
R563_NOTES_BYTES = 39891
R563_NOTES_SHA256 = "402909b82be3f8f35add301a487b2a1777ed76b0a369c23e24350c7733bb5ff7"
# docs/releases/r5.62.md as it stood when r5.63 was published: the r5.62 text and the addition r5.63 made, whole.
R562_NOTES_BYTES = 24530
R562_NOTES_SHA256 = "7f8a911087b3c2fb5100028ce86e775d3dedced4b46d6273db0d1e364bdbd228"
# What the release workflow published for r5.63 on 2026-12-05 (read from the release page that day).
R563_ROW = ("| **r5.63** | ZIP，2,227,889 字节，388 个条目；聊天核心版单文件 409,041 字节，完整版单文件 1,393,852 字节"
            "（2026-12-05 由发布工作流发布） |")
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
        self.assertNotRegex(app, r"novel-workshop-commercial-r5\.6[0123]\.zip")
        self.assertIn(f"<title>小说写作工坊 {VERSION}", html)
        self.assertIn(f"releases/download/{VERSION}/portable-novel-workshop-full.md", html)
        self.assertNotIn(f"releases/download/{PREVIOUS}/", html)
        self.assertNotIn(f"releases/tag/{PREVIOUS}", html)
        self.assertIn(f'<div class="stat-val">{VERSION}</div>', html)
        # the date beside the version in the first stat box is the one in the version id
        self.assertEqual(re.findall(r"当前公开版（([0-9-]+)）", html), [VERSION_ID[:10]])

    def test_applicable_version_lines(self):
        for rel in ("docs/tools.md", "docs/usage.md"):
            with self.subTest(page=rel):
                self.assertIn(f"适用版本 `{VERSION_ID}`", read(ROOT / rel))

    def test_versions_page(self):
        text = read(ROOT / "docs" / "versions.md")
        self.assertIn(f"版本号：`{VERSION_ID}`", text)
        self.assertIn(f"| **{VERSION}**（当前版） |", text)
        self.assertEqual(text.count("（当前版）"), 1)
        # r5.63 moved down to a history row and has the figures of what was published
        self.assertIn(R563_ROW, text)
        self.assertIn("| **r5.62** | ZIP，2,223,888 字节", text)
        self.assertIn("| **r5.61** | ZIP，2,168,413 字节", text)
        self.assertLess(text.index(f"| **{VERSION}**（当前版） |"), text.index(R563_ROW))
        self.assertIn("### r5.64 改了什么", text)
        self.assertLess(text.index("### r5.64 改了什么"), text.index("### r5.63 改了什么"))
        changed = text[text.index("### r5.64 改了什么"):text.index("### r5.63 改了什么")]
        self.assertIn("上锁的文件一个没有改", changed)
        self.assertIn(CHAPTER_GATE_SHA256, changed)
        self.assertIn("tests/test_r564_locks.py", changed)

    def test_the_package_readme(self):
        text = read(ROOT / "tools" / "package" / "README.md")
        self.assertIn(f"`{VERSION}`", text)
        self.assertIn(f"`{VERSION_ID}`", text)

    def test_the_demo_page_says_it_was_not_rerun(self):
        text = read(ROOT / "demo" / "README.md")
        self.assertIn("r5.61、r5.62、r5.63、r5.64 没有拿新版重跑这些演示", text)
        self.assertIn("在 r5.64 下是否照样成立未验证", text)


class ReleaseNotes(unittest.TestCase):
    def setUp(self):
        self.notes = read(ROOT / "docs" / "releases" / f"{VERSION}.md")

    def test_the_notes_the_workflow_publishes(self):
        self.assertEqual(self.notes.splitlines()[0], f"# 小说写作工坊 {VERSION}")
        self.assertIn(f"版本号 `{VERSION_ID}`", self.notes)
        self.assertNotRegex(self.notes, r"整理中|发布说明草稿")
        self.assertNotIn("@@", self.notes, "a number in the notes was left unfilled")
        for heading in ("## 这一版做了什么", "## 交付物", "## 上锁的文件没有改", "## 新旧脚本混用", "## 这一版没有修的",
                        "## 方案里列了、这一版没有做的", "## 哪些没有验证", "## 没有做的对照", "## 这一版的测试说明"):
            self.assertIn("\n" + heading + "\n", self.notes)
        self.assertIn("没有做 A/B 盲评", self.notes)
        self.assertIn("测试通过不说明工坊写得更好", self.notes)
        self.assertIn("不是独立评审", self.notes)

    def test_each_change_has_its_section(self):
        for heading in ("## 同一章再归档，不再换掉旧的归档文件", "## 压缩只搬四种正文字段", "## 压缩以后照样能学成案例",
                        "## 已定稿却没归档的章，输出里写明缘故", "## 较早的存根找不到事件时说一声",
                        "## r5.63 已经发布的 7 个测试用例改了", "## 文档补记和 CI", "### CI 上实际跳过多少"):
            self.assertIn("\n" + heading + "\n", self.notes)
        for word in ("`skipped_chapters`", "`earlier_events_not_found`", "`content`", "`returned_text`", "`text`",
                     "`input_text`", "`missing_blob`", "`compact --include-demos`", "`--keep-recent`"):
            self.assertIn(word, self.notes)

    def test_no_locked_file_was_edited_and_the_notes_say_so(self):
        part = section(self.notes, "## 上锁的文件没有改")
        self.assertIn("作者 2026-12-05 定了这一版不改 `chapter_gate.py`", part)
        self.assertIn(CHAPTER_GATE_SHA256, part)
        self.assertIn("tests/test_r564_locks.py", part)
        self.assertEqual(hashlib.sha256((ROOT / "skills" / "novel-workshop" / "scripts" / "chapter_gate.py")
                                        .read_bytes()).hexdigest(), CHAPTER_GATE_SHA256)

    def test_running_old_scripts_on_new_records_is_warned_about(self):
        part = section(self.notes, "## 新旧脚本混用")
        for phrase in ("r5.64 的记录不要再拿 r5.63 或更早的脚本去写", "它又把 `ch01.json` 原地换掉了",
                       "这一章读成无效记录", "r5.62 自己的脚本在 r5.64 写的记录上，写的这一轮没有跑"):
            self.assertIn(phrase, part)
        for rel in ("docs/versions.md", "docs/tools.md"):
            with self.subTest(page=rel):
                self.assertIn("releases/r5.64.md#新旧脚本混用", read(ROOT / rel))

    def test_what_is_not_fixed_is_said(self):
        part = section(self.notes, "## 这一版没有修的")
        for phrase in ("已经丢掉的归档找不回来", "已经被旧版 `compact` 弄坏的记录不修", "报的是哈希对不上",
                       "拷之前先把原来的那份文件另存一份", "第一份草稿交不进去", "不再用的文件工具不删",
                       "`--keep-recent` 按编号顺序留章"):
            self.assertIn(phrase, part)
        # The "confirmation without who confirmed" note keeps a finished chapter out of the archive, as before.
        self.assertIn("“确认里没写是谁确认的”那条提示照旧挡住归档，这一版没有改", self.notes)

    def test_what_was_decided_against_is_listed(self):
        part = section(self.notes, "## 方案里列了、这一版没有做的")
        for phrase in ("放回去的命令", "要改上锁的 `chapter_gate.py` 一处，没有做", "要改上锁的 `chapter_gate.py` 三处，没有做",
                       "tests/test_r564_unreadable_hint.py", "把章节门的错误码原样带出来", "CI 里装 Pillow 和 PyYAML"):
            self.assertIn(phrase, part)

    def test_what_was_not_run_is_called_unverified(self):
        part = section(self.notes, "## 哪些没有验证")
        for phrase in ("Windows、macOS 真机都没有跑过", "CI 还没有跑过这一版", "真实用户的记录没有试过",
                       "从外面真的杀进程", "修的这一轮没有重跑", "发布工作流那时也还没有为 r5.64 派发过",
                       "写这份说明时（2026-12-05）"):
            self.assertIn(phrase, part)
        self.assertGreaterEqual(self.notes.count("未验证"), 10)

    def test_the_changed_r563_cases_are_named(self):
        part = section(self.notes, "## r5.63 已经发布的 7 个测试用例改了")
        self.assertIn("作者 2026-12-05 同意改这 7 个", part)
        readme = read(ROOT / "tests" / "README.md")
        for name in ("test_the_chapters_own_file_left_by_an_interrupted_run_is_used_again",
                     "test_the_chapters_own_file_with_other_bytes_is_kept_and_not_replaced",
                     "test_an_older_file_of_the_same_name_in_learning_history_must_be_replaced",
                     "test_the_author_can_reopen_such_a_chapter_and_it_is_archived_again_in_the_default_folder"):
            self.assertIn(name, readme)
        self.assertIn("r5.63 已经发布的测试里有 7 个用例在 r5.64 改了，作者 2026-12-05 同意的", readme)


class WhatR563Published(unittest.TestCase):
    def test_the_published_r563_notes_keep_their_bytes(self):
        data = (ROOT / "docs" / "releases" / f"{PREVIOUS}.md").read_bytes()
        self.assertEqual(hashlib.sha256(data[:R563_NOTES_BYTES]).hexdigest(), R563_NOTES_SHA256,
                         "the text published with r5.63 was changed; what is learned later goes below it")
        added = data[R563_NOTES_BYTES:].decode("utf-8")
        self.assertTrue(added.startswith("\n## 补记（2026-12-05，r5.64 整理时加）\n"))
        for phrase in ("发布工作流跑过了", "ZIP 2,227,889 字节，388 个条目", "409,041 字节", "1,393,852 字节",
                       "`64011f7`", "跳过 83 项", "跳过 101 项", "拷之前先把原来的那份文件另存一份", "推断",
                       "不会跟着这一段补记变"):
            self.assertIn(phrase, added)
        self.assertNotIn("@@", added)

    def test_the_r562_notes_and_the_addition_r563_made_keep_their_bytes(self):
        data = (ROOT / "docs" / "releases" / "r5.62.md").read_bytes()
        self.assertEqual(len(data), R562_NOTES_BYTES)
        self.assertEqual(hashlib.sha256(data).hexdigest(), R562_NOTES_SHA256)

    def test_pages_that_said_ci_had_not_run_carry_a_dated_line(self):
        # The r5.63 sentences stay as written; a line dated r5.64 after them says what happened since.
        for rel, kept in (("docs/tools.md", "这以后做的一处改动还没有在 CI 上跑过，未验证。"),
                          ("docs/tools.md", "还没有在 CI 上跑，Windows 一支未验证。"),
                          ("docs/tools.md", "这以后改的一处还没有在 CI 上跑过，Windows 一支未验证"),
                          ("tests/README.md", "r5.63 作者定了以后做的那一处改动还没有在 CI 上跑过，未验证。）"),
                          ("tests/README.md", "r5.63 作者定了以后做的这一处改动还没有在 CI 上跑过，Windows 一支未验证。")):
            with self.subTest(page=rel, sentence=kept):
                text = read(ROOT / rel)
                self.assertEqual(text.count(kept), 1)
                after = text[text.index(kept):]
                self.assertIn("r5.64 补", after[:1200])
        # Until CI has run r5.64, each page says that it has not.
        for rel in ("docs/tools.md", "tests/README.md", f"docs/releases/{VERSION}.md"):
            with self.subTest(page=rel):
                self.assertRegex(read(ROOT / rel), r"r5\.64 的改动[^。]*还没有在 CI 上跑过，未验证")

    def test_the_two_r563_sentences_on_the_versions_page_carry_a_dated_line(self):
        text = read(ROOT / "docs" / "versions.md")
        for kept in ("带着这个问题的已定稿章不归档。", "r5.61、r5.62 归档过的记录照常读（上一条说的那种例外除外）。"):
            with self.subTest(sentence=kept):
                self.assertEqual(text.count(kept), 1)
                self.assertTrue(text[text.index(kept) + len(kept):].startswith("（r5.64 补，2026-12-05："))


class WhatCISkips(unittest.TestCase):
    def test_the_numbers_read_from_the_ci_logs_are_written_down(self):
        for rel in (f"docs/releases/{VERSION}.md", "tests/README.md"):
            with self.subTest(page=rel):
                text = read(ROOT / rel)
                for row in ("| CI `ubuntu-latest`（Python 3.12） | 跳过 83 项 | 跳过 77 项 |",
                            "| CI `windows-latest`（Python 3.12） | 跳过 101 项 | 跳过 95 项 |",
                            "| 发布工作流（Linux） | 跳过 83 项 | 跳过 77 项 |"):
                    self.assertIn(row, text)
                self.assertIn("推断", text)  # what was worked out, not read, is called so
                self.assertNotIn("@@", text)

    def test_the_tests_that_run_nowhere_are_named(self):
        text = section(read(ROOT / "tests" / "README.md"), "## CI 上实际跳过的（r5.64 写）")
        for name in ("Constitution.test_the_approval_is_recorded_in_the_personal_build",
                     "CON012.test_the_approval_is_recorded", "Starter.test_the_demo_is_labelled",
                     "RelocatedEvaluation.test_the_packaged_r5_evaluation_replays_from_its_snapshots",
                     "Starter.test_the_examples", "Licence.test_the_pages_state_the_current_terms",
                     "ThePointEditIsDefinedOnce.test_the_other_pages_only_point_there",
                     "Repair42.test_refuses_cleanly_where_project_state_is_unsupported",
                     "test_visual_materials_pipeline.py", "Data.test_library_json_is_the_yaml",
                     "Data.test_r546_repairs_are_still_there", "WindowsLikeLock"):
            self.assertIn(name, text)
        self.assertIn("在 Windows 上一次没有跑过，未验证", text)

    def test_the_named_tests_exist(self):
        # A name on the page that no test file has any more would be a stale page.
        for rel, names in (("test_r534_review_followups.py", ("test_the_approval_is_recorded_in_the_personal_build",)),
                           ("test_r535_con012.py", ("test_the_approval_is_recorded",)),
                           ("test_r535_starter.py", ("test_the_demo_is_labelled", "test_the_examples")),
                           ("test_r51_review_repairs.py",
                            ("test_the_packaged_r5_evaluation_replays_from_its_snapshots",)),
                           ("test_r555_package.py", ("test_the_pages_state_the_current_terms",)),
                           ("test_r558_point_edit.py", ("test_the_other_pages_only_point_there",)),
                           ("test_r42.py", ("test_refuses_cleanly_where_project_state_is_unsupported",)),
                           ("test_r547_style_packs.py", ("test_library_json_is_the_yaml",
                                                          "test_r546_repairs_are_still_there")),
                           ("test_portability.py", ("class WindowsLikeLock",)),
                           ("test_r563_store_folders.py", ("class AStoreR562LeftInAFolderWhoseNameTheRuleRefuses",))):
            text = read(ROOT / "tests" / rel)
            for name in names:
                with self.subTest(file=rel, name=name):
                    self.assertIn(name if name.startswith("class ") else "def " + name + "(", text)

    def test_the_ci_commands_print_every_test_and_install_nothing(self):
        text = read(ROOT / ".github" / "workflows" / "ci.yml")
        commands = [line.strip() for line in text.splitlines() if line.strip().startswith("python -I -B tests/")]
        self.assertEqual(commands, ["python -I -B tests/run_tests.py -v",
                                    'python -I -B tests/run_tests.py --package-root "$RUNNER_TEMP/pkg" -v'])
        # The pages say CI has neither PyYAML nor Pillow. A step that installs them makes those sentences untrue:
        # change tests/README.md ("CI 上实际跳过的") and the notes of that version together with the workflow.
        for rel in (".github/workflows/ci.yml", ".github/workflows/release.yml"):
            with self.subTest(workflow=rel):
                self.assertNotRegex(read(ROOT / rel), r"pip3? install|requirements")


if __name__ == "__main__":
    unittest.main()
