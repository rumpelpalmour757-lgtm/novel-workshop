"""r5.66: faults a second check, by readers who had not seen the work, found in the finished version before it was published.

State card and views: an answer, a thread's status, an event or a "knows" only the author has given carries the mark on
every line that prints it; a value the text has since replaced is not "in the text" any more; a thread that only the
author has closed is said, a thread no accepted chapter has planted stands apart.
Write-back (chapter_state.py commit): a claim that says something else than the ledger is not "unchanged"; the story
time of an earlier draft is not dropped without a word; note and links of a claim arrive, fields nobody reads are
named; a quote that stands twice gives both lines; the owner of the ledger stays the owner; every reading error names
its file.
Checks: a word the book itself counts does not judge under --strict either, a scan step that died is no pass, a rule
the author switched off is not counted; the text report prints what "ignore" has to repeat; a passage is skipped only
where a repeated sentence stands.
dialogue_lines.py: 门口站着一个老顾问。 is no speech tag of 老顾.
NoTestHeldIt: repairs that a third reader could undo, one piece of old code at a time, without any test noticing.
Material is invented test data, not literary judgment.
"""
import json
import os
from pathlib import Path
import sys
import tempfile
import types
import unittest
from unittest import mock

sys.dont_write_bytecode = True
HERE = Path(__file__).resolve().parent
if str(HERE) not in sys.path:
    sys.path.insert(0, str(HERE))
import _here  # noqa: E402
import test_r566_review_repairs as first  # noqa: E402
import test_r566_state_and_checks as base  # noqa: E402

here, told, HAND = first.here, first.told, first.HAND
STATE, STATS, CLI, DIALOGUE, CARDS = first.STATE, first.STATS, first.CLI, first.DIALOGUE, first.CARDS
DECIDED, CH2, REFERENCES = first.DECIDED, first.CH2, first.REFERENCES
MARK = "【作者确认，正文还没写到】"
stats = _here.load(STATS)


def truth(*fact, **extra):
    return dict(first.truth(*fact), **extra)


