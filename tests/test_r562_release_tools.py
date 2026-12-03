"""r5.62: the release workflow, the local build and nw_cli scan-chapter.

1. r5.61's release workflow had a "replace" input that rebuilt from whatever commit was dispatched and clobbered the
   assets of a published release without moving its tag. r5.62 drops it: a published version is never overwritten, a
   tag that points elsewhere stops the run, releases go out from main only, for a commit with a successful CI run, and
   the tests run before the build are the CI's (tests/run_tests.py). Only the workflow text is checked here; the
   workflow has not been dispatched on GitHub (unverified).
2. tools/build_release.py copied every file under skills/ and optional/, untracked ones included. It now copies the
   files git tracks, stops on a tracked file missing on disk, and outside a git work tree refuses unless told
   --allow-untracked.
3. nw_cli.py scan-chapter always reported dialogue_lines 0: it read "line_count"/"lines", which dialogue_lines.py never
   writes; the count is in "dialogue_lines". When the count cannot be read it is null, not 0.

These show that the tools do what the release notes say; they say nothing about the writing.
"""
import argparse
import importlib.util
import json
from pathlib import Path
import shutil
import subprocess
import sys
import tempfile
import unittest

sys.dont_write_bytecode = True

ROOT = Path(__file__).resolve().parents[1]
SKILL = ROOT / "skills" / "novel-workshop"
GIT = shutil.which("git")


def read(path):
    return Path(path).read_text(encoding="utf-8")


def load_build_release():
    spec = importlib.util.spec_from_file_location("nw_build_release_r562", ROOT / "tools" / "build_release.py")
    module = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(module)
    return module


def git(cwd, *args):
    return subprocess.run(
        [GIT, "-c", "user.name=test", "-c", "user.email=test@example.invalid", "-c", "commit.gpgsign=false",
         "-c", "init.defaultBranch=main", *args],
        cwd=str(cwd), capture_output=True, check=True,
    )


class ReleaseWorkflow(unittest.TestCase):
    def setUp(self):
        self.text = read(ROOT / ".github" / "workflows" / "release.yml")

    def test_a_published_version_is_never_replaced(self):
        self.assertNotIn("replace:", self.text)
        self.assertNotIn("REPLACE", self.text)
        self.assertNotIn("--clobber", self.text)
        self.assertNotIn("gh release upload", self.text)
        self.assertNotIn("gh release edit", self.text)
        self.assertIn("不覆盖", self.text)

    def test_a_tag_pointing_elsewhere_stops_the_run(self):
        self.assertIn('git rev-parse -q --verify "refs/tags/$TAG"', self.text)
        self.assertIn('test "$tagged" = "$GITHUB_SHA"', self.text)
        self.assertIn('--target "$GITHUB_SHA"', self.text)

    def test_main_only_and_ci_must_have_passed(self):
        self.assertIn("if: github.ref == 'refs/heads/main'", self.text)
        self.assertIn('test "$REF" = "refs/heads/main"', self.text)
        self.assertIn("actions/workflows/ci.yml/runs?head_sha=$GITHUB_SHA&status=success", self.text)
        self.assertIn("actions: read", self.text)
        # The CI check comes before anything is built or published.
        self.assertLess(self.text.index("ci.yml/runs"), self.text.index("build_release.py"))
        self.assertLess(self.text.index("ci.yml/runs"), self.text.index("gh release create"))

    def test_the_tests_before_the_build_are_the_ci_suite(self):
        self.assertIn("python -I -B tests/run_tests.py", self.text)
        self.assertIn("python -I -B tests/run_tests.py", read(ROOT / ".github" / "workflows" / "ci.yml"))
        self.assertNotIn("unittest discover", self.text)


    def test_the_package_about_to_be_published_is_tested(self):
        # r5.62 review: the checks that only run on an assembled package were always skipped before publishing.
        build = self.text.index('build_release.py --version "$TAG"')
        package_run = self.text.index('tests/run_tests.py --package-root "$RUNNER_TEMP/pkg"')
        self.assertLess(build, package_run)
        self.assertLess(package_run, self.text.index("gh release create"))
        self.assertIn("--require-private-terms", self.text)
        self.assertIn("NW_PRIVATE_TERMS_JSON: ${{ secrets.NW_PRIVATE_TERMS_SHA256 }}", self.text)

    def test_assets_from_another_commit_must_be_on_main_and_have_passed_ci(self):
        assets = self.text[self.text.index('if [ -f "docs/releases/$TAG.assets" ]'):self.text.index("else\n")]
        self.assertIn('git merge-base --is-ancestor "$sha" "$GITHUB_SHA"', assets)
        self.assertIn("ci.yml/runs?head_sha=$sha&status=success", assets)
        self.assertLess(assets.index("--is-ancestor"), assets.index('git show "$ref:$file"'))

    def test_release_page_links_are_absolute(self):
        self.assertIn('tools/release_notes.py "docs/releases/$TAG.md"', self.text)
        self.assertNotIn('tail -n +2 "docs/releases/$TAG.md"', self.text)
        spec = importlib.util.spec_from_file_location("nw_release_notes", ROOT / "tools" / "release_notes.py")
        notes = importlib.util.module_from_spec(spec)
        spec.loader.exec_module(notes)
        base = "https://github.com/o/r/blob/abc"
        out = notes.body("# t\n见[a](../versions.md#x)和[b](../../tests/README.md)、[c](https://e.x/y)、`[d](../e.md)`\n",
                         "docs/releases/rX.md", base)
        self.assertEqual(out, "见[a](%s/docs/versions.md#x)和[b](%s/tests/README.md)、[c](https://e.x/y)、`[d](../e.md)`\n"
                         % (base, base))
        rendered = notes.body(read(ROOT / "docs" / "releases" / "r5.62.md"), "docs/releases/r5.62.md", base)
        self.assertNotRegex(rendered, r"\]\((?!https?:|#)[^)]+\)")


