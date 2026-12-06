"""r5.65: the locked files are the bytes r5.64 shipped; none was edited.

r5.65 changes one step of archive-chapters: how the archive file is created (so that an existing name is never
replaced, also when another store file in the folder writes at the same moment) and which errors are read as "the
name is too long". All of it is in learning_loop.py, which is not a locked file. Nothing else under skills/ was
edited. This file states that for r5.65 and checks the whole locked set in one place, the same files at the same
hashes as tests/test_r564_locks.py:

1. chapter_gate.py is byte for byte the file r5.63 pinned (history in tests/test_r563_locks.py);
2. the seven files tests/test_r562_locks.py pins (the five scripts a delivery record is bound to, _platform_io.py
   and install.py) are at their pinned bytes;
3. the six protected sections are at the hashes tests/test_r562_locks.py keeps, among them the locked section of
   references/chapter-confirmation.md;
4. the constitution, the rule registry, the delivery-gate card, the revision card and the style cards are the bytes
   r5.63 and r5.64 shipped;
5. learning_loop.py is not r5.64's file any more, and its top-level names are exactly r5.64's: none taken away and
   none added (the two new helpers are inside archive_chapters; two imports, tempfile and time, are new, which
   the check does not list).

One thing met a locked file and left it alone: install.py refuses a destination with a link on its path, and the
default temporary folder of macOS lies under such a link. The macOS runner of the CI names its temporary folder
by its real path instead (tests/test_r565_ci_workflow.py); install.py is at its pinned bytes.

The locks hash the raw bytes, line endings included, as the earlier lock files do, and follow --package-root
(NW_PACKAGE_ROOT). They show that the files are the ones the author approved; they say nothing about writing.
"""
import ast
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

# The r5.63 bytes (tests/test_r563_locks.py). Neither r5.64 nor r5.65 edited the file.
CHAPTER_GATE_SHA256 = "f4f0cf51d2d48af3f2ca704f7d0f9d3565f24c5d7953c40dca246c753949b0dd"

# Files r5.65 leaves as r5.63 and r5.64 shipped them, beside those the two earlier lock files pin.
R563_BYTES_SHA256 = {
    "skills/novel-workshop/CONSTITUTION.md": "618105fb7e7d0885773b03b0a15774c10574490d6cbe95a41ef2b9680dfa1573",
    "skills/novel-workshop/assets/constitution-rules.json":
        "10bb9bd456a053eab0929270dfdb11ca736622c4584c0ce2c503e3e94be270bc",
    "skills/novel-workshop/assets/delivery-gate-card.md":
        "4569fe40f8f3f0a2e331d7f5cdb14be639b8a4d8b19f739664788dcb7a60991f",
    "skills/novel-workshop/assets/revision-card.md": "eb1182b64656c3dac3735d43a4cda6929605bdb196925de0bfdb942c4e6cf851",
    "skills/novel-workshop/assets/style-cards/cards.json":
        "1867b0cf45bd320f834259780658839fdf911afaf886eeb711d4101211a9bd22",
}

# learning_loop.py is not locked. r5.64's file, and the top-level names it defined (tests/test_r564_locks.py lists
# them: r5.63's and the six r5.64 added). r5.65 adds none.
R564_LOOP_SHA256 = "736435cfae85e8fda26113f57de8534d9fa01de7c90183d5fe6d1008c6e7aaf7"
R565_NEW_LOOP_NAMES = ()


def raw_sha256(path):
    return hashlib.sha256(Path(path).read_bytes()).hexdigest()


def load(path, name):
    spec = importlib.util.spec_from_file_location(name, path)
    module = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(module)
    return module


def top_level_names(path):
    names = []
    for node in ast.parse(Path(path).read_bytes().decode("utf-8")).body:
        if isinstance(node, (ast.FunctionDef, ast.ClassDef)):
            names.append(node.name)
        elif isinstance(node, ast.Assign):
            names.extend(target.id for target in node.targets if isinstance(target, ast.Name))
    return names


r562 = load(ROOT / "tests" / "test_r562_locks.py", "r565_reads_r562_locks")
r563 = load(ROOT / "tests" / "test_r563_locks.py", "r565_reads_r563_locks")
r564 = load(ROOT / "tests" / "test_r564_locks.py", "r565_reads_r564_locks")


