"""r5.66: faults a review found in the new scripts before they were published, each with the case that showed it.

Write-back (chapter_state.py commit): a lasting state the new chapter repeats stays lasting; the story time of the
claims file wins over the ledger's; facts of a version that was taken back do not count again on their own; claims of a
chapter registered before are named instead of passed over; a refusal names the chapter, file and claim it is about;
two commits at the same moment never lose one; nothing old in the ledger is changed, moved or dropped.
State card and views: an answer only the author has given is marked wherever it is listed; threads carry what is
recorded about them; a lasting "does not know" stays on the list; names that are not in the ledger are said; a line
break in a value makes no line of its own.
Checks: scan-chapter --strict sees open punctuation errors with --original too, takes a scanner without a result for
not passed, and lists hits that rest on a count or a length alone without judging by them; repetition is found without
an end mark, dividers are no repetition, wrong rules files end with exit 2.
dialogue_lines.py: 夫人道了谢 is not a speech tag. style_cards.py: a chapter given twice in the config is refused, a
chapter card that does not go with the book's fixed base card is said.
Material is invented test data, not literary judgment.
"""
import contextlib
import json
import os
from pathlib import Path
import subprocess
import sys
import tempfile
import time
import unittest
from unittest import mock

sys.dont_write_bytecode = True
HERE = Path(__file__).resolve().parent
if str(HERE) not in sys.path:
    sys.path.insert(0, str(HERE))
import _here  # noqa: E402
import test_r566_state_and_checks as base  # noqa: E402

SKILL = base.SKILL
SCRIPTS = base.SCRIPTS
STATE, STATS, CLI, GUARD = base.STATE, base.STATS, base.CLI, base.GUARD
DIALOGUE, CARDS = SCRIPTS / "dialogue_lines.py", SCRIPTS / "style_cards.py"
REFERENCES = SKILL / "references"
CH1, CH2, CH3, DECIDED = base.CH1, base.CH2, base.CH3, base.DECIDED
AUTHOR = "作者 2026-12-23 在对话里定的"


def here(script, *args):
    """(exit code, the JSON or text printed) of the script run in this process."""
    code, out, err = _here.run_main(script, args, HERE)
    try:
        return code, json.loads(out)
    except ValueError:
        return code, out or err


class BookCase(unittest.TestCase):
    def setUp(self):
        self.tmp = tempfile.TemporaryDirectory()
        self.addCleanup(self.tmp.cleanup)
        self.book = base.Book(self.tmp.name)

    def read(self):
        return json.loads(self.book.ledger.read_bytes().decode("utf-8"))

    def change(self, edit):
        data = self.read()
        edit(data)
        self.book.write(self.book.ledger, data)

    def add(self, *facts):
        self.change(lambda data: data["facts"].extend(facts))

    def claims2(self, *claims, story_time="D2", **extra):
        self.book.claims_for(2, "第02章.md", CH2, list(claims), story_time=story_time)
        if extra:
            data = json.loads(self.book.claims.read_bytes().decode("utf-8"))
            data.update(extra)
            self.book.write(self.book.claims, data)

    def commit(self, *extra, claims=None, said="第二章就这样，采纳", sha=None):
        return here(STATE, "commit", self.book.ledger, claims or self.book.claims, "--chapters-dir", self.book.chapters,
                    "--expect-ledger-sha256", sha or self.book.ledger_sha(), "--author-said", said, *extra)

    def open_items(self, claims=None):
        code, report = here(GUARD, "check", self.book.ledger, claims or self.book.claims, "--chapters-dir",
                            self.book.chapters)
        return [item["id"] for item in report["review_items"]]

    def commit_all(self, *extra, claims=None):
        items = self.open_items(claims)
        return self.commit(*(["--decided", *items] if items else []), *extra, claims=claims)

    def card(self, chapter, *extra):
        code, report = here(STATE, "card", self.book.ledger, "--chapter", chapter, *extra)
        self.assertEqual(code, 0, report)
        return report

    def views(self, *extra):
        code, report = here(STATE, "views", self.book.ledger, *extra)
        self.assertEqual(code, 0, report)
        return report

    def assertRefused(self, code, result, before=None):
        self.assertEqual((result[0], result[1].get("code")), (1, code), result[1])
        if before is not None:
            self.assertEqual(self.book.ledger.read_bytes(), before)
        return result[1]


HAND = {"id": "C-02-03", "entity": "person:林岚", "attribute": "injury.左手", "value": "骨裂",
        "basis": "text_statement", "quote": "林岚用右手推开门"}


