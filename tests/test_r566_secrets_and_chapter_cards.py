"""r5.66: the three layers of a secret on the state card and in the views (chapter_state.py), and style cards given
per chapter in the book config (style_cards.py --chapter).

1. continuity.md asks for secrets to be kept in three layers: what the author has decided, what the reader has been
   told, what each person in the story knows. The card and the views list them apart: author_confirmed facts of the
   thing itself, each marked whether an accepted chapter already has the same value ("正文还没揭示" when not);
   known_by.读者 (reading order); known_by.<person>; beliefs apart. Only baseline facts (accepted from an accepted
   chapter, or author_confirmed) count; the card only those before its chapter.
2. A book config may give each chapter its cards (chapters). load / review / copied --chapter N load those and only
   those, under the same limits as naming them (layer limits, conflicts, exclude), which check also applies; a chapter
   with no cards gets NO_CARDS. Card content is not touched.
Material is invented test data, not literary judgment.
"""
import hashlib
import json
import os
from pathlib import Path
import subprocess
import sys
import tempfile
import unittest

sys.dont_write_bytecode = True
HERE = Path(__file__).resolve().parent
if str(HERE) not in sys.path:
    sys.path.insert(0, str(HERE))
import _prop as P  # noqa: E402
import _here  # noqa: E402

ROOT = Path(os.environ.get("NW_PACKAGE_ROOT", HERE.parent))
SKILL = ROOT / "skills" / "novel-workshop"
STATE = SKILL / "scripts" / "chapter_state.py"
CARDS = SKILL / "scripts" / "style_cards.py"
LIBRARY = SKILL / "assets" / "style-cards" / "cards.json"


def sha(data):
    return hashlib.sha256(data).hexdigest()


def run(script, *args, cwd=None):
    proc = subprocess.run([sys.executable, "-I", "-B", str(script), *map(str, args)], capture_output=True, cwd=cwd,
                          timeout=120)
    out = proc.stdout.decode("utf-8")
    try:
        return proc.returncode, json.loads(out)
    except ValueError:
        return proc.returncode, out


CH1 = "林岚在灯下拆开遗嘱，看完又折好。\n周远在门外，以为遗嘱写的是她。\n"
CH2 = "第二天，铜匣送到了当铺。\n"
AUTHOR = "作者 2026-12-10 在对话里定的：遗嘱把老宅留给周远"


def fact(fid, entity, attribute, value, chapter, layer="accepted", basis="text_statement", source=None, **extra):
    return dict({"id": fid, "entity": entity, "attribute": attribute, "value": value, "chapter": chapter,
                 "layer": layer, "basis": basis, "source": source or "第%02d章.md 第1行" % chapter}, **extra)


def truth(fid, entity, attribute, value, chapter):
    return fact(fid, entity, attribute, value, chapter, layer="author_confirmed", basis="author_confirmed",
                source=AUTHOR)


def ledger_with(facts, accepted=(1,)):
    texts = {1: CH1, 2: CH2}
    return {"schema": "fact-ledger/1",
            "entities": {"item:遗嘱": {"name": "遗嘱", "aliases": ["遗嘱"], "kind": "item"},
                         "item:铜匣": {"name": "铜匣", "aliases": ["铜匣"], "kind": "item"},
                         "person:林岚": {"name": "林岚", "aliases": ["林岚"], "kind": "person"},
                         "thread:老宅": {"name": "老宅", "aliases": ["老宅"], "kind": "thread"}},
            "chapters": {str(n): {"status": "accepted", "file": "第%02d章.md" % n,
                                  "sha256": sha(texts[n].encode("utf-8"))} for n in accepted},
            "facts": facts}


BASE_FACTS = [
    truth("A-01-01", "item:遗嘱", "heir", "周远", 1),
    fact("F-01-01", "item:遗嘱", "known_by.读者", False, 1),
    fact("F-01-02", "item:遗嘱", "known_by.林岚", True, 1, time="D1 21:00"),
    fact("F-01-03", "item:遗嘱", "belief.周远.heir", "林岚", 1, basis="inference"),
    truth("A-01-02", "item:铜匣", "location", "当铺", 1),
    fact("F-02-01", "item:铜匣", "location", "当铺", 2, basis="witnessed_action", change=True),
    truth("A-03-01", "item:遗嘱", "witness", "韩冯", 3),
    fact("C-01-09", "item:遗嘱", "known_by.读者", True, 1, layer="candidate", source="废稿"),
    fact("S-01-01", "item:遗嘱", "heir", "林岚", 1, layer="summary", basis="summary", source="摘要"),
]


class Book:
    def __init__(self, folder, facts=BASE_FACTS, accepted=(1, 2)):
        self.root = Path(folder)
        self.ledger = self.root / "ledger.json"
        self.ledger.write_bytes(json.dumps(ledger_with(facts, accepted), ensure_ascii=False, indent=1).encode("utf-8"))


