"""r5.66: faults the last two readers found in the write-back (chapter_state.py) before it was published.

An answer of the author that a chapter covers is named also when the text had it before. What cannot be put back after
the ledger has been written (owner, group, mode) is a warning and not an error, and the lock file belongs to whom the
ledger belongs to. A ledger marked read-only is left alone by root too. A state that begins and changes inside one
chapter is not lost without a word. An empty note, a story time that stands in the ledger, a chapter accepted a second
time and two things of one name each did something the page does not say.
Material is invented test data, not literary judgment.
"""
import json
import os
from pathlib import Path
import sys
import unittest
from unittest import mock

sys.dont_write_bytecode = True
HERE = Path(__file__).resolve().parent
if str(HERE) not in sys.path:
    sys.path.insert(0, str(HERE))
import _here  # noqa: E402
import test_r566_review_repairs as first  # noqa: E402
import test_r566_second_review as second  # noqa: E402
import test_r566_state_and_checks as base  # noqa: E402

STATE, HAND, DECIDED, told, truth = first.STATE, first.HAND, first.DECIDED, first.told, second.truth
LOCKED_IN = "周远把铜匣锁进柜子"


def knows(number, **extra):
    return dict({"id": "C-02-%02d" % number, "entity": "person:周远", "attribute": "known_by.韩冯", "value": True,
                 "basis": "text_statement", "quote": "黑伞是我师父的"}, **extra)


class Case(first.BookCase):
    saved = second.WhatCommitDoesWithClaims.saved


