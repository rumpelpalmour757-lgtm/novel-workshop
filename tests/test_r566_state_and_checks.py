"""r5.66: chapter state card and write-back after acceptance (chapter_state.py); length and repetition scan
(chapter_stats.py) and nw_cli.py scan-chapter --strict.

1. Before a chapter: `card` lists what the accepted chapters before it say about the people, places and objects the
   chapter plan names, the persistent states, the open foreshadowing threads and the plans for this chapter. Facts of
   this chapter or later, and facts of chapters not accepted, are left out.
2. After the author accepts a chapter: `commit` turns its checked claims into accepted facts and registers the chapter
   with the SHA-256 of its file. It writes nothing when the ledger changed since it was read, when fact_guard.py check
   finds a conflict, when a review item is not decided, when the file is outside the chapters folder or the chapter is
   already accepted with other bytes. What it writes passes fact_guard.py status, and the next chapter's check stands
   on it.
3. `views` works the state, who knows what, the threads and the timeline out again from the ledger, and writes over a
   view file only if that file is one it wrote.
4. chapter_stats.py lists repeated sentences, repeated stretches and stutters; length and short paragraphs only when
   the book's rules give the numbers; a hit kept with a reason no longer counts. nw_cli.py scan-chapter --strict exits
   1 while any prose, punctuation or stats hit is open that does not rest on a count or a length alone.
"""
import hashlib
import importlib.util
import json
import os
from pathlib import Path
import random
import subprocess
import sys
import tempfile
import unittest

ROOT = Path(os.environ.get("NW_PACKAGE_ROOT", Path(__file__).resolve().parents[1]))
SKILL = ROOT / "skills" / "novel-workshop"
SCRIPTS = SKILL / "scripts"
STATE = SCRIPTS / "chapter_state.py"
STATS = SCRIPTS / "chapter_stats.py"
CLI = SCRIPTS / "nw_cli.py"
GUARD = SCRIPTS / "fact_guard.py"
CONTINUITY = SKILL / "references" / "continuity.md"


def load(path, name):
    spec = importlib.util.spec_from_file_location(name, path)
    module = importlib.util.module_from_spec(spec)
    sys.modules[name] = module
    spec.loader.exec_module(module)
    return module


def run(script, *args, cwd=None):
    proc = subprocess.run([sys.executable, "-I", "-B", str(script), *map(str, args)], capture_output=True,
                          cwd=cwd, timeout=120)
    out = proc.stdout.decode("utf-8")
    try:
        return proc.returncode, json.loads(out)
    except ValueError:
        return proc.returncode, out


def sha(data):
    return hashlib.sha256(data).hexdigest()


CH1 = "林岚把铜匣交给周远。\n她左手骨裂，提不了重物。\n门口那把黑伞没人认领。\n"
CH2 = "周远把铜匣锁进柜子。\n林岚用右手推开门，说：“黑伞是我师父的。”\n"
CH3 = "第二天一早，柜子里的铜匣还在。\n"


