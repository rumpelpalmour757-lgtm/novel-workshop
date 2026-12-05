"""r5.64: compact moves only the manuscript bodies, and checks that every chapter still reads the same.

compact (r5.61) moved every string of at least --min-chars characters (default 400) in the ledger, the chapter
records and the runs to a file under learning-blobs/ and left a reference in its place. The chapter gate reads such
a reference back only for a stage's content (and reports on a teacher return's returned_text). With default settings
a source_ref of 400 characters on a presentation was moved too: the chapter then read as an invalid store, a reopen
was refused, archive-chapters stopped for the whole store, and compact had reported success. With --min-chars 100
the author's quotes and reopen reasons were replaced by references that no command reads back; the words were then
only in learning-blobs/.

From r5.64 (learning_loop.py, not a locked file):

1. compact moves a string only when it is the value of content, returned_text, text or input_text. Quotes, reasons,
   source references, visual evidence, review findings and every string that is an item of a list stay in the record
   word for word.
2. Before and after the move every chapter in the store is read through the chapter gate. If any chapter reads
   differently afterwards, compact stops, says which, and the store is not written. A chapter that could not be read
   before and cannot be read after, for the same reason, counts as unchanged. Text files already written by that
   run stay in learning-blobs/; the record was not written, so usually nothing refers to them. When the move wrote
   back a text file that a chapter was missing, that chapter reads again and a second compact goes through.

Not repaired: a store that r5.61-r5.63's compact already left with such references (pinned below: compact still
runs on it and the chapter stays unreadable). r5.63's compact run on an r5.64 store moves those fields again. The
check under 2 is run here by making the move change a field on purpose. The review met two records that trigger it
without that: a chapter whose missing text file compact writes back, and a hand-edited record whose confirmation
carries an object with a long text where the role belongs; neither is pinned in this file.
compact --include-demos: a case keeps its texts under before/after, which are not among the four fields, so nothing
in a case is moved (r5.63 moved them and then refused the store, leaving it unchanged); pinned below.

Run on Markdown and pure JSON stores with synthetic text, on this machine's platform; the scripts follow
--package-root (NW_PACKAGE_ROOT). Windows and macOS were not run here.
"""
import importlib.util
import json
from pathlib import Path
import sys
import unittest
from unittest import mock

sys.dont_write_bytecode = True

ROOT = Path(__file__).resolve().parents[1]
spec = importlib.util.spec_from_file_location("r564_support_for_compact",
                                              ROOT / "tests" / "test_r564_archive_generations.py")
support = importlib.util.module_from_spec(spec)
spec.loader.exec_module(support)
loop = support.loop
KINDS, AUTHOR, sha = support.KINDS, support.AUTHOR, support.sha

MOVED = ("content", "returned_text", "text", "input_text")
BODY = "合成：渡口的灯亮了，船工把缆绳系在桩上。" * 30  # 600 characters
LONG_REF = "合成出处：第三本笔记第十二页，夹在渡口那一节后面的两张便条；" * 14  # 420 characters
QUOTE_130 = "合成：这一步可以，照这个往下写，" * 8 + "不用再问。"  # 133 characters
REASON_130 = "合成：这一章的修订要再来一遍，" * 9
INPUT = "合成原文：他把伞靠在门边，没有说话。" * 30
DRAFT = "合成初稿：他把伞靠在门边。“雨大，你先进来。”" * 30
FINDING = "合成意见：这一句的回应没有接住上一句的动作，" * 20


def references(value, key=None, path=""):
    """(path, key, is a list item) of every blob reference in the stored data."""
    if isinstance(value, dict):
        for name, item in value.items():
            yield from references(item, name, path + "/" + name)
    elif isinstance(value, list):
        for number, item in enumerate(value):
            if isinstance(item, str):
                if loop.BLOB_REF_RE.match(item):
                    yield path, key, True
            else:
                yield from references(item, key, "%s[%d]" % (path, number))
    elif isinstance(value, str) and loop.BLOB_REF_RE.match(value):
        yield path, key, False


def strings(value):
    if isinstance(value, dict):
        for item in value.values():
            yield from strings(item)
    elif isinstance(value, list):
        for item in value:
            yield from strings(item)
    elif isinstance(value, str):
        yield value