class OnlyTheAuthorHasSaidSo(first.BookCase):
    def text(self, chapter=2):
        return self.card(chapter, "--format", "text")

    def test_the_mark_stands_on_every_line_that_prints_such_a_fact(self):
        self.add(truth("A-01", "person:韩冯", "secret_job", "密探"), truth("A-02", "person:韩冯", "known_by.读者", True),
                 truth("A-03", "person:韩冯", "known_by.周远", True), truth("A-04", "person:韩冯", "belief.林岚.来历", "是贼"),
                 truth("A-05", "thread:黑伞", "status", "推进"), truth("A-06", "person:韩冯", "location", "码头", change=True))
        card, views = self.text(), self.views()
        for line in (MARK + "读者已知：true（第 1 章，按阅读先后）", MARK + "周远 知道：true（第 1 章",
                     MARK + "猜测/误信 林岚.来历：是贼（第 1 章；只是看法"):
            self.assertIn("- " + line, card)
            self.assertIn("- " + line, views)
        self.assertIn("- 黑伞：%s推进，首次入账 第 1 章" % MARK, card)
        self.assertIn("- 黑伞【未收】：第 1 章 埋下；第 1 章 %s推进" % MARK, views)
        self.assertIn("第 1 章 %s韩冯（person:韩冯）location：码头" % MARK, views)
        for text in (card, views):  # no line prints one of them bare
            for words in ("密探", "读者已知：true", "周远 知道：true", "是贼", "推进", "码头"):
                for line in text.split("\n"):
                    if words in line and "作者真相" not in line and line != "- 黑伞（thread:黑伞）status：推进":  # the plan
                        self.assertIn(MARK, line)
        report = self.views("--format", "json")
        steps = next(t for t in report["threads"] if t["entity"] == "thread:黑伞")["history"]
        self.assertEqual([(s["value"], s["layer"], s.get("in_text")) for s in steps],
                         [("埋下", "accepted", None), ("推进", "author_confirmed", False)])
        self.assertEqual([e["in_text"] for e in report["events"] if e["fact"] == "A-06"], [False])

    def test_what_the_text_said_once_and_then_changed_is_no_longer_in_the_text(self):
        # The text: 周远 has the box, then 林岚. The author: what she took is a copy, the box is still with 周远.
        self.change(lambda d: d["chapters"].update({"2": {"status": "accepted", "file": "第02章.md",
                                                          "sha256": base.sha(CH2.encode("utf-8"))}}))
        self.add(told("F-02-10", "item:铜匣", "holder", "林岚", 2, change=True),
                 truth("A-01", "item:铜匣", "holder", "周远", 2, change=True))
        text, views = self.card(3, "--format", "text"), self.views()
        for listed in (text, views):
            self.assertIn("- %sholder：周远（第 2 章" % MARK, listed)
            self.assertIn("- 作者真相 holder：周远（正文还没揭示", listed)
        self.assertIn("第 2 章 %s铜匣（item:铜匣）holder：周远" % MARK, views)
        # Once a later chapter tells it, nothing is left to mark, neither the state nor the event of chapter 2.
        self.change(lambda d: d["chapters"].update({"3": {"status": "accepted"}}))
        self.add(told("F-03-10", "item:铜匣", "holder", "周远", 3, change=True))
        self.assertNotIn(MARK, self.views())

    def test_what_a_person_knows_goes_by_story_time_whatever_the_order_of_the_chapters(self):
        # Chapter 2: 周远 knows it. Chapter 3 is a flashback, when he did not. The author then confirms that he knows.
        self.change(lambda d: d["chapters"].update({"2": {"status": "accepted"}, "3": {"status": "accepted"}}))
        for attribute, marked in (("known_by.周远", False), ("known_by.读者", True)):  # the reader goes by chapters
            with self.subTest(attribute=attribute):
                self.add(told("F-02-%s" % attribute, "item:铜匣", attribute, True, 2, time="D2 08:00"),
                         told("F-03-%s" % attribute, "item:铜匣", attribute, False, 3, time="D1 08:00"),
                         truth("A-%s" % attribute, "item:铜匣", attribute, True, 3, time="D2 10:00"))
                rows = [r for r in self.views("--format", "json")["knowledge"] if r["attribute"] == attribute]
                self.assertEqual([(r["value"], r["in_text"]) for r in rows], [(True, not marked)])

    def test_a_thread_only_the_author_has_closed_is_said(self):
        self.add(truth("A-01", "thread:黑伞", "status", "作者废弃"))
        card = self.card(2)
        self.assertEqual(card["open_threads"], [])
        self.assertEqual([(t["name"], t["status"]["value"]) for t in card["threads_only_the_author_closed"]],
                         [("黑伞", "作者废弃")])
        self.assertIn("- 没列进来：黑伞，作者确认已“作者废弃”，正文还没写到（第 1 章；%s）" % first.AUTHOR, self.text())
        self.add(told("F-01-20", "thread:黑伞", "status", "作者废弃"))
        self.assertNotIn("没列进来", self.text())

    def test_a_thread_nobody_has_planted_yet_stands_apart(self):
        self.change(lambda d: d["entities"].update({"thread:假信": {"name": "假信", "aliases": ["假信"], "kind": "thread"}}))
        self.add(told("X-01", "thread:假信", "status", "埋下", layer="abandoned"),
                 told("X-02", "thread:假信", "status", "埋下", 9, layer="plan", basis="plan"))
        card = self.card(2)
        self.assertEqual([t["entity"] for t in card["open_threads"]], ["thread:黑伞"])
        self.assertEqual([t["name"] for t in card["threads_not_planted"]], ["假信"])
        self.assertIn("只登记了名字、前面的章还没埋的：假信\n", self.text())
        self.assertIn("- 假信【还没埋】：没记状态\n", self.views())