class Book:
    """A two-chapter book in a temporary folder: chapter 1 accepted, chapter 2 a candidate with claims."""

    def __init__(self, folder):
        self.root = Path(folder)
        self.chapters = self.root / "chapters"
        self.chapters.mkdir()
        for name, text in (("第01章.md", CH1), ("第02章.md", CH2), ("第03章.md", CH3)):
            (self.chapters / name).write_bytes(text.encode("utf-8"))
        self.ledger = self.root / "ledger.json"
        self.claims = self.root / "claims.json"
        self.write(self.ledger, {
            "schema": "fact-ledger/1",
            "entities": {
                "person:林岚": {"name": "林岚", "aliases": ["林岚"], "kind": "person"},
                "person:周远": {"name": "周远", "aliases": ["周远"], "kind": "person"},
                "person:韩冯": {"name": "韩冯", "aliases": ["韩冯"], "kind": "person"},
                "item:铜匣": {"name": "铜匣", "aliases": ["铜匣"], "kind": "item"},
                "thread:黑伞": {"name": "黑伞", "aliases": ["黑伞"], "kind": "thread"},
                "thread:旧账": {"name": "旧账", "aliases": ["旧账"], "kind": "伏笔"},
            },
            "chapters": {"1": {"status": "accepted", "file": "第01章.md", "sha256": sha(CH1.encode("utf-8")),
                               "story_time": "D1"}},
            "facts": [
                {"id": "F-01-01", "entity": "item:铜匣", "attribute": "holder", "value": "周远", "chapter": 1,
                 "layer": "accepted", "basis": "witnessed_action", "change": True,
                 "source": "第01章.md 第1行：林岚把铜匣交给周远"},
                {"id": "F-01-02", "entity": "person:林岚", "attribute": "injury.左手", "value": "骨裂", "chapter": 1,
                 "layer": "accepted", "basis": "text_statement", "persist": True,
                 "source": "第01章.md 第2行：她左手骨裂"},
                {"id": "F-01-03", "entity": "thread:黑伞", "attribute": "status", "value": "埋下", "chapter": 1,
                 "layer": "accepted", "basis": "text_statement", "source": "第01章.md 第3行：门口那把黑伞"},
                {"id": "F-01-04", "entity": "thread:旧账", "attribute": "status", "value": "回收", "chapter": 1,
                 "layer": "accepted", "basis": "text_statement", "source": "第01章.md 第3行"},
                {"id": "F-01-05", "entity": "person:周远", "attribute": "known_by.林岚", "value": True, "chapter": 1,
                 "layer": "accepted", "basis": "text_statement", "time": "D1 08:00", "source": "第01章.md 第1行"},
                {"id": "C-01-09", "entity": "person:韩冯", "attribute": "location", "value": "码头", "chapter": 1,
                 "layer": "candidate", "basis": "text_statement", "source": "废稿"},
                {"id": "P-02-01", "entity": "thread:黑伞", "attribute": "status", "value": "推进", "chapter": 2,
                 "layer": "plan", "basis": "plan", "source": "章纲"},
                {"id": "F-02-99", "entity": "item:铜匣", "attribute": "location", "value": "井底", "chapter": 2,
                 "layer": "summary", "basis": "summary", "source": "摘要"},
            ],
        })
        self.claims_for(2, "第02章.md", CH2, [
            {"id": "C-02-01", "entity": "item:铜匣", "attribute": "location", "value": "柜子",
             "basis": "witnessed_action", "quote": "周远把铜匣锁进柜子", "change": True},
            {"id": "C-02-02", "entity": "thread:黑伞", "attribute": "status", "value": "推进",
             "basis": "text_statement", "quote": "黑伞是我师父的", "change": True},
        ], story_time="D2")

    @staticmethod
    def write(path, data):
        path.write_bytes(json.dumps(data, ensure_ascii=False, indent=2).encode("utf-8"))

    def claims_for(self, chapter, name, text, claims, story_time=None, path=None):
        data = {"schema": "fact-claims/1", "chapter": chapter, "candidate": "chapters/" + name,
                "candidate_sha256": sha(text.encode("utf-8")), "extracted_by": "self_check", "claims": claims}
        if story_time:
            data["story_time"] = story_time
        self.write(path or self.claims, data)

    def ledger_sha(self):
        return sha(self.ledger.read_bytes())

    def commit(self, *extra, claims=None):
        return run(STATE, "commit", self.ledger, claims or self.claims, "--chapters-dir", self.chapters,
                   "--expect-ledger-sha256", self.ledger_sha(), "--author-said", "第二章就这样，采纳", *extra)


DECIDED = ("--decided", "F-C-02-01", "--decided", "F-C-02-02", "--decided", "W-F-01-02")