def run_to_finish(store, run_id="A", finding=FINDING):
    """One run with long input, draft and a long review finding, finished on a teacher's pass."""
    teacher = {"name": "合成教师", "role": "teacher", "mode": "independent_agent", "context_id": "t"}
    revised = DRAFT + "（改）"
    for name, fields in (
            ("start", dict(task="dialogue_revision", tags=["回应"], group_id="g-" + run_id, input_text=INPUT,
                           source_ref="合成#" + run_id, constraints=["合成约束：" + "伞留在门边；" * 80])),
            ("plan", dict(applications=[], checks=["合成"])),
            ("draft", dict(text=DRAFT, source_ref="合成#d", actor={"name": "合成写作者", "context_id": "w1"})),
            ("review", dict(review_id="t1", draft_sha256=sha(DRAFT), reviewer=teacher, verdict="revise",
                            findings=[{"id": "f1", "issue": finding, "evidence": finding + "（证据）", "scope": "第一句"}],
                            source_ref="合成#t1")),
            ("decide", dict(review_id="t1", decisions=[{"finding_id": "f1", "decision": "adopt", "reason": "照改"}])),
            ("revise", dict(parent_sha256=sha(DRAFT), review_id="t1", text=revised, source_ref="合成#d2",
                            actor={"name": "合成写作者", "context_id": "w1"})),
            ("review", dict(review_id="t2", draft_sha256=sha(revised), reviewer=teacher, verdict="pass", findings=[],
                            rechecks=["t1"], source_ref="合成#t2")),
            ("finish", dict(draft_sha256=sha(revised)))):
        support.op(store, name, event_id="%s-%s-%s" % (run_id, name, fields.get("review_id", "")), run_id=run_id,
                   **fields)
    return revised


class Base(support.Base):
    def readings(self, store):
        """What chapter_gate.py status prints for every chapter, without the version of the store file itself."""
        answers = {}
        for chapter in support.records(store):
            code, answer = support.gate_status(store, chapter)
            answer.pop("store_version", None)
            answers[chapter] = (code, answer)
        return answers

    def assertOnlyBodiesMoved(self, store):
        found = list(references(support.data(store)))
        self.assertTrue(found, "nothing was moved")
        for path, key, in_list in found:
            self.assertIn(key, MOVED, path)
            self.assertFalse(in_list, path)
        return found


