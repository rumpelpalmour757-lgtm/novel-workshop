"""r5.62: locks on the files the author approved, and on the six protected sections.

r5.61 changed three files that were meant to stay as they were: workflow_guard.py, project_state.py and install.py.
The author looked at the changes and approved them (the retract command, native Windows support, the new install
options). r5.60 pinned the bound scripts in a test that r5.61 dropped, so from r5.62 this file pins them again:

1. The five scripts the delivery records are bound to (workflow_guard.VERIFIERS), chapter_gate.py, install.py and
   _platform_io.py (project_state.py loads it, but it is not in VERIFIERS, so a change to it would not make an old
   record STALE). install.py is pinned at its r5.62 bytes: r5.61's plus the style-pack fix (the only change the
   author allowed to it); the r5.61 hash is kept beside it.
2. The six protected sections of constitution-rules.json, section by section (from the heading to the next heading of
   the same or a higher level, the way darwin_eval.py reads them). The author approved one change inside them: item 5
   of "作者收回采纳" in quality-loop.md, which said workflow_guard.py had no command to take an acceptance back. That
   sentence now describes retract; the rest of the section is r5.60's, byte for byte. The registry is not changed, so
   its entry for that section still holds the sha256 of the r5.58 lines.
3. The pages say that records made before r5.61 read STALE and how to bring them back, and the tools do what the
   pages say (synthetic task, run here).

The file locks hash the raw bytes, line endings included: workflow_guard binds the five scripts by their raw bytes,
so a copy with CRLF line endings makes records written by the other copy read STALE, and the lock must see that too
(r5.62 review; the earlier draft read CRLF as LF). .gitattributes keeps text files LF in every checkout. The file and
section locks and the tool runs follow --package-root (NW_PACKAGE_ROOT), so an unpacked package is checked with its
own files; the Docs checks always read the repository's docs/. These tests show that the files are what the author
approved and that the documented behaviour holds; they say nothing about writing quality.
"""
import hashlib
import importlib.util
import json
import os
from pathlib import Path
import re
import shutil
import subprocess
import sys
import tempfile
import unittest

sys.dont_write_bytecode = True

ROOT = Path(__file__).resolve().parents[1]
PKG = Path(os.environ.get("NW_PACKAGE_ROOT") or ROOT).resolve()
SKILLS = PKG / "skills"
SKILL = SKILLS / "novel-workshop"
SCRIPTS = SKILL / "scripts"
REGISTRY = SKILL / "assets" / "constitution-rules.json"
QUALITY_LOOP = "novel-workshop/references/quality-loop.md"

# The five bound scripts first (workflow_guard.VERIFIERS), then the others locked with them.
PINNED_FILES_SHA256 = {
    "skills/novel-workshop/scripts/workflow_guard.py": "95afc8f2e348d5dc9975be202a1ccf9da73c6942ddc2f030ba4073ec342f5950",
    "skills/novel-workshop/scripts/punctuation_lint.py": "a7165e542df8e14480807cb19173d8e9516b413b24707dbbed955e4dcff59b43",
    "skills/novel-workshop/scripts/prose_lint.py": "58a059ac86dc97c20deb2a63c14c0b5bed78a194790f39b66e2074a8ddf4257e",
    "skills/novel-workshop/scripts/fact_guard.py": "1d8cc4e027674ce27f7413ef63fdced9986043618db95217d4c7dcb0b41be9e4",
    "skills/novel-workshop/scripts/project_state.py": "3310edb66c71bcef9a493ba739d6798e3b57a0774eefda3767dbfe6db85ad53d",
    "skills/novel-workshop/scripts/_platform_io.py": "446aea0644598d062e9696a51771223a24a213fb30e871a403e386569b02143f",
    "skills/novel-workshop/scripts/chapter_gate.py": "341f232273bb0982bc2bccd8eff6683d2c5ce7ffed0afa57f8ffa7f88423423e",
    # r5.62: the style-pack fix (tests/test_r562_style_packs.py); r5.61's bytes were 1a675de5...1879.
    "install.py": "8a7a4c5eb6c3f69557847f5ea24ff011cfd8d2ec0764c9d54e0891ef975237ad",
}
R561_INSTALL_SHA256 = "1a675de56ac7643469436fd99fbbbe146c2cc2a8176ae9e5db2bb832671a1879"
# r5.60's bytes of the three files r5.61 changed (and of chapter_gate.py, which r5.61 changed too; the author accepted
# that change after reading the diff), kept to show what the lock replaced. The other three bound scripts are r5.60's.
R560_SHA256 = {
    "skills/novel-workshop/scripts/workflow_guard.py": "f4d644de5235f49e382018b12447c5de596c2273edeb3b947f1119f710d87200",
    "skills/novel-workshop/scripts/project_state.py": "48f938f4df33e0d7805d75593bb15802d8ff397f7c060e59e61ac63c8d2011c1",
    "install.py": "42b5d44b964890ff034dbf8023a3252192650cf0c5e41ce6f8421b31fd4839a2",
    "skills/novel-workshop/scripts/chapter_gate.py": "570b148498d976bb5ca8e01d6d214ceb2c6f9a1b575fb30eb27a62fb42c4f3c2",
}
UNCHANGED_SINCE_R560 = ("punctuation_lint", "prose_lint", "fact_guard")