class StateCard(unittest.TestCase):
    def setUp(self):
        self.tmp = tempfile.TemporaryDirectory()
        self.book = Book(self.tmp.name)

    def tearDown(self):
        self.tmp.cleanup()

    def card(self, *extra):
        code, report = run(STATE, "card", self.book.ledger, "--chapter", 2, *extra)
        self.assertEqual(code, 0, report)
        return report

    def test_the_card_holds_what_the_plan_names_and_only_accepted_earlier_facts(self):
        plan = self.book.root / "plan.md"
        plan.write_bytes("第二章：周远收好铜匣，林岚认出黑伞。".encode("utf-8"))
        report = self.card("--plan", plan)
        names = [e["entity"] for e in report["entities"]]
        self.assertEqual(sorted(names), ["item:铜匣", "person:周远", "person:林岚"])
        self.assertEqual(report["left_out"], [{"entity": "person:韩冯", "name": "韩冯"}])
        box = next(e for e in report["entities"] if e["entity"] == "item:铜匣")
        self.assertEqual([(r["attribute"], r["value"]) for r in box["state"]], [("holder", "周远")])
        self.assertEqual([(p["entity"], p["attribute"], p["value"]) for p in report["persistent_states"]],
                         [("person:林岚", "injury.左手", "骨裂")])
        self.assertEqual([t["entity"] for t in report["open_threads"]], ["thread:黑伞"])
        self.assertEqual([p["fact"] for p in report["plans_for_this_chapter"]], ["P-02-01"])
        self.assertEqual(report["ledger_sha256"], self.book.ledger_sha())

    def test_without_a_plan_every_entity_is_on_the_card(self):
        report = self.card()
        self.assertEqual(len(report["entities"]), 4)
        self.assertEqual(report["left_out"], [])

    def test_the_text_card_marks_persistent_states_and_plans(self):
        code, text = run(STATE, "card", self.book.ledger, "--chapter", 2, "--names", "林岚", "--format", "text")
        self.assertEqual(code, 0)
        self.assertIn("【持续】injury.左手：骨裂", text)
        self.assertIn("## 本章规划（不是事实）", text)
        self.assertIn("黑伞：埋下，首次入账 第 1 章（章纲没提到）", text)


