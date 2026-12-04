"""r5.63: a teacher return whose text can no longer be read is said so, and is not built on.

compact (r5.61) moves long texts out of the store into learning-blobs/ and leaves a reference in the record:
[blob:sha256:<hash> chars:<n> path:<file>]. For a teacher return the chapter gate compared the hash written in the
reference with the hash written beside it and never opened the file, so a return whose file was deleted, changed, or
never existed read as sound, and a review could be presented on words nobody could read any more.

From r5.63 (chapter_gate.py is a locked file; the author approved this edit):

1. status lists such a return under record_problems and marks it text_unreadable in valid_teacher_returns; the
   command still exits 0, and the chapter is never read as an invalid store because of it.
2. A new review presentation naming it is refused (missing_blob); nothing is written.
3. What was already presented or confirmed reads as before: a review presented before the file was lost can still be
   confirmed, and the later stages go on.
4. Only the returns that count are looked at: before review is presented, the returns for the confirmed draft; from
   then on, the one the review is bound to. A return for a draft that was given up is not reported.
5. The hint differs: before review is presented, restore the file or record what the author brings again as a new
   teacher_return; afterwards, restore the file, or reopen review first. Neither tells anyone to edit a record.
6. With no store folder known (status called on a payload alone) nothing is judged, as in r5.62.
7. A teacher_return event whose returned_text is itself written in the reference form is refused (invalid_event):
   r5.62 saved it, and the chapter then read as an invalid store for good.
8. A file that is in its place and cannot be read (an error from the system, bytes that are not text, a path longer
   than the system takes) is the same case as a missing one: status exits 0 and lists it, the text can be recorded
   again, and the other chapters of the store still archive. Found in review of the first r5.63 draft, where the
   error escaped and the chapter read as an invalid store.

Run on Markdown stores and on pure JSON stores, with synthetic text, on this machine's platform. The scripts follow
--package-root (NW_PACKAGE_ROOT). These tests show what the gate reports and refuses; they say nothing about writing.
"""
import copy
import errno
import hashlib
import importlib.util
import json
import os
from pathlib import Path
import re
import subprocess
import sys
import tempfile
import unittest
from unittest import mock

sys.dont_write_bytecode = True

ROOT = Path(__file__).resolve().parents[1]
PKG = Path(os.environ.get("NW_PACKAGE_ROOT") or ROOT).resolve()
SCRIPTS = PKG / "skills" / "novel-workshop" / "scripts"

spec = importlib.util.spec_from_file_location("r563_text_learning_loop", SCRIPTS / "learning_loop.py")
loop = importlib.util.module_from_spec(spec)
spec.loader.exec_module(loop)
gate = loop.chapter_gate  # the instance learning_loop.py itself loaded

AUTHOR = {"actor_role": "author", "mode": "human"}
STAGES = ("scope", "outline", "preparation", "draft", "review", "revision", "final")
KINDS = ("markdown", "json")
POINTER = re.compile(r"^\[blob:sha256:([0-9a-f]{64}) chars:(\d+) path:([^\]]+)\]$")
# What r5.62's status printed for a chapter waiting for review with one return; r5.63 adds nothing to a sound store.
R562_STATUS_KEYS = {"status", "chapter_status", "chapter_id", "project_id", "current_stage", "presentation_id",
                    "presentation_version", "artifact_sha256", "last_valid_confirmation", "next_action",
                    "workflow_policy", "valid_teacher_returns", "store_version"}
R562_RETURN_KEYS = {"teacher_return_id", "returned_sha256", "draft_presentation_id", "draft_presentation_version",
                    "draft_sha256"}
RETURNED = "合成教师批注：第二段少一个动作接缝，建议补上人物的视线。" * 20
RETURNED_AGAIN = "合成教师批注（另一份）：结尾收得太快，建议多留一拍。" * 20
RETURNED_OTHER_CHAPTER = "合成教师批注（另一章）：开头的雨写得太满，建议删去一句。" * 20


def sha(text):
    return hashlib.sha256(text.encode("utf-8")).hexdigest()