class OnlyTheBodies(Base):
    def test_a_long_source_ref_stays_and_the_chapter_reads_as_before(self):
        # r5.63, default settings: compact reported success and the chapter then read as an invalid store.
        for kind in KINDS:
            with self.subTest(store=kind):
                store = self.store(kind)
                support.finish(store, "ch01", "a", words=BODY, source_ref=LONG_REF)
                support.finish(store, "ch02", "b", words=BODY, stages=support.STAGES[:4])  # still being written
                before = self.readings(store)
                self.assertEqual([code for code, _ in before.values()], [0, 0])
                result = loop.compact_store(store)
                self.assertEqual(result["status"], "compacted")
                self.assertEqual(self.readings(store), before)
                self.assertOnlyBodiesMoved(store)
                history = support.records(store)["ch01"]["history"]
                self.assertEqual([item["source_ref"] for item in history if item["action"] == "present"],
                                 [LONG_REF] * 7)
                self.assertTrue(all(loop.BLOB_REF_RE.match(item["content"]) for item in history
                                    if item["action"] == "present"))
                # the chapter can still be reopened and archived
                support.reopen_and_finish(store, "ch01", "r2")
                self.assertEqual(loop.archive_chapters(store, keep_recent=0)["archived_chapters"], ["ch01"])
                self.assertReads(store, "ch01")

    def test_with_min_chars_100_the_authors_words_and_reasons_stay_in_the_record(self):
        # r5.63: the quotes and the reason were replaced by references that no command reads back.
        for kind in KINDS:
            with self.subTest(store=kind):
                store = self.store(kind, quote=QUOTE_130 + "（定下规矩）")
                support.finish(store, "ch01", "a", words=BODY, quote=QUOTE_130)
                support.reopen_and_finish(store, "ch01", "r2", words=BODY + "（改）", reason=REASON_130)
                before = self.readings(store)
                kept = sorted(text for text in strings(support.data(store))
                              if text.startswith(QUOTE_130[:12]) or text == REASON_130)
                self.assertGreaterEqual(len(kept), 8)
                result = loop.compact_store(store, min_chars=100)
                self.assertEqual(result["status"], "compacted")
                self.assertEqual(self.readings(store), before)
                self.assertOnlyBodiesMoved(store)
                self.assertEqual(sorted(text for text in strings(support.data(store))
                                        if text.startswith(QUOTE_130[:12]) or text == REASON_130), kept)
                policy = support.data(store)["chapter_workflow_policy"]
                self.assertIn(QUOTE_130 + "（定下规矩）", list(strings(policy)))

    def test_visual_evidence_and_a_teacher_return(self):
        for kind in KINDS:
            with self.subTest(store=kind):
                store = self.store(kind, visual=True, handoff="user_return")
                evidence = {"mode": "author_images", "source_refs": ["合成图一：" + "渡口的照片；" * 80],
                            "observation_ref": "合成观察记录：" + "灯在左，桩在右；" * 60,
                            "selection_ref": "合成选图记录：" + "留第一张；" * 90}
                returned = "合成教师批注：这一段可以再紧一点。" * 40
                support.finish(store, "ch01", "a", words=BODY, teacher=returned,
                               extra={"preparation": {"visual_evidence": evidence}})
                before = self.readings(store)
                self.assertEqual(before["ch01"][0], 0, before)
                self.assertEqual(loop.compact_store(store)["status"], "compacted")
                self.assertEqual(self.readings(store), before)
                found = self.assertOnlyBodiesMoved(store)
                self.assertIn("returned_text", [key for _, key, _ in found])
                record = support.records(store)["ch01"]
                shown = next(item for item in record["history"] if item.get("stage") == "preparation")
                self.assertEqual(shown["visual_evidence"], evidence)
                # the teacher's words are read back from the file by the gate's own reader
                with loop.chapter_gate.blob_context(store.parent):
                    self.assertEqual(loop.chapter_gate._resolve_blob_text(record["teacher_returns"][0]["returned_text"],
                                                                          store.parent), returned)

    def test_a_runs_texts_are_moved_and_read_back_and_its_findings_stay(self):
        for kind in KINDS:
            with self.subTest(store=kind):
                store = self.store(kind, learning=True)
                revised = run_to_finish(store)
                self.assertEqual(loop.compact_store(store)["status"], "compacted")
                found = self.assertOnlyBodiesMoved(store)
                self.assertEqual(sorted({key for _, key, _ in found}), ["input_text", "text"])
                run = support.data(store)["learning_runs"]["A"]
                finding = run["reviews"]["t1"]["findings"][0]
                self.assertEqual((finding["issue"], finding["evidence"]), (FINDING, FINDING + "（证据）"))
                self.assertEqual(run["constraints"], ["合成约束：" + "伞留在门边；" * 80])  # an item of a list
                exported = loop.export_samples(store)
                self.assertEqual(exported["runs_count"], 1)
                sample = next(item for item in exported["records"] if item["record_type"] == "learning_run")
                self.assertEqual((sample["before"], sample["after"]), (INPUT, revised))

    def test_through_the_command_line(self):
        store = self.store("markdown")
        support.finish(store, "ch01", "a", words=BODY, source_ref=LONG_REF)
        before = self.readings(store)
        code, answer = support.cli("learning_loop.py", "compact", store)
        self.assertEqual((code, answer.get("status")), (0, "compacted"), answer)
        self.assertEqual(sorted(answer), ["after_bytes", "before_bytes", "blobs_dir", "blobs_reused", "blobs_written",
                                          "fields_compacted", "reformatted", "status", "version", "warnings"])
        self.assertEqual(self.readings(store), before)
        code, answer = support.cli("learning_loop.py", "compact", store)
        self.assertEqual((code, answer.get("status"), answer.get("fields_compacted")), (0, "unchanged", 0), answer)