class WhatCommitWrites(BookCase):
    def test_a_lasting_state_repeated_by_the_chapter_stays_lasting(self):
        self.claims2(HAND)
        code, report = self.commit_all()
        self.assertEqual((code, report["status"], report["persist_ended"]), (0, "saved", []), report)
        self.assertIs(self.read()["facts"][-1]["persist"], True)
        states = [(p["entity"], p["chapter"]) for p in self.card(3)["persistent_states"]]
        self.assertEqual(states, [("person:林岚", 2)])
        # and the check of chapter 3 goes on asking about the hand
        self.book.claims_for(3, "第03章.md", CH3 + "林岚提起木箱。\n", [], path=self.book.root / "c3.json")
        (self.book.chapters / "第03章.md").write_bytes((CH3 + "林岚提起木箱。\n").encode("utf-8"))
        self.assertEqual(self.open_items(self.book.root / "c3.json"), ["W-F-02-03"])

    def test_a_lasting_state_with_a_new_value_is_named_and_can_be_kept_on(self):
        changed = dict(HAND, value="骨裂，已上夹板", change=True)
        self.claims2(changed)
        code, report = self.commit_all("--dry-run")
        self.assertEqual(report["persist_ended"],
                         [{"fact": "F-01-02", "was": "骨裂", "now": "骨裂，已上夹板", "claim": "C-02-03"}], report)
        self.claims2(dict(changed, persist=True))
        code, report = self.commit_all()
        self.assertEqual((code, report["persist_ended"]), (0, []), report)
        self.assertEqual([p["value"] for p in self.card(3)["persistent_states"]], ["骨裂，已上夹板"])

    def test_knowledge_marked_lasting_never_ends_and_is_not_said_to(self):
        self.change(lambda d: d["facts"][4].update(persist=True))  # F-01-05: 林岚 knows about 周远
        self.claims2({"id": "C-02-04", "entity": "person:周远", "attribute": "known_by.林岚", "value": "未知",
                      "basis": "text_statement", "quote": "林岚用右手推开门", "time": "D2 09:00", "change": True})
        code, report = self.commit_all()
        self.assertEqual((code, report.get("persist_ended")), (0, []), report)
        self.assertIn(("known_by.林岚", "未知"), [(p["attribute"], p["value"]) for p in self.card(3)["persistent_states"]])

    def test_the_story_time_of_the_claims_wins_and_both_entries_are_shown(self):
        self.change(lambda d: d["chapters"].update({"2": {"status": "candidate", "story_time": "D9", "note": "章纲"}}))
        code, report = self.commit(*DECIDED)
        self.assertEqual((code, report["chapter_entry"]["story_time"]), (0, "D2"), report)
        self.assertEqual(report["chapter_entry_before"]["story_time"], "D9")
        self.assertEqual((self.read()["chapters"]["2"]["story_time"], self.read()["chapters"]["2"]["note"]), ("D2", "章纲"))

    def test_the_time_and_the_links_of_a_claim_are_written(self):
        self.claims2(dict(HAND, time="D2 09:30"),
                     {"id": "C-02-05", "entity": "item:铜匣", "attribute": "holder", "value": "周远",
                      "basis": "witnessed_action", "quote": "周远把铜匣锁进柜子", "depends_on": ["C-02-03", "F-01-01"]})
        code, report = self.commit_all()
        self.assertEqual(code, 0, report)
        hand, holder = self.read()["facts"][-2:]
        self.assertEqual((hand["id"], hand["time"]), ("F-02-03", "D2 09:30"))
        self.assertEqual(holder["depends_on"], ["F-02-03", "F-01-01"])  # the claim's id became the fact's id

    def test_nothing_that_was_in_the_ledger_is_changed_moved_or_dropped(self):
        self.change(lambda d: (d.update(book="样书", note="作者写的"), d["facts"][0].update(note="作者写的", extra=[1, 2]),
                               d["chapters"]["1"].update(note="作者写的"),
                               d["chapters"].update({"7": {"status": "plan", "story_time": "D30"}}),
                               d["entities"]["item:铜匣"].update(colour="旧铜色")))
        before = self.read()
        code, report = self.commit(*DECIDED)
        self.assertEqual(code, 0, report)
        after = self.read()
        self.assertEqual(after["facts"][:len(before["facts"])], before["facts"])
        self.assertEqual(len(after["facts"]), len(before["facts"]) + 2)
        self.assertEqual({k: v for k, v in after["chapters"].items() if k != "2"}, before["chapters"])
        self.assertEqual({k: v for k, v in after.items() if k not in ("facts", "chapters")},
                         {k: v for k, v in before.items() if k not in ("facts", "chapters")})
        self.assertEqual(list(after), list(before))

    def test_a_quote_over_two_lines_is_one_line_in_the_source(self):
        text = "周远把铜匣\n锁进柜子。\n"
        (self.book.chapters / "第02章.md").write_bytes(text.encode("utf-8"))
        self.book.claims_for(2, "第02章.md", text, [
            {"id": "C-02-01", "entity": "item:铜匣", "attribute": "location", "value": "柜子", "basis": "witnessed_action",
             "quote": "周远把铜匣\n锁进柜子", "change": True}])
        code, report = self.commit_all()
        self.assertEqual(code, 0, report)
        self.assertEqual(self.read()["facts"][-1]["source"], "第02章.md 第1行：周远把铜匣／锁进柜子")

    @unittest.skipUnless(os.name == "posix", "file modes")
    def test_the_file_mode_of_the_ledger_is_kept(self):
        os.chmod(self.book.ledger, 0o664)
        self.assertEqual(self.commit(*DECIDED)[0], 0)
        self.assertEqual(self.book.ledger.stat().st_mode & 0o777, 0o664)

    def test_no_working_file_is_left_beside_the_ledger(self):
        for step in (("--dry-run", *DECIDED), (), DECIDED):  # listed only, refused, saved
            self.commit(*step)
            names = sorted(p.name for p in self.book.root.iterdir() if p.is_file())
            self.assertEqual(names, [".ledger.json.lock", "claims.json", "ledger.json"], step)