class Book:
    """A synthetic store, written only through learning_loop.py apply."""

    def __init__(self, folder, kind, project_id="syn-book", repeat=20):
        self.folder, self.project_id, self.count, self.repeat = folder, project_id, 0, repeat
        folder.mkdir(parents=True, exist_ok=True)
        if kind == "json":
            self.store = folder / "state.json"
            loop.state.init_state(self.store, project_id, None)
        else:
            self.store = folder / "learning-memory.md"
            payload = {"schema_version": 1, "project_id": project_id, "revision": 0, "data": {
                "demonstration_learning": {"enabled": False, "loop_enabled": False}, "demonstrations": {},
                "learning_runs": {}, "learning_events": {}}}
            self.store.write_bytes(("# 合成记录\n\n<!-- NOVEL_WORKSHOP_LEARNING_START -->\n```json\n"
                                    + json.dumps(payload) + "\n```\n<!-- NOVEL_WORKSHOP_LEARNING_END -->\n")
                                   .encode("utf-8"))
        self.send(event_id="cfg", action="configure", visual_required=False, teacher_handoff="user_return",
                  author_quote="合成：这本不看图，初稿交教师。", source_ref="合成消息#1", **AUTHOR)

    def send(self, **event):
        _, version = loop.read_store(self.store)
        return loop.apply_event(self.store, {"op": "chapter_gate", **event}, self.project_id, version)

    def text(self, chapter, stage):
        return ("合成（%s，%s）：渡口的灯亮了，船工把缆绳系在桩上。" % (chapter, stage)) * self.repeat

    def present(self, chapter, stage, **extra):
        self.count += 1
        event = {"event_id": "%s-p-%s-%d" % (chapter, stage, self.count), "chapter_id": chapter, "action": "present",
                 "stage": stage, "content": self.text(chapter, stage), "source_ref": "合成展示#%d" % self.count}
        if stage == "draft":
            event["artifact_sha256"] = sha(self.text(chapter, "draft"))
        if stage in ("revision", "final"):
            event["content"] = self.text(chapter, "revision")
            event["artifact_sha256"] = sha(self.text(chapter, "revision"))
        return self.send(**{**event, **extra})

    def confirm(self, chapter, stage, shown):
        self.count += 1
        event = {"event_id": "%s-c-%s-%d" % (chapter, stage, self.count), "chapter_id": chapter, "action": "confirm",
                 "stage": stage, "presentation_id": shown["presentation_id"],
                 "presentation_version": shown["presentation_version"],
                 "author_quote": "定稿。" if stage == "final" else "合成：这一步可以。",
                 "source_ref": "合成确认#%d" % self.count, **AUTHOR}
        if stage == "final":
            event["decision"] = "accept_final_version"
        return self.send(**event)

    def through(self, chapter, stages, **extra):
        shown = None
        for stage in stages:
            shown = self.present(chapter, stage, **(extra if stage == "review" else {}))
            self.confirm(chapter, stage, shown)
        return shown

    def teacher_return(self, chapter, event_id, text=RETURNED):
        draft = gate.confirmed_presentation(self.payload(), chapter, "draft", store_dir=self.folder)
        return self.send(event_id=event_id, chapter_id=chapter, action="teacher_return",
                         draft_presentation_id=draft["presentation_id"], draft_presentation_version=draft["version"],
                         draft_sha256=draft["artifact_sha256"], returned_text=text, source_ref="合成回传：" + event_id,
                         teacher_name="合成教师")

    def payload(self):
        return loop.read_store(self.store)[0]

    def record(self, chapter):
        return self.payload()["data"]["chapter_confirmations"][chapter]

    def blob_of(self, chapter, event_id):
        """The file a compacted teacher return points at."""
        text = next(item for item in self.record(chapter)["teacher_returns"]
                    if item["event_id"] == event_id)["returned_text"]
        match = POINTER.match(text)
        assert match, "the return is not kept as a reference: " + text[:40]
        return self.folder / match.group(3)

    def cli(self, chapter):
        result = subprocess.run([sys.executable, "-I", "-B", str(SCRIPTS / "chapter_gate.py"), "status",
                                 str(self.store), "--chapter-id", chapter], capture_output=True, text=True,
                                encoding="utf-8")
        return result.returncode, json.loads(result.stdout or result.stderr)