class WhatCommitDoesWithClaims(first.BookCase):
    def saved(self, *claims, **extra):
        self.claims2(*claims, **extra)
        code, report = self.commit_all()
        self.assertEqual((code, report.get("status")), (0, "saved"), report)
        return report

    def test_the_same_claims_again_are_unchanged_and_other_ones_are_not(self):
        links = {"id": "C-02-05", "entity": "item:铜匣", "attribute": "holder", "value": "周远",
                 "basis": "witnessed_action", "quote": "周远把铜匣锁进柜子", "depends_on": ["C-02-03", "F-01-01"]}
        self.saved(dict(HAND, value="骨裂，已上夹板", change=True, time="D2 09:30"), links)
        before = self.book.ledger.read_bytes()
        code, report = self.commit()
        self.assertEqual((code, report["status"]), (0, "unchanged"), report)
        # persist: true added after the save, as someone would who only then saw persist_ended
        self.claims2(dict(HAND, value="骨裂，已上夹板", change=True, time="D2 09:30", persist=True), links)
        report = self.assertRefused("claims_differ_from_ledger", self.commit(), before)
        self.assertEqual(report["differences"], [{"claim": "C-02-03", "fact": "F-02-03", "fields": ["persist"]}])
        self.claims2(dict(HAND, value="骨裂，已上夹板", time="D2 10:30"), dict(links, depends_on=["F-01-01"]), story_time="D3")
        report = self.assertRefused("claims_differ_from_ledger", self.commit(), before)
        self.assertEqual(report["differences"],
                         [{"claim": "C-02-03", "fact": "F-02-03", "fields": ["time"]},
                          {"claim": "C-02-05", "fact": "F-02-05", "fields": ["depends_on"]},
                          {"story_time": "D3", "registered": "D2"}])

    def test_a_state_carried_over_as_lasting_is_no_difference(self):
        self.saved(HAND)  # 骨裂 again, written without persist: commit keeps the mark
        self.assertIs(self.read()["facts"][-1]["persist"], True)
        self.assertEqual(self.commit()[1]["status"], "unchanged")

    def test_the_story_time_of_an_earlier_draft_is_asked_for_and_not_dropped(self):
        self.change(lambda d: d["chapters"].update({"2": {"status": "candidate", "file": "第02章-旧.md", "sha256": "0" * 64,
                                                          "story_time": "D9"}}))
        self.claims2(HAND, story_time=None)
        report = self.assertRefused("story_time_of_another_version", self.commit_all(), self.book.ledger.read_bytes())
        self.assertIn("D9", report["message"])
        self.assertEqual(report["registered"]["story_time"], "D9")
        data = json.loads(self.book.claims.read_bytes().decode("utf-8"))
        self.book.write(self.book.claims, dict(data, story_time=None))  # said on purpose: this version has none
        code, report = self.commit_all()
        self.assertEqual((code, report["chapter_entry_before"]["story_time"]), (0, "D9"), report)
        self.assertNotIn("story_time", self.read()["chapters"]["2"])

    def test_the_story_time_of_an_abandoned_draft_is_asked_for_even_without_its_hash(self):
        entry = {"status": "abandoned", "file": "第02章-旧.md", "story_time": "D9"}
        self.change(lambda d: d["chapters"].update({"2": entry}))
        self.claims2(HAND, story_time=None)
        report = self.assertRefused("story_time_of_another_version", self.commit_all(), self.book.ledger.read_bytes())
        self.assertEqual(report["registered"], entry)
        self.change(lambda d: d["chapters"]["2"].update(status="candidate"))  # no hash and not given up: this text's own entry
        self.assertEqual(self.saved(HAND, story_time=None)["status"], "saved")
        self.assertEqual(self.read()["chapters"]["2"]["story_time"], "D9")

    def test_the_note_of_a_claim_arrives_and_a_misspelt_field_is_named(self):
        report = self.saved(dict(HAND, note="大夫的话在下一章", persit=True),
                            {"id": "C-02-06", "entity": "person:周远", "attribute": "known_by.林岚", "value": True,
                             "basis": "text_statement", "quote": "黑伞是我师父的", "note": "她猜出来的"})
        hand, knows = self.read()["facts"][-2:]
        self.assertEqual(hand["note"], "大夫的话在下一章")
        self.assertEqual(knows["note"], "她猜出来的；本条没写 time，按本章 story_time 算")
        self.assertEqual(report["ignored_fields"], [{"claim": "C-02-03", "fields": ["persit"]}])
        self.assertEqual(self.commit()[1]["status"], "unchanged")

    def test_what_the_reader_knows_goes_by_chapters_and_gets_no_story_time(self):
        self.saved({"id": "C-02-07", "entity": "thread:黑伞", "attribute": "known_by.读者", "value": True,
                    "basis": "text_statement", "quote": "黑伞是我师父的"})
        self.assertNotIn("note", self.read()["facts"][-1])
        self.assertIn("- 读者 对“黑伞”：true（第 2 章）", self.views())

    def test_an_answer_the_chapter_covers_with_another_value_is_named(self):
        """The author has decided that 林岚 keeps the box; the chapter shows it with 周远 (a copy, not told yet). Once the
        chapter is accepted the card goes by it, so commit names the answer; under a name of its own the answer stays."""
        for chapter in (1, 2):  # the answer recorded for an earlier chapter, or for this very one
            with self.subTest(chapter=chapter):
                self.change(lambda d: d.update(facts=[f for f in d["facts"] if not f["id"].startswith("A-")]))
                self.add(truth("A-01", "item:铜匣", "holder", "林岚", chapter, change=True),
                         truth("A-02", "item:铜匣", "真相.holder", "林岚", chapter))
                self.claims2({"id": "C-02-08", "entity": "item:铜匣", "attribute": "holder", "value": "周远", "change": True,
                              "basis": "witnessed_action", "quote": "周远把铜匣锁进柜子"}, HAND)
                code, report = self.commit_all("--dry-run")
                self.assertEqual((code, report["author_answers_covered"]),
                                 (0, [{"fact": "A-01", "author_said": "林岚", "text_says": "周远", "claim": "C-02-08"}]))
        self.assertEqual(self.commit_all()[1]["status"], "saved")
        text = self.card(3, "--format", "text")
        self.assertIn("- holder：周远（第 2 章", text)
        self.assertIn("- 作者真相 真相.holder：林岚（正文还没揭示", text)
        self.assertNotIn("作者真相 holder", text)

    def test_an_answer_the_text_already_has_is_not_covered(self):
        self.add(truth("A-01", "item:铜匣", "holder", "周远"), truth("A-02", "person:周远", "location", "柜子边"))
        report = self.saved({"id": "C-02-08", "entity": "item:铜匣", "attribute": "holder", "value": "柜子", "change": True,
                             "basis": "witnessed_action", "quote": "周远把铜匣锁进柜子"},  # the text had said 周远
                            {"id": "C-02-09", "entity": "person:周远", "attribute": "location", "value": "柜子边",
                             "basis": "text_statement", "quote": "周远把铜匣锁进柜子"})  # the text now says it too
        self.assertEqual(report["author_answers_covered"], [])

    def test_a_chapter_that_shows_another_value_first_and_then_the_answer_covers_nothing(self):
        self.add(truth("A-01", "item:铜匣", "holder", "林岚", 2, change=True))
        both = [{"id": "C-02-%02d" % n, "entity": "item:铜匣", "attribute": "holder", "value": value, "change": True,
                 "basis": "witnessed_action", "quote": "周远把铜匣锁进柜子"} for n, value in ((8, "柜子"), (9, "林岚"))]
        self.assertEqual(self.saved(*both)["author_answers_covered"], [])

    def test_words_that_stand_twice_give_every_line(self):
        text = "“走。”周远说。\n林岚没动。\n“走。”林岚说。\n"
        (self.book.chapters / "第02章.md").write_bytes(text.encode("utf-8"))
        self.book.claims_for(2, "第02章.md", text, [
            {"id": "C-02-01", "entity": "person:林岚", "attribute": "location", "value": "门外", "basis": "text_statement",
             "quote": "“走。”"}])
        code, report = self.commit_all()
        self.assertEqual(code, 0, report)
        self.assertEqual(self.read()["facts"][-1]["source"], "第02章.md 第1、3行：“走。”")
        self.assertEqual(report["quotes_found_more_than_once"], [{"claim": "C-02-01", "lines": [1, 3]}])

    def test_a_link_names_a_fact_a_claim_or_the_claim_a_fact_came_from(self):
        self.add(told("F-01-40", "person:韩冯", "location", "码头", from_claim="C-01-40"))
        taken = dict(HAND, id="F-01-01", depends_on=["F-01-01", "C-01-40"])  # a claim named like a fact that is there
        self.saved(taken)
        self.assertEqual((self.read()["facts"][-1]["id"], self.read()["facts"][-1]["depends_on"]),
                         ("F-01-01-2", ["F-01-01", "F-01-40"]))
        self.assertEqual(self.commit()[1]["status"], "unchanged")  # the same claims again, their links as they were written
        self.add(told("F-01-41", "person:韩冯", "job", "船工", from_claim="C-01-40"))  # a second fact from that claim since
        self.assertEqual(self.commit()[1]["status"], "unchanged")
        before = self.book.ledger.read_bytes()
        for links in (["F-01-01"], ["C-01-40", "F-01-01"], ["F-01-01", "C-01-41"], []):
            self.claims2(dict(taken, depends_on=links))
            if links:
                report = self.assertRefused("claims_differ_from_ledger", self.commit(), before)
                self.assertEqual(report["differences"], [{"claim": "F-01-01", "fact": "F-01-01-2", "fields": ["depends_on"]}])

    def test_a_link_to_nothing_is_refused(self):
        self.claims2(dict(HAND, depends_on=["F-01-01", "F-09-09"]))
        report = self.assertRefused("unknown_links", self.commit_all(), self.book.ledger.read_bytes())
        self.assertEqual(report["links"], [{"claim": "C-02-03", "id": "F-09-09"}])

    def test_a_file_already_registered_for_another_chapter_is_said(self):
        self.assertEqual(self.commit(*DECIDED)[1]["warnings"], [])
        data = json.loads(self.book.claims.read_bytes().decode("utf-8"))
        self.book.write(self.book.claims, dict(data, chapter=3))
        code, report = self.commit("--dry-run", "--decided", *self.open_items())
        self.assertEqual((code, len(report["warnings"])), (0, 1), report)
        self.assertIn("第 2 章", report["warnings"][0])

    def test_a_chapter_registered_without_its_file_or_hash_is_told_so(self):
        digest = base.sha(CH2.encode("utf-8"))
        for entry, words in (({}, "file、sha256"), ({"file": "第02章.md"}, "sha256"), ({"sha256": digest}, "file")):
            self.change(lambda d: d["chapters"].update({"2": dict(entry, status="accepted")}))
            report = self.assertRefused("registered_without_file_or_hash", self.commit(*DECIDED), self.book.ledger.read_bytes())
            self.assertIn("没有写 %s；" % words, report["message"])
            self.assertEqual((report["file"], report["sha256"]), ("第02章.md", digest))
        self.change(lambda d: d["chapters"].update({"2": {"status": "accepted", "file": "第02章.md", "sha256": digest.upper()}}))
        self.assertRefused("claims_not_in_ledger", self.commit(*DECIDED))  # the same text: only its claims are missing