class WhatCommitRefuses(BookCase):
    def test_facts_of_a_version_that_was_taken_back(self):
        self.change(lambda d: d["chapters"].update({"2": {"status": "candidate", "file": "第02章-旧.md", "sha256": "0" * 64}}))
        self.add({"id": "F-02-01", "entity": "person:韩冯", "attribute": "location", "value": "码头", "chapter": 2,
                  "layer": "accepted", "basis": "text_statement", "source": "第02章-旧.md 第4行"})
        before = self.book.ledger.read_bytes()
        report = self.assertRefused("facts_of_an_earlier_version", self.commit(*DECIDED), before)
        self.assertEqual(report["facts"], ["F-02-01"])
        self.change(lambda d: d["facts"][-1].update(layer="abandoned"))  # what the author decides about it
        self.assertEqual(self.commit(*DECIDED)[0], 0)

    def test_a_chapter_registered_under_another_file_name(self):
        self.assertEqual(self.commit(*DECIDED)[0], 0)
        (self.book.chapters / "第02章.md").rename(self.book.chapters / "第02章-定稿.md")
        self.book.claims_for(2, "第02章-定稿.md", CH2, [], story_time="D2")
        report = self.assertRefused("registered_under_another_name", self.commit(), self.book.ledger.read_bytes())
        self.assertIn("第02章.md", report["message"])

    def test_claims_of_a_chapter_registered_before_are_named_and_not_passed_over(self):
        self.change(lambda d: d["chapters"].update({"2": {"status": "accepted", "file": "第02章.md",
                                                          "sha256": base.sha(CH2.encode("utf-8"))}}))
        report = self.assertRefused("claims_not_in_ledger", self.commit(*DECIDED), self.book.ledger.read_bytes())
        self.assertEqual(report["claims"], ["C-02-01", "C-02-02"])

    def test_an_earlier_chapter_that_changed_is_named(self):
        (self.book.chapters / "第01章.md").write_bytes((CH1 + "雨停了。\n").encode("utf-8"))
        report = self.assertRefused("check_failed", self.commit(*DECIDED), self.book.ledger.read_bytes())
        self.assertEqual(report["check_status"], "LEDGER_PROBLEMS")
        self.assertEqual([(c["chapter"], c["file"]) for c in report["chapter_files"]], [(1, "第01章.md")])
        (self.book.chapters / "第01章.md").unlink()
        report = self.assertRefused("check_failed", self.commit(*DECIDED))
        self.assertEqual([(c["chapter"], c["file"]) for c in report["chapter_files"]], [(1, "第01章.md")])

    def test_a_chapter_edited_after_its_claims_were_written(self):
        (self.book.chapters / "第02章.md").write_bytes((CH2 + "雨停了。\n").encode("utf-8"))
        report = self.assertRefused("check_failed", self.commit(*DECIDED), self.book.ledger.read_bytes())
        self.assertEqual(report["check_status"], "STALE")
        self.assertEqual(report["candidate"]["declared_sha256"], base.sha(CH2.encode("utf-8")))

    def test_a_ledger_that_would_get_new_problems(self):
        state = _here.load(STATE)
        before = self.book.ledger.read_bytes()
        answers = iter([(set(), None), ({"a problem that was not there"}, None)])
        with mock.patch.object(state, "_status_problems", lambda *_: next(answers)):
            self.assertRefused("would_add_ledger_problems", self.commit(*DECIDED), before)

    def test_a_ledger_saved_by_another_program_while_commit_works(self):
        state = _here.load(STATE)
        check = state.fact_guard.check

        def saved_meanwhile(*args, **kwargs):
            self.change(lambda d: d.update(note="另一个程序刚存的"))
            return check(*args, **kwargs)
        with mock.patch.object(state.fact_guard, "check", saved_meanwhile):
            self.assertRefused("stale_ledger", self.commit(*DECIDED))
        self.assertEqual((self.read()["note"], "2" in self.read()["chapters"]), ("另一个程序刚存的", False))

    def test_wrong_input_ends_with_exit_2_and_writes_nothing(self):
        def attempt(name, edit=lambda d: None, claims=None, said="采纳"):
            with self.subTest(name), tempfile.TemporaryDirectory() as folder:
                self.book = base.Book(folder)
                self.change(edit)
                if claims is not None:
                    self.claims2(*claims)
                before = self.book.ledger.read_bytes()
                code, report = self.commit(*(DECIDED if claims is None else ()), said=said)
                self.assertEqual((code, report["status"]), (2, "INPUT_ERROR"), report)
                self.assertEqual(self.book.ledger.read_bytes(), before)
        attempt("the author has said nothing", said="  ")
        attempt("a chapter entry that is no object", lambda d: d["chapters"].update({"3": "候选"}))
        attempt("chapters is a list", lambda d: d.update(chapters=[]))
        attempt("the chapter stands there as 02", lambda d: d["chapters"].update({"02": {"status": "plan"}}))
        for links in ("F-01-02", None, 3, [1]):
            attempt("depends_on %r" % (links,), claims=[dict(HAND, depends_on=links)])

    def test_a_ledger_that_is_not_there_leaves_no_file_behind(self):
        before = sorted(self.book.root.rglob("*"))
        self.assertTrue(before)
        code, report = here(STATE, "commit", self.book.root / "没有这份账本.json", self.book.claims, "--chapters-dir",
                            self.book.chapters, "--expect-ledger-sha256", "0" * 64, "--author-said", "采纳")
        self.assertEqual((code, sorted(self.book.root.rglob("*"))), (2, before), report)

    def test_a_number_json_cannot_hold_is_not_written(self):
        raw = self.book.ledger.read_bytes().replace(b'"value": "\xe5\x9f\x8b\xe4\xb8\x8b"', b'"value": 9e999', 1)
        self.assertIn(b"9e999", raw)
        self.book.ledger.write_bytes(raw)
        code, report = self.commit(*DECIDED)
        self.assertEqual((code, self.book.ledger.read_bytes()), (2, raw), report)

    def test_both_ways_to_name_decided_items(self):
        ids = [i for i in DECIDED if i != "--decided"]
        for form in (("--decided", *ids), DECIDED, ("--decided", ids[0], "--decided", *ids[1:])):
            code, report = self.commit("--dry-run", *form)
            self.assertEqual((code, report.get("decided")), (0, ids), report)