class Base(unittest.TestCase):
    def setUp(self):
        self.temp = tempfile.TemporaryDirectory()
        self.addCleanup(self.temp.cleanup)
        self.dir = Path(self.temp.name).resolve()
        self.books = 0

    def waiting(self, kind, compact=True, returns=(("tr-1", RETURNED),), repeat=20):
        """ch01 with its draft confirmed and the teacher's result recorded, review not yet presented."""
        self.books += 1
        book = Book(self.dir / ("book-%d" % self.books), kind, repeat=repeat)
        book.through("ch01", STAGES[:4])
        for event_id, text in returns:
            book.teacher_return("ch01", event_id, text)
        if compact:
            self.assertEqual(loop.compact_store(book.store)["status"], "compacted")
        return book

    def problems(self, status):
        return [line for line in status.get("record_problems", []) if line.startswith("Teacher return")]

    def marked(self, status):
        return [item["teacher_return_id"] for item in status.get("valid_teacher_returns", [])
                if item.get("text_unreadable")]

    def assertReported(self, book, event_id, before_review):
        code, status = book.cli("ch01")
        self.assertEqual(code, 0, status)
        lines = self.problems(status)
        self.assertEqual(len(lines), 1, status)
        self.assertIn(event_id, lines[0])
        self.assertIn("Restore the file from a backup", lines[0])
        self.assertIn("Do not write the file or the record by hand", lines[0])
        # the two hints: recording again is open before review is presented, afterwards review is reopened first
        self.assertEqual("new action:teacher_return" in lines[0], before_review, lines[0])
        self.assertEqual("reopen review" in lines[0], not before_review, lines[0])
        self.assertEqual(self.marked(status), [event_id])
        self.assertNotIn("code", status)
        return status


class LostBeforeReview(Base):
    def test_a_deleted_file_is_reported_and_status_still_exits_0(self):
        for kind in KINDS:
            with self.subTest(store=kind):
                book = self.waiting(kind)
                book.blob_of("ch01", "tr-1").unlink()
                status = self.assertReported(book, "tr-1", before_review=True)
                self.assertEqual((status["status"], status["current_stage"], status["next_action"]),
                                 ("awaiting_presentation", "review", "present"))

    def test_a_changed_file_is_reported_the_same_way(self):
        for kind in KINDS:
            with self.subTest(store=kind):
                book = self.waiting(kind)
                book.blob_of("ch01", "tr-1").write_bytes("合成：别的字。".encode("utf-8"))
                self.assertReported(book, "tr-1", before_review=True)

    def test_a_reference_written_by_hand_with_no_file_is_reported(self):
        # Not written by the tools: the record is edited so that it holds a reference with an invented hash.
        book = self.waiting("markdown", compact=False, returns=(("tr-1", "合成：短批注。"),))
        raw, fake = book.store.read_bytes().decode("utf-8"), "f" * 64
        pointer = "[blob:sha256:%s chars:999 path:learning-blobs/none.txt]" % fake
        held = '"returned_text": ' + json.dumps("合成：短批注。", ensure_ascii=False)
        self.assertEqual(raw.count(held), 1)
        book.store.write_bytes(raw.replace(held, '"returned_text": ' + json.dumps(pointer))
                               .replace(sha("合成：短批注。"), fake).encode("utf-8"))
        self.assertReported(book, "tr-1", before_review=True)
        with self.assertRaises(loop.LoopError) as caught:
            book.present("ch01", "review", teacher_return_id="tr-1")
        self.assertEqual(caught.exception.code, "missing_blob")

    def test_a_new_review_naming_it_is_refused_and_nothing_is_written(self):
        for kind in KINDS:
            with self.subTest(store=kind):
                book = self.waiting(kind)
                book.blob_of("ch01", "tr-1").unlink()
                before = book.store.read_bytes()
                with self.assertRaises(loop.LoopError) as caught:
                    book.present("ch01", "review", teacher_return_id="tr-1")
                self.assertEqual(caught.exception.code, "missing_blob")
                self.assertIn("tr-1", str(caught.exception))
                self.assertIn("new action:teacher_return", str(caught.exception))
                self.assertIn("Do not write the file or the record by hand", str(caught.exception))
                self.assertEqual(book.store.read_bytes(), before)
                self.assertEqual(book.cli("ch01")[1]["current_stage"], "review")

    def test_recording_the_return_again_clears_it_and_the_chapter_archives(self):
        for kind in KINDS:
            with self.subTest(store=kind):
                book = self.waiting(kind)
                book.blob_of("ch01", "tr-1").unlink()
                again = book.teacher_return("ch01", "tr-2", RETURNED_AGAIN)
                # the lost one still counts until a review is bound to a return that can be read
                self.assertEqual(self.marked(again), ["tr-1"])
                self.assertReported(book, "tr-1", before_review=True)
                shown = book.present("ch01", "review", teacher_return_id="tr-2")
                self.assertNotIn("record_problems", shown)
                book.confirm("ch01", "review", shown)
                book.through("ch01", STAGES[5:])
                code, status = book.cli("ch01")
                self.assertEqual((code, status["status"]), (0, "final_confirmation_recorded"))
                self.assertNotIn("record_problems", status)
                self.assertEqual(self.marked(status), [])
                archived = loop.archive_chapters(book.store, keep_recent=0)
                self.assertEqual(archived["archived_chapters"], ["ch01"])
                self.assertIs(book.record("ch01")["archived"], True)
                code, status = book.cli("ch01")
                self.assertEqual((code, status["status"]), (0, "final_confirmation_recorded"))

    def test_before_review_every_return_for_the_draft_counts_and_afterwards_only_the_bound_one(self):
        book = self.waiting("markdown", returns=(("tr-1", RETURNED), ("tr-2", RETURNED_AGAIN)))
        book.blob_of("ch01", "tr-1").unlink()
        self.assertReported(book, "tr-1", before_review=True)
        shown = book.present("ch01", "review", teacher_return_id="tr-2")
        code, status = book.cli("ch01")
        self.assertEqual((code, status["status"]), (0, "awaiting_confirmation"))
        self.assertEqual(self.problems(status), [])
        self.assertEqual(self.marked(status), [])
        self.assertEqual([item["teacher_return_id"] for item in status["valid_teacher_returns"]], ["tr-1", "tr-2"])
        book.confirm("ch01", "review", shown)
        self.assertNotIn("record_problems", book.cli("ch01")[1])


