"""r5.63: chapter_gate.py is locked at its new bytes.

chapter_gate.py is one of the files that are not changed without the author's say. r5.62 pinned it at its r5.61 bytes
(tests/test_r562_locks.py) and wrote down two doubts for the next version: a teacher return kept as a blob reference
was checked against the hash in the reference without the file being read, and the path in a reference was not kept
inside the store folder. r5.63 took both up, together with a third case found while reproducing them (returned_text
written as a reference). The author approved editing the file for these three things and nothing else, and later the
same day (2026-12-04) for a fourth:

1. a teacher return whose text cannot be read is listed by status, and a new review naming it is refused
   (tests/test_r563_teacher_return_text.py);
2. a path kept in a record is used only in the shape the tools write, and an archived chapter's record must carry
   the sha256 of its file (tests/test_r563_pointer_paths.py);
3. a teacher_return event whose returned_text is written as a blob reference is refused
   (tests/test_r563_teacher_return_text.py);
4. an archived chapter whose history_path is not of that shape is no longer refused outright: the path is still never
   used, and the file is read by its own name from learning-history/ in the store folder once its sha256 has been
   checked. The rule of point 2 had locked out archives r5.62 itself wrote under a folder with a colon or a
   backslash in its name, or a name of dots and spaces only; the author was shown two ways and chose this one
   (tests/test_r563_pointer_paths.py, tests/test_r563_store_folders.py).

So the lock moves: this file pins the r5.63 bytes with all four edits and keeps the earlier hashes as history (the
bytes with the first three were committed and ran in CI before the fourth was made); tests/test_r562_locks.py
keeps the other seven files where they were. The lock hashes the raw bytes, as there. chapter_gate.py is not one of
the five scripts a delivery record is bound to, so this edit does not make earlier delivery records read STALE.

The file lock follows --package-root (NW_PACKAGE_ROOT); the Docs checks read the repository's pages. This shows the
file is the one the author approved; it says nothing about writing.
"""
import ast
import hashlib
import importlib.util
import os
from pathlib import Path
import re
import sys
import unittest

sys.dont_write_bytecode = True

ROOT = Path(__file__).resolve().parents[1]
PKG = Path(os.environ.get("NW_PACKAGE_ROOT") or ROOT).resolve()
SCRIPTS = PKG / "skills" / "novel-workshop" / "scripts"
CHAPTER_GATE = "skills/novel-workshop/scripts/chapter_gate.py"

CHAPTER_GATE_SHA256 = "f4f0cf51d2d48af3f2ca704f7d0f9d3565f24c5d7953c40dca246c753949b0dd"
# What the lock replaced: the r5.63 bytes before the fourth edit, r5.61's bytes (r5.62 shipped the same; the author accepted them in r5.62), and r5.60's.
R563_THREE_EDITS_SHA256 = "9ad165df8f2adccc741ded00033c2c62d15daae41cb8eee16da7134c91557e4d"
R561_CHAPTER_GATE_SHA256 = "341f232273bb0982bc2bccd8eff6683d2c5ce7ffed0afa57f8ffa7f88423423e"
R560_CHAPTER_GATE_SHA256 = "570b148498d976bb5ca8e01d6d214ceb2c6f9a1b575fb30eb27a62fb42c4f3c2"

# Every top-level name r5.62's chapter_gate.py defined. The edit adds to the file; it takes no check away.
R562_NAMES = (
    "STAGES", "DEFAULT_POLICY", "EARLIER_POLICY", "LIVE", "_BLOB_REF_RE", "_STORE_DIR", "blob_context",
    "_blob_sha256", "_resolve_blob_text", "GateError", "_need", "_text", "_artifact", "validate_policy",
    "_project_policy", "_policy", "_policy_view", "_freeze", "_visual_evidence", "_version", "_filled",
    "_resolve_archived_chapter", "_chapter", "_teacher_returns", "_same_text_elsewhere", "_confirmation_gaps",
    "_identity_gaps", "_same_words", "_walk", "_progress", "_problem_text", "_unnamed_text", "_summary", "status",
    "confirmed_presentation", "_evidence", "_THIS", "_FIRM", "_END", "_ACCEPTS", "_ADDS_NOTHING", "_final_decision",
    "_OTHERWISE", "apply", "_read_store", "HELP", "main")