class WhatCommitLeavesOfTheFile(first.BookCase):
    def test_a_number_that_would_lose_digits_is_not_written_again(self):
        def with_value(number):
            text = self.book.ledger.read_bytes().decode("utf-8").replace('"value": "骨裂"', '"value": %s' % number)
            self.book.ledger.write_bytes(text.encode("utf-8"))
            return self.commit("--dry-run", *DECIDED)
        original = self.book.ledger.read_bytes()
        for number in ("3.14159265358979323846", "1e-400", "12345678901234567890.5"):
            code, report = with_value(number)
            self.assertEqual((code, number in report["error"], self.book.ledger.name in report["error"]), (2, True, True), report)
            self.book.ledger.write_bytes(original)
        for number in ("9.90", "1e3", "0.1", "123456789012345678901234567890", "-0.0"):
            self.assertEqual(with_value(number)[0], 0, number)
            self.book.ledger.write_bytes(original)

    @unittest.skipUnless(os.name == "posix", "file owners")
    def test_the_owner_is_put_back_or_said(self):
        state, ledger = _here.load(STATE), self.book.ledger
        now = ledger.stat()
        old = types.SimpleNamespace(st_uid=now.st_uid + 1, st_gid=now.st_gid, st_mode=0o100640)
        for error, said in ((None, 0), (PermissionError("not allowed"), 1)):
            with mock.patch.object(state.os, "chown", side_effect=error) as chown:
                self.assertEqual(len(state._give_back(ledger, old)), said, error)
            chown.assert_called_once_with(ledger, now.st_uid + 1, now.st_gid)
            self.assertEqual(ledger.stat().st_mode & 0o777, 0o640)
        with mock.patch.object(state, "_give_back", return_value=["said"]) as back:
            self.assertEqual(self.commit(*DECIDED)[1]["warnings"], ["said"])
        self.assertEqual(back.call_args.args[1].st_uid, now.st_uid)

    def test_a_ledger_the_system_calls_read_only_is_left_alone(self):
        state = _here.load(STATE)
        with mock.patch.object(state.os, "access", return_value=False):
            self.assertRefused("ledger_read_only", self.commit(*DECIDED), self.book.ledger.read_bytes())
            self.assertEqual(self.commit("--dry-run", *DECIDED)[0], 0)

    @unittest.skipUnless(os.name == "posix", "file modes")
    def test_a_new_view_can_be_read_like_any_other_file(self):
        out = self.book.root / "视图.md"
        plain = self.book.root / "plain"
        plain.write_bytes(b"")
        for mode in (plain.stat().st_mode & 0o777, 0o640):
            self.views("--out", out)
            self.assertEqual(out.stat().st_mode & 0o777, mode)
            os.chmod(out, 0o640)

    def test_every_reading_error_names_its_file(self):
        def attempt(path, data, *command):
            old = path.read_bytes() if path.exists() else None
            path.write_bytes(data)
            code, report = here(STATE, *command)
            self.assertEqual((code, path.name in report["error"]), (2, True), report)
            path.write_bytes(old) if old is not None else path.unlink()
            return report["error"]
        book, plan, chapter = self.book, self.book.root / "章纲.md", self.book.chapters / "第02章.md"
        commit = ("commit", book.ledger, book.claims, "--chapters-dir", book.chapters, "--author-said", "采纳", "--expect-ledger-sha256")
        for broken in (b"{,}", b"\xff\xfe{}"):
            attempt(book.claims, broken, *commit, book.ledger_sha())
            attempt(book.ledger, broken, *commit, base.sha(broken))
            attempt(book.ledger, broken, "views", book.ledger)
            attempt(book.ledger, broken, "card", book.ledger, "--chapter", 2)
        attempt(chapter, b"\xc2\x20", *commit, book.ledger_sha())
        attempt(plan, b"\xc2\x20", "card", book.ledger, "--chapter", 2, "--plan", plan)
        marked = b"\xef\xbb\xbf" + book.ledger.read_bytes()
        self.assertIn("BOM", attempt(book.ledger, marked, *commit, base.sha(marked)))
        claims = json.loads(book.claims.read_bytes().decode("utf-8"))
        del claims["candidate"]
        self.assertIn("candidate", attempt(book.claims, json.dumps(claims).encode("utf-8"), *commit, book.ledger_sha()))