class WriteBack(unittest.TestCase):
    def setUp(self):
        self.tmp = tempfile.TemporaryDirectory()
        self.book = Book(self.tmp.name)

    def tearDown(self):
        self.tmp.cleanup()

    def assertUnchanged(self, before):
        self.assertEqual(self.book.ledger.read_bytes(), before)

    def test_undecided_review_items_stop_the_write(self):
        before = self.book.ledger.read_bytes()
        code, report = self.book.commit()
        self.assertEqual((code, report["code"]), (1, "undecided_review_items"), report)
        self.assertEqual(report["undecided"], ["F-C-02-01", "F-C-02-02", "W-F-01-02"])
        self.assertUnchanged(before)

    def test_a_changed_ledger_stops_the_write(self):
        before = self.book.ledger.read_bytes()
        code, report = run(STATE, "commit", self.book.ledger, self.book.claims, "--chapters-dir", self.book.chapters,
                           "--expect-ledger-sha256", "0" * 64, "--author-said", "采纳", *DECIDED)
        self.assertEqual((code, report["code"]), (1, "stale_ledger"), report)
        self.assertUnchanged(before)

    def test_a_conflict_stops_the_write(self):
        self.book.claims_for(2, "第02章.md", CH2, [
            {"id": "C-02-01", "entity": "item:铜匣", "attribute": "holder", "value": "林岚",
             "basis": "witnessed_action", "quote": "周远把铜匣锁进柜子"}])
        before = self.book.ledger.read_bytes()
        code, report = self.book.commit()
        self.assertEqual((code, report["code"]), (1, "check_failed"), report)
        self.assertEqual(report["check_status"], "CONFLICTS")
        self.assertUnchanged(before)

    def test_a_quote_not_in_the_chapter_stops_the_write(self):
        self.book.claims_for(2, "第02章.md", CH2, [
            {"id": "C-02-01", "entity": "item:铜匣", "attribute": "location", "value": "柜子",
             "basis": "witnessed_action", "quote": "这句话正文里没有", "change": True}])
        before = self.book.ledger.read_bytes()
        code, report = self.book.commit()
        self.assertEqual((code, report["code"]), (1, "check_failed"), report)
        self.assertUnchanged(before)

    def test_a_file_outside_the_chapters_folder_is_refused(self):
        (self.book.root / "第02章.md").write_bytes(CH2.encode("utf-8"))
        data = json.loads(self.book.claims.read_bytes().decode("utf-8"))
        data["candidate"] = "第02章.md"
        self.book.write(self.book.claims, data)
        before = self.book.ledger.read_bytes()
        code, report = self.book.commit(*DECIDED)
        self.assertEqual((code, report["code"]), (1, "outside_chapters_dir"), report)
        self.assertUnchanged(before)

    def test_dry_run_writes_nothing(self):
        before = self.book.ledger.read_bytes()
        code, report = self.book.commit("--dry-run", *DECIDED)
        self.assertEqual((code, report["status"]), (0, "dry_run"), report)
        self.assertEqual(len(report["added_facts"]), 2)
        self.assertUnchanged(before)

    def test_decided_items_must_be_items_of_this_check(self):
        code, report = self.book.commit(*DECIDED, "--decided", "F-C-09-09")
        self.assertEqual(code, 2, report)

    def test_the_accepted_chapter_is_written_back_and_the_next_check_stands_on_it(self):
        code, report = self.book.commit(*DECIDED)
        self.assertEqual((code, report["status"]), (0, "saved"), report)
        ledger = json.loads(self.book.ledger.read_bytes().decode("utf-8"))
        entry = ledger["chapters"]["2"]
        self.assertEqual((entry["status"], entry["file"], entry["sha256"], entry["story_time"]),
                         ("accepted", "第02章.md", sha(CH2.encode("utf-8")), "D2"))
        self.assertEqual(entry["accepted_by_author"], "第二章就这样，采纳")
        added = [f for f in ledger["facts"] if f["chapter"] == 2 and f["layer"] == "accepted"]
        self.assertEqual([(f["id"], f["entity"], f["attribute"], f["value"]) for f in added],
                         [("F-02-01", "item:铜匣", "location", "柜子"), ("F-02-02", "thread:黑伞", "status", "推进")])
        self.assertEqual(added[0]["source"], "第02章.md 第1行：周远把铜匣锁进柜子")
        self.assertEqual(added[1]["source"], "第02章.md 第2行：黑伞是我师父的")
        self.assertEqual(report["ledger_sha256"], self.book.ledger_sha())
        code, status = run(GUARD, "status", self.book.ledger, "--chapters-dir", self.book.chapters)
        self.assertEqual((code, status["status"], status["accepted_through_chapter"]), (0, "OK", 2), status)
        # Chapter 3 says the box is in the cupboard: before the write-back there was nothing to check it against.
        claims3 = self.book.root / "claims3.json"
        self.book.claims_for(3, "第03章.md", CH3, [
            {"id": "C-03-01", "entity": "item:铜匣", "attribute": "location", "value": "柜子",
             "basis": "witnessed_action", "quote": "柜子里的铜匣还在"}], path=claims3)
        code, check = run(GUARD, "check", self.book.ledger, claims3, "--chapters-dir", self.book.chapters)
        self.assertEqual((code, check["status"]), (0, "CONSISTENT"), check)
        # The card for chapter 3 now carries chapter 2's facts.
        code, card = run(STATE, "card", self.book.ledger, "--chapter", 3, "--names", "铜匣")
        box = next(e for e in card["entities"] if e["entity"] == "item:铜匣")
        self.assertIn(("location", "柜子", 2), [(r["attribute"], r["value"], r["chapter"]) for r in box["state"]])

    def test_committing_the_same_chapter_again_changes_nothing(self):
        self.assertEqual(self.book.commit(*DECIDED)[0], 0)
        before = self.book.ledger.read_bytes()
        code, report = self.book.commit()
        self.assertEqual((code, report["status"]), (0, "unchanged"), report)
        self.assertUnchanged(before)

    def test_an_accepted_chapter_with_other_bytes_is_refused(self):
        self.assertEqual(self.book.commit(*DECIDED)[0], 0)
        changed = CH2 + "她把门带上。\n"
        (self.book.chapters / "第02章.md").write_bytes(changed.encode("utf-8"))
        self.book.claims_for(2, "第02章.md", changed, [], story_time="D2")
        before = self.book.ledger.read_bytes()
        code, report = self.book.commit()
        self.assertEqual((code, report["code"]), (1, "already_accepted"), report)
        self.assertUnchanged(before)

    def test_a_project_state_snapshot_is_not_written_here(self):
        snapshot = self.book.root / "state.json"
        self.book.write(snapshot, {"schema_version": 1, "data": {"facts": {"schema": "fact-ledger/1"}}})
        code, report = run(STATE, "commit", snapshot, self.book.claims, "--chapters-dir", self.book.chapters,
                           "--expect-ledger-sha256", sha(snapshot.read_bytes()), "--author-said", "采纳")
        self.assertEqual(code, 2, report)