class LostAfterReview(Base):
    def test_a_review_presented_before_the_loss_can_still_be_confirmed(self):
        for kind in KINDS:
            with self.subTest(store=kind):
                book = self.waiting(kind)
                shown = book.present("ch01", "review", teacher_return_id="tr-1")
                loop.compact_store(book.store)
                book.blob_of("ch01", "tr-1").unlink()
                status = self.assertReported(book, "tr-1", before_review=False)
                self.assertEqual((status["status"], status["current_stage"], status["next_action"]),
                                 ("awaiting_confirmation", "review", "confirm"))
                confirmed = book.confirm("ch01", "review", shown)
                self.assertEqual(confirmed["current_stage"], "revision")
                book.through("ch01", STAGES[5:])
                status = self.assertReported(book, "tr-1", before_review=False)
                self.assertEqual(status["status"], "final_confirmation_recorded")

    def test_lost_after_review_was_confirmed_the_chapter_reads_and_goes_on(self):
        for kind in KINDS:
            with self.subTest(store=kind):
                book = self.waiting(kind)
                book.through("ch01", ("review",), teacher_return_id="tr-1")
                loop.compact_store(book.store)
                book.blob_of("ch01", "tr-1").unlink()
                status = self.assertReported(book, "tr-1", before_review=False)
                self.assertEqual((status["status"], status["current_stage"]), ("awaiting_presentation", "revision"))
                found = gate.confirmed_presentation(book.payload(), "ch01", "review", store_dir=book.folder)
                self.assertEqual(found["teacher_return_id"], "tr-1")
                self.assertEqual(loop.status(book.store)["project_id"], "syn-book")
                book.through("ch01", STAGES[5:])
                self.assertEqual(book.cli("ch01")[1]["status"], "final_confirmation_recorded")

    def test_presenting_the_review_again_on_it_is_refused_and_the_standing_one_can_be_confirmed(self):
        book = self.waiting("markdown")
        shown = book.present("ch01", "review", teacher_return_id="tr-1")
        loop.compact_store(book.store)
        book.blob_of("ch01", "tr-1").unlink()
        before = book.store.read_bytes()
        with self.assertRaises(loop.LoopError) as caught:
            book.present("ch01", "review", teacher_return_id="tr-1")
        self.assertEqual(caught.exception.code, "missing_blob")
        # a return cannot be recorded while a review presentation stands, so the hint is the other one
        self.assertIn("reopen review", str(caught.exception))
        self.assertNotIn("new action:teacher_return", str(caught.exception))
        self.assertEqual(book.store.read_bytes(), before)
        self.assertEqual(book.confirm("ch01", "review", shown)["current_stage"], "revision")

    def test_a_finished_chapter_with_this_problem_is_not_archived(self):
        book = self.waiting("markdown")
        book.through("ch01", STAGES[4:], teacher_return_id="tr-1")
        loop.compact_store(book.store)
        book.blob_of("ch01", "tr-1").unlink()
        before = book.store.read_bytes()
        result = loop.archive_chapters(book.store, keep_recent=0)
        self.assertEqual((result["status"], result["archived_chapters"]), ("unchanged", []))
        self.assertEqual(book.store.read_bytes(), before)
        self.assertFalse((book.folder / "learning-history").exists())
        self.assertEqual(book.cli("ch01")[1]["status"], "final_confirmation_recorded")

    def test_after_reopening_review_the_return_can_be_recorded_again(self):
        book = self.waiting("markdown")
        book.present("ch01", "review", teacher_return_id="tr-1")
        loop.compact_store(book.store)
        book.blob_of("ch01", "tr-1").unlink()
        self.assertReported(book, "tr-1", before_review=False)
        with self.assertRaises(loop.LoopError) as caught:  # while the review stands no return is recorded
            book.teacher_return("ch01", "tr-2", RETURNED_AGAIN)
        self.assertEqual(caught.exception.code, "invalid_transition")
        book.send(event_id="reopen-1", chapter_id="ch01", action="reopen", stage="review",
                  reason="合成：教师批注的文件丢了，重新登记。", author_quote="合成：重开审稿。", source_ref="合成消息#9")
        self.assertReported(book, "tr-1", before_review=True)
        book.teacher_return("ch01", "tr-2", RETURNED_AGAIN)
        shown = book.present("ch01", "review", teacher_return_id="tr-2")
        self.assertNotIn("record_problems", shown)
        self.assertEqual(self.marked(book.cli("ch01")[1]), [])


