"""r5.64: a run whose texts compact moved out can still be learned as a case.

learn copies the run's input text and final draft into the new case. After compact those two are references to
files under learning-blobs/. r5.63 copied the references themselves; the case then failed its own check ("hashes.before
does not match the text"), the event was refused, and no command could make the case from that run any more.

From r5.64 (learning_loop.py, not a locked file) learn reads both texts back from their files first and checks each
against the SHA-256 in its reference (the draft also against the hash the run keeps for it). The case holds the full
words, in the same shape as a case learned from a run that was never compacted. If a file is missing, cannot be read
or holds other bytes, learn is refused in plain words and nothing is written; the files are not repaired.

Run on Markdown and pure JSON stores with synthetic text, on this machine's platform; the scripts follow
--package-root (NW_PACKAGE_ROOT). Windows and macOS were not run here.
"""
import importlib.util
from pathlib import Path
import sys
import unittest

sys.dont_write_bytecode = True

ROOT = Path(__file__).resolve().parents[1]
spec = importlib.util.spec_from_file_location("r564_support_for_learn",
                                              ROOT / "tests" / "test_r564_archive_generations.py")
support = importlib.util.module_from_spec(spec)
spec.loader.exec_module(support)
loop = support.loop
KINDS, AUTHOR, sha = support.KINDS, support.AUTHOR, support.sha

INPUT = "合成原文：他把伞靠在门边，没有说话。" * 30
DRAFT = "合成初稿：他把伞靠在门边。“雨大，你先进来。”" * 30
TEACHER = {"name": "合成教师", "role": "teacher", "mode": "independent_agent", "context_id": "t"}
STEPS = (
    ("start", dict(task="dialogue_revision", tags=["回应"], group_id="g-A", input_text=INPUT, source_ref="合成#A",
                   constraints=["合成约束"])),
    ("plan", dict(applications=[], checks=["合成"])),
    ("draft", dict(text=DRAFT, source_ref="合成#d", actor={"name": "合成写作者", "context_id": "w1"})),
    ("review", dict(review_id="t1", draft_sha256=sha(DRAFT), reviewer=TEACHER, verdict="pass", findings=[],
                    source_ref="合成#t1")),
    ("finish", dict(draft_sha256=sha(DRAFT))),
)
LEARN = dict(case_id="case-A", why="合成依据。", when=["合成条件"], decisions=["照改"], **{"except": []})


def run(store, compact_after=None):
    """The run up to finish; compact right after the named step."""
    for name, fields in STEPS:
        support.op(store, name, event_id="A-" + name, run_id="A", **fields)
        if name == compact_after:
            result = loop.compact_store(store)
            assert result["status"] == "compacted" and result["fields_compacted"] >= 1, result


def learn(store, **more):
    return support.op(store, "learn", event_id="A-learn", run_id="A", **{**LEARN, **more})


class LearnAfterCompact(support.Base):
    def test_the_case_is_made_with_the_full_texts_whenever_compact_ran(self):
        for kind in KINDS:
            plain = self.store(kind, learning=True)
            run(plain)
            learn(plain)
            expected = support.data(plain)["demonstrations"]["case-A"]
            self.assertEqual((expected["before"], expected["after"]), (INPUT, DRAFT))
            for after in ("start", "draft", "review", "finish"):
                with self.subTest(store=kind, compact_after=after):
                    store = self.store(kind, learning=True)
                    run(store, compact_after=after)
                    held = support.data(store)["learning_runs"]["A"]
                    self.assertTrue(loop.BLOB_REF_RE.match(held["input_text"]))
                    if after != "start":
                        self.assertTrue(loop.BLOB_REF_RE.match(held["drafts"][-1]["text"]))
                    result = learn(store)  # r5.63: refused, "hashes.before does not match the text"
                    self.assertEqual(result["status"], "saved")
                    case = support.data(store)["demonstrations"]["case-A"]
                    self.assertEqual(case, expected)  # the same case as from the run that was never compacted
                    self.assertEqual(case["hashes"], {"before": sha(INPUT), "after": sha(DRAFT)})
                    accepted = support.op(store, "case_accept", event_id="A-accept", case_id="case-A",
                                          case_sha256=sha(DRAFT), quote="采纳当前稿。", source_ref="合成对话#A", **AUTHOR)
                    self.assertEqual(accepted["status"], "saved")
                    self.assertEqual(support.data(store)["demonstrations"]["case-A"]["status"], "author_accepted")
                    exported = loop.export_samples(store)
                    sample = next(item for item in exported["records"] if item["record_type"] == "demonstration")
                    self.assertEqual((sample["before"], sample["after"]), (INPUT, DRAFT))

    def test_through_the_command_line(self):
        store = self.store("markdown", learning=True)
        run(store, compact_after="finish")
        event = self.dir / "learn.json"
        event.write_bytes(support.json.dumps({"event_id": "A-learn", "op": "learn", "run_id": "A", **LEARN},
                                             ensure_ascii=False).encode("utf-8"))
        version = loop.read_store(store)[1]
        code, answer = support.cli("learning_loop.py", "apply", store, event, "--project-id", support.PROJECT,
                                   "--if-version", version)
        self.assertEqual((code, answer.get("status")), (0, "saved"), answer)
        self.assertEqual(support.data(store)["demonstrations"]["case-A"]["after"], DRAFT)

    def test_a_file_that_is_missing_or_holds_other_bytes_is_a_plain_refusal_and_nothing_is_written(self):
        for kind in KINDS:
            for which, text in (("input text", INPUT), ("final draft", DRAFT)):
                for damage in ("missing", "other bytes", "not text"):
                    with self.subTest(store=kind, text=which, file=damage):
                        store = self.store(kind, learning=True)
                        run(store, compact_after="finish")
                        blob = store.parent / "learning-blobs" / (sha(text)[:16] + ".txt")
                        self.assertEqual(blob.read_bytes(), text.encode("utf-8"))
                        if damage == "missing":
                            blob.unlink()
                        elif damage == "other bytes":
                            blob.write_bytes("合成：别的字。".encode("utf-8"))
                        else:
                            blob.write_bytes(b"\xff\xfe\x00")
                        before = support.tree(store.parent)
                        with self.assertRaises(loop.LoopError) as caught:
                            learn(store)
                        self.assertEqual(caught.exception.code, "missing_blob")
                        message = str(caught.exception)
                        self.assertIn("the run's " + which, message)
                        self.assertIn("learning-blobs/" + blob.name, message)
                        self.assertIn("is missing, cannot be read, or its bytes differ", message)
                        self.assertIn("nothing was written", message)
                        self.assertEqual(support.tree(store.parent), before)
                        self.assertNotIn("case-A", support.data(store)["demonstrations"])
                        # put back, the same event is taken
                        blob.write_bytes(text.encode("utf-8"))
                        self.assertEqual(learn(store)["status"], "saved")

    def test_a_reference_that_names_another_text_than_the_draft_hash_is_refused(self):
        store = self.store("json", learning=True)
        run(store, compact_after="finish")
        other, _ = loop._write_blob(store.parent / "learning-blobs", store.parent, "合成：另一段足够长的文字。" * 40)

        def point_elsewhere(held):
            held["data"]["learning_runs"]["A"]["drafts"][-1]["text"] = other

        support.rewrite_store(store, point_elsewhere)
        before = store.read_bytes()
        with self.assertRaises(loop.LoopError) as caught:
            learn(store)
        self.assertEqual(caught.exception.code, "missing_blob")
        self.assertIn("is not the one the run keeps for this text", str(caught.exception))
        self.assertEqual(store.read_bytes(), before)