class Views(unittest.TestCase):
    def setUp(self):
        self.tmp = tempfile.TemporaryDirectory()
        self.book = Book(self.tmp.name)

    def tearDown(self):
        self.tmp.cleanup()

    def test_views_are_worked_out_from_the_ledger(self):
        code, report = run(STATE, "views", self.book.ledger, "--format", "json")
        self.assertEqual(code, 0, report)
        threads = {t["entity"]: (t["status"], t["closed"]) for t in report["threads"]}
        self.assertEqual(threads, {"thread:黑伞": ("埋下", False), "thread:旧账": ("回收", True)})
        self.assertEqual([(k["person"], k["name"], k["value"]) for k in report["knowledge"]], [("林岚", "周远", True)])
        self.assertNotIn("井底", json.dumps(report, ensure_ascii=False))  # a summary is not a fact
        self.assertNotIn("码头", json.dumps(report, ensure_ascii=False))  # nor a fact from a rejected draft
        self.assertEqual([c["chapter"] for c in report["chapters"]], [1])

    def test_out_writes_a_view_and_never_over_another_file(self):
        out = self.book.root / "views.md"
        code, report = run(STATE, "views", self.book.ledger, "--out", out)
        self.assertEqual((code, report["status"]), (0, "written"), report)
        first = out.read_bytes().decode("utf-8")
        self.assertTrue(first.startswith("<!-- chapter_state.py views"))
        self.assertIn("黑伞【未收】：第 1 章 埋下", first)
        self.assertEqual(run(STATE, "views", self.book.ledger, "--out", out)[0], 0)
        notes = self.book.root / "notes.md"
        notes.write_bytes("作者的笔记\n".encode("utf-8"))
        code, report = run(STATE, "views", self.book.ledger, "--out", notes)
        self.assertEqual((code, report["code"]), (1, "not_a_generated_view"), report)
        self.assertEqual(notes.read_bytes(), "作者的笔记\n".encode("utf-8"))


stats = load(STATS, "r566_chapter_stats")