class ThereButCannotBeRead(Base):
    """The file is in its place, or the record names one, and reading it fails. r5.62 never opened the file, so
    none of this stopped it; the gate must not answer with an invalid store where r5.62 read the chapter."""

    def two_chapters(self, kind="markdown"):
        """ch02 finished on a return of its own, ch01 waiting for review on tr-1; compacted."""
        self.books += 1
        book = Book(self.dir / ("book-%d" % self.books), kind)
        book.through("ch02", STAGES[:4])
        book.teacher_return("ch02", "tr-other", RETURNED_OTHER_CHAPTER)
        book.through("ch02", STAGES[4:], teacher_return_id="tr-other")
        book.through("ch01", STAGES[:4])
        book.teacher_return("ch01", "tr-1", RETURNED)
        self.assertEqual(loop.compact_store(book.store)["status"], "compacted")
        return book

    def forge(self, book, pointer, returned_sha256=None):
        """Rewrite the record of tr-1 by hand. The tools do not write this; it is what a damaged record looks like."""
        record = next(item for item in book.record("ch01")["teacher_returns"] if item["event_id"] == "tr-1")
        raw = book.store.read_bytes().decode("utf-8")
        self.assertIn(record["returned_text"], raw)
        raw = raw.replace(record["returned_text"], pointer)
        if returned_sha256 is not None:
            raw = raw.replace(record["returned_sha256"], returned_sha256)
        book.store.write_bytes(raw.encode("utf-8"))

    def assertTheWayOutIsOpen(self, book, status=None):
        """Listed, not an invalid store; no review on it; the other chapter archives; the text is recorded again."""
        if status is None:
            self.assertReported(book, "tr-1", before_review=True)  # through the command line: exit code 0
        else:
            self.assertEqual((self.marked(status), len(self.problems(status))), (["tr-1"], 1), status)
            self.assertIn("cannot be read as text", self.problems(status)[0])
        with self.assertRaises(loop.LoopError) as caught:
            book.present("ch01", "review", teacher_return_id="tr-1")
        self.assertEqual(caught.exception.code, "missing_blob")
        self.assertEqual(loop.archive_chapters(book.store, keep_recent=0)["archived_chapters"], ["ch02"])
        saved = book.teacher_return("ch01", "tr-2", RETURNED_AGAIN)
        self.assertEqual(self.marked(saved), ["tr-1"])
        shown = book.present("ch01", "review", teacher_return_id="tr-2")
        self.assertNotIn("record_problems", shown)
        self.assertEqual(shown["teacher_return_id"], "tr-2")

    def test_an_error_from_the_system_while_reading(self):
        # Made in this process: read_bytes fails for that one file, the way a locked or damaged file does.
        book = self.two_chapters()
        name, real = book.blob_of("ch01", "tr-1").name, Path.read_bytes

        def failing(path):
            if path.name == name:
                raise OSError(errno.EIO, "synthetic: input/output error")
            return real(path)

        with mock.patch.object(Path, "read_bytes", failing):
            status = gate.status(book.payload(), "ch01", store_dir=book.folder)
            self.assertEqual(status["status"], "awaiting_presentation")
            self.assertTheWayOutIsOpen(book, status)

    def test_a_file_the_system_refuses_to_read_through_the_command_line(self):
        unreadable = Path("/proc/self/mem")  # a regular file to is_file(), and reading it fails
        if not unreadable.is_file():
            self.skipTest("no file here that exists and cannot be read")
        book = self.two_chapters()
        blob = book.blob_of("ch01", "tr-1")
        blob.unlink()
        try:
            os.symlink(unreadable, blob)
            blob.read_bytes()
        except (OSError, NotImplementedError) as error:
            if not os.path.lexists(blob):
                self.skipTest("cannot make a link here: %s" % error)
        else:
            self.skipTest("the file could be read after all")
        self.assertTheWayOutIsOpen(book)
        self.assertEqual(book.cli("ch02")[1].get("status"), "final_confirmation_recorded")

    def test_bytes_that_match_the_sha256_and_are_not_text(self):
        # Markdown store only: a pure JSON store checks its own content hash and does not read once edited by hand.
        book = self.two_chapters()
        data = b"\xff\xfe\x00synthetic" * 50
        digest = hashlib.sha256(data).hexdigest()
        self.forge(book, "[blob:sha256:%s chars:10 path:learning-blobs/%s.txt]" % (digest, digest[:16]), digest)
        (book.folder / "learning-blobs" / (digest[:16] + ".txt")).write_bytes(data)
        self.assertTheWayOutIsOpen(book)

    def test_a_path_longer_than_the_system_takes(self):
        book = self.two_chapters()
        blob = book.blob_of("ch01", "tr-1")
        self.forge(book, "[blob:sha256:%s chars:10 path:%s]" % (sha(RETURNED), "x" * 5000))
        blob.unlink()  # where such a path is merely not found, the names built from the hash are tried
        self.assertTheWayOutIsOpen(book)

    def test_a_folder_where_the_file_was(self):
        for kind in KINDS:
            with self.subTest(store=kind):
                book = self.two_chapters(kind)
                blob = book.blob_of("ch01", "tr-1")
                blob.unlink()
                blob.mkdir()
                self.assertTheWayOutIsOpen(book)


