"""r5.62: install.py no longer drops the optional style packs.

r5.61 moved the two style packs out of the skill folder into optional/style-packs/ and added --include-style-packs,
which copies them into the installed novel-workshop/assets/style-packs/. Two things went wrong:

1. After an install with --include-style-packs, running install.py again for the same version stopped with
   "Existing skill differs": the style-pack files counted as program files. Following the message (--upgrade) moved
   the packs into the backup folder, and the new version had none.
2. Someone on r5.60 (packs shipped inside the skill, at the same path) who ran --upgrade without
   --include-style-packs lost them without a word, and --dry-run did not say so either.

From r5.62 the files under assets/style-packs/ are not compared when deciding whether the installed version is this
one, an --upgrade without --include-style-packs carries them into the new version (each file checked by its SHA-256)
and says so on stderr, --dry-run too, and --include-style-packs moves differing installed packs into the backup folder
instead of deleting them.

The "older version" here is the current skill folder with one changed line in SKILL.md and the packs under
assets/style-packs/, the way r5.60 laid them out; the real r5.60 package is not in the repository. Run only on this
machine's platform: Windows is not verified.
"""
import json
import os
from pathlib import Path
import shutil
import subprocess
import sys
import tempfile
import unittest

sys.dont_write_bytecode = True

# Follows --package-root (run_tests.py sets NW_PACKAGE_ROOT), so an unpacked package is checked with its own install.py.
ROOT = Path(os.environ.get("NW_PACKAGE_ROOT") or Path(__file__).resolve().parents[1]).resolve()
INSTALL = ROOT / "install.py"
PACKS = ROOT / "optional" / "style-packs"
SKILL_DIRS = {"novel-workshop": ROOT / "skills" / "novel-workshop",
              "darwin-novel-workshop": ROOT / "skills" / "darwin-novel-workshop"}
IGNORE = shutil.ignore_patterns("__pycache__", "*.pyc", "*.pyo")


def files(root):
    return {p.relative_to(root).as_posix(): p.read_bytes() for p in root.rglob("*") if p.is_file()
            and "__pycache__" not in p.parts and p.suffix not in (".pyc", ".pyo")}


def run(*args):
    result = subprocess.run([sys.executable, "-I", "-B", str(INSTALL), *args], capture_output=True, text=True,
                            encoding="utf-8")
    report = None
    if result.stdout.strip():
        report = json.loads(result.stdout)
    return result, report


def skill_item(report, name="novel-workshop"):
    return next(item for item in report["skills"] if item["name"] == name)