class NoTestHeldIt(first.BookCase):
    def test_the_card_speaks_of_the_chapters_before_and_not_of_the_whole_ledger(self):
        self.change(lambda d: d["chapters"].update({"5": {"status": "accepted"}}))
        self.change(lambda d: d.update(facts=[f for f in d["facts"] if f["id"] != "F-01-03"]))  # 黑伞 埋下
        self.add(told("F-01-20", "thread:黑伞", "condition", "伞骨断了"), told("F-05-01", "person:韩冯", "location", "码头", 5),
                 told("F-05-02", "thread:黑伞", "status", "推进", 5))
        text = self.card(2, "--format", "text")
        self.assertIn("## 韩冯（person:韩冯）\n- 这一章以前还没有已采纳的事实\n", text)
        self.assertIn("- 黑伞：这一章以前没记状态，首次入账 第 1 章", text)

    def test_the_views_name_what_an_event_is_about_and_keep_threads_under_their_own_heading(self):
        text, report = self.views(), self.views("--format", "json")
        self.assertIn(" 第 1 章 铜匣（item:铜匣）holder：周远\n", text)
        self.assertEqual([(e["name"], e["layer"]) for e in report["events"] if e["fact"] == "F-01-01"], [("铜匣", "accepted")])
        self.assertNotIn("### 黑伞", text)
        self.assertNotIn("thread:黑伞", [s["entity"] for s in report["state"]])
        self.assertIn("现状取每个属性最后一条已采纳或作者确认的事实", text)

    def test_the_hash_belongs_to_the_ledger_that_was_read(self):
        module = _here.load(STATE)
        real, calls = module.fact_guard.load_ledger, []

        def load(path):
            ledger = real(path)
            if not calls:  # someone saves the ledger right after it was read the first time
                self.add(told("F-01-40", "person:韩冯", "location", "码头"))
            calls.append(path)
            return ledger
        with mock.patch.object(module.fact_guard, "load_ledger", load):
            ledger, digest = module._load_with_hash(self.book.ledger)
        self.assertEqual((digest, len(calls), "F-01-40" in [f["id"] for f in ledger["facts"]]), (self.book.ledger_sha(), 2, True))

    def test_a_refusal_lists_the_problems_of_the_ledger(self):
        self.add(told("F-01-30", "item:铜匣", "holder", "林岚"))  # a second holder in chapter 1 and no word of a change
        report = self.assertRefused("check_failed", self.commit(*DECIDED), self.book.ledger.read_bytes())
        self.assertEqual((report["check_status"], [p.get("fact") or p.get("id") for p in report["ledger_problems"]]),
                         ("LEDGER_PROBLEMS", ["F-01-30"]), report)

    def test_a_file_nested_too_deeply_is_an_answer_and_no_traceback(self):
        deep = b'{"a":' * 100000 + b"1" + b"}" * 100000
        for path, command in ((self.book.claims, lambda: self.commit()), (self.book.ledger, lambda: here(STATE, "views", self.book.ledger))):
            path.write_bytes(deep)
            code, report = command()
            self.assertEqual((code, report["status"], report["error"].split(":")[0]), (2, "INPUT_ERROR", "RecursionError"))

    def test_files_beside_the_ledger_are_left_alone(self):
        names = [".ledger.json.chapter_state-trial", ".ledger.json.trial", ".ledger.json.tmp", "ledger.json.trial", "ledger.json.bak"]
        for name in names:
            (self.book.root / name).write_bytes(b"\xe4\xbd\x9c\xe8\x80\x85\xe7\x9a\x84")
        self.assertEqual(self.commit(*DECIDED)[1]["status"], "saved")
        self.assertEqual([(self.book.root / name).read_bytes() for name in names], [b"\xe4\xbd\x9c\xe8\x80\x85\xe7\x9a\x84"] * 5)

    def test_what_the_repetition_check_says_and_what_it_passes_over(self):
        for marks in ("“……”", "——"):  # marks alone are no sentence, however short the book lets a sentence be
            self.assertEqual(stats.inspect("%s\n\n%s\n" % (marks, marks), {"repeat_min_chars": 0})["findings"], [])
        same = "他把那张纸条折了两折塞进袖口里头"
        found = stats.inspect("%s。\n\n%s！\n" % (same, same))
        self.assertIn("字全相同（不计标点）", found["findings"][0]["message"])  # not word for word: the marks may differ
        self.assertIn("占 0.0%；引号内的文字（连引号和标点）占 0.0%。", stats.report_text(found))
        kept = {"rule": "repeated-sentence", "line": 9, "text": SPAN * 3, "reason": "作者要的回环"}
        self.assertIn("第 9 行【repeated-sentence】%s\n" % (SPAN * 3), stats.report_text(stats.inspect("她推开门。", {"ignore": [kept]})) + "\n")
        off = [{"rule": "repeated-sentence", "reason": "整章用复沓"}]
        for switched, unused in (([], [kept]), (off, [])):  # an exemption from a rule that is off is not out of date
            self.assertEqual(stats.inspect("她推开门。", {"off": switched, "ignore": [kept]})["unused_ignores"], unused)


