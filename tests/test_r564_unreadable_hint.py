"""r5.64: what status says about an unreadable teacher return once the chapter is reviewed by the host.

r5.63 lists a teacher return whose text can no longer be read under record_problems and tells what to do: restore
the file, or record the teacher's text again with a new teacher_return. When the author then says that this chapter
is not taken to a teacher any more (chapter_policy, teacher_handoff "host"), the line stays until review is
presented, and its second half names a step this chapter no longer takes: a new teacher_return is refused there.

Changing the line needs an edit to chapter_gate.py, a locked file. The author decided on 2026-12-05 that r5.64 does
not edit it. So the line is as r5.63 wrote it, the pages say what to do instead, and this file pins what the scripts
do today, so that the pages cannot drift from them:

1. after the change to host the line is still there, word for word as before the change; status exits 0;
2. a new teacher_return for that chapter is refused and nothing is written;
3. review presented without a return is saved, and from then on the line is gone;
4. the chapter can then be finished and archived, and the output of archive-chapters has no skipped_chapters.

Run on Markdown stores and on pure JSON stores, with synthetic text. The scripts follow --package-root
(NW_PACKAGE_ROOT). These tests show what the gate reports and refuses; they say nothing about writing.
"""
import importlib.util
from pathlib import Path
import sys
import unittest

sys.dont_write_bytecode = True

ROOT = Path(__file__).resolve().parents[1]

spec = importlib.util.spec_from_file_location("r564_hint_reads_r563_text",
                                              ROOT / "tests" / "test_r563_teacher_return_text.py")
r563 = importlib.util.module_from_spec(spec)
spec.loader.exec_module(r563)
loop, gate = r563.loop, r563.gate

R563_HINT = ("Restore the file from a backup, or have the author bring the teacher's text again, record it with a new "
             "action:teacher_return and present review with that one.")


class TheHintAfterTheChapterGoesToTheHost(r563.Base):
    def lost(self, kind):
        """ch01 waits for review; its only teacher return was compacted and the file is gone."""
        book = self.waiting(kind)
        book.blob_of("ch01", "tr-1").unlink()
        return book

    def to_host(self, book):
        return book.send(event_id="pol-host", chapter_id="ch01", action="chapter_policy", teacher_handoff="host",
                         author_quote="合成：这一章不交教师了。", source_ref="合成消息#host", **r563.AUTHOR)

    def test_the_line_stays_as_it_was_until_review_is_presented(self):
        for kind in r563.KINDS:
            with self.subTest(kind=kind):
                book = self.lost(kind)
                code, before = book.cli("ch01")
                self.assertEqual(code, 0)
                self.assertEqual(len(before["record_problems"]), 1)
                self.assertIn("tr-1", before["record_problems"][0])
                self.assertIn(R563_HINT, before["record_problems"][0])
                self.to_host(book)
                code, after = book.cli("ch01")
                self.assertEqual(code, 0)
                self.assertEqual(after["workflow_policy"]["teacher_handoff"], "host")
                self.assertEqual(after["record_problems"], before["record_problems"])
                self.assertEqual([item.get("text_unreadable") for item in after["valid_teacher_returns"]], [True])

    def test_a_new_teacher_return_is_refused_there_and_nothing_is_written(self):
        for kind in r563.KINDS:
            with self.subTest(kind=kind):
                book = self.lost(kind)
                self.to_host(book)
                stored = book.store.read_bytes()
                with self.assertRaises((loop.LoopError, gate.GateError)) as caught:
                    book.teacher_return("ch01", "tr-2", r563.RETURNED_AGAIN)
                self.assertIn("chapter_policy", str(caught.exception))
                self.assertEqual(book.store.read_bytes(), stored)

    def test_review_without_a_return_is_saved_and_the_line_goes(self):
        for kind in r563.KINDS:
            with self.subTest(kind=kind):
                book = self.lost(kind)
                self.to_host(book)
                shown = book.present("ch01", "review")
                code, status = book.cli("ch01")
                self.assertEqual(code, 0)
                self.assertEqual((status["current_stage"], status["next_action"]), ("review", "confirm"))
                self.assertNotIn("record_problems", status)
                book.confirm("ch01", "review", shown)
                book.through("ch01", r563.STAGES[5:])
                code, status = book.cli("ch01")
                self.assertEqual(code, 0)
                self.assertIsNone(status["current_stage"])
                self.assertNotIn("record_problems", status)
                result = loop.archive_chapters(book.store, keep_recent=0)
                self.assertEqual(result["archived_chapters"], ["ch01"])
                self.assertNotIn("skipped_chapters", result)
                self.assertEqual(book.cli("ch01")[0], 0)


if __name__ == "__main__":
    unittest.main()