class WhatTheAuthorIsTold(Case):
    def test_the_example_of_the_page_an_answer_the_text_had_before(self):
        """The box is with 周远; chapter 2 shows it in the cupboard. The author has said what is there is a copy, the
        real one is still with 周远 (references/continuity.md, 秘密分三层, uses the same case)."""
        shown = {"id": "C-02-08", "entity": "item:铜匣", "attribute": "holder", "value": "柜子", "change": True,
                 "basis": "witnessed_action", "quote": LOCKED_IN}
        for chapter in (1, 2):  # said when chapter 1 was written, or only now
            with self.subTest(chapter=chapter):
                self.change(lambda d: d.update(facts=[f for f in d["facts"] if not f["id"].startswith("A-")]))
                self.add(truth("A-01", "item:铜匣", "holder", "周远", chapter))
                self.claims2(shown, HAND)
                code, report = self.commit_all("--dry-run")
                self.assertEqual((code, report["author_answers_covered"]),
                                 (0, [{"fact": "A-01", "author_said": "周远", "text_says": "柜子", "claim": "C-02-08",
                                       "text_had_it": True}]))
        self.saved(shown, HAND)
        self.assertNotIn("holder：周远", self.card(3, "--format", "text"))  # why it has to be said

    def test_an_answer_the_chapter_has_on_the_way_and_then_leaves(self):
        """What counts is the value the chapter ends on: that is the one the card lists."""
        held = {"id": "C-02-07", "entity": "item:铜匣", "attribute": "holder", "value": "韩冯",
                "basis": "witnessed_action", "quote": LOCKED_IN, "change": True}
        shut = dict(held, id="C-02-08", value="柜子")
        self.add(truth("A-01", "item:铜匣", "holder", "韩冯", 2, change=True))  # no chapter before has it
        for claims, listed in (((held, shut), [("柜子", "C-02-08", True)]), ((shut,), [("柜子", "C-02-08", False)]),
                               ((dict(shut, id="C-02-06"), held), [])):
            with self.subTest(claims=[c["value"] for c in claims]):
                self.claims2(*claims, HAND)
                code, report = self.commit_all("--dry-run")
                self.assertEqual(code, 0, report)
                self.assertEqual([(a["text_says"], a["claim"], a["text_had_it"])
                                  for a in report["author_answers_covered"]], listed)

    def test_a_state_that_begins_and_changes_in_one_chapter(self):
        def leg(number, value, **extra):
            return dict({"id": "C-02-%02d" % number, "entity": "person:周远", "attribute": "injury.腿", "value": value,
                         "basis": "text_statement", "quote": LOCKED_IN}, **extra)
        report = self.saved(leg(11, "扭伤", persist=True), leg(12, "扭伤，上了夹板", change=True))
        self.assertEqual(report["persist_ended"],
                         [{"fact": "F-02-11", "was": "扭伤", "now": "扭伤，上了夹板", "claim": "C-02-12"}])
        self.assertNotIn("persist", self.read()["facts"][-1])

    def test_a_state_that_never_was_lasting_ends_without_a_word(self):
        def place(number, value, **extra):
            return dict({"id": "C-02-%02d" % number, "entity": "person:周远", "attribute": "location", "value": value,
                         "basis": "witnessed_action", "quote": LOCKED_IN}, **extra)
        report = self.saved(place(11, "柜子边"), place(12, "门口", change=True), place(13, "柜子边", change=True))
        self.assertEqual((report["persist_ended"], [f.get("persist") for f in report["added_facts"]]), ([], [None] * 3))

    def test_said_twice_in_one_chapter_a_lasting_state_goes_on(self):
        again = {"id": "C-02-12", "entity": "person:周远", "attribute": "injury.腿", "value": "扭伤",
                 "basis": "text_statement", "quote": LOCKED_IN}
        report = self.saved(dict(again, id="C-02-11", persist=True), again)
        self.assertEqual((report["persist_ended"], self.read()["facts"][-1]["persist"]), ([], True))
        self.assertEqual(self.commit()[1]["status"], "unchanged")

    def test_a_lasting_state_that_changes_and_comes_back_goes_on(self):
        between = dict(HAND, id="C-02-11", value="骨裂，已上夹板", change=True)
        report = self.saved(between, dict(HAND, change=True))
        self.assertEqual([(e["fact"], e["claim"]) for e in report["persist_ended"]], [("F-01-02", "C-02-11")])
        self.assertIs(self.read()["facts"][-1]["persist"], True)

    def test_which_lasting_state_a_later_claim_goes_back_to_or_ends(self):
        """Chapter 1 has left 骨裂 as lasting, this chapter adds 骨裂，已上夹板 as lasting."""
        splint = dict(HAND, id="C-02-11", value="骨裂，已上夹板", change=True, persist=True)
        self.claims2(splint, dict(HAND, change=True))
        report = self.commit_all("--dry-run")[1]  # back to what chapter 1 had
        self.assertEqual((report["persist_ended"], report["added_facts"][-1].get("persist")), ([], True))
        self.claims2(splint, dict(HAND, value="夹板拆了", change=True))
        report = self.commit_all("--dry-run")[1]  # the last one ends
        self.assertEqual(report["persist_ended"],
                         [{"fact": "F-02-11", "was": "骨裂，已上夹板", "now": "夹板拆了", "claim": "C-02-03"}])

    def test_a_lasting_state_the_author_has_decided_for_this_chapter_goes_on(self):
        """The author has said for chapter 2 that the leg is sprained and stays so; the claims do not repeat persist."""
        leg = {"id": "C-02-11", "entity": "person:周远", "attribute": "injury.腿", "value": "扭伤",
               "basis": "text_statement", "quote": LOCKED_IN}
        self.add(dict(truth("A-01", "person:周远", "injury.腿", "扭伤", 2), persist=True))
        self.claims2(leg, HAND)
        report = self.commit_all("--dry-run")[1]
        self.assertEqual((report["persist_ended"], report["added_facts"][0].get("persist")), ([], True))
        self.claims2(dict(leg, value="扭伤，上了夹板", change=True), HAND)
        report = self.commit_all("--dry-run")[1]
        self.assertEqual(report["persist_ended"], [{"fact": "A-01", "was": "扭伤", "now": "扭伤，上了夹板", "claim": "C-02-11"}])

    def test_what_the_author_says_ends_does_not_end_what_the_text_goes_on_with(self):
        """Chapter 1 has left the hand as lasting; the author has said for chapter 2 that it has healed, the text of
        chapter 2 still has the old state."""
        self.add(truth("A-01", HAND["entity"], HAND["attribute"], "好了", 2, change=True))
        report = self.saved(dict(HAND, change=True))
        self.assertEqual((report["persist_ended"], self.read()["facts"][-1]["persist"]), ([], True))

    def test_an_event_only_the_author_has_given_is_marked_though_the_text_had_the_value_before(self):
        shown = {"id": "C-02-08", "entity": "item:铜匣", "attribute": "holder", "value": "柜子", "change": True,
                 "basis": "witnessed_action", "quote": LOCKED_IN}
        self.add(dict(truth("A-01", "item:铜匣", "holder", "周远", 2), change=True))
        self.saved(shown, HAND)
        mark = "【作者确认，正文还没写到】铜匣（item:铜匣）holder：周远"
        self.assertIn(mark, self.views())
        self.change(lambda d: d["facts"].append(dict(d["facts"][-2], id="F-02-20", value="周远")))  # the text says it after all
        self.assertNotIn(mark, self.views())

    def test_an_event_the_text_has_at_the_same_story_time_is_not_marked(self):
        """The author confirms for chapter 2 what chapter 1 has told with its time. At another time it is another event, and
        so it is when nobody knows which day is meant: a clock time alone, in chapters that say their days."""
        def event(fid, chapter, time, **more):
            return dict(truth(fid, "item:铜匣", "holder", "周远", chapter), time=time, **more)
        for days, text, author, marked in (("D1 D3", "D1 22:00", "D1 22:00", False), ("D1 D3", "D1 22:00", "D1 23:00", True),
                                           ("D1 D3", "D1 22:00", "D3 22:00", True), ("D1 D3", "22:00", "22:00", True),
                                           ("", "22:00", "22:00", False)):
            with self.subTest(days=days, text=text, author=author):
                first, second = days.split() or (None, None)
                self.change(lambda d: (d.update(facts=[f for f in d["facts"] if f["id"] not in ("A-01", "F-01-30")]),
                                       d["chapters"]["1"].update(story_time=first),
                                       d["chapters"].update({"2": {"status": "plan", "story_time": second}})))
                self.add(event("F-01-30", 1, text, layer="accepted", basis="witnessed_action", source="第01章"),
                         event("A-01", 2, author))
                shown = [row for row in self.views().splitlines() if "第 2 章 " in row and "铜匣（item:铜匣）holder：周远" in row]
                self.assertEqual([("【作者确认，正文还没写到】" in row) for row in shown], [marked], shown)

    def test_a_step_of_a_thread_is_marked_as_among_the_events(self):
        """The text stands at 推进; a step the author has given for the next chapter is not in it, though the word is the
        same. What the author only says again about where the thread stands is no step."""
        def status(fid, value, chapter, **more):
            return dict(truth(fid, "thread:黑伞", "status", value, chapter), **more)
        self.add(status("F-01-41", "推进", 1, layer="accepted", basis="text_statement", source="第01章", change=True))
        for more, marked in (({"change": True}, True), ({}, False)):
            with self.subTest(**more):
                self.change(lambda d: d.update(facts=[f for f in d["facts"] if f["id"] != "A-01"]))
                self.add(status("A-01", "推进", 2, **more))
                line = next(row for row in self.views().splitlines() if "第 1 章 推进；" in row)
                self.assertEqual("第 2 章 【作者确认，正文还没写到】推进" in line, marked, line)

    def test_an_empty_note_is_no_difference(self):
        for note in ("", None):
            with self.subTest(note=note):
                self.setUp()
                report = self.saved(knows(6, note=note))
                self.assertEqual(report["added_facts"][0]["note"], "本条没写 time，按本章 story_time 算")
                before = self.book.ledger.read_bytes()
                code, report = self.commit()
                self.assertEqual((code, report["status"]), (0, "unchanged"), report)
                self.assertEqual(self.book.ledger.read_bytes(), before)

    def test_the_time_in_the_ledger_is_named_in_the_note_too(self):
        self.change(lambda d: d["chapters"].update({"2": {"status": "candidate", "story_time": "D2", "file": "第02章.md"}}))
        report = self.saved(knows(6), story_time=None)
        self.assertEqual(self.read()["facts"][-1]["note"], "本条没写 time，按本章 story_time 算")
        self.assertEqual(list(report["chapter_entry"]), ["status", "story_time", "file", "sha256", "accepted_by_author"])
        self.assertEqual(report["chapter_entry"]["story_time"], "D2")
        self.assertIn("- 韩冯 对“周远”：true（第 2 章，按本章故事时间 D2）", self.views())
        self.assertEqual(self.commit()[1]["status"], "unchanged")

    def test_a_link_to_a_claim_of_a_chapter_accepted_a_second_time(self):
        self.saved({"id": "C-02-01", "entity": "item:铜匣", "attribute": "location", "value": "柜子", "change": True,
                    "basis": "witnessed_action", "quote": LOCKED_IN}, HAND)

        def take_back(data):
            data["chapters"]["2"]["status"] = "candidate"
            for fact in data["facts"]:
                if fact["chapter"] == 2 and fact["layer"] == "accepted":
                    fact["layer"] = "abandoned"
        rest = {"id": "C-03-01", "entity": "item:铜匣", "attribute": "seen_in", "value": "柜子", "basis": "text_statement",
                "quote": "柜子里的铜匣还在", "depends_on": ["C-02-01"]}

        def link_of_chapter_3():
            three = self.book.root / "claims3.json"
            self.book.claims_for(3, "第03章.md", base.CH3, [rest], path=three)
            code, report = self.commit_all("--dry-run", claims=three)
            self.assertEqual(code, 0, report)
            return report["added_facts"][0].get("depends_on")
        self.change(take_back)
        self.assertEqual(link_of_chapter_3(), ["F-02-01"])  # the only one there is
        self.assertEqual(self.commit_all()[1]["status"], "saved")
        self.assertEqual(link_of_chapter_3(), ["F-02-01-2"])
        self.book.claims_for(3, "第03章.md", base.CH3, [rest])
        self.add(told("F-01-41", "person:韩冯", "job", "船工", from_claim="C-02-01"))  # two in force: which one is meant?
        report = self.assertRefused("unknown_links", self.commit_all(), self.book.ledger.read_bytes())
        self.assertEqual(report["links"], [{"claim": "C-03-01", "id": "C-02-01", "facts": ["F-02-01-2", "F-01-41"]}])

    def test_two_things_of_one_name_stand_apart_under_who_knows_what(self):
        self.assertIn("- 林岚 对“周远”：true（第 1 章", self.views())
        self.change(lambda d: d["entities"].update({"person:周远·祖父": {"name": "周远", "aliases": ["老周远"], "kind": "person"}}))
        self.add(told("F-01-30", "person:周远·祖父", "known_by.林岚", False, basis="text_statement"))
        text = self.views()
        self.assertIn("- 林岚 对“周远”（person:周远）：true（第 1 章", text)
        self.assertIn("- 林岚 对“周远”（person:周远·祖父）：false（第 1 章", text)

    def test_the_card_names_the_ledger_it_was_made_from(self):
        state, before = _here.load(STATE), self.book.ledger_sha()
        real = state.card

        def meanwhile(*args):
            report = real(*args)
            self.book.ledger.write_bytes(self.book.ledger.read_bytes() + b"\n")  # saved by another program
            return report
        with mock.patch.object(state, "card", meanwhile):
            self.assertEqual(self.card(2)["ledger_sha256"], before)

    def test_a_claim_without_an_id_is_named_as_the_check_names_it(self):
        nameless = {k: v for k, v in dict(HAND, depends_on="F-01-01").items() if k != "id"}
        self.claims2(nameless)
        name = _here.load(first.GUARD).claim_ids([nameless])[0]
        code, report = self.commit_all()
        self.assertEqual((code, "claim %s: depends_on" % name in report["error"]), (2, True), report)