SPAN = "掌柜把账本翻到最后一页，用指头点着那行小字念了半天"  # 24 characters without the comma


class Repetition(unittest.TestCase):
    def hits(self, text, **rules):
        report = stats.inspect(text, dict({"off": [], "ignore": []}, **rules))
        return [(f["rule"], f["line"], f["first_line"]) for f in report["findings"] if "first_line" in f]

    def test_a_passage_is_passed_over_only_where_a_repeated_sentence_stands(self):
        text = "%s。\n\n%s。她没有抬头。\n\n后来她总想起%s的样子。\n" % (SPAN, SPAN, SPAN)
        self.assertEqual(self.hits(text), [("repeated-sentence", 3, 1), ("repeated-span", 5, 1)])
        off = [{"rule": "repeated-sentence", "reason": "这本书整章用复沓"}]
        self.assertEqual(self.hits(text, off=off), [("repeated-span", 3, 1), ("repeated-span", 5, 1)])

    def test_a_pasted_passage_is_named_by_the_line_it_begins_on(self):
        passage = SPAN + "，也没念出声。\n"
        self.assertEqual(self.hits("他走了。\n\n%s\n雨停了。\n\n%s\n她笑。\n" % (passage, passage)), [("repeated-sentence", 7, 3)])
        cut = "%s，也没\n念出声。\n" % SPAN  # broken by hand, so no line of it is a sentence that stands twice
        self.assertEqual(self.hits("他走了。\n\n%s\n雨停了。\n\n%s\n她笑。\n" % (cut, cut + "他")),
                         [("repeated-sentence", 8, 3), ("repeated-span", 8, 3)])
        self.assertEqual(self.hits("他走了。%s，也\n\n雨停了。%s，又\n" % (SPAN, SPAN)), [("repeated-span", 3, 1)])
        report = stats.inspect("他走了。%s，也\n\n雨停了。%s，又\n" % (SPAN, SPAN))
        self.assertTrue(report["findings"][0]["text"].startswith("掌柜"), report["findings"])
        # a short sentence before it that is the same both times belongs to it
        report = stats.inspect("雨停了。%s，也\n\n雨停了。%s，又\n" % (SPAN, SPAN))
        self.assertTrue(report["findings"][0]["text"].startswith("雨停了掌柜"), report["findings"])

    def test_the_text_report_prints_what_an_exemption_has_to_repeat(self):
        sentence = SPAN + "，才抬头看看门口站着的那个人，那人还是不说话。"
        report = stats.inspect("%s\n\n%s\n" % (sentence, sentence))
        shown = next(l for l in stats.report_text(report).split("\n") if "repeated-sentence" in l)
        text = shown.split("（不计标点）：", 1)[1]
        kept = {"rule": "repeated-sentence", "line": 3, "text": text, "reason": "作者要的回环"}
        report = stats.inspect("%s\n\n%s\n" % (sentence, sentence), {"off": [], "ignore": [kept]})
        self.assertEqual((report["findings"], report["unused_ignores"], len(report["kept_with_reason"])), ([], [], 1))
        self.assertIn(sentence, stats.report_text(report))

    def test_the_passage_check_is_switched_off_under_off_only(self):
        with tempfile.TemporaryDirectory() as folder:
            rules = Path(folder) / "rules.json"
            rules.write_bytes(json.dumps({"schema": stats.SCHEMA, "span_min_chars": 0}).encode("utf-8"))
            with self.assertRaisesRegex(ValueError, "span_min_chars.*off"):
                stats.load_rules(rules)

    def test_the_page_says_what_is_not_found(self):
        page = (REFERENCES / "continuity.md").read_bytes().decode("utf-8")
        same = "你明天真的要去县城吗？"
        for text in ("他说：“%s”\n\n她问：“%s”\n" % (same, same), "他站在门口……半天没有说话。\n\n他站在门口……半天没有说话。\n",
                     "他把那张纸条折了两折塞进\n袖口里头。\n\n他把那张纸条折了\n两折塞进袖口里头。\n",
                     "“救命——救命——救命——”\n", "“走吧！”“走吧！”“走吧！”三个孩子一起喊。\n"):
            self.assertEqual(stats.inspect(text)["findings"], [], text)
        for words in ("说话人写在前面", "句子中间带“……”", "段内手动折行", "中间用“，、；。！？……”隔开"):
            self.assertIn(words, page)