REJECTED = "合成稿乙：他推门进来，没有说话。" * 40
SECOND = "合成稿丙：他推门进来。“雨大。”" * 40
AUTHOR_REVIEWER = {"name": "合成作者", "role": "author", "mode": "human", "context_id": "au"}


class AnAuthorObjectionToTheInputText(support.Base):
    """Run A's draft is a text the author sent back, and the objection stays open. Run B starts from that very text
    and ends on a teacher's pass. Without compact B finishes as author_objection_open and learn makes a candidate
    that names A/au1: a teacher's pass does not answer the author. compact turns B's input text into a reference;
    demonstration_memory.py hashed the reference itself, the link to the objection was lost, and from r5.64 (learn
    after compact no longer refused) the case would have been written as teacher_approved. The SHA-256 named in the
    reference is now used, so finish and learn give what they give without compact."""

    def flow(self, kind, compact_at):
        store = self.store(kind, learning=True)

        def send(name, run_id, **fields):
            return support.op(store, name, event_id="%s-%s" % (run_id, name), run_id=run_id, **fields)

        send("start", "A", task="dialogue_revision", tags=["回应"], group_id="g-A", input_text=INPUT,
             source_ref="合成#A", constraints=["合成约束"])
        send("plan", "A", applications=[], checks=["合成"])
        send("draft", "A", text=REJECTED, source_ref="合成#d", actor={"name": "合成写作者", "context_id": "w1"})
        send("review", "A", review_id="au1", draft_sha256=sha(REJECTED), reviewer=AUTHOR_REVIEWER, verdict="revise",
             findings=[{"id": "f1", "issue": "合成：作者不认这一稿。", "evidence": "合成证据", "scope": "全篇"}],
             source_ref="合成#au1")
        send("start", "B", task="dialogue_revision", tags=["回应"], group_id="g-B", input_text=REJECTED,
             source_ref="合成#B", constraints=["合成约束"])
        send("plan", "B", applications=[], checks=["合成"])
        send("draft", "B", text=SECOND, source_ref="合成#d2", actor={"name": "合成写作者", "context_id": "w1"})
        send("review", "B", review_id="t1", draft_sha256=sha(SECOND), reviewer=TEACHER, verdict="pass", findings=[],
             source_ref="合成#t1")
        if compact_at == "before finish":
            self.assertGreaterEqual(loop.compact_store(store)["fields_compacted"], 1)
        finished = send("finish", "B", draft_sha256=sha(SECOND))
        if compact_at == "after finish":
            self.assertGreaterEqual(loop.compact_store(store)["fields_compacted"], 1)
        if compact_at != "never":
            self.assertTrue(loop.BLOB_REF_RE.match(support.data(store)["learning_runs"]["B"]["input_text"]))
        learned = send("learn", "B", **{**LEARN, "case_id": "case-B"})
        held = support.data(store)
        return finished, learned, held["learning_runs"]["B"]["completion"], held["demonstrations"]["case-B"]

    def test_the_objection_still_counts_after_compact(self):
        for kind in KINDS:
            _, _, _, expected = self.flow(kind, "never")
            for compact_at in ("before finish", "after finish"):
                with self.subTest(store=kind, compact=compact_at):
                    finished, learned, completion, case = self.flow(kind, compact_at)
                    self.assertEqual(finished.get("earlier_author_objections"), ["A/au1"])
                    self.assertEqual(completion, "author_objection_open")
                    self.assertEqual(learned.get("earlier_author_objections"), ["A/au1"])
                    self.assertEqual(case["status"], "candidate")  # not teacher_approved
                    self.assertEqual(case["source"]["earlier_author_objections"], ["A/au1"])
                    self.assertEqual(case["before"], REJECTED)
                    self.assertEqual(case, expected)


if __name__ == "__main__":
    unittest.main()