R563_NEW_NAMES = ("_plain_relative", "_text_unreadable", "_unreadable_returns", "_unreadable_text")


def read(path):
    return Path(path).read_bytes().decode("utf-8")


def top_level_names(source):
    names = []
    for node in ast.parse(source).body:
        if isinstance(node, (ast.FunctionDef, ast.ClassDef)):
            names.append(node.name)
        elif isinstance(node, ast.Assign):
            names.extend(target.id for target in node.targets if isinstance(target, ast.Name))
    return names


class TheLock(unittest.TestCase):
    def test_chapter_gate_is_the_bytes_the_author_approved(self):
        data = (PKG / CHAPTER_GATE).read_bytes()
        self.assertNotIn(b"\r\n", data, CHAPTER_GATE + " has CRLF line endings")
        self.assertEqual(hashlib.sha256(data).hexdigest(), CHAPTER_GATE_SHA256,
                         CHAPTER_GATE + " changed: the author approved the r5.63 bytes; another change needs the "
                         "author's approval and a new entry here")

    def test_the_earlier_hashes_are_kept_as_history(self):
        self.assertEqual(len({CHAPTER_GATE_SHA256, R563_THREE_EDITS_SHA256, R561_CHAPTER_GATE_SHA256,
                              R560_CHAPTER_GATE_SHA256}), 4)

    def test_the_edit_adds_and_takes_nothing_away(self):
        names = top_level_names(read(PKG / CHAPTER_GATE))
        self.assertEqual(len(names), len(set(names)))
        self.assertEqual([name for name in R562_NAMES if name not in names], [])
        self.assertEqual(sorted(set(names) - set(R562_NAMES)), sorted(R563_NEW_NAMES))

    def test_delivery_records_are_not_bound_to_this_file(self):
        source = read(SCRIPTS / "workflow_guard.py")
        verifiers = re.search(r"^VERIFIERS = \(([^)]*)\)", source, re.M).group(1)
        self.assertNotIn("chapter_gate", re.findall(r'"([a-z_]+)"', verifiers))

    def test_the_r562_lock_file_keeps_the_other_seven(self):
        path = ROOT / "tests" / "test_r562_locks.py"
        spec = importlib.util.spec_from_file_location("r563_reads_r562_locks", path)
        module = importlib.util.module_from_spec(spec)
        spec.loader.exec_module(module)
        self.assertEqual(sorted(module.PINNED_FILES_SHA256), sorted([
            "install.py", "skills/novel-workshop/scripts/_platform_io.py",
            "skills/novel-workshop/scripts/fact_guard.py", "skills/novel-workshop/scripts/project_state.py",
            "skills/novel-workshop/scripts/prose_lint.py", "skills/novel-workshop/scripts/punctuation_lint.py",
            "skills/novel-workshop/scripts/workflow_guard.py"]))
        self.assertNotIn(CHAPTER_GATE, module.R560_SHA256)
        self.assertIn("tests/test_r563_locks.py", read(path))


class Docs(unittest.TestCase):
    def test_the_approval_and_the_hashes_are_written_down(self):
        for rel in ("docs/versions.md", "docs/releases/r5.63.md"):
            with self.subTest(file=rel):
                text = read(ROOT / rel)
                self.assertIn("作者同意这一版改上锁的 `chapter_gate.py`", text)
                self.assertIn(CHAPTER_GATE_SHA256, text)
                self.assertIn(R563_THREE_EDITS_SHA256, text)  # said to be the bytes before the fourth edit
                self.assertIn("第四处", text)
                self.assertIn(R561_CHAPTER_GATE_SHA256, text)
                self.assertIn("tests/test_r563_locks.py", text)
        self.assertIn("test_r563_locks.py", read(ROOT / "tests" / "README.md"))

    def test_the_two_doubts_r562_wrote_down_are_answered(self):
        text = read(ROOT / "docs" / "versions.md")
        # the r5.62 sentence stays; the r5.63 line after it says what was done
        self.assertIn("读差异时看到两处留到下一版处理", text)
        self.assertIn("这两处 r5.63 实际构造记录试过", text)


if __name__ == "__main__":
    unittest.main()