class StylePacks(unittest.TestCase):
    def setUp(self):
        self.tmp = tempfile.TemporaryDirectory()
        self.dest = Path(self.tmp.name) / "skills"
        self.addCleanup(self.tmp.cleanup)
        self.packs = files(PACKS)
        self.assertGreater(len(self.packs), 0)

    def older_install(self, change_pack=False):
        """An older version laid out as r5.60 was: the packs inside the skill folder."""
        for name, source in SKILL_DIRS.items():
            shutil.copytree(source, self.dest / name, ignore=IGNORE)
        skill = self.dest / "novel-workshop"
        page = skill / "SKILL.md"
        page.write_bytes(page.read_bytes() + "\n<!-- an older version -->\n".encode("utf-8"))
        shutil.copytree(PACKS, skill / "assets" / "style-packs", ignore=IGNORE)
        if change_pack:
            readme = skill / "assets" / "style-packs" / "urban-martial-style-engines" / "README.md"
            readme.write_bytes(readme.read_bytes() + "\nthe user's own note\n".encode("utf-8"))
        return files(skill / "assets" / "style-packs")

    def installed_packs(self):
        return files(self.dest / "novel-workshop" / "assets" / "style-packs")

    def backups(self):
        return sorted((self.dest / ".novel-workshop-backups").glob("*"))

    def test_upgrade_from_the_r560_layout_keeps_the_packs_and_says_so(self):
        before = self.older_install()
        dry, report = run("--dest", str(self.dest), "--upgrade", "--dry-run")
        self.assertEqual(dry.returncode, 0, dry.stderr)
        item = skill_item(report)
        self.assertEqual(item["action"], "upgrade")
        self.assertEqual(item["style_packs_carried"], len(before))
        self.assertIs(item["style_packs_match_package"], True)
        self.assertIn("would be carried into the new version", dry.stderr)
        self.assertEqual(self.backups(), [])  # a dry run writes nothing
        self.assertIn("an older version", (self.dest / "novel-workshop" / "SKILL.md").read_text(encoding="utf-8"))

        real, report = run("--dest", str(self.dest), "--upgrade")
        self.assertEqual(real.returncode, 0, real.stderr)
        self.assertEqual(skill_item(report)["style_packs_carried"], len(before))
        self.assertIn("were carried into the new version", real.stderr)
        self.assertIn("same as this package's optional/style-packs/", real.stderr)
        self.assertEqual(self.installed_packs(), before)
        self.assertEqual((self.dest / "novel-workshop" / "SKILL.md").read_bytes(),
                         (SKILL_DIRS["novel-workshop"] / "SKILL.md").read_bytes())
        # The old version, packs included, is in the backup folder as well.
        (stamp,) = self.backups()
        self.assertEqual(files(stamp / "novel-workshop" / "assets" / "style-packs"), before)

        # Now it is this version: a second run changes nothing.
        again, report = run("--dest", str(self.dest))
        self.assertEqual(again.returncode, 0, again.stderr)
        self.assertEqual(skill_item(report)["action"], "unchanged")
        self.assertEqual(self.installed_packs(), before)

    def test_carried_packs_that_differ_from_the_package_are_named(self):
        before = self.older_install(change_pack=True)
        real, report = run("--dest", str(self.dest), "--upgrade")
        self.assertEqual(real.returncode, 0, real.stderr)
        self.assertIs(skill_item(report)["style_packs_match_package"], False)
        self.assertIn("differ from this package's optional/style-packs/", real.stderr)
        self.assertIn("--include-style-packs", real.stderr)
        self.assertEqual(self.installed_packs(), before)

    def test_install_with_packs_then_install_again(self):
        first, report = run("--dest", str(self.dest), "--include-style-packs")
        self.assertEqual(first.returncode, 0, first.stderr)
        self.assertEqual(report["optional_style_packs"]["style_packs"], "installed")
        self.assertEqual(self.installed_packs(), self.packs)
        # r5.61 stopped here with "Existing skill differs".
        for extra in ((), ("--upgrade",), ("--include-style-packs",), ("--upgrade", "--include-style-packs")):
            again, report = run("--dest", str(self.dest), *extra)
            self.assertEqual(again.returncode, 0, (extra, again.stderr))
            self.assertEqual(skill_item(report)["action"], "unchanged", extra)
            self.assertNotIn("backup", report, extra)
            if "--include-style-packs" in extra:
                self.assertEqual(report["optional_style_packs"]["style_packs"], "unchanged", extra)
            self.assertEqual(self.installed_packs(), self.packs, extra)
        self.assertEqual(self.backups(), [])
        status, report = run("--dest", str(self.dest), "--status")
        self.assertEqual(status.returncode, 0, status.stderr)
        info = report["hosts"][0]["skills"]["novel-workshop"]
        self.assertIs(info["matches_package"], True)
        self.assertIs(info["has_style_packs"], True)

    def test_upgrade_with_include_puts_the_package_copies_in_and_backs_up_the_old(self):
        before = self.older_install(change_pack=True)
        dry, report = run("--dest", str(self.dest), "--upgrade", "--include-style-packs", "--dry-run")
        self.assertEqual(dry.returncode, 0, dry.stderr)
        self.assertEqual(skill_item(report)["style_packs_in_backup"], len(before))
        self.assertNotIn("style_packs_carried", skill_item(report))
        self.assertEqual(self.backups(), [])
        real, report = run("--dest", str(self.dest), "--upgrade", "--include-style-packs")
        self.assertEqual(real.returncode, 0, real.stderr)
        self.assertIn("kept in the backup folder", real.stderr)
        self.assertEqual(self.installed_packs(), self.packs)
        (stamp,) = self.backups()
        self.assertEqual(files(stamp / "novel-workshop" / "assets" / "style-packs"), before)

    def test_upgrade_with_include_dry_run_says_what_the_real_run_does(self):
        # r5.62 review: the preview compared with the installed packs, which the real run first moves into the backup
        # of the old version; it said "unchanged" (or announced a separate move) while the real run said "installed".
        for change in (False, True):
            with self.subTest(changed_pack=change):
                shutil.rmtree(self.dest, ignore_errors=True)
                before = self.older_install(change_pack=change)
                dry, report = run("--dest", str(self.dest), "--upgrade", "--include-style-packs", "--dry-run")
                self.assertEqual(dry.returncode, 0, dry.stderr)
                preview = report["optional_style_packs"]
                self.assertEqual(preview["style_packs"], "would_install")
                self.assertIn("backup of the old version", preview["installed_copies"])
                self.assertIn("would be installed", dry.stderr)
                real, report = run("--dest", str(self.dest), "--upgrade", "--include-style-packs")
                self.assertEqual(real.returncode, 0, real.stderr)
                self.assertEqual(report["optional_style_packs"]["style_packs"], "installed")
                self.assertNotIn("installed_copies_moved_to", report["optional_style_packs"])
                (stamp,) = self.backups()
                self.assertEqual(files(stamp / "novel-workshop" / "assets" / "style-packs"), before)
                self.assertEqual(self.installed_packs(), self.packs)

    def test_recovering_packs_lost_under_r561_needs_upgrade(self):
        # Someone who lost the packs while upgrading with r5.61 still has a version installed that is not this one:
        # without --upgrade the installer stops, so the pages must give --upgrade --include-style-packs.
        for name, source in SKILL_DIRS.items():
            shutil.copytree(source, self.dest / name, ignore=IGNORE)
        page = self.dest / "novel-workshop" / "SKILL.md"
        page.write_bytes(page.read_bytes() + b"\n<!-- r5.61 -->\n")
        plain, _ = run("--dest", str(self.dest), "--include-style-packs")
        self.assertEqual(plain.returncode, 1)
        self.assertIn("Existing skill differs", plain.stderr)
        self.assertFalse((self.dest / "novel-workshop" / "assets" / "style-packs").exists())
        fixed, report = run("--dest", str(self.dest), "--upgrade", "--include-style-packs")
        self.assertEqual(fixed.returncode, 0, fixed.stderr)
        self.assertEqual(self.installed_packs(), self.packs)
        repo = Path(__file__).resolve().parents[1]
        for rel in ("QUICKSTART.md", "docs/releases/r5.62.md"):
            text = (repo / rel).read_text(encoding="utf-8")
            with self.subTest(page=rel):
                self.assertIn("python install.py --upgrade --include-style-packs", text)
                self.assertNotIn("运行 `python install.py --include-style-packs`", text)

    def test_include_over_changed_packs_of_this_version_moves_them_aside(self):
        first, _ = run("--dest", str(self.dest), "--include-style-packs")
        self.assertEqual(first.returncode, 0, first.stderr)
        readme = self.dest / "novel-workshop" / "assets" / "style-packs" / "urban-martial-style-engines" / "README.md"
        readme.write_bytes(readme.read_bytes() + "\nthe user's own note\n".encode("utf-8"))
        changed = self.installed_packs()
        dry, report = run("--dest", str(self.dest), "--include-style-packs", "--dry-run")
        self.assertEqual(dry.returncode, 0, dry.stderr)
        self.assertIn("installed_copies", report["optional_style_packs"])
        self.assertEqual(self.installed_packs(), changed)
        real, report = run("--dest", str(self.dest), "--include-style-packs")
        self.assertEqual(real.returncode, 0, real.stderr)
        moved = Path(report["optional_style_packs"]["installed_copies_moved_to"])
        self.assertTrue(moved.is_relative_to(self.dest / ".novel-workshop-backups"))
        self.assertEqual(files(moved), changed)
        self.assertEqual(self.installed_packs(), self.packs)

    def test_upgrade_from_a_version_without_packs_adds_none(self):
        for name, source in SKILL_DIRS.items():
            shutil.copytree(source, self.dest / name, ignore=IGNORE)
        page = self.dest / "novel-workshop" / "SKILL.md"
        page.write_bytes(page.read_bytes() + b"\n<!-- older -->\n")
        real, report = run("--dest", str(self.dest), "--upgrade")
        self.assertEqual(real.returncode, 0, real.stderr)
        self.assertNotIn("style_packs_carried", skill_item(report))
        self.assertNotIn("style-pack", real.stderr)
        self.assertFalse((self.dest / "novel-workshop" / "assets" / "style-packs").exists())


if __name__ == "__main__":
    unittest.main()