# sha256 of each protected section as darwin_eval.section_of returns it (UTF-8, no trailing line break).
SECTION_SHA256 = {
    "novel-workshop/references/learning-loop.md": "48537207c43bbe28776b791168954fd67244d2d2da55788d786d96562da12cde",
    QUALITY_LOOP: "b154bcd1f78859826e4cf8b954529a61f110926672fe0e21b20f202330c5da27",
    "novel-workshop/references/teacher-review.md": "f3c1d1079704b9c2a5813acc66128a2e8bb6c227e111cc06bbb4c3dc4962ad90",
    "novel-workshop/references/editorial-judgment.md": "f693d21e9c768ee57bed18def858195e9b87852c913558bf071a45dc6392df08",
    "novel-workshop/references/author-preferences.md": "50869a0ca162c548a058e902d29bba12e45d83eed1236e7bbc8d1f6413a78302",
    "novel-workshop/references/chapter-confirmation.md": "cca65f3ee47ca2e87e0e40585461170000817cde6067dd9cf1b77ee8cb7d2768",
}
# quality-loop.md: the whole section before the approved change (r5.60 and r5.61 read the same), the registry's r5.58
# hash of lines 99-104, lines 99-103 (left as they were) and lines 99-104 as they read now.
R560_QUALITY_SECTION_SHA256 = "3a06e0230eec622b638a1ebe9efb84625492ea3aaa60bfb161068bf68ad342da"
R558_QUALITY_LINES_SHA256 = "2e7453c4391a7f0984e189c1612f540cdaf93fff3bb6f63b7daa6431341a0b24"
QUALITY_LINES_99_103_SHA256 = "05e04e43301bfd36bcf1c734d3f7d855311916be82551e7e8c8ea853ba45879e"
QUALITY_LINES_99_104_SHA256 = "76f6c6798e31d856f149d44f73216fd2452617b534df5f43dc5abe9f215bbed9"
OLD_ITEM_5 = "`workflow_guard.py` 还没有收回采纳的命令"
NEW_ITEM_5_START = "  5. **现在的限制。** r5.61 起 `workflow_guard.py` 有收回采纳的命令 `retract`"

TEXT = "雨停的时候，周岚把船绳绕上第三根桩子。老韩站在渡口，没说话，把烟掐了。\n"


def read(path):
    return Path(path).read_text(encoding="utf-8")


def raw_sha256(path):
    return hashlib.sha256(Path(path).read_bytes()).hexdigest()


def lines_of(path):
    return read(path).replace("\r\n", "\n").split("\n")


def load(path, name):
    spec = importlib.util.spec_from_file_location(name, path)
    module = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(module)
    return module


darwin = load(SKILLS / "darwin-novel-workshop" / "scripts" / "darwin_eval.py", "r562_darwin_eval")


