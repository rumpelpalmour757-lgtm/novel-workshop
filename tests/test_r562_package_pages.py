"""r5.62: the pages a package points to are there, and the single file says what it carries.

1. r5.61 removed QUICKSTART.md, USAGE.md, EXAMPLES.md and CHANGELOG.md from the package root, while pages in the skill
   still sent the reader to QUICKSTART.md for upgrade, rollback and backups. r5.62 puts back a slim QUICKSTART.md (the
   same file at the repository root and in the package) and points the rest elsewhere.
2. The package's README.md was the repository front page, whose relative links go to docs/ and demo/, which the package
   does not carry. r5.62 packs tools/package/README.md instead.
3. The chat-core single file opened with "the core writing, revision, punctuation and delivery rules are expanded; no
   need to read anything else", though it leaves out chinese-punctuation.md and some fifty other pages. Its opening now
   lists what is embedded and what is not, and links to a page left out say so. The full single file is a release
   asset of its own.

These check that the pages are there and say what they say; they do not show the pages are clearer or better.
"""
import importlib.util
from pathlib import Path
import re
import sys
import tempfile
import unittest
import zipfile

sys.dont_write_bytecode = True

ROOT = Path(__file__).resolve().parents[1]
SKILL = ROOT / "skills" / "novel-workshop"
LINK = re.compile(r"\]\(([^)\s]+)\)")


def read(path):
    return Path(path).read_text(encoding="utf-8")


def relative_links(text):
    return [t.split("#", 1)[0] for t in LINK.findall(text) if not re.match(r"[a-z]+:", t) and not t.startswith("#")]


def load(path, name):
    spec = importlib.util.spec_from_file_location(name, path)
    module = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(module)
    return module


class QuickStart(unittest.TestCase):
    def test_the_page_is_back_with_the_section_the_skill_points_to(self):
        text = read(ROOT / "QUICKSTART.md")
        self.assertIn("## 可选：使用本地安装脚本", text)
        for phrase in ("**你的记录跟着升级。**", "**风格包（r5.62）。**", "**交付记录。**", "**退回时你的记录在哪。**",
                       "`style_packs_carried`", "`retract`", "BUDGET_EXHAUSTED"):
            self.assertIn(phrase, text)
        pointer = "写在包根目录的 `QUICKSTART.md`“可选：使用本地安装脚本”"
        self.assertIn(pointer, read(SKILL / "references" / "author-preferences.md"))
        self.assertIn("QUICKSTART.md", read(ROOT / "skills" / "darwin-novel-workshop" / "SKILL.md"))

    def test_its_links_open_in_the_repository_and_in_the_package(self):
        for target in relative_links(read(ROOT / "QUICKSTART.md")):
            with self.subTest(target=target):
                self.assertTrue((ROOT / target).exists())
                self.assertFalse(target.startswith(("docs/", "demo/", "tests/")))

    def test_no_live_link_to_a_removed_root_page(self):
        removed = ("USAGE.md", "EXAMPLES.md", "CHANGELOG.md", "VERIFICATION.md", "LICENSE-NOTICES.md")
        pages = [ROOT / "QUICKSTART.md", ROOT / "README.md", ROOT / "tools" / "package" / "README.md",
                 *SKILL.rglob("*.md"), *(ROOT / "skills" / "darwin-novel-workshop").rglob("*.md")]
        for page in pages:
            if "style-packs" in page.parts:
                continue
            for target in relative_links(read(page)):
                with self.subTest(page=page.relative_to(ROOT).as_posix(), target=target):
                    self.assertNotIn(Path(target).name, removed)


class PackageReadme(unittest.TestCase):
    def test_the_package_readme_links_only_to_what_the_package_carries(self):
        text = read(ROOT / "tools" / "package" / "README.md")
        for target in relative_links(text):
            with self.subTest(target=target):
                self.assertFalse(target.startswith(("docs/", "demo/", "tests/", "tools/")))
                if target != "PACKAGE-MANIFEST.json":  # written by the build
                    self.assertTrue((ROOT / target).exists())
        self.assertIn("QUICKSTART.md", text)
        self.assertIn("portable-novel-workshop-full.md", text)

    def test_the_build_packs_it_and_the_quick_start(self):
        source = read(ROOT / "tools" / "build_release.py")
        self.assertIn('PACKAGE_README = ROOT / "tools" / "package" / "README.md"', source)
        self.assertIn('"QUICKSTART.md"', source)
        self.assertIn('FULL_PORTABLE = "portable-novel-workshop-full.md"', source)
        release = read(ROOT / ".github" / "workflows" / "release.yml")
        self.assertIn("portable-novel-workshop-full.md", release)


class SingleFile(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.exporter = load(SKILL / "scripts" / "export_portable.py", "nw_export_r562_pages")
        cls.files = {}
        with tempfile.TemporaryDirectory() as tmp:
            for profile in ("chat-core", "full"):
                target = Path(tmp) / (profile + ".zip")
                cls.exporter.export(SKILL, target, mode="sale", portable_profile=profile)
                with zipfile.ZipFile(target) as archive:
                    cls.files[profile] = archive.read("portable-novel-workshop.md").decode("utf-8")

    def opening(self, profile):
        return self.files[profile].split("\n-----\n", 1)[0]

    def embedded(self, profile):
        return re.findall(r"^# 内嵌内容：(\S+)$", self.files[profile], re.MULTILINE)

    def test_the_repository_copy_is_the_chat_core_export(self):
        self.assertEqual(read(ROOT / "portable-novel-workshop.md"), self.files["chat-core"])

    def test_the_chat_core_opening_lists_what_is_in_and_what_is_not(self):
        opening = self.opening("chat-core")
        self.assertNotIn("已展开核心写作、改稿、标点与交付规则", opening)
        listed_in = opening.split("内嵌的：", 1)[1].split("。", 1)[0].split("、")
        listed_out = opening.split("没有内嵌的说明页和模板有", 1)[1].split("：", 1)[1].split("。", 1)[0].split("、")
        self.assertEqual(listed_in, self.embedded("chat-core"))
        self.assertEqual(set(listed_in) & set(listed_out), set())
        self.assertIn("references/chinese-punctuation.md", listed_out)
        self.assertIn("portable-novel-workshop-full.md", opening)
        for sentence in ("纯聊天模式不执行脚本，不冒称程序检查或自动存档。", "风格包和任何一本书的项目包都不展开在本文件里。"):
            self.assertIn(sentence, opening)

    def test_links_to_pages_left_out_say_so(self):
        text = self.files["chat-core"]
        self.assertIn("中文标点（chinese-punctuation.md，本文件未内嵌）", text)
        self.assertNotIn("中文标点（chinese-punctuation.md）", text)
        # A page that is embedded is not marked.
        self.assertIn("编辑（editing.md）", text)
        self.assertNotIn("editing.md，本文件未内嵌", text)

    def test_the_full_file_embeds_every_page_and_marks_none(self):
        text = self.files["full"]
        self.assertTrue(self.opening("full").startswith("# 小说写作工坊：便携单文件版\n\n本文件是完整版单文件"))
        self.assertNotIn("本文件未内嵌", text)
        embedded = set(self.embedded("full"))
        for page in (SKILL / "references").glob("*.md"):
            self.assertIn("references/" + page.name, embedded)
        self.assertGreater(len(text), 2 * len(self.files["chat-core"]))


if __name__ == "__main__":
    unittest.main()