class TwoCommitsAtOnce(BookCase):
    def test_the_ledger_is_read_and_written_only_while_the_lock_is_held(self):
        """The next test needs two commands to meet, which they do not always do; this one does not go by the clock."""
        module = _here.load(STATE)
        lock, write, held, seen = module._state._locked, module._plat.atomic_write_bytes, [], []

        @contextlib.contextmanager
        def locked(path, *args, **kwargs):
            with lock(path, *args, **kwargs):
                held.append(path)
                try:
                    yield
                finally:
                    held.pop()

        def written(path, payload):
            seen.append(("write", bool(held)))
            return write(path, payload)

        def status(path, chapters_dir, real=module._status_problems):
            seen.append(("read", bool(held)))
            return real(path, chapters_dir)
        with mock.patch.object(module._state, "_locked", locked), mock.patch.object(module._plat, "atomic_write_bytes", written), \
                mock.patch.object(module, "_status_problems", status):
            report = module.commit(self.book.ledger, self.book.claims, self.book.chapters, self.book.ledger_sha(), "采纳",
                                   [i for i in DECIDED if i != "--decided"])
        self.assertEqual((report["status"], held, seen), ("saved", [], [("read", True), ("read", True), ("write", True)]))

    def test_one_is_saved_and_the_other_is_told_the_ledger_changed(self):
        self.book.claims_for(3, "第03章.md", CH3, [
            {"id": "C-03-01", "entity": "person:韩冯", "attribute": "location", "value": "柜子边", "basis": "text_statement",
             "quote": "柜子里的铜匣还在"}], path=self.book.root / "claims3.json")
        second = self.book.root / "claims3.json"
        decided3 = self.open_items(second)
        start = self.book.ledger.read_bytes()
        for _ in range(4):
            self.book.ledger.write_bytes(start)
            commands = [[sys.executable, "-I", "-B", str(STATE), "commit", str(self.book.ledger), str(claims),
                         "--chapters-dir", str(self.book.chapters), "--expect-ledger-sha256", base.sha(start),
                         "--author-said", "采纳", "--decided", *ids]
                        for claims, ids in ((self.book.claims, [i for i in DECIDED if i != "--decided"]), (second, decided3))]
            running = [subprocess.Popen(c, stdout=subprocess.PIPE, stderr=subprocess.PIPE) for c in commands]
            answers = [json.loads(p.communicate(timeout=60)[0].decode("utf-8")) for p in running]
            self.assertEqual(sorted(a.get("code") or a["status"] for a in answers), ["saved", "stale_ledger"], answers)
            saved = next(a["chapter"] for a in answers if a["status"] == "saved")
            self.assertEqual(set(self.read()["chapters"]), {"1", str(saved)})


def truth(fid, entity, attribute, value, chapter=1):
    return {"id": fid, "entity": entity, "attribute": attribute, "value": value, "chapter": chapter,
            "layer": "author_confirmed", "basis": "author_confirmed", "source": AUTHOR}


def told(fid, entity, attribute, value, chapter=1, **extra):
    return dict({"id": fid, "entity": entity, "attribute": attribute, "value": value, "chapter": chapter,
                 "layer": "accepted", "basis": "text_statement", "source": "第%02d章.md 第1行" % chapter}, **extra)