class PinnedFiles(unittest.TestCase):
    def test_the_approved_files_are_the_locked_bytes(self):
        for rel, expected in PINNED_FILES_SHA256.items():
            with self.subTest(file=rel):
                self.assertNotIn(b"\r\n", (PKG / rel).read_bytes(), rel + " has CRLF line endings")
                self.assertEqual(raw_sha256(PKG / rel), expected,
                                 rel + " changed: the author approved the r5.61 bytes; a change needs the author's "
                                 "approval and a new entry here, and a bound script makes old records STALE")

    def test_the_lock_sees_what_the_delivery_records_bind(self):
        # workflow_guard hashes the raw bytes of the bound scripts; a CRLF copy must fail the lock as it fails the records
        guard = load(SCRIPTS / "workflow_guard.py", "r562_guard_for_lock")
        for name, value in guard.checker_hashes().items():
            self.assertEqual(value, PINNED_FILES_SHA256["skills/novel-workshop/scripts/%s.py" % name], name)
        with tempfile.TemporaryDirectory() as tmp:
            crlf = Path(tmp) / "workflow_guard.py"
            crlf.write_bytes((SCRIPTS / "workflow_guard.py").read_bytes().replace(b"\n", b"\r\n"))
            self.assertNotEqual(raw_sha256(crlf), PINNED_FILES_SHA256["skills/novel-workshop/scripts/workflow_guard.py"])

    def test_git_keeps_the_scripts_lf(self):
        attributes = (ROOT / ".gitattributes").read_text(encoding="utf-8").splitlines()
        self.assertIn("* text=auto eol=lf", attributes)
        self.assertIn("*.cmd text eol=crlf", attributes)

    def test_windows_launchers_keep_their_r560_crlf_bytes(self):
        # r5.61 turned these CRLF files into LF; r5.62 restores r5.60's bytes. Not run on a real Windows machine.
        for rel in ("skills/novel-workshop/scripts/oh-story/open-workbench.cmd",
                    "skills/novel-workshop/scripts/oh-story/open-workbench-demo.cmd",
                    "skills/novel-workshop/scripts/oh-story/open-workbench-edit.cmd",
                    "optional/typesafe-ai/LICENSE", "optional/typesafe-ai/SKILL.md"):
            with self.subTest(file=rel):
                data = (PKG / rel).read_bytes()
                self.assertIn(b"\r\n", data)
                self.assertNotRegex(data, rb"(?<!\r)\n")

    def test_the_bound_scripts_are_still_the_five(self):
        source = read(SCRIPTS / "workflow_guard.py")
        verifiers = re.search(r"^VERIFIERS = \(([^)]*)\)", source, re.M).group(1)
        names = tuple(re.findall(r'"([a-z_]+)"', verifiers))
        self.assertEqual(names, ("workflow_guard", "punctuation_lint", "prose_lint", "fact_guard", "project_state"))
        for name in names:
            self.assertIn("skills/novel-workshop/scripts/%s.py" % name, PINNED_FILES_SHA256)

    def test_what_r561_changed_and_what_it_left(self):
        for rel, old in R560_SHA256.items():
            self.assertNotEqual(PINNED_FILES_SHA256[rel], old)
        for name in UNCHANGED_SINCE_R560:
            self.assertNotIn("skills/novel-workshop/scripts/%s.py" % name, R560_SHA256)
        # project_state.py loads _platform_io.py, which the records do not bind: that is why it is pinned here
        self.assertIn('with_name("_platform_io.py")', read(SCRIPTS / "project_state.py"))