class SecretsOnTheCard(unittest.TestCase):
    def setUp(self):
        self.tmp = tempfile.TemporaryDirectory()
        self.book = Book(self.tmp.name)

    def tearDown(self):
        self.tmp.cleanup()

    def secrets(self, command, *extra):
        code, report = run(STATE, command, self.book.ledger, *extra)
        self.assertEqual(code, 0, report)
        return {s["entity"]: s for s in report["secrets"]}

    def test_the_three_layers_are_listed_apart(self):
        will = self.secrets("card", "--chapter", 2)["item:遗嘱"]
        self.assertEqual([(r["attribute"], r["value"], r["in_text"]) for r in will["author_truth"]], [("heir", "周远", False)])
        self.assertEqual(will["not_yet_in_text"], ["heir"])
        self.assertEqual([(r["value"], r["chapter"]) for r in will["reader_knows"]], [(False, 1)])
        self.assertEqual([(r["person"], r["value"], r["time"]) for r in will["characters_know"]], [("林岚", True, "D1 21:00")])
        self.assertEqual([(r["attribute"], r["value"]) for r in will["beliefs"]], [("belief.周远.heir", "林岚")])

    def test_only_baseline_facts_before_the_chapter_count(self):
        secrets = self.secrets("card", "--chapter", 2)
        dumped = json.dumps(secrets, ensure_ascii=False)
        self.assertNotIn("C-01-09", dumped)  # a rejected draft does not tell the reader anything
        self.assertNotIn("S-01-01", dumped)  # a summary is not the author's truth
        self.assertNotIn("witness", dumped)  # decided for chapter 3: not on the card of chapter 2
        self.assertIn("witness", json.dumps(self.secrets("views", "--format", "json"), ensure_ascii=False))

    def test_an_answer_the_text_has_given_is_marked_as_given(self):
        # Before chapter 2 the author's answer (铜匣 is at the pawnshop) is not in the text yet.
        self.assertEqual(self.secrets("card", "--chapter", 2)["item:铜匣"]["not_yet_in_text"], ["location"])
        # From chapter 3 on, the accepted fact of chapter 2 is the latest: the answer is in the text, nothing is left.
        self.assertNotIn("item:铜匣", self.secrets("card", "--chapter", 3))
        # An answer the author confirmed after the text already gave the same value is marked as given.
        Book(self.tmp.name, [fact("F-01-05", "item:铜匣", "holder", "周远", 1, basis="witnessed_action"),
                             truth("A-01-05", "item:铜匣", "holder", "周远", 1)])
        box = self.secrets("card", "--chapter", 2)["item:铜匣"]
        self.assertEqual([(r["fact"], r["in_text"]) for r in box["author_truth"]], [("A-01-05", True)])
        self.assertEqual(box["not_yet_in_text"], [])

    def test_the_text_card_and_the_views_say_what_is_not_yet_in_the_text(self):
        code, text = run(STATE, "card", self.book.ledger, "--chapter", 2, "--format", "text")
        self.assertEqual(code, 0, text)
        self.assertIn("## 秘密分三层（作者真相／读者已知／人物已知）", text)
        self.assertIn("作者真相 heir：周远（正文还没揭示：只限制创作，不直接写进人物对白", text)
        self.assertIn("读者已知：false（第 1 章，按阅读先后）", text)
        self.assertIn("林岚 知道：true（第 1 章，故事时间 D1 21:00）", text)
        self.assertIn("猜测/误信 周远.heir：林岚", text)
        out = self.book.root / "views.md"
        self.assertEqual(run(STATE, "views", self.book.ledger, "--out", out)[0], 0)
        self.assertIn("## 秘密分三层", out.read_bytes().decode("utf-8"))

    def test_a_card_that_leaves_an_entity_out_leaves_its_secrets_out(self):
        secrets = self.secrets("card", "--chapter", 2, "--names", "铜匣")
        self.assertNotIn("item:遗嘱", secrets)

    def test_threads_are_not_listed_as_secrets(self):
        facts = BASE_FACTS + [truth("A-01-09", "thread:老宅", "status", "埋下", 1)]
        Book(self.tmp.name, facts)
        self.assertNotIn("thread:老宅", self.secrets("views", "--format", "json"))


ATTRIBUTES = ("heir", "location", "known_by.读者", "known_by.reader", "known_by.林岚", "known_by.周远",
              "belief.周远.heir", "record.heir", "claim.林岚.heir")
LAYERS = ("accepted", "author_confirmed", "candidate", "abandoned", "summary", "plan")