class WhoseFileItIs(Case):
    def test_a_ledger_marked_read_only_is_left_alone_by_everybody(self):
        self.addCleanup(os.chmod, self.book.ledger, 0o644)
        os.chmod(self.book.ledger, 0o444)
        for may_write in (False, True):  # the system lets root write it
            with mock.patch.object(_here.load(STATE).os, "access", return_value=may_write):
                self.assertRefused("ledger_read_only", self.commit(*DECIDED), self.book.ledger.read_bytes())
        self.assertEqual(self.commit("--dry-run", *DECIDED)[0], 0)

    @unittest.skipUnless(os.name == "posix", "file owners")
    def test_group_mode_and_owner_in_the_order_the_system_allows(self):
        state, ledger = _here.load(STATE), self.book.ledger
        now, done = ledger.stat(), []

        def give(mode_error=None, owner_error=None, group_error=None):
            done.clear()

            def fchown(_, uid, gid):
                done.append((uid, gid))
                error = owner_error if gid == -1 else group_error
                if error:
                    raise error

            def fchmod(_, mode):
                done.append(oct(mode))
                if mode_error:
                    raise mode_error
            with mock.patch.object(state.os, "fchown", fchown), mock.patch.object(state.os, "fchmod", fchmod):
                return state._give_back(ledger, now.st_uid + 1, now.st_gid + 1, 0o751)
        order = [(-1, now.st_gid + 1), "0o751", (now.st_uid + 1, -1)]
        no = PermissionError(1, "Operation not permitted")
        self.assertEqual((give(), done), ([], order))
        for errors, what in (({"owner_error": no}, "只是所有者没能"), ({"mode_error": no}, "只是权限没能"),
                             ({"group_error": no, "owner_error": no}, "只是组、所有者没能")):
            said = give(**errors)
            self.assertEqual((len(said), what in said[0], done), (1, True, order), said)  # the other steps are still tried
        self.assertEqual(state._give_back(ledger, now.st_uid, now.st_gid, 0o600), [])
        self.assertEqual(ledger.stat().st_mode & 0o777, 0o600)
        self.assertEqual(len(state._give_back(ledger.with_name("not there"), None, None, 0o600)), 1)
        for make in (os.symlink, os.link):  # behind another name there may be somebody else's file
            link = ledger.with_name(make.__name__)
            make(ledger, link)
            self.assertEqual(len(state._give_back(link, None, None, 0o666)), 1, make)
            self.assertEqual(ledger.stat().st_mode & 0o777, 0o600, make)

    @unittest.skipUnless(os.name == "posix", "file modes")
    def test_a_mode_that_cannot_be_set_is_a_warning_once_the_file_is_written(self):
        state, view, before = _here.load(STATE), self.book.root / "视图.md", self.book.ledger.read_bytes()
        self.addCleanup(os.umask, os.umask(0o022))  # what mode a new file has here must not decide the outcome
        os.chmod(self.book.ledger, 0o664)
        with mock.patch.object(state.os, "fchmod", side_effect=PermissionError(1, "Operation not permitted")):
            for _ in range(2):  # a new view file, then an older one
                report = self.views("--out", view)
                self.assertEqual((report["status"], len(report["warnings"])), ("written", 1), report)
                os.chmod(view, 0o640)
            code, report = self.commit(*DECIDED)
        self.assertEqual((code, report["status"], len(report["warnings"])), (0, "saved", 1), report)
        self.assertIn("ledger.json 已经写好，只是权限没能设好", report["warnings"][0])
        self.assertNotEqual(self.book.ledger.read_bytes(), before)

    @unittest.skipUnless(os.name == "posix", "file owners")
    def test_the_lock_belongs_to_whom_the_ledger_belongs_to(self):
        lock = self.book.root / ".ledger.json.lock"
        for mode, lock_mode in ((0o644, 0o600), (0o664, 0o660), (0o666, 0o666), (0o600, 0o600)):
            for step in (("--dry-run", *DECIDED), ()):  # listed only, refused: the lock is made there too
                os.chmod(self.book.ledger, mode)
                lock.unlink(missing_ok=True)
                self.commit(*step)
                self.assertEqual(oct(lock.stat().st_mode & 0o777), oct(lock_mode), (oct(mode), step))
        state = _here.load(STATE)
        with mock.patch.object(state, "_hand_over", return_value=[]) as hand:
            self.assertEqual(self.commit(*DECIDED)[0], 0)
        now = self.book.ledger.stat()
        self.assertEqual([(c.args[0].name, *c.args[1:3]) for c in hand.call_args_list],
                         [("ledger.json", now.st_uid, now.st_gid), (".ledger.json.lock", now.st_uid, now.st_gid)])
        if os.geteuid() == 0:  # as in a container: the author's files, the command run by root
            try:
                os.chown(self.book.ledger, 1234, 1235)
            except OSError:
                return  # a sandbox without other users
            self.book.claims_for(3, "第03章.md", base.CH3, [])
            self.assertEqual(self.commit_all()[1]["status"], "saved")
            for file in (self.book.ledger, lock):
                self.assertEqual((file.stat().st_uid, file.stat().st_gid), (1234, 1235), file.name)

    def test_a_lock_that_cannot_be_opened_is_explained(self):
        state, before, real = _here.load(STATE), self.book.ledger.read_bytes(), os.open

        def shut(path, *args, **options):
            if str(path).endswith(".lock"):
                raise PermissionError(13, "Permission denied", str(path))
            return real(path, *args, **options)
        lock = self.book.ledger.with_name(".ledger.json.lock")
        for there, said, not_said in ((True, (".ledger.json.lock 打不开", "删掉再提交"), "不能新建文件"),
                                      (False, ("文件夹里不能新建文件", ".ledger.json.lock"), "删掉")):
            with self.subTest(lock_is_there=there):
                lock.write_bytes(b"") if there else lock.unlink()
                with mock.patch.object(state.os, "open", shut):
                    code, report = self.commit(*DECIDED)
                self.assertEqual((code, report["status"]), (2, "INPUT_ERROR"))
                for words in said + ("账本没有动",):
                    self.assertIn(words, report["error"])
                self.assertNotIn(not_said, report["error"])
                self.assertEqual(self.book.ledger.read_bytes(), before)

        def unreadable(path, *args, **options):  # any other file keeps its own message
            raise PermissionError(13, "Permission denied", str(self.book.claims))
        with mock.patch.object(state, "_commit", unreadable):
            self.assertEqual("打不开" in self.commit(*DECIDED)[1]["error"], False)


class ThePageSaysIt(unittest.TestCase):
    def test_continuity(self):
        text = (first.REFERENCES / "continuity.md").read_bytes().decode("utf-8")
        for words in ("`text_had_it`", "同一章里先标了持续、后面又变了值的，也列", "给候选稿改了名的，显示 BLOCKED、STALE，采纳变成 `NOT_ACCEPTED`",
                      "改了检查单里那份主张的，检查和审稿显示 STALE，采纳还在"):
            self.assertIn(words, text)


if __name__ == "__main__":
    unittest.main()