class WhatTheCardAndTheViewsSay(BookCase):
    MARK = "【作者确认，正文还没写到】"

    def test_an_answer_only_the_author_has_given_is_marked_wherever_it_is_listed(self):
        self.add(truth("A-01", "person:韩冯", "secret_job", "密探"))
        for text in (self.card(2, "--format", "text"), self.views()):
            self.assertIn("- %ssecret_job：密探（第 1 章；%s）" % (self.MARK, AUTHOR), text)
        state = next(e for e in self.card(2)["entities"] if e["entity"] == "person:韩冯")["state"]
        self.assertEqual([(r["layer"], r["in_text"]) for r in state], [("author_confirmed", False)])
        # The same answer in an accepted chapter: nothing left to mark.
        self.add(told("F-01-20", "person:韩冯", "secret_job", "密探"), truth("A-02", "person:韩冯", "secret_job", "密探"))
        self.assertNotIn(self.MARK, self.card(2, "--format", "text") + self.views())

    def test_a_thread_carries_its_answer_and_who_knows_it(self):
        self.add(truth("A-01", "thread:黑伞", "owner", "林岚的师父"),
                 told("F-01-20", "thread:黑伞", "known_by.周远", True), told("F-01-21", "thread:黑伞", "known_by.读者", False),
                 told("F-01-22", "thread:黑伞", "condition", "伞骨断了", persist=True))
        card = self.card(2)
        secret = next(s for s in card["secrets"] if s["entity"] == "thread:黑伞")
        self.assertEqual([(r["attribute"], r["in_text"]) for r in secret["author_truth"]], [("owner", False)])
        self.assertEqual([r["person"] for r in secret["characters_know"]], ["周远"])
        self.assertIn(("thread:黑伞", "condition"), [(p["entity"], p["attribute"]) for p in card["persistent_states"]])
        for text in (self.card(2, "--format", "text"), self.views()):
            for words in ("owner：林岚的师父", "周远 知道：true", "读者已知：false", "【持续】condition：伞骨断了"):
                self.assertIn(words, text)

    def test_a_lasting_state_that_says_no_or_unknown_stays_on_the_list(self):
        self.add(told("F-01-20", "item:铜匣", "known_by.韩冯", False, persist=True),
                 told("F-01-21", "item:铜匣", "sealed", False, persist=True),
                 told("F-01-22", "person:韩冯", "location", "未知", persist=True),
                 told("F-01-23", "item:铜匣", "known_by.韩冯", True))  # later and without the mark: it still lasts
        states = {(p["entity"], p["attribute"], str(p["value"])) for p in self.card(2)["persistent_states"]}
        self.assertEqual(states, {("person:林岚", "injury.左手", "骨裂"), ("item:铜匣", "known_by.韩冯", "True"),
                                  ("item:铜匣", "sealed", "False"), ("person:韩冯", "location", "未知")})
        self.assertIn("【持续】韩冯 对“铜匣”：true", self.views())

    def test_a_fact_of_a_chapter_that_is_not_accepted_stays_off_the_card(self):
        self.change(lambda d: d["chapters"].update({"2": {"status": "candidate"}}))
        self.add(told("F-02-20", "person:韩冯", "location", "码头", 2))
        self.assertNotIn("码头", json.dumps(self.card(3), ensure_ascii=False))

    def test_names_are_found_without_being_repeated_in_aliases_and_unknown_ones_are_said(self):
        self.change(lambda d: d["entities"]["person:林岚"].update(aliases=["师姐"]))
        for comma in ",，、":
            card = self.card(2, "--names", "林岚%s林蓝" % comma)
            self.assertEqual([e["entity"] for e in card["entities"]], ["person:林岚"])
            self.assertEqual(card["names_not_in_ledger"], ["林蓝"])
        text = self.card(2, "--names", "林岚,林蓝", "--format", "text")
        self.assertIn("账本里没有这个名字：林蓝\n", text)
        self.assertIn("没放进卡的：周远（person:周远）、韩冯（person:韩冯）、铜匣（item:铜匣）\n", text)

    def test_the_card_speaks_only_of_what_it_looked_at(self):
        self.add(truth("A-01", "person:韩冯", "secret_job", "密探"), told("F-05-01", "person:韩冯", "location", "码头", 5))
        text = self.card(2, "--names", "林岚", "--format", "text")
        self.assertNotIn("账上没有作者确认的答案", text)
        self.assertIn("这里列到的实体，账上最新的记录里没有作者确认的答案", text)

    def test_the_text_card_prints_the_hash_commit_asks_for(self):
        self.assertIn("账本哈希（回写时填进 --expect-ledger-sha256）：%s\n" % self.book.ledger_sha(),
                      self.card(2, "--format", "text"))

    def test_the_story_time_of_the_chapter_is_named_as_such(self):
        self.add(told("F-01-20", "item:铜匣", "known_by.韩冯", True),
                 told("F-01-21", "item:铜匣", "known_by.周远", True, time="D1 08:00"))
        text = self.views()
        self.assertIn("韩冯 对“铜匣”：true（第 1 章，按本章故事时间 D1）", text)
        self.assertIn("周远 对“铜匣”：true（第 1 章，故事时间 D1 08:00）", text)
        self.change(lambda d: d["chapters"]["1"].update(story_time={"from": "D1 07:00", "to": "D1 12:00"}))
        self.assertIn("- 韩冯 知道：true（第 1 章，按本章故事时间 D1 07:00—D1 12:00）", self.card(2, "--format", "text"))

    def test_a_line_break_or_a_bar_makes_no_line_or_cell_of_its_own(self):
        self.add(told("F-01-20", "item:铜匣", "location", "柜子\n## 伏笔\n- 黑伞【已收】", source="第01章.md 第1行：一\n- 二"))
        self.change(lambda d: d["chapters"]["1"].update(file="第01章|旧.md"))
        for text in (self.card(2, "--format", "text"), self.views()):
            self.assertIn("柜子／## 伏笔／- 黑伞【已收】", text)
            self.assertNotIn("\n- 黑伞【已收】", text)
            self.assertNotIn("\n- 二", text)
        self.assertIn("| 1 | accepted | D1 | 第01章\\|旧.md |", self.views())

    def test_the_words_that_close_a_thread(self):
        words = ("回收", "已回收", "废弃", "已废弃", "作者废弃", "被取代", "已被取代", "被新版取代", "resolved", "Abandoned", "replaced")
        page = (REFERENCES / "continuity.md").read_bytes().decode("utf-8")
        for word in words:
            self.change(lambda d: d["facts"][2].update(value=word))
            self.assertEqual(self.card(2)["open_threads"], [], word)
            self.assertTrue("“%s”" % word in page or "`%s`" % word.lower() in page, word)
        for word in ("埋下", "推进", "回收：是师父的", "未回收"):
            self.change(lambda d: d["facts"][2].update(value=word))
            self.assertEqual([t["entity"] for t in self.card(2)["open_threads"]], ["thread:黑伞"], word)

    def test_an_event_with_a_clock_time_only_comes_after_the_dated_ones(self):
        self.change(lambda d: (d["chapters"]["1"].update(story_time={"from": "D1 07:00", "to": "D2 12:00"}),
                               d["chapters"].update({"2": {"status": "accepted"}})))
        self.add(told("F-02-20", "person:韩冯", "location", "码头", 2, time="09:00"),
                 told("F-02-21", "person:韩冯", "mood", "急", 2, time="D1 10:00"))
        times = [e["time"] for e in self.views("--format", "json")["events"]]
        self.assertLess(times.index("D1 10:00"), times.index("09:00"), times)

    def test_a_view_file_is_markdown_only(self):
        out = self.book.root / "视图.json"
        code, _ = here(STATE, "views", self.book.ledger, "--format", "json", "--out", out)
        self.assertEqual((code, out.exists()), (2, False))

    def test_the_hash_is_the_one_of_the_ledger_that_was_read(self):
        state = _here.load(STATE)
        load, saves = state.fact_guard.load_ledger, []

        def saved_after_reading(path):
            ledger = load(path)
            if not saves:
                saves.append(1)
                self.add(told("F-01-30", "item:铜匣", "location", "新柜子"))
            return ledger
        with mock.patch.object(state.fact_guard, "load_ledger", saved_after_reading):
            card = self.card(2)
        self.assertEqual(card["ledger_sha256"], self.book.ledger_sha())
        self.assertIn("新柜子", json.dumps(card, ensure_ascii=False))