class StrictScan(first.ScanCase):
    def test_the_strict_scan_and_the_help_say_what_counts(self):
        code, report = self.scan(self.CLEAN)
        self.assertIn("只按次数或长短报的提示照样列出，不算在内；作者给这本书关掉、用 --hint 又跑了一遍的规则也不算",
                      report["summary"]["strict"]["rule"])
        code, text = here(CLI, "scan-chapter", self.write("c.md", self.CLEAN), "--strict", "--format", "text")
        self.assertIn("- strict: passed=True open_hits=0 count_only_hits=0\n", text)
        code, text = here(CLI, "scan-chapter", "--help")
        self.assertIn("hits that rest on a count or a length alone are listed and not counted", " ".join(text.split()))
        code, text = here(CARDS, "load", "--help")
        self.assertIn("gives this chapter, plus any named here", " ".join(text.split()))

    def test_a_word_the_book_counts_does_not_judge(self):
        text = "他下意识抬手。\n\n她下意识退开半步，撞翻了凳子。\n\n门外的人下意识回头。\n"
        for least, code, open_hits, count_only in ((3, 0, 0, 3), (1, 1, 3, 0)):
            rules = self.write("prose.json", {"terms": [{"id": "tic", "text": "下意识", "min_occurrences": least}]})
            end, report = self.scan(text, "--prose-rules", rules)
            strict = report["summary"]["strict"]
            self.assertEqual((end, strict["open_hits"], strict["count_only_hits"], report["summary"]["prose_findings"]),
                             (code, open_hits, count_only, 3), report["summary"])

    def test_a_rule_the_author_switched_off_is_listed_and_not_counted(self):
        text = "屋里的气氛顿时紧张起来，掌柜往后让了一步。\n"
        open_code, report = self.scan(text)
        hit = report["steps"][0]["output"]["findings"]
        self.assertEqual((open_code, len(hit)), (1, 1), report["summary"])
        rules = self.write("prose.json", {"off": [{"rule": hit[0]["rule"], "reason": "这本书要这种写法"}]})
        code, report = self.scan(text, "--prose-rules", rules, "--hint", "all")
        strict = report["summary"]["strict"]
        self.assertEqual((code, strict["passed"], strict["open_hits"], strict["switched_off_hits"]), (0, True, 0, 1), report["summary"])
        self.assertGreaterEqual(report["summary"]["prose_findings"], 1)
        code, shown = here(CLI, "scan-chapter", self.write("c.md", text), "--strict", "--prose-rules", rules, "--hint", "all",
                           "--format", "text")
        self.assertIn("- strict: passed=True open_hits=0 count_only_hits=0 switched_off_hits=1\n", shown)

    def test_any_scan_that_ended_without_a_result_is_no_pass(self):
        cli = _here.load(CLI)
        real = cli._run_tool
        original = self.write("o.md", self.CLEAN)
        for tool in ("dialogue_lines.py", "detail_check.py", "check_chapter_handoff.py"):
            for code, output in ((-9, None), (1, None), (-9, {"findings": []})):
                def stopped(name, args, tool=tool, code=code, output=output):
                    return {"tool": name, "returncode": code, "ok": False, "output": output} if name == tool else real(name, args)
                with mock.patch.object(cli, "_run_tool", stopped):
                    end, report = here(CLI, "scan-chapter", self.write("c.md", self.CLEAN), "--strict", "--original", original,
                                       "--handoff")
                strict = report["summary"]["strict"]
                self.assertEqual((end, strict["unread"], strict["passed"]), (1, [tool], False), (tool, code, output))

    def test_a_handoff_the_check_blocks_was_read(self):
        end, report = self.scan("<<<<<<< a\n她推开窗。\n=======\n她关上窗。\n>>>>>>> b\n", "--handoff")
        self.assertEqual((end, report["summary"]["handoff_status"]), (1, "blocked"), report["summary"])
        self.assertNotIn("check_chapter_handoff.py", report["summary"]["strict"]["unread"])


