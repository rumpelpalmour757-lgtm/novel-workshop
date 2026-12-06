"""r5.64: archive-chapters says which finished chapters it did not archive, and why.

archive-chapters archives a chapter only when the chapter gate reads it as finished without any note
(record_problems). A finished chapter whose record carries a note stayed in the store and appeared in no list of the
answer: not under archived_chapters, not under kept_finalized_chapters. Two kinds of note are known to do this: a
teacher return whose text file cannot be read (r5.63 wrote about that one), and a confirmation that does not say who
confirmed (records from before the identity fields; r5.63's notes did not mention it). And when the gate could not
read one chapter at all, the whole command stopped with the gate's sentence, which did not always say which chapter.

From r5.64 (learning_loop.py, not a locked file; nothing about which chapters are archived is changed):

- the answer carries skipped_chapters, only when a finished chapter was skipped: for each, the chapter id, a
  sentence in plain words from learning_loop.py, and the gate's own notes copied as they are;
- when a chapter cannot be read the command stops as before, with the same code (invalid_event) and exit status,
  and the message now begins with the chapter's id.

A confirmation that does not say who confirmed still keeps a chapter from being archived; this version only makes it
visible. The record without identity fields is made here by taking the two fields out of a record this version
wrote; no record written by the old version itself was at hand.

Run on Markdown and pure JSON stores with synthetic text, on this machine's platform; the scripts follow
--package-root (NW_PACKAGE_ROOT). Windows and macOS were not run here.
"""
import importlib.util
from pathlib import Path
import sys
import unittest

sys.dont_write_bytecode = True

ROOT = Path(__file__).resolve().parents[1]
spec = importlib.util.spec_from_file_location("r564_support_for_report",
                                              ROOT / "tests" / "test_r564_archive_generations.py")
support = importlib.util.module_from_spec(spec)
spec.loader.exec_module(support)
loop = support.loop
KINDS, sha = support.KINDS, support.sha

RETURNED = "合成教师批注：这一段可以再紧一点。" * 40
UNCHANGED_KEYS = ["after_bytes", "archived_chapters", "before_bytes", "history_dir", "kept_finalized_chapters",
                  "status", "version"]  # what r5.63 printed when nothing was archived
ARCHIVED_KEYS = sorted(UNCHANGED_KEYS + ["events_archived", "warnings"])  # and when something was


def gate_notes(store, chapter):
    code, status = support.gate_status(store, chapter)
    assert code == 0 and status["current_stage"] is None, status
    return status["record_problems"]


class Base(support.Base):
    def with_an_unreadable_return(self, kind, others=()):
        """ch01 finished with a teacher return whose text compact moved out; the file is then taken away."""
        store = self.store(kind, handoff="user_return")
        support.finish(store, "ch01", "a", teacher=RETURNED)
        for number, chapter in enumerate(others):
            support.finish(store, chapter, "o%d" % number, teacher=True)
        self.assertEqual(loop.compact_store(store)["status"], "compacted")
        (store.parent / "learning-blobs" / (sha(RETURNED)[:16] + ".txt")).unlink()
        return store

    def without_who_confirmed(self, kind, others=()):
        """ch01 finished; one confirmation then loses actor_role and mode, as in a record from before those fields."""
        store = self.store(kind)
        support.finish(store, "ch01", "a")
        for number, chapter in enumerate(others):
            support.finish(store, chapter, "o%d" % number)

        def before_the_identity_fields(held):
            item = next(item for item in held["data"]["chapter_confirmations"]["ch01"]["history"]
                        if item.get("stage") == "outline" and item.get("status") == "confirmed")
            del item["confirmation"]["actor_role"], item["confirmation"]["mode"]

        support.rewrite_store(store, before_the_identity_fields)
        return store