stats = _here.load(STATS)
SPAN = "掌柜把账本翻到最后一页用指头点着那行小字"  # 20 characters


class Repetition(unittest.TestCase):
    def rules(self, text, **values):
        return [f["rule"] for f in stats.inspect(text, stats.load_rules(None) | values)["findings"]]

    def test_a_sentence_without_an_end_mark_counts_too(self):
        for line in ("他说灯还亮着，别进去", "“你明天真的要去县城——”", "门后贴着一张旧告示：", "【今夜子时城门落锁】"):
            self.assertEqual(self.rules(line + "\n\n雨停了。\n\n" + line + "\n\n她走了。\n"), ["repeated-sentence"], line)
        self.assertEqual(self.rules("门后贴着一张旧的告示\n\n门后贴着一张旧的告示。\n"), ["repeated-sentence"])

    def test_a_divider_is_no_repetition(self):
        for mark in "=*※◇~":
            divider = mark * 24
            self.assertEqual(self.rules("她走了。\n\n%s\n\n他留下。\n\n%s\n\n雨停了。\n" % (divider, divider)), [], mark)

    def test_a_passage_that_begins_inside_an_earlier_repeat(self):
        a, b, c = "甲乙丙丁戊己庚辛壬癸", "子丑寅卯辰巳午未申酉", "天地玄黄宇宙洪荒日月"
        text = "%s。\n\n%s。\n\n%s。\n\n%s。\n" % (a + b, a + b + c, "她推开门", b + c)
        self.assertEqual(self.rules(text).count("repeated-span"), 2, stats.inspect(text)["findings"])

    def test_the_limits_themselves(self):
        self.assertEqual(len(SPAN), 20)
        text = "后来%s。\n\n雨停了。\n\n原先%s。\n"
        self.assertEqual(self.rules(text % (SPAN, SPAN)), ["repeated-span"])
        self.assertEqual(self.rules(text % (SPAN[:-1], SPAN[1:])), [])  # 18 characters in common
        self.assertEqual(self.rules("一二三四五六七八九十甲乙\n\n她走了\n", max_short_paragraph_ratio=0.9), ["short-paragraphs"])
        self.assertEqual(self.rules("一二三四五六七八九十甲乙丙\n\n她走了\n", max_short_paragraph_ratio=0.9), [])
        self.assertEqual((self.rules("雨停了。\n", max_chars=2), self.rules("雨停了。\n", max_chars=3)), (["length"], []))

    def test_a_long_line_without_an_end_mark_is_read_quickly(self):
        text = "".join(chr(0x4E00 + (i * 7919) % 20000) for i in range(60000)) + "\n\n她走了。\n"
        start = time.perf_counter()
        stats.inspect(text)
        self.assertLess(time.perf_counter() - start, 20)  # a fraction of a second; it took minutes when each start was tried

    def test_the_numbers_in_the_message_do_not_contradict_it(self):
        text = "".join("短。\n\n" for _ in range(5)) + "".join("这一段写得比较长，超过了十二个字的线。%s\n\n" % n for n in "一二三四五六")
        found = stats.inspect(text, stats.load_rules(None) | {"max_short_paragraph_ratio": 0.45})["findings"]
        self.assertEqual([f["message"] for f in found if f["rule"] == "short-paragraphs"],
                         ["短段（12 字以内）占 45.5%，高于本书定的 45.0%"])

    def test_an_exemption_that_fits_nothing_any_more_is_listed(self):
        text = "他看着她，他看着她，他看着她。\n"
        old = {"rule": "stutter", "line": 9, "text": "他看着她，他看着她，他看着她", "reason": "作者要的回环"}
        report = stats.inspect(text, stats.load_rules(None) | {"ignore": [old, dict(old, line=1)]})
        self.assertEqual((report["findings"], report["unused_ignores"]), ([], [old]))
        self.assertIn("对不上的", stats.report_text(report))

    def test_wrong_rules_files_end_with_exit_2(self):
        with tempfile.TemporaryDirectory() as folder:
            chapter, rules = Path(folder) / "c.md", Path(folder) / "rules.json"
            chapter.write_bytes(("她推开窗。" * 20 + "\n").encode("utf-8"))
            good = '"schema": "chapter-stats-rules/1"'
            keep = '"rule": "stutter", "line": 1, "text": "x"'
            for bad in ('"off": null', '"ignore": null', '"ignore": false', '"off": 3', '"max_chars": 1e999',
                        '"span_min_chars": Infinity', '"max_short_paragraph_ratio": NaN', '"off": [{"rule": "stutter", "reason": null}]',
                        '"ignore": [{%s, "reason": null}]' % keep, '"off": %s' % ("[" * 100000 + "]" * 100000)):
                rules.write_bytes(("{%s, %s}" % (good, bad)).encode("utf-8"))
                code, report = here(STATS, chapter, "--rules", rules)
                self.assertEqual((code, report["status"]), (2, "error"), bad[:60])
            rules.write_bytes(('{%s, "span_min_chars": 20.0}' % good).encode("utf-8"))
            self.assertEqual(here(STATS, chapter, "--rules", rules)[0], 0)

    def test_the_template_sets_no_number_for_the_author(self):
        rules = stats.load_rules(SKILL / "assets" / "chapter-stats-rules-template.json")
        self.assertEqual((rules["off"], rules["ignore"]), ([], []))
        report = stats.inspect("她走了。\n", rules)
        self.assertEqual(report["findings"], [])
        self.assertNotIn("length", report["checks_run"])
        self.assertNotIn("short-paragraphs", report["checks_run"])