class EveryChapterIsReadBeforeAndAfter(Base):
    def test_a_move_that_would_change_what_a_chapter_reads_as_is_refused_and_nothing_is_saved(self):
        real = loop._compact_walk
        for kind in KINDS:
            for label in ("another stage text", "a broken record"):
                with self.subTest(store=kind, change=label):
                    store = self.store(kind)
                    support.finish(store, "ch01", "a", words=BODY)
                    support.finish(store, "ch02", "b", words=BODY)
                    before = store.read_bytes()

                    def walk(obj, *args, **kwargs):
                        real(obj, *args, **kwargs)
                        if isinstance(obj, dict) and isinstance(obj.get("ch02"), dict) and "history" in obj["ch02"]:
                            if label == "another stage text":  # what a move of a field the gate does not read back does
                                obj["ch02"]["history"][0]["source_ref"] = "合成：换掉的出处"
                            else:
                                obj["ch02"]["history"] = "合成：不是列表"

                    with mock.patch.object(loop, "_compact_walk", walk), self.assertRaises(loop.LoopError) as caught:
                        loop.compact_store(store)
                    self.assertEqual(caught.exception.code, "invalid_store")
                    message = str(caught.exception)
                    self.assertIn("chapter ch02 would read differently afterwards", message)
                    self.assertNotIn("chapter ch01", message)
                    self.assertIn("The record was not written", message)
                    self.assertIn("run compact once more", message)
                    self.assertEqual(store.read_bytes(), before)
                    self.assertReads(store, "ch01", "ch02")
                    # the text files that run wrote stay; here nothing refers to them
                    self.assertTrue(list((store.parent / "learning-blobs").iterdir()))
                    self.assertEqual(list(references(support.data(store))), [])

    def test_a_chapter_an_older_compact_left_unreadable_does_not_stop_compact_and_stays_as_it_was(self):
        # Laid out by hand the way r5.61-r5.63's compact left it: a presentation's source_ref replaced by a
        # reference, the text in learning-blobs/. (Compared once, by hand, with what a copy of the r5.63 scripts
        # wrote for the same chapter.) r5.64 does not put the field back; it reads the same before and after.
        for kind in KINDS:
            with self.subTest(store=kind):
                store = self.store(kind)
                support.finish(store, "ch01", "a", words=BODY, source_ref=LONG_REF)
                support.finish(store, "ch02", "b", words=BODY)
                pointer, _ = loop._write_blob(store.parent / "learning-blobs", store.parent, LONG_REF)

                def as_an_older_compact_left_it(held):
                    for item in held["data"]["chapter_confirmations"]["ch01"]["history"]:
                        if item.get("source_ref") == LONG_REF:
                            item["source_ref"] = pointer

                support.rewrite_store(store, as_an_older_compact_left_it)
                before = self.readings(store)
                self.assertEqual((before["ch01"][0], before["ch01"][1].get("code")), (2, "invalid_store"), before)
                self.assertEqual(before["ch02"][0], 0)
                result = loop.compact_store(store)
                self.assertEqual(result["status"], "compacted")
                self.assertEqual(self.readings(store), before)
                history = support.records(store)["ch01"]["history"]
                self.assertEqual({item["source_ref"] for item in history if item["action"] == "present"}, {pointer})


class IncludeDemos(Base):
    def test_nothing_in_a_case_is_moved(self):
        # r5.63: the case's before/after were moved, the store was then refused (hashes.before does not match the
        # text) and stayed unchanged. From r5.64 before/after are not among the fields compact moves.
        for kind in KINDS:
            with self.subTest(store=kind):
                store = self.store(kind, learning=True)
                revised = run_to_finish(store)
                support.op(store, "learn", event_id="A-learn", run_id="A", case_id="case-A", why="合成依据。" * 90,
                           when=["合成条件"], decisions=["照改"], **{"except": []})
                first = loop.compact_store(store, include_demos=True)
                self.assertEqual(first["status"], "compacted")  # the run's texts and the ledger; not the case
                case = support.data(store)["demonstrations"]["case-A"]
                self.assertEqual((case["before"], case["after"], case["why"]), (INPUT, revised, "合成依据。" * 90))
                self.assertEqual([path for path, _, _ in references(support.data(store)["demonstrations"])], [])
                kept = store.read_bytes()
                again = loop.compact_store(store, include_demos=True)
                self.assertEqual((again["status"], again["fields_compacted"]), ("unchanged", 0))
                self.assertEqual(store.read_bytes(), kept)
                code, answer = support.cli("learning_loop.py", "compact", store, "--include-demos")
                self.assertEqual((code, answer.get("status")), (0, "unchanged"), answer)

    def test_the_help_says_so(self):
        result = support.subprocess.run([sys.executable, "-I", "-B", str(support.SCRIPTS / "learning_loop.py"),
                                         "compact", "--help"], capture_output=True, text=True, encoding="utf-8")
        text = " ".join(result.stdout.split())
        self.assertEqual(result.returncode, 0)
        self.assertIn("compact moves only content, returned_text, text and input_text", text)
        self.assertIn("nothing in a case is moved", text)


if __name__ == "__main__":
    unittest.main()