class WhatIsNotReported(Base):
    def test_a_return_for_a_draft_that_was_given_up(self):
        for kind in KINDS:
            with self.subTest(store=kind):
                book = self.waiting(kind)
                book.blob_of("ch01", "tr-1").unlink()
                book.send(event_id="reopen-1", chapter_id="ch01", action="reopen", stage="draft",
                          reason="合成：初稿重写。", author_quote="合成：重开初稿。", source_ref="合成消息#9")
                code, status = book.cli("ch01")
                self.assertEqual((code, status["current_stage"]), (0, "draft"))
                self.assertNotIn("record_problems", status)
                self.assertNotIn("valid_teacher_returns", status)
                book.through("ch01", ("draft",))
                code, status = book.cli("ch01")
                self.assertEqual((code, status["status"]), (0, "await_teacher_return"))
                self.assertNotIn("record_problems", status)
                self.assertNotIn("valid_teacher_returns", status)
                self.assertEqual(len(book.record("ch01")["teacher_returns"]), 1)  # the old record is kept

    def test_sound_stores_show_no_new_field(self):
        for kind in KINDS:
            for compact in (True, False):
                with self.subTest(store=kind, compacted=compact):
                    book = self.waiting(kind, compact=compact)
                    code, status = book.cli("ch01")
                    self.assertEqual(code, 0)
                    self.assertEqual(set(status), R562_STATUS_KEYS)
                    self.assertEqual([set(item) for item in status["valid_teacher_returns"]], [R562_RETURN_KEYS])
                    shown = book.present("ch01", "review", teacher_return_id="tr-1")
                    self.assertNotIn("record_problems", shown)
                    self.assertNotIn("text_unreadable", json.dumps(shown))

    def test_with_no_store_folder_known_nothing_is_judged(self):
        # Short stage texts, so that compact moves only the teacher's text out: a chapter whose stage content is a
        # reference cannot be read without the store folder at all (r5.61 and r5.62 alike).
        book = self.waiting("markdown", repeat=1)
        book.blob_of("ch01", "tr-1").unlink()
        payload = book.payload()
        alone = gate.status(payload, "ch01")  # no store_dir, no blob_context: r5.62's reading
        self.assertNotIn("record_problems", alone)
        self.assertEqual(self.marked(alone), [])
        event = {"op": "chapter_gate", "event_id": "review-1", "chapter_id": "ch01", "action": "present",
                 "stage": "review", "content": "合成：审稿方案。", "source_ref": "合成展示#9", "teacher_return_id": "tr-1"}
        result = gate.apply(copy.deepcopy(payload), event, "syn-book")
        self.assertEqual(result["status"], "awaiting_confirmation")
        known = gate.status(payload, "ch01", store_dir=book.folder)
        self.assertEqual(self.marked(known), ["tr-1"])
        with gate.blob_context(book.folder):
            self.assertEqual(self.marked(gate.status(payload, "ch01")), ["tr-1"])
            with self.assertRaises(gate.GateError) as caught:
                gate.apply(copy.deepcopy(payload), event, "syn-book")
        self.assertEqual(caught.exception.code, "missing_blob")


