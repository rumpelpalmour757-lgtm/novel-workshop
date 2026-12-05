"""r5.64: the locked files are the bytes r5.63 shipped; none was edited.

r5.64 changes archive-chapters, compact and learn. All of it is in learning_loop.py, which is not a locked file,
but for one place in demonstration_memory.py (a pattern and two lines; not locked either; added in the review
round: where a run's input text is a reference compact left, the SHA-256 named in the reference is used when
looking for the author's objections). The
author decided on 2026-12-05 that chapter_gate.py is not edited in this version (the two proposals that needed it
were turned down), so its lock stays where tests/test_r563_locks.py put it. This file states that for r5.64 and
checks the whole locked set in one place:

1. chapter_gate.py is byte for byte the file r5.63 pinned (four approved edits; history in tests/test_r563_locks.py);
2. the seven files tests/test_r562_locks.py pins (the five scripts a delivery record is bound to, _platform_io.py
   and install.py) are at their pinned bytes;
3. the six protected sections are at the hashes tests/test_r562_locks.py keeps, among them the locked section of
   references/chapter-confirmation.md;
4. the constitution, the rule registry, the delivery-gate card, the revision card and the style cards are the bytes
   r5.63 shipped (measured on the r5.63 commit when this file was written);
5. learning_loop.py still defines every top-level name it had in r5.63; the edit adds six definitions
   (and one import, errno, which the check does not list) and takes none away.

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

# The r5.63 bytes (tests/test_r563_locks.py). r5.64 did not edit the file.
CHAPTER_GATE_SHA256 = "f4f0cf51d2d48af3f2ca704f7d0f9d3565f24c5d7953c40dca246c753949b0dd"

# Files r5.64 leaves as r5.63 shipped them, beside those the two earlier lock files pin.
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

# learning_loop.py is not locked. Every top-level name r5.63's file defined, and the ones r5.64 adds.
R563_LOOP_SHA256 = "a7823179d7c2fa900c240bfe0fbb79f52863bb70991263686eb46111aa076a13"
R563_LOOP_NAMES = (
    "_sibling", "memory", "state", "chapter_gate", "_plat", "NAMESPACES", "OPS", "CLOSED_CASE", "SWITCH_OFF",
    "LoopError", "_need", "_text", "_strings", "_encode", "_encode_pretty", "_hash", "_stub", "BLOB_REF_RE",
    "_blob_sha256", "_text_sha256", "_plain_relative", "_resolve_blob_text", "_validate", "_decode", "read_store",
    "_enabled", "_missing_switches", "_author_words", "_accepting", "_chapter_record", "_chapter_linked",
    "_chapter_summary", "_author_handoff", "_confirmed_stage", "_lineage", "_confirmed_plan", "_final_confirmed",
    "PLAN_FIRST", "FINAL_FIRST", "DRAFT_FIRST", "DRAFT_IS_INPUT", "FINISHED", "_reviews", "_withdrawn",
    "_author_objections", "_earlier_objections", "_late_author_word", "_actionable", "_deferred", "_pass",
    "_teacher_pass", "_live_cases", "_next", "status", "_context", "context", "ACTOR_ROLES", "_actor",
    "_case_available", "_checked", "_applicable", "_plan_scopes", "_case_accept", "_decide", "_apply",
    "_atomic_bytes", "_ledger_copy", "_retry_result", "apply_event", "_store_folder", "_store_subdir",
    "_archive_target", "_write_blob", "_compact_walk", "compact_store", "archive_chapters", "export_samples",
    "_brief", "HELP", "main")
R564_NEW_LOOP_NAMES = ("COMPACT_KEYS", "_chapter_readings", "_earlier_events_not_found", "_held_archive",
                       "_reading_words", "_stored_text")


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


r562 = load(ROOT / "tests" / "test_r562_locks.py", "r564_reads_r562_locks")
r563 = load(ROOT / "tests" / "test_r563_locks.py", "r564_reads_r563_locks")


class TheLockedFiles(unittest.TestCase):
    def test_chapter_gate_is_the_file_r563_pinned(self):
        data = (PKG / CHAPTER_GATE).read_bytes()
        self.assertNotIn(b"\r\n", data, CHAPTER_GATE + " has CRLF line endings")
        self.assertEqual(hashlib.sha256(data).hexdigest(), CHAPTER_GATE_SHA256,
                         CHAPTER_GATE + " changed: the author decided on 2026-12-05 that r5.64 does not edit it; "
                         "another change needs the author's approval and a new entry in a lock file")
        self.assertEqual(r563.CHAPTER_GATE_SHA256, CHAPTER_GATE_SHA256)  # the r5.63 lock was not moved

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
        for rel, expected in R563_BYTES_SHA256.items():
            with self.subTest(file=rel):
                self.assertEqual(raw_sha256(PKG / rel), expected, rel + " was not to be changed in r5.64")

    def test_no_locked_file_is_listed_twice_or_left_out(self):
        locked = [CHAPTER_GATE, *r562.PINNED_FILES_SHA256, *R563_BYTES_SHA256]
        self.assertEqual(len(locked), len(set(locked)))
        self.assertEqual(len(locked), 13)
        self.assertNotIn("skills/novel-workshop/scripts/learning_loop.py", locked)
        self.assertNotIn("skills/novel-workshop/scripts/demonstration_memory.py", locked)


class TheFileThatWasEdited(unittest.TestCase):
    def test_learning_loop_keeps_every_name_and_adds_six(self):
        path = SCRIPTS / "learning_loop.py"
        self.assertNotIn(b"\r\n", path.read_bytes())
        self.assertNotEqual(raw_sha256(path), R563_LOOP_SHA256)  # it is the edited file, not r5.63's
        names = top_level_names(path)
        self.assertEqual(len(names), len(set(names)))
        self.assertEqual([name for name in R563_LOOP_NAMES if name not in names], [])
        self.assertEqual(sorted(set(names) - set(R563_LOOP_NAMES)), sorted(R564_NEW_LOOP_NAMES))

    def test_the_four_fields_compact_moves(self):
        loop = load(SCRIPTS / "learning_loop.py", "r564_locks_learning_loop")
        self.assertEqual(tuple(loop.COMPACT_KEYS), ("content", "returned_text", "text", "input_text"))

    def test_delivery_records_are_not_bound_to_learning_loop(self):
        guard = load(SCRIPTS / "workflow_guard.py", "r564_guard_for_lock")
        self.assertNotIn("learning_loop", guard.checker_hashes())
        self.assertNotIn("demonstration_memory", guard.checker_hashes())
        self.assertNotIn("chapter_gate", guard.checker_hashes())


if __name__ == "__main__":
    unittest.main()