class CIWorkflow(unittest.TestCase):
    def setUp(self):
        self.text = read(ROOT / ".github" / "workflows" / "ci.yml")

    def test_multi_line_steps_run_under_bash_with_errexit(self):
        # Under the default pwsh on Windows a multi-line step reports only the last command's exit code.
        steps = self.text.split("      - name: ")[1:]
        for step in steps:
            if "run: |" in step:
                with self.subTest(step=step.splitlines()[0]):
                    self.assertIn("shell: bash", step)
                    self.assertIn("set -euo pipefail", step)

    def test_ci_tests_the_built_package(self):
        self.assertIn('tests/run_tests.py --package-root "$RUNNER_TEMP/pkg"', self.text)
        self.assertLess(self.text.index("build_release.py --version ci-smoke"), self.text.index("--package-root"))


@unittest.skipIf(GIT is None, "git is not installed")
class BuildOnlyTrackedFiles(unittest.TestCase):
    def setUp(self):
        self.br = load_build_release()
        self.saved_root = self.br.ROOT
        self.tmp = tempfile.TemporaryDirectory()
        self.addCleanup(self.tmp.cleanup)
        self.addCleanup(setattr, self.br, "ROOT", self.saved_root)
        self.root = Path(self.tmp.name) / "repo"
        (self.root / "skills" / "demo").mkdir(parents=True)
        (self.root / "skills" / "demo" / "kept.md").write_bytes("跟踪的文件\n".encode("utf-8"))
        (self.root / "skills" / "demo" / "名字.md").write_bytes(b"tracked, non-ASCII name\n")
        git(self.root, "init", "-q")
        git(self.root, "add", "-A")
        git(self.root, "commit", "-q", "-m", "init")
        (self.root / "skills" / "demo" / "stray.md").write_bytes(b"untracked\n")
        (self.root / "skills" / "demo" / "new-dir").mkdir()
        (self.root / "skills" / "demo" / "new-dir" / "draft.md").write_bytes(b"untracked\n")
        self.br.ROOT = self.root

    def test_untracked_files_stay_out(self):
        tracked = self.br.tracked_files()
        self.assertEqual(tracked, sorted(["skills/demo/kept.md", "skills/demo/名字.md"]))
        dst = Path(self.tmp.name) / "stage"
        self.br._copy_clean_tree(self.root / "skills", dst, tracked)
        got = sorted(p.relative_to(dst).as_posix() for p in dst.rglob("*") if p.is_file())
        self.assertEqual(got, sorted(["demo/kept.md", "demo/名字.md"]))

    def test_uncommitted_edits_are_listed(self):
        self.assertEqual(self.br.uncommitted_changes(["skills"]), [])
        (self.root / "skills" / "demo" / "kept.md").write_bytes("改过没提交\n".encode("utf-8"))
        self.assertEqual(self.br.uncommitted_changes(["skills"]), ["skills/demo/kept.md"])

    def test_a_tracked_file_missing_on_disk_stops_the_copy(self):
        (self.root / "skills" / "demo" / "kept.md").unlink()
        with self.assertRaises(FileNotFoundError):
            self.br._copy_clean_tree(self.root / "skills", Path(self.tmp.name) / "stage", self.br.tracked_files())

    def test_outside_git_the_build_refuses_without_the_flag(self):
        plain = Path(self.tmp.name) / "plain"
        (plain / "skills").mkdir(parents=True)
        self.br.ROOT = plain
        self.assertIsNone(self.br.tracked_files())
        with self.assertRaises(RuntimeError):
            self.br.build_release("t", Path(self.tmp.name) / "out")
        self.assertFalse((Path(self.tmp.name) / "out").exists())

    def test_the_real_build_uses_git(self):
        source = read(ROOT / "tools" / "build_release.py")
        self.assertIn('"ls-files", "-z", "--cached"', source)
        self.assertIn("--allow-untracked", source)
        self.assertIn('_copy_clean_tree(ROOT / "skills", stage / "skills", tracked)', source)
        self.assertIn('_copy_clean_tree(ROOT / "optional", stage / "optional", tracked)', source)