class SkippedChapters(Base):
    def test_a_finished_chapter_that_is_not_archived_is_listed_with_the_gates_own_notes(self):
        for kind in KINDS:
            for label, make, words in (("unreadable return", self.with_an_unreadable_return, "Teacher return"),
                                       ("no identity", self.without_who_confirmed, "actor_role")):
                with self.subTest(store=kind, note=label):
                    store = make(kind)
                    notes = gate_notes(store, "ch01")
                    self.assertEqual(len(notes), 1)
                    self.assertIn(words, notes[0])
                    before = support.tree(store.parent)
                    result = loop.archive_chapters(store, keep_recent=0)
                    # r5.63: the same answer without skipped_chapters; ch01 was in no list at all
                    self.assertEqual(sorted(result), sorted(UNCHANGED_KEYS + ["skipped_chapters"]))
                    self.assertEqual((result["status"], result["archived_chapters"],
                                      result["kept_finalized_chapters"]), ("unchanged", [], []))
                    self.assertEqual(len(result["skipped_chapters"]), 1)
                    skipped = result["skipped_chapters"][0]
                    self.assertEqual(sorted(skipped), ["chapter_id", "note", "reason", "record_problems"])
                    self.assertEqual((skipped["chapter_id"], skipped["reason"]), ("ch01", "record_problems"))
                    self.assertEqual(skipped["record_problems"], notes)  # the gate's sentences, word for word
                    self.assertIn("Finished, but not archived", skipped["note"])
                    self.assertEqual(support.tree(store.parent), before)  # nothing written, no folder made
                    self.assertFalse((store.parent / "learning-history").exists())

    def test_it_is_also_said_when_other_chapters_are_archived_and_it_does_not_count_as_kept(self):
        for kind in KINDS:
            for make in (self.with_an_unreadable_return, self.without_who_confirmed):
                with self.subTest(store=kind, made_by=make.__name__):
                    store = make(kind, others=("ch02", "ch03"))
                    result = loop.archive_chapters(store, keep_recent=1)
                    self.assertEqual(sorted(result), sorted(ARCHIVED_KEYS + ["skipped_chapters"]))
                    self.assertEqual((result["status"], result["archived_chapters"],
                                      result["kept_finalized_chapters"]), ("archived", ["ch02"], ["ch03"]))
                    self.assertEqual([item["chapter_id"] for item in result["skipped_chapters"]], ["ch01"])
                    held = support.records(store)
                    self.assertNotIn("archived", held["ch01"])
                    self.assertIs(held["ch02"]["archived"], True)
                    again = loop.archive_chapters(store, keep_recent=1)  # nothing left to archive: still said
                    self.assertEqual((again["status"], [item["chapter_id"] for item in again["skipped_chapters"]]),
                                     ("unchanged", ["ch01"]))

    def test_a_sound_store_answers_with_the_keys_r563_printed(self):
        for kind in KINDS:
            with self.subTest(store=kind):
                store = self.store(kind, ["ch01", "ch02"])
                support.finish(store, "ch03", "c", stages=support.STAGES[:3])  # being written: not a skipped chapter
                kept = loop.archive_chapters(store, keep_recent=2)
                self.assertEqual((sorted(kept), kept["kept_finalized_chapters"]), (UNCHANGED_KEYS, ["ch01", "ch02"]))
                done = loop.archive_chapters(store, keep_recent=1)
                self.assertEqual((sorted(done), done["archived_chapters"]), (ARCHIVED_KEYS, ["ch01"]))

    def test_through_the_command_line_the_exit_status_stays_0(self):
        store = self.without_who_confirmed("markdown", others=("ch02",))
        code, answer = support.cli("learning_loop.py", "archive-chapters", store, "--keep-recent", "0")
        self.assertEqual((code, answer["archived_chapters"]), (0, ["ch02"]), answer)
        self.assertEqual(answer["skipped_chapters"][0]["record_problems"], gate_notes(store, "ch01"))
        code, answer = support.cli("learning_loop.py", "archive-chapters", store, "--keep-recent", "0")
        self.assertEqual((code, answer["status"], answer["skipped_chapters"][0]["chapter_id"]),
                         (0, "unchanged", "ch01"), answer)

    def test_the_help_says_how_keep_recent_counts(self):
        result = support.subprocess.run([sys.executable, "-I", "-B", str(support.SCRIPTS / "learning_loop.py"),
                                         "archive-chapters", "--help"], capture_output=True, text=True,
                                        encoding="utf-8")
        self.assertEqual(result.returncode, 0)
        self.assertIn("in the order of their ids, not of when they were finished", " ".join(result.stdout.split()))


class AChapterThatCannotBeRead(Base):
    def test_the_command_stops_as_before_and_the_message_names_the_chapter(self):
        for kind in KINDS:
            for label in ("stage text changed", "history is not a list"):
                with self.subTest(store=kind, damage=label):
                    store = self.store(kind, ["ch01", "ch02", "ch03"])

                    def by_hand(held):
                        record = held["data"]["chapter_confirmations"]["ch02"]
                        if label == "stage text changed":
                            record["history"][0]["content"] = "合成：记录外头改过的字。"
                        else:
                            record["history"] = "合成：不是列表"

                    support.rewrite_store(store, by_hand)
                    code, error = support.gate_status(store, "ch02")
                    self.assertEqual((code, error["code"]), (2, "invalid_store"), error)
                    self.assertNotIn("ch02", error["message"])  # the gate's sentence does not name the chapter
                    before = support.tree(store.parent)
                    code, answer = support.cli("learning_loop.py", "archive-chapters", store, "--keep-recent", "0")
                    self.assertEqual((code, answer["status"], answer["code"]), (2, "error", "invalid_event"), answer)
                    self.assertTrue(answer["message"].startswith("Chapter ch02 cannot be read: " + error["message"]),
                                    answer["message"])
                    self.assertIn("nothing was archived or written", answer["message"])
                    self.assertEqual(support.tree(store.parent), before)
                    self.assertFalse((store.parent / "learning-history").exists())
                    with self.assertRaises(loop.LoopError) as caught:
                        loop.archive_chapters(store, keep_recent=0)
                    self.assertEqual(caught.exception.code, "invalid_event")


if __name__ == "__main__":
    unittest.main()
