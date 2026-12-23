"""r5.66: the locked files are the bytes r5.65 shipped; none was edited.

r5.66 adds chapter_state.py and chapter_stats.py and edits nw_cli.py, style_cards.py, dialogue_lines.py and pages. None
of these is a locked file. This file checks the whole locked set in one place, the same files at the same hashes as
tests/test_r565_locks.py: chapter_gate.py (pinned by r5.63), the seven files of tests/test_r562_locks.py, the six
protected sections, and the constitution, the rule registry, the delivery-gate card, the revision card and the style
cards. It also states what the notes say beside that: learning_loop.py and demonstration_memory.py, which keep the learning record, are r5.65's bytes,
the new scripts write through the locked helper of _platform_io.py and are not bound to a delivery record.

The locks hash the raw bytes, line endings included, and follow --package-root (NW_PACKAGE_ROOT). They show that the
files are the ones the author approved; they say nothing about writing.
"""
import hashlib
import importlib.util
import json
import os
from pathlib import Path
import sys
import unittest

sys.dont_write_bytecode = True

ROOT = Path(__file__).resolve().parents[1]
PKG = Path(os.environ.get("NW_PACKAGE_ROOT") or ROOT).resolve()
SKILLS = PKG / "skills"
SCRIPTS = SKILLS / "novel-workshop" / "scripts"
CHAPTER_GATE = "skills/novel-workshop/scripts/chapter_gate.py"
CHAPTER_GATE_SHA256 = "f4f0cf51d2d48af3f2ca704f7d0f9d3565f24c5d7953c40dca246c753949b0dd"
# Not locked; r5.66 leaves them as r5.65 published them (commit 315533d).
R565_RECORD_SCRIPTS_SHA256 = {
    "learning_loop.py": "60183975326f885fb2710ae38948fb44f54a3769f49bba1fe9ac029368e2602c",
    "demonstration_memory.py": "591cf3a3f4d537d65193f36d318fefeb1a31ee2a37d8db0670a6178dacdf54ec",
}


def raw_sha256(path):
    return hashlib.sha256(Path(path).read_bytes()).hexdigest()


def load(path, name):
    spec = importlib.util.spec_from_file_location(name, path)
    module = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(module)
    return module


r562 = load(ROOT / "tests" / "test_r562_locks.py", "r566_reads_r562_locks")
r565 = load(ROOT / "tests" / "test_r565_locks.py", "r566_reads_r565_locks")


class TheLockedFiles(unittest.TestCase):
    def test_chapter_gate_is_the_file_r563_pinned(self):
        data = (PKG / CHAPTER_GATE).read_bytes()
        self.assertNotIn(b"\r\n", data, CHAPTER_GATE + " has CRLF line endings")
        self.assertEqual(hashlib.sha256(data).hexdigest(), CHAPTER_GATE_SHA256,
                         CHAPTER_GATE + " changed: another change needs the author's approval and a new entry in a lock file")
        self.assertEqual(r565.CHAPTER_GATE_SHA256, CHAPTER_GATE_SHA256)  # the statement r5.65 made was not moved

    def test_the_other_locked_files(self):
        self.assertEqual((len(r562.PINNED_FILES_SHA256), len(r565.R563_BYTES_SHA256)), (7, 5))
        for rel, expected in {**r562.PINNED_FILES_SHA256, **r565.R563_BYTES_SHA256}.items():
            with self.subTest(file=rel):
                self.assertEqual(raw_sha256(PKG / rel), expected, rel + " is a locked file and changed")

    def test_the_six_protected_sections(self):
        entries = json.loads((SKILLS / "novel-workshop" / "assets" / "constitution-rules.json")
                             .read_bytes().decode("utf-8"))["protected_sections"]
        self.assertEqual([entry["file"] for entry in entries], list(r562.SECTION_SHA256))
        self.assertEqual(len(entries), 6)
        for entry in entries:
            with self.subTest(file=entry["file"]):
                text = (SKILLS / entry["file"]).read_bytes().decode("utf-8")
                section = r562.darwin.section_of(text, entry["section"])
                self.assertNotIn(section, ("missing", "ambiguous"))
                self.assertEqual(hashlib.sha256(section.encode("utf-8")).hexdigest(), r562.SECTION_SHA256[entry["file"]])


class TheFilesBesideThem(unittest.TestCase):
    def test_the_record_scripts_are_the_ones_r565_published(self):
        for name, expected in R565_RECORD_SCRIPTS_SHA256.items():
            with self.subTest(file=name):
                self.assertEqual(raw_sha256(SCRIPTS / name), expected)

    def test_delivery_records_are_not_bound_to_what_changed(self):
        bound = load(SCRIPTS / "workflow_guard.py", "r566_guard_for_lock").checker_hashes()
        for name in ("chapter_state", "chapter_stats", "nw_cli", "style_cards", "dialogue_lines"):
            self.assertNotIn(name, bound)

    def test_the_write_back_takes_the_shared_lock_once_and_writes_through_the_shared_helper(self):
        text = (SCRIPTS / "chapter_state.py").read_bytes().decode("utf-8")
        self.assertEqual(text.count("_locked("), 1)
        for word in ("os.replace", "write_text(", "fcntl", "msvcrt"):
            self.assertNotIn(word, text)


if __name__ == "__main__":
    unittest.main()