class NamesInsideWords(unittest.TestCase):
    speaker = first.SpeechTags.speaker

    def test_a_noun_that_begins_with_a_name_is_no_tag(self):
        for text, names, who in (("“你找谁？”门口站着一个老顾问。", "老顾", []), ("老周说：“坐。”厂里请的是老顾问。", "老顾,老周", ["老周"]),
                                 ("老周说：“往东。”出了门就是老街道。", "老街,老周", ["老周"]),
                                 ("老周说：“走。”她最爱看小小说。", "小小,老周", ["老周"])):
            self.assertEqual(self.speaker(text, names), who, text)

    def test_tags_are_still_found(self):
        for text in ("“他是谁？”老顾问。", "“他是谁？”这时老顾问。", "“他是谁？”坐在窗边的老顾问道。", "“他是谁？”坐在窗边的老顾问了一声。",
                     "后来老顾问：“他是谁？”", "旁边老顾问: “他是谁？”"):
            self.assertEqual(self.speaker(text, "老顾"), ["老顾"], text)


class CardsPerChapter(first.CardCase):
    def test_two_lists_of_chapters_are_refused(self):
        a, b = sorted(c for c, v in self.cards.items() if v["layer"] == "scene")[:2]
        code, report = here(CARDS, "check", "--project", self.config('"chapters": {"12": ["%s"]}, "chapters": {"13": ["%s"]}' % (a, b)))
        self.assertNotEqual(code, 0)
        self.assertIn("chapters 这一栏写了两遍", json.dumps(report, ensure_ascii=False) if isinstance(report, dict) else report)


if __name__ == "__main__":
    unittest.main()