class ProtectedSections(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.entries = json.loads(read(REGISTRY))["protected_sections"]

    def test_six_sections_each_locked(self):
        self.assertEqual([e["file"] for e in self.entries], list(SECTION_SHA256))
        for entry in self.entries:
            with self.subTest(file=entry["file"]):
                section = darwin.section_of(read(SKILLS / entry["file"]), entry["section"])
                self.assertNotIn(section, ("missing", "ambiguous"))
                self.assertEqual(hashlib.sha256(section.encode("utf-8")).hexdigest(), SECTION_SHA256[entry["file"]])

    def test_the_registry_hashes_still_match_the_untouched_five(self):
        for entry in self.entries:
            if entry["file"] == QUALITY_LOOP:
                continue
            key = next(k for k in entry if k.endswith("_lines"))
            numbers = [int(n) for n in re.findall(r"\d+", entry[key])]
            if "-" in entry[key]:
                numbers = list(range(numbers[0], numbers[1] + 1))
            lines = lines_of(SKILLS / entry["file"])
            hashes = {hashlib.sha256("".join(lines[n - 1 + shift] + "\n" for n in numbers).encode("utf-8")).hexdigest()
                      for shift in range(-60, 200) if 0 < numbers[0] + shift and numbers[-1] + shift <= len(lines)}
            with self.subTest(file=entry["file"]):
                self.assertIn(entry["sha256"], hashes)

    def test_only_the_approved_sentence_changed_in_quality_loop(self):
        entry = next(e for e in self.entries if e["file"] == QUALITY_LOOP)
        # the registry is not changed: it still records the r5.58 lines
        self.assertEqual((entry["r5.58_lines"], entry["sha256"]), ("99-104", R558_QUALITY_LINES_SHA256))
        self.assertNotEqual(SECTION_SHA256[QUALITY_LOOP], R560_QUALITY_SECTION_SHA256)
        lines = lines_of(SKILLS / QUALITY_LOOP)
        self.assertEqual(hashlib.sha256("".join(l + "\n" for l in lines[98:103]).encode("utf-8")).hexdigest(),
                         QUALITY_LINES_99_103_SHA256)
        self.assertEqual(hashlib.sha256("".join(l + "\n" for l in lines[98:104]).encode("utf-8")).hexdigest(),
                         QUALITY_LINES_99_104_SHA256)
        self.assertTrue(lines[103].startswith(NEW_ITEM_5_START))
        section = darwin.section_of(read(SKILLS / QUALITY_LOOP), entry["section"])
        self.assertNotIn(OLD_ITEM_5, section)
        self.assertNotIn("这一版没有改这个脚本", section)
        for phrase in ("`AUTHOR=NOT_ACCEPTED (retracted by author)`", "“说定本”（`claim_final`）是 BLOCK",
                       "脚本核不了这句话是不是作者本人说的", "不能照这个状态说“已定稿”“定本”"):
            self.assertIn(phrase, lines[103])


class Docs(unittest.TestCase):
    def test_usage_says_old_records_read_stale_and_what_to_do(self):
        text = read(ROOT / "docs" / "usage.md")
        for phrase in ("从 r5.60 或更早的版本升到 r5.61 或更新的版本", "`MECHANICAL=STALE`、`EDITORIAL=STALE`",
                       "脚本没有“重新登记”的命令", "`BUDGET_EXHAUSTED`", "Windows、macOS 上没有跑，未验证"):
            self.assertIn(phrase, text)
        self.assertNotIn("升到 r5.60，交付记录照旧", text)
        self.assertNotIn("交付门脚本 `workflow_guard.py` 还没有收回采纳的命令", text)

    def test_the_approval_is_registered(self):
        for rel in ("docs/versions.md", "docs/releases/r5.62.md"):
            with self.subTest(file=rel):
                text = read(ROOT / rel)
                self.assertIn("作者认可 r5.61 对这三个文件的改动", text)
                self.assertIn("tests/test_r562_locks.py", text)
        versions = read(ROOT / "docs" / "versions.md")
        for rel in ("install.py", "skills/novel-workshop/scripts/workflow_guard.py",
                    "skills/novel-workshop/scripts/project_state.py"):
            self.assertIn(PINNED_FILES_SHA256[rel], versions)
            self.assertIn(R560_SHA256[rel], versions)
        self.assertIn(R561_INSTALL_SHA256, versions)
        self.assertIn("r5.62.md", read(ROOT / "docs" / "releases" / "r5.61.md"))


class WhatTheToolsDo(unittest.TestCase):
    """A synthetic chapter, the commands run the way the pages give them."""

    def setUp(self):
        self.temp = tempfile.TemporaryDirectory()
        self.addCleanup(self.temp.cleanup)
        self.dir = Path(self.temp.name)
        self.work = self.dir / "work"
        self.work.mkdir()
        (self.work / "ch03.txt").write_bytes(TEXT.encode("utf-8"))
        self.digest = hashlib.sha256(TEXT.encode("utf-8")).hexdigest()
        self.write("checks.json", {"candidate": "ch03.txt", "checks": [{"id": "len", "type": "length", "min": 20}]})
        self.write("review.json", {
            "schema": "editorial-review/2", "verdict": "PASS", "candidate_sha256": self.digest,
            "reviewer": {"mode": "self_check", "label": "合成演练：同一模型自查"}, "checked_against": ["合成演练：本章全文"],
            "inputs_read": [], "evidence": [{"quote": "周岚把船绳绕上第三根桩子", "in": "candidate"}], "issues": [],
            "machine_dispositions": [], "counter_evidence": "合成演练，只核对工具行为"})
        self.write("accept.json", {"candidate_sha256": self.digest, "source": "合成：作者消息“定稿。”", "scope": "第三章"})

    def write(self, name, value):
        (self.work / name).write_bytes(json.dumps(value, ensure_ascii=False).encode("utf-8"))

    def guard(self, scripts, *args):
        return subprocess.run([sys.executable, "-I", "-B", str(scripts / "workflow_guard.py"), *map(str, args)],
                              capture_output=True, text=True, encoding="utf-8", cwd=self.work)

    def ok(self, scripts, *args):
        out = self.guard(scripts, *args)
        self.assertEqual(out.returncode, 0, out.stdout + out.stderr)
        return out

    def accepted(self, scripts, *start_extra):
        self.ok(scripts, "start", "run.json", "--task-id", "ch03", "--spec", "checks.json", *start_extra)
        self.ok(scripts, "record", "run.json", "--event-id", "verify-0", "--review", "review.json")
        self.ok(scripts, "accept", "run.json", "--event-id", "accept-1", "--decision", "accept.json")

    def gate(self, scripts):
        return json.loads(self.ok(scripts, "status", "run.json").stdout)["gate"]

    def older_copy(self):
        """A copy of the skill whose project_state.py differs by one comment line: the way a record made under another
        version of a bound script looks to this one."""
        copy = self.dir / "older"
        shutil.copytree(SCRIPTS, copy / "scripts", ignore=shutil.ignore_patterns("__pycache__", "tests"))
        shutil.copy2(SKILL / "CONSTITUTION.md", copy / "CONSTITUTION.md")
        (copy / "assets").mkdir()
        shutil.copy2(REGISTRY, copy / "assets" / "constitution-rules.json")
        target = copy / "scripts" / "project_state.py"
        target.write_bytes(target.read_bytes() + b"# another version\n")
        return copy / "scripts"

    def test_retract_reads_as_the_page_says(self):
        self.accepted(SCRIPTS)
        self.write("retract.json", {"candidate_sha256": self.digest, "source": "合成：作者消息“这一章先别算定稿”",
                                    "scope": "第三章"})
        self.ok(SCRIPTS, "retract", "run.json", "--event-id", "retract-1", "--decision", "retract.json")
        gate = self.gate(SCRIPTS)
        self.assertEqual(gate["author"], "NOT_ACCEPTED (retracted by author)")
        self.assertEqual(gate["permissions"]["claim_final"]["decision"], "BLOCK")
        self.write("manifest.json", {"schema": "delivery-manifest/1", "stage": "accepted", "expected_units": ["ch03"],
                                     "records": [{"unit": "ch03", "candidate": "ch03.txt", "state": "run.json"}]})
        out = subprocess.run([sys.executable, "-I", "-B", str(SCRIPTS / "delivery_manifest.py"), "manifest.json"],
                             capture_output=True, text=True, encoding="utf-8", cwd=self.work)
        self.assertIn("AUTHOR_NOT_ACCEPTED", out.stdout)
        again = self.guard(SCRIPTS, "retract", "run.json", "--event-id", "retract-2", "--decision", "retract.json")
        self.assertEqual(again.returncode, 2)
        self.assertIn("RETRACT_INVALID", again.stdout)

    def test_a_record_from_another_script_version_is_stale_until_rechecked(self):
        older = self.older_copy()
        self.accepted(older)
        self.assertEqual(self.gate(older)["mechanical"], "GREEN")
        gate = self.gate(SCRIPTS)
        self.assertEqual((gate["mechanical"], gate["editorial"], gate["author"]), ("STALE", "STALE", "ACCEPTED"))
        self.assertEqual(gate["permissions"]["claim_final"]["decision"], "ALLOW")
        self.ok(SCRIPTS, "reserve", "run.json", "--event-id", "recheck-1")
        self.ok(SCRIPTS, "record", "run.json", "--event-id", "verify-1", "--review", "review.json")
        gate = self.gate(SCRIPTS)
        self.assertEqual((gate["mechanical"], gate["editorial"], gate["author"]), ("GREEN", "PASS[self_check]", "ACCEPTED"))
        state = json.loads((self.work / "run.json").read_text(encoding="utf-8"))
        self.assertEqual(state["budgets"]["revisions_used"], 1)

    def test_with_no_budget_left_the_record_stays_stale(self):
        older = self.older_copy()
        self.accepted(older, "--max-revisions", "0")
        out = self.guard(SCRIPTS, "reserve", "run.json", "--event-id", "recheck-1")
        self.assertEqual(out.returncode, 2)
        self.assertIn("BUDGET_EXHAUSTED", out.stdout)
        gate = self.gate(SCRIPTS)
        self.assertEqual((gate["mechanical"], gate["editorial"], gate["author"]), ("STALE", "STALE", "ACCEPTED"))


if __name__ == "__main__":
    unittest.main()