class ReferenceShapedText(Base):
    def test_returned_text_written_as_a_reference_is_refused(self):
        for kind in KINDS:
            with self.subTest(store=kind):
                book = self.waiting(kind, compact=False, returns=())
                before = book.store.read_bytes()
                pointer = "[blob:sha256:%s chars:5 path:learning-blobs/x.txt]" % ("a" * 64)
                for text in (pointer, pointer + "\n"):
                    with self.assertRaises(loop.LoopError) as caught:
                        book.teacher_return("ch01", "tr-1", text)
                    self.assertEqual(caught.exception.code, "invalid_event")
                    self.assertIn("returned_text must be the teacher's words themselves", str(caught.exception))
                self.assertEqual(book.store.read_bytes(), before)
                code, status = book.cli("ch01")
                self.assertEqual((code, status["status"]), (0, "await_teacher_return"))

    def test_a_text_that_only_mentions_a_reference_is_the_teachers_words(self):
        book = self.waiting("markdown", compact=False, returns=())
        pointer = "[blob:sha256:%s chars:5 path:learning-blobs/x.txt]" % ("a" * 64)
        saved = book.teacher_return("ch01", "tr-1", "合成批注：记录里这一行 " + pointer + " 是什么意思？")
        self.assertEqual(saved["teacher_return_id"], "tr-1")
        code, status = book.cli("ch01")
        self.assertEqual(code, 0)
        self.assertNotIn("record_problems", status)


class Help(unittest.TestCase):
    def test_help_names_the_new_line(self):
        result = subprocess.run([sys.executable, "-I", "-B", str(SCRIPTS / "chapter_gate.py"), "status", "--help"],
                                capture_output=True, text=True, encoding="utf-8")
        self.assertEqual(result.returncode, 0)
        text = " ".join(result.stdout.split())
        self.assertIn("text_unreadable in valid_teacher_returns", text)
        self.assertIn("a file that is missing, changed or cannot be read", text)
        self.assertIn("a new review naming it is refused", text)


if __name__ == "__main__":
    unittest.main()