class SecretsFollowTheLedger(unittest.TestCase):
    """For any ledger of these attributes and layers, every row of the secrets is the latest baseline fact of its
    attribute, in the layer it says, and in_text says whether the accepted text has the value (text_has)."""

    def text_has(self, base, fact):
        """The rule of the page: the accepted text stood at the value when the author said it, or has come to it since;
        what a person knows goes by story time, so there any accepted fact counts."""
        def order(g):
            return g["chapter"], g["_order"]
        written = [g for g in base if g["layer"] == "accepted" and (g["entity"], g["attribute"]) == (fact["entity"], fact["attribute"])]
        if not fact["attribute"].startswith("known_by.") or fact["attribute"] in ("known_by.读者", "known_by.reader"):
            stood = max(map(order, (g for g in written if order(g) < order(fact))), default=(0, 0))
            written = [g for g in written if order(g) >= stood]
        return any(g["value"] == fact["value"] and type(g["value"]) is type(fact["value"]) for g in written)

    def test_every_row_stands_on_the_ledger(self):
        state = _here.load(STATE)
        self.seen = {True: 0, False: 0}

        def generate(rng):
            facts = []
            for k in range(rng.randint(1, 14)):
                layer = rng.choice(LAYERS)
                basis = {"author_confirmed": "author_confirmed", "summary": "summary", "plan": "plan"}.get(layer, "text_statement")
                # Plain attributes half of the time and few values, so the same answer is often both decided by
                # the author and given by the text (in_text true) as well as not (in_text false).
                attribute = rng.choice(ATTRIBUTES[:2]) if rng.random() < 0.5 else rng.choice(ATTRIBUTES)
                value = rng.choice(["周远", "林岚"] if attribute in ATTRIBUTES[:2] else ["周远", "林岚", True, False])
                facts.append(fact("X-%02d" % k, rng.choice(["item:遗嘱", "item:铜匣"]), attribute, value,
                                  rng.choice([1, 2, 3]), layer=layer, basis=basis,
                                  source=AUTHOR if layer == "author_confirmed" else None))
            return facts, rng.choice([2, 3, 4])

        def prop(case):
            facts, chapter = case
            folder = Path(tempfile.mkdtemp())
            try:
                Book(folder, facts)
                ledger = state.fact_guard.load_ledger(folder / "ledger.json")
            finally:
                for path in folder.iterdir():
                    path.unlink()
                folder.rmdir()
            report = state.card(ledger, chapter)
            base = state._baseline(ledger, before=chapter)
            latest = state._latest(base)
            by_id = {f["id"]: f for f in base}
            for item in report["secrets"]:
                rows = item["author_truth"] + item["reader_knows"] + item["characters_know"] + item["beliefs"]
                self.assertTrue(rows)
                for row in rows:
                    f = by_id[row["fact"]]  # KeyError: a row from outside the baseline
                    self.assertIs(latest[(f["entity"], f["attribute"])], f)
                for row in item["author_truth"]:
                    f = by_id[row["fact"]]
                    self.assertEqual(f["layer"], "author_confirmed")
                    self.assertFalse(f["attribute"].startswith(("known_by.", "record.", "belief.", "claim.")))
                    self.seen[row["in_text"]] += 1
                for row in rows:
                    f = by_id[row["fact"]]
                    self.assertEqual(row.get("in_text"), self.text_has(base, f) if f["layer"] == "author_confirmed" else None)
                self.assertTrue(all(r["attribute"] in ("known_by.读者", "known_by.reader") for r in item["reader_knows"]))
                self.assertTrue(all(r["person"] not in ("读者", "reader") for r in item["characters_know"]))
            # and nothing is missed: every latest baseline fact of these kinds is somewhere in the secrets
            listed = {r["fact"] for item in report["secrets"] for key in ("author_truth", "reader_knows", "characters_know",
                                                                            "beliefs") for r in item[key]}
            for (entity, attribute), f in latest.items():
                kind = (f["layer"] == "author_confirmed" and not attribute.startswith(("known_by.", "record.", "belief.", "claim."))
                        or attribute.startswith(("known_by.", "belief.")))
                self.assertEqual(f["id"] in listed, kind, f)

        P.check(self, generate, prop, cases=150)
        self.assertTrue(self.seen[True] and self.seen[False], self.seen)  # the generator reaches both answers


def config(path, **fields):
    data = dict({"format": "novel-workshop-style-card-config", "format_version": 1}, **fields)
    path.write_bytes(json.dumps(data, ensure_ascii=False).encode("utf-8"))
    return path