class LengthAndRepetition(unittest.TestCase):
    def rules(self, **values):
        return stats.load_rules(None) | values

    def test_each_kind_of_repetition_is_listed(self):
        text = ("雨下了一整夜，城门口的灯笼一盏接一盏地熄了。\n\n他看着她，他看着她，他看着她。\n\n"
                "雨下了一整夜，城门口的灯笼一盏接一盏地熄了。\n\n掌柜把账本翻到最后一页，用指头点着那行小字慢慢念出来\n\n"
                "后来掌柜把账本翻到最后一页用指头点着那行小字慢慢念出来给大家听\n")
        report = stats.inspect(text)
        self.assertEqual([(f["rule"], f["line"]) for f in report["findings"]],
                         [("stutter", 3), ("repeated-sentence", 5), ("repeated-span", 9)])
        self.assertEqual(report["findings"][1]["first_line"], 1)
        self.assertEqual(report["findings"][2]["first_line"], 7)

    def test_plain_prose_lists_nothing_and_counts_are_reported(self):
        text = "她推开窗。\n\n楼下卖馄饨的担子刚支起来，汤锅冒着白气。\n\n“两碗，多放葱。”\n"
        report = stats.inspect(text)
        self.assertEqual(report["findings"], [])
        self.assertEqual(report["stats"]["paragraphs"], 3)
        self.assertEqual(report["stats"]["short_paragraphs"], 2)
        self.assertNotIn("length", report["checks_run"])

    def test_length_and_short_paragraphs_only_with_the_books_numbers(self):
        text = "好。\n\n行。\n\n她把门关上，转身去厨房烧水，水壶是早上刚洗过的。\n"
        self.assertEqual(stats.inspect(text)["findings"], [])
        report = stats.inspect(text, self.rules(min_chars=100, max_short_paragraph_ratio=0.5))
        self.assertEqual(sorted(f["rule"] for f in report["findings"]), ["length", "short-paragraphs"])

    def test_a_hit_kept_with_a_reason_no_longer_counts(self):
        text = "他看着她，他看着她，他看着她。\n"
        keep = {"rule": "stutter", "line": 1, "text": "他看着她，他看着她，他看着她", "reason": "作者要的回环"}
        report = stats.inspect(text, self.rules(ignore=[keep]))
        self.assertEqual(report["findings"], [])
        self.assertEqual(report["kept_with_reason"][0]["reason"], "作者要的回环")
        off = stats.inspect(text, self.rules(off=[{"rule": "stutter", "reason": "这本书的口癖"}]))
        self.assertEqual((off["findings"], "stutter" in off["checks_run"]), ([], False))

    def test_line_endings_do_not_change_the_answer(self):
        text = "雨下了一整夜，城门口的灯笼一盏接一盏地熄了。\n\n雨下了一整夜，城门口的灯笼一盏接一盏地熄了。\n"
        self.assertEqual(stats.inspect(text)["findings"], stats.inspect(text.replace("\n", "\r\n"))["findings"])

    def test_a_sentence_written_twice_is_always_found(self):
        rng = random.Random(566)
        pool = "林周岚韩冯穗郝丁宋许沈陆蒋邹贺温江叶秦云霜梅松竹兰雪峰河川波涛远航灯火城门账本柜子"
        for case in range(200):
            sentences = ["".join(rng.choice(pool) for _ in range(rng.randint(3, 14))) + "。" for _ in range(6)]
            twice = "".join(rng.choice(pool) for _ in range(rng.randint(8, 14))) + "。"
            at, again = sorted(rng.sample(range(len(sentences) + 1), 2))
            sentences.insert(at, twice)
            sentences.insert(again + 1, twice)
            text = "\n\n".join(sentences) + "\n"
            rules = [f["rule"] for f in stats.inspect(text)["findings"]]
            self.assertIn("repeated-sentence", rules, "case %d: %s" % (case, text))

    def test_bad_rules_are_refused(self):
        with tempfile.TemporaryDirectory() as folder:
            chapter = Path(folder) / "c.md"
            chapter.write_bytes("她推开窗。\n".encode("utf-8"))
            for bad in ({"schema": "x"}, {"schema": stats.SCHEMA, "max_chars": -1},
                        {"schema": stats.SCHEMA, "max_short_paragraph_ratio": 2},
                        {"schema": stats.SCHEMA, "ignore": [{"rule": "stutter"}]},
                        {"schema": stats.SCHEMA, "words": 3}):
                rules = Path(folder) / "rules.json"
                rules.write_bytes(json.dumps(bad).encode("utf-8"))
                code, report = run(STATS, chapter, "--rules", rules)
                self.assertEqual(code, 2, (bad, report))


class StrictScan(unittest.TestCase):
    def scan(self, text, *extra):
        with tempfile.TemporaryDirectory() as folder:
            chapter = Path(folder) / "c.md"
            chapter.write_bytes(text.encode("utf-8"))
            return run(CLI, "scan-chapter", chapter, *extra)

    def test_strict_fails_while_a_hit_is_open_and_passes_on_clean_text(self):
        looping = "她推开窗。\n\n他看着她，他看着她，他看着她。\n"
        code, report = self.scan(looping)
        self.assertEqual((code, report["summary"]["stats_findings"]), (0, 1), report)
        self.assertNotIn("strict", report["summary"])
        code, report = self.scan(looping, "--strict")
        self.assertEqual(code, 1, report)
        self.assertFalse(report["summary"]["strict"]["passed"])
        code, report = self.scan("她推开窗。\n\n楼下卖馄饨的担子刚支起来。\n", "--strict")
        self.assertEqual((code, report["summary"]["strict"]["open_hits"]), (0, 0), report)
        self.assertTrue(report["summary"]["strict"]["passed"])


class Documented(unittest.TestCase):
    def test_the_reference_describes_both_tools(self):
        text = CONTINUITY.read_bytes().decode("utf-8")
        for words in ("## 章级状态卡与采纳后回写", "chapter_state.py card", "chapter_state.py commit",
                      "chapter_state.py views", "chapter_stats.py", "--strict"):
            self.assertIn(words, text)


if __name__ == "__main__":
    unittest.main()