class ScanCase(unittest.TestCase):
    CLEAN = "她推开窗。\n\n楼下卖馄饨的担子刚支起来。\n"

    def setUp(self):
        self.tmp = tempfile.TemporaryDirectory()
        self.addCleanup(self.tmp.cleanup)
        self.dir = Path(self.tmp.name)

    def write(self, name, text):
        path = self.dir / name
        path.write_bytes((text if isinstance(text, str) else json.dumps(text, ensure_ascii=False)).encode("utf-8"))
        return path

    def scan(self, text, *extra):
        return base.run(CLI, "scan-chapter", self.write("c.md", text), "--strict", *extra)


class StrictScan(ScanCase):
    def test_open_errors_count_when_the_chapter_is_compared_with_its_original(self):
        broken = "她说：“走吧。\n\n雨停了。\n"  # the quotation mark is never closed, in the original already
        original = self.write("o.md", broken)
        code, report = self.scan(broken + "\n她把门带上。\n", "--original", original)
        self.assertEqual((code, report["summary"]["strict"]["passed"]), (1, False), report["summary"])
        self.assertGreaterEqual(report["summary"]["strict"]["open_hits"], 1)
        self.assertEqual(report["summary"]["punctuation_findings"], 0)  # what the revision brought in
        code, report = self.scan(broken, "--original", self.write("o.md", self.CLEAN))
        self.assertEqual((code, report["summary"]["punctuation_findings"] >= 1), (1, True), report["summary"])
        code, report = self.scan(self.CLEAN, "--original", original)
        self.assertEqual((code, report["summary"]["strict"]["passed"]), (0, True), report["summary"])

    def test_prose_and_punctuation_hits_count(self):
        code, report = self.scan("她推开窗。\n\n此处续写正文。\n")
        self.assertEqual((code, report["summary"]["prose_findings"] >= 1), (1, True), report["summary"])
        code, report = self.scan("她推开窗。。\n")
        self.assertEqual((code, report["summary"]["punctuation_findings"] >= 1), (1, True), report["summary"])

    def test_hits_that_only_count_are_listed_and_do_not_judge(self):
        text = "他随即起身。\n\n她随即坐下，把茶碗推到一边。\n\n门随即开了，外头站着的人谁都不认识。\n"
        rules = self.write("rules.json", {"schema": stats.SCHEMA, "min_chars": 5000, "max_short_paragraph_ratio": 0.1})
        code, report = self.scan(text, "--stats-rules", rules)
        strict = report["summary"]["strict"]
        self.assertEqual((code, strict["passed"], strict["open_hits"]), (0, True, 0), report["summary"])
        self.assertEqual(report["summary"]["stats_findings"], 2)  # length and short-paragraphs, still listed
        self.assertGreaterEqual(report["summary"]["prose_findings"], 3)  # 随即, three times
        self.assertEqual(strict["count_only_hits"], report["summary"]["stats_findings"] + report["summary"]["prose_findings"]
                         + report["summary"]["punctuation_findings"])
        code, report = self.scan(text + "\n他看着她，他看着她，他看着她。\n", "--stats-rules", rules)
        self.assertEqual((code, report["summary"]["strict"]["open_hits"]), (1, 1), report["summary"])

    def test_the_rules_named_as_counts_exist_and_stand_on_the_page(self):
        page = (REFERENCES / "continuity.md").read_bytes().decode("utf-8")
        cli, prose = _here.load(CLI), _here.load(SCRIPTS / "prose_lint.py")
        marks = _here.load(SCRIPTS / "punctuation_lint.py")
        self.assertLessEqual(set(cli.COUNT_ONLY["prose_lint.py"]), set(prose.HINTS))
        self.assertLessEqual(set(cli.COUNT_ONLY["punctuation_lint.py"]), set(marks.RULE_TEXT) - marks.FORMAT_RULES)
        self.assertLessEqual(set(cli.COUNT_ONLY["chapter_stats.py"]), set(stats.RULES))
        for rule in cli.COUNT_ONLY["prose_lint.py"] + cli.COUNT_ONLY["chapter_stats.py"]:
            self.assertIn("`%s`" % rule, page)
        self.assertEqual(cli.COUNT_ONLY["punctuation_lint.py"], ("P10", "P11", "P12", "P13"))
        self.assertIn("标点的 P10—P13", page)

    def test_a_scanner_without_a_result_is_not_a_pass(self):
        cli = _here.load(CLI)
        real = cli._run_tool
        for tool, label in (("prose_lint.py", "prose_findings"), ("punctuation_lint.py", "punctuation_findings"),
                            ("chapter_stats.py", "stats_findings")):
            for code, output in ((-9, None), (1, None), (0, "not JSON"), (0, {"status": "?"})):
                def stopped(name, args, tool=tool, code=code, output=output):
                    return {"tool": name, "returncode": code, "ok": False, "output": output} if name == tool else real(name, args)
                with mock.patch.object(cli, "_run_tool", stopped):
                    end, report = here(CLI, "scan-chapter", self.write("c.md", self.CLEAN), "--strict")
                self.assertEqual((end, report["summary"][label], report["summary"]["strict"]["unread"]), (1, None, [label]),
                                 (tool, code, output))
                if tool != "prose_lint.py":
                    break  # the reading is the same for all three