class ChapterCards(unittest.TestCase):
    def setUp(self):
        self.tmp = tempfile.TemporaryDirectory()
        self.dir = Path(self.tmp.name)
        library = json.loads(LIBRARY.read_bytes().decode("utf-8"))
        self.cards = {c["id"]: c for c in library["cards"]}
        self.pair = ["hemingway-iceberg", "tense-suspense-probe"]
        self.book = config(self.dir / "book.json", chapters={"3": self.pair})

    def tearDown(self):
        self.tmp.cleanup()

    def cards_cli(self, *args):
        return _here.run_main(CARDS, list(map(str, args)), self.dir)

    def test_a_chapter_loads_exactly_the_cards_named_for_it(self):
        by_chapter = self.cards_cli("load", "--chapter", 3, "--project", self.book)
        by_name = self.cards_cli("load", *self.pair)
        self.assertEqual(by_chapter[0], 0, by_chapter)
        self.assertEqual(by_chapter[1], by_name[1])  # the same directions, word for word
        for kind in ("review", "copied"):
            extra = ["--file", self.write("d.txt", "他没说话。")] if kind == "copied" else []
            self.assertEqual(self.cards_cli(kind, "--chapter", 3, "--project", self.book, *extra, "--format", "json"),
                             self.cards_cli(kind, *self.pair, "--project", self.book, *extra, "--format", "json"))

    def write(self, name, text):
        (self.dir / name).write_bytes(text.encode("utf-8"))
        return self.dir / name

    def test_a_chapter_with_no_cards_loads_none(self):
        code, out, _ = self.cards_cli("load", "--chapter", 4, "--project", self.book)
        self.assertEqual((code, json.loads(out)["status"]), (0, "NO_CARDS"))

    def test_a_fixed_base_card_still_comes_with_a_chapter_without_cards(self):
        base = next(cid for cid, c in sorted(self.cards.items()) if c["layer"] == "base")
        book = config(self.dir / "fixed.json", fixed_base_card=base, chapters={"3": self.pair})
        code, out, _ = self.cards_cli("load", "--chapter", 4, "--project", book)
        self.assertEqual(code, 0, out)
        self.assertIn(base, out)
        code, out, _ = self.cards_cli("load", "--chapter", 4, "--project", book, "--no-fixed-base")
        self.assertEqual(json.loads(out)["status"], "NO_CARDS")

    def test_chapter_needs_the_config_and_no_cards_at_all_is_refused(self):
        code, out, _ = self.cards_cli("load", "--chapter", 3)
        self.assertEqual((code, json.loads(out)["status"]), (2, "ERROR"))
        code, out, _ = self.cards_cli("load")
        self.assertEqual((code, json.loads(out)["status"]), (2, "ERROR"))

    def test_check_applies_the_limits_load_applies(self):
        clash = next((cid, c["conflicts_with"][0]) for cid, c in sorted(self.cards.items()) if c["conflicts_with"]
                     and c["conflicts_with"][0] in self.cards)
        scenes = sorted(cid for cid, c in self.cards.items() if c["layer"] == "scene")[:3]
        bad = config(self.dir / "bad.json", exclude=[self.pair[1]],
                     chapters={"1": list(clash), "02": [self.pair[0]], "3": [], "4": ["no-such-card"], "5": [self.pair[1]],
                               "6": scenes})
        code, out, _ = self.cards_cli("check", "--project", bad)
        problems = json.loads(out)["config"]["problems"]
        self.assertEqual(code, 1)
        self.assertEqual(len(problems), 6, problems)
        for words in ("chapters 1:", "02 is not a chapter number", "chapters 3 must be", "no-such-card", "chapters 5:",
                      "chapters 6: at most"):
            self.assertTrue(any(words in p for p in problems), (words, problems))
        code, out, _ = self.cards_cli("load", "--chapter", 3, "--project", bad)
        self.assertEqual(code, 2)  # a config with problems is refused, as before
        self.assertEqual(json.loads(self.cards_cli("check", "--project", self.book)[1])["status"], "OK")

    def test_the_card_library_is_not_changed(self):
        before = LIBRARY.read_bytes()
        self.cards_cli("load", "--chapter", 3, "--project", self.book)
        self.assertEqual(LIBRARY.read_bytes(), before)

    def test_the_cli_gives_the_same_answer_as_in_process(self):
        proc = subprocess.run([sys.executable, "-I", "-B", str(CARDS), "load", "--chapter", "3", "--project",
                               str(self.book)], capture_output=True, cwd=self.dir)
        here = self.cards_cli("load", "--chapter", 3, "--project", self.book)
        self.assertEqual((proc.returncode, proc.stdout.decode("utf-8").replace("\r\n", "\n")), here[:2])


class Documented(unittest.TestCase):
    def test_the_references_say_how(self):
        continuity = (SKILL / "references" / "continuity.md").read_bytes().decode("utf-8")
        cards = (SKILL / "references" / "style-cards.md").read_bytes().decode("utf-8")
        self.assertIn("**秘密分三层。**", continuity)
        self.assertIn("正文还没揭示", continuity)
        self.assertIn('"chapters": {"12": ["卡的id", "另一张卡的id"]}', cards)
        self.assertIn("--chapter 12 --project 配置文件", cards)


if __name__ == "__main__":
    unittest.main()