class ScanChapterCountsDialogue(unittest.TestCase):
    def run_cli(self, *args):
        proc = subprocess.run(
            [sys.executable, "-I", "-B", str(SKILL / "scripts" / "nw_cli.py"), *map(str, args)],
            capture_output=True, text=True, encoding="utf-8",
        )
        self.assertIn(proc.returncode, (0, 1), proc.stderr)
        return json.loads(proc.stdout)

    def dialogue_lines_count(self, path):
        proc = subprocess.run(
            [sys.executable, "-I", "-B", str(SKILL / "scripts" / "dialogue_lines.py"), str(path), "--format", "json"],
            capture_output=True, text=True, encoding="utf-8",
        )
        self.assertEqual(proc.returncode, 0, proc.stderr)
        return json.loads(proc.stdout)["dialogue_lines"]

    def test_the_summary_counts_the_lines(self):
        with tempfile.TemporaryDirectory() as tmp:
            ms = Path(tmp) / "chapter.md"
            ms.write_bytes("“你去哪？”周明问。\n\n“回家。”林舟说。\n\n他沉默了很久。\n\n“明天见。”\n".encode("utf-8"))
            report = self.run_cli("scan-chapter", ms)
            self.assertEqual(report["summary"]["dialogue_lines"], 3)
            self.assertEqual(report["summary"]["dialogue_lines"], self.dialogue_lines_count(ms))

    def test_no_dialogue_is_zero(self):
        with tempfile.TemporaryDirectory() as tmp:
            ms = Path(tmp) / "chapter.md"
            ms.write_bytes("他推开木门，屋里没有人。\n\n灯还亮着。\n".encode("utf-8"))
            report = self.run_cli("scan-chapter", ms)
            self.assertEqual(report["summary"]["dialogue_lines"], 0)

    def test_an_unreadable_count_is_null_not_zero(self):
        spec = importlib.util.spec_from_file_location("nw_cli_r562", SKILL / "scripts" / "nw_cli.py")
        cli = importlib.util.module_from_spec(spec)
        spec.loader.exec_module(cli)
        with tempfile.TemporaryDirectory() as tmp:
            ms = Path(tmp) / "chapter.md"
            ms.write_bytes("“走吧。”\n".encode("utf-8"))
            real = cli._run_tool

            def fake(script, args):
                entry = real(script, args)
                if script == "dialogue_lines.py":
                    entry["output"] = "not json"
                return entry

            cli._run_tool = fake
            args = argparse.Namespace(
                manuscript=ms, hint=[], deai=False, paragraph_mode="blank", prose_rules=None, punct_rules=None,
                original=None, dialogue_soft_wrap=False, names=None, voices=None, keep=None, fact_ledger=None,
                fact_claims=None, chapters_dir=None, handoff=False,
            )
            report, _ = cli.cmd_scan_chapter(args)
            self.assertIsNone(report["summary"]["dialogue_lines"])


class DocsSayWhatCIRuns(unittest.TestCase):
    def test_no_page_claims_204_style_packs(self):
        for path in [ROOT / "README.md", ROOT / "QUICKSTART.md", ROOT / "docs" / "usage.md", ROOT / "docs" / "tools.md",
                     ROOT / "docs" / "index.html", ROOT / "tools" / "package" / "README.md"]:
            self.assertNotIn("204 个可选题材风格包", read(path), path)
            self.assertNotIn("204 个风格包", read(path), path)

    def test_platform_claims_follow_ci(self):
        index = read(ROOT / "docs" / "index.html")
        self.assertNotIn("Windows / macOS / Linux 原生运行", index)
        self.assertIn("macOS 未验证", index)
        tools = read(ROOT / "docs" / "tools.md")
        self.assertIn("`ubuntu-latest` 和 `windows-latest`", tools)
        self.assertIn("macOS 不在 CI 里", tools)
        self.assertNotIn("`project_state.py` 使用 POSIX 文件锁，只支持 Linux、macOS 等系统", tools)
        usage = read(ROOT / "docs" / "usage.md")
        self.assertNotIn("全部核心脚本（含", usage)
        self.assertIn("macOS、Windows 桌面真机未验证", usage)
        refs = sorted((SKILL / "references").glob("*.md"))
        self.assertIn(f"`references/` 下的 {len(refs)} 篇方法参考", usage)

    def test_r561_notes_are_corrected_in_r562_not_rewritten(self):
        r561 = read(ROOT / "docs" / "releases" / "r5.61.md")
        self.assertIn("204 个可选题材风格包", r561)  # the published text stays as it was
        r562 = read(ROOT / "docs" / "releases" / "r5.62.md")
        self.assertIn("## 更正 r5.61 的发布说明", r562)
        self.assertIn("**2 个风格包（共 204 个文件）**", r562)
        packs = sorted(p.name for p in (ROOT / "optional" / "style-packs").iterdir() if p.is_dir())
        self.assertEqual(len(packs), 2)
        files = [p for p in (ROOT / "optional" / "style-packs").rglob("*") if p.is_file()]
        self.assertEqual(len(files), 204)


if __name__ == "__main__":
    unittest.main()