class SpeechTags(unittest.TestCase):
    def speaker(self, text, names):
        with tempfile.TemporaryDirectory() as folder:
            path = Path(folder) / "c.md"
            path.write_bytes((text + "\n").encode("utf-8"))
            report = here(DIALOGUE, path, "--names", names, "--format", "json")[1]
        return [name for name, lines in report["speakers"].items() for _ in lines]

    def test_thanking_asking_the_way_and_lying_are_no_tags(self):
        for text, names in (("老周说：“坐。”夫人道了谢，才坐下。", "夫人,老周"), ("老周说：“往东走。”老顾问了路，转身就走。", "老顾,老周"),
                            ("老周说：“你去过没有？”小小说了谎，脸红了。", "小小,老周"),
                            ("老周说：“谁在外面？”胡适应了门，把灯点上。", "胡适,老周")):
            self.assertEqual(self.speaker(text, names), ["老周"], text)

    def test_a_verb_that_ends_at_once_is_still_a_tag(self):
        for text, name in (("“坐。”夫人道。", "夫人"), ("“坐。”夫人道了一句。", "夫人"), ("“他是谁？”老顾问。", "老顾"),
                           ("“他是谁？”老顾问了一声。", "老顾"), ("“他是谁？”老顾问道。", "老顾")):
            self.assertEqual(self.speaker(text, name), [name], text)


class CardCase(unittest.TestCase):
    def setUp(self):
        self.tmp = tempfile.TemporaryDirectory()
        self.addCleanup(self.tmp.cleanup)
        self.cards = {c["id"]: c for c in json.loads((SKILL / "assets" / "style-cards" / "cards.json").read_bytes().decode("utf-8"))["cards"]}

    def config(self, body):
        path = Path(self.tmp.name) / "cards.json"
        path.write_bytes(('{"format": "novel-workshop-style-card-config", "format_version": 1, %s}' % body).encode("utf-8"))
        return path


class CardsPerChapter(CardCase):
    def test_a_chapter_given_twice_is_refused(self):
        a, b = sorted(c for c, v in self.cards.items() if v["layer"] == "scene")[:2]
        code, report = here(CARDS, "check", "--project", self.config('"chapters": {"12": ["%s"], "12": ["%s"]}' % (a, b)))
        self.assertNotEqual(code, 0)
        self.assertIn("第 12 章在 chapters 里写了两遍", json.dumps(report, ensure_ascii=False) if isinstance(report, dict) else report)

    def test_a_chapter_number_with_a_line_break_is_refused(self):
        a = sorted(self.cards)[0]
        code, report = here(CARDS, "check", "--project", self.config('"chapters": {"12\\n": ["%s"]}' % a))
        self.assertEqual((code, len(report["config"]["problems"])), (1, 1), report)

    def test_cards_named_beside_the_chapter_are_added(self):
        a, b = sorted(c for c, v in self.cards.items() if v["layer"] == "scene" and not v["conflicts_with"])[:2]
        config = self.config('"chapters": {"12": ["%s"]}' % a)
        code, text = here(CARDS, "load", "--chapter", 12, b, "--project", config)
        self.assertEqual(code, 0, text)
        for card in (a, b):
            self.assertIn(card, text if isinstance(text, str) else json.dumps(text, ensure_ascii=False))

    def test_a_card_that_does_not_go_with_the_fixed_base_card_is_said(self):
        bases = {c for c, v in self.cards.items() if v["layer"] == "base"}
        pair = next((base_, other) for base_ in sorted(bases) for other in sorted(self.cards)
                    if other not in bases and (other in self.cards[base_]["conflicts_with"] or base_ in self.cards[other]["conflicts_with"]))
        config = self.config('"fixed_base_card": "%s", "chapters": {"12": ["%s"]}' % pair)
        code, report = here(CARDS, "check", "--project", config)
        self.assertEqual((code, report["status"], report["config"]["problems"]), (0, "OK", []), report)
        self.assertTrue(any("第 12 章" in n and "--no-fixed-base" in n for n in report["config"]["notices"]), report)


if __name__ == "__main__":
    unittest.main()