class TheLockedFiles(unittest.TestCase):
    def test_chapter_gate_is_the_file_r563_pinned(self):
        data = (PKG / CHAPTER_GATE).read_bytes()
        self.assertNotIn(b"\r\n", data, CHAPTER_GATE + " has CRLF line endings")
        self.assertEqual(hashlib.sha256(data).hexdigest(), CHAPTER_GATE_SHA256,
                         CHAPTER_GATE + " changed: r5.65 was not to edit it (the author's decision of 2026-12-06 names no "
                         "locked file); "
                         "another change needs the author's approval and a new entry in a lock file")
        self.assertEqual(r563.CHAPTER_GATE_SHA256, CHAPTER_GATE_SHA256)  # the r5.63 lock was not moved
        self.assertEqual(r564.CHAPTER_GATE_SHA256, CHAPTER_GATE_SHA256)  # nor the statement r5.64 made of it

    def test_the_seven_files_of_the_r562_lock(self):
        self.assertEqual(len(r562.PINNED_FILES_SHA256), 7)
        self.assertNotIn(CHAPTER_GATE, r562.PINNED_FILES_SHA256)
        for rel, expected in r562.PINNED_FILES_SHA256.items():
            with self.subTest(file=rel):
                self.assertEqual(raw_sha256(PKG / rel), expected, rel + " is a locked file and changed")

    def test_the_six_protected_sections(self):
        entries = json.loads((SKILLS / "novel-workshop" / "assets" / "constitution-rules.json")
                             .read_bytes().decode("utf-8"))["protected_sections"]
        self.assertEqual([entry["file"] for entry in entries], list(r562.SECTION_SHA256))
        self.assertIn("novel-workshop/references/chapter-confirmation.md", r562.SECTION_SHA256)
        for entry in entries:
            with self.subTest(file=entry["file"]):
                text = (SKILLS / entry["file"]).read_bytes().decode("utf-8")
                section = r562.darwin.section_of(text, entry["section"])
                self.assertNotIn(section, ("missing", "ambiguous"))
                self.assertEqual(hashlib.sha256(section.encode("utf-8")).hexdigest(),
                                 r562.SECTION_SHA256[entry["file"]])

    def test_the_constitution_the_cards_and_the_registry_are_r563s_bytes(self):
        self.assertEqual(R563_BYTES_SHA256, r564.R563_BYTES_SHA256)  # the same five files at the same hashes
        for rel, expected in R563_BYTES_SHA256.items():
            with self.subTest(file=rel):
                self.assertEqual(raw_sha256(PKG / rel), expected, rel + " was not to be changed in r5.65")

    def test_no_locked_file_is_listed_twice_or_left_out(self):
        locked = [CHAPTER_GATE, *r562.PINNED_FILES_SHA256, *R563_BYTES_SHA256]
        self.assertEqual(len(locked), len(set(locked)))
        self.assertEqual(len(locked), 13)
        self.assertNotIn("skills/novel-workshop/scripts/learning_loop.py", locked)
        self.assertNotIn("skills/novel-workshop/scripts/demonstration_memory.py", locked)


class TheFileThatWasEdited(unittest.TestCase):
    def test_learning_loop_keeps_every_name_and_adds_none(self):
        path = SCRIPTS / "learning_loop.py"
        self.assertNotIn(b"\r\n", path.read_bytes())
        self.assertNotEqual(raw_sha256(path), R564_LOOP_SHA256)  # it is the edited file, not r5.64's
        self.assertNotEqual(raw_sha256(path), r564.R563_LOOP_SHA256)
        names = top_level_names(path)
        self.assertEqual(len(names), len(set(names)))
        before = (*r564.R563_LOOP_NAMES, *r564.R564_NEW_LOOP_NAMES)
        self.assertEqual([name for name in before if name not in names], [])
        self.assertEqual(sorted(set(names) - set(before)), sorted(R565_NEW_LOOP_NAMES))

    def test_the_archive_file_is_made_without_a_second_lock(self):
        # What the notes say of the way the archive file is created, read off the source: a hard link (which the
        # system refuses when the name exists), an exclusive create where the folder takes no links, and no lock
        # other than the store's own. How it behaves is in tests/test_r565_archive_together.py.
        text = (SCRIPTS / "learning_loop.py").read_bytes().decode("utf-8")
        start = text.index("\ndef archive_chapters(")
        end = text.index("\ndef ", start + 1)
        archive = text[start:end]
        self.assertIn("os.link(temp_name, target)", archive)
        self.assertIn("os.O_EXCL", archive)
        self.assertEqual(archive.count("_locked("), 1)  # the store's own lock, taken once
        self.assertNotIn("lock_fd", archive)
        self.assertNotIn("os.replace", archive)
        self.assertNotIn("_atomic_bytes(target", archive)  # the helper that replaces no longer writes archives

    def test_the_four_fields_compact_moves(self):
        loop = load(SCRIPTS / "learning_loop.py", "r565_locks_learning_loop")
        self.assertEqual(tuple(loop.COMPACT_KEYS), ("content", "returned_text", "text", "input_text"))

    def test_delivery_records_are_not_bound_to_learning_loop(self):
        guard = load(SCRIPTS / "workflow_guard.py", "r565_guard_for_lock")
        self.assertNotIn("learning_loop", guard.checker_hashes())
        self.assertNotIn("demonstration_memory", guard.checker_hashes())
        self.assertNotIn("chapter_gate", guard.checker_hashes())


if __name__ == "__main__":
    unittest.main()
