"""Implicit invariants the tools rely on, written down and checked. Standard library only.

Each class states one invariant that no page or test said outright. Where it holds by construction it is checked on
generated inputs (tests/_prop.py, fixed seeds) or on the whole shipped data; where a generated input broke it, the
smallest input found is kept as an expected failure, so the suite stays green and says so, and turns red the day the
behaviour changes. The list with results is in tests/README.md ("不变量").
"""
import importlib.util
import json
import os
from pathlib import Path
import re
import shutil
import sys
import tempfile
import unittest

sys.dont_write_bytecode = True
HERE = Path(__file__).resolve().parent
if str(HERE) not in sys.path:
    sys.path.insert(0, str(HERE))
import _prop as P  # noqa: E402

ROOT = Path(os.environ.get("NW_PACKAGE_ROOT") or HERE.parent).resolve()
SKILL = ROOT / "skills" / "novel-workshop"
SCRIPTS = SKILL / "scripts"


def load(name, path=None):
    spec = importlib.util.spec_from_file_location("inv_" + name, path or SCRIPTS / (name + ".py"))
    module = importlib.util.module_from_spec(spec)
    sys.modules[spec.name] = module
    spec.loader.exec_module(module)
    return module


detail_check = load("detail_check")
dialogue_lines = load("dialogue_lines")
learning_loop = load("learning_loop")


def _edited_pair(rng):
    """An original of 1..12 sentences (some repeated) and a revision made of random deletions, insertions,
    one-character edits, moves and splits, each laid out in paragraphs at random."""
    pool = [P.sentence(rng, 2, 10) for _ in range(rng.randint(1, 12))]
    if rng.random() < 0.5:
        pool += [rng.choice(pool) for _ in range(rng.randint(0, 4))]
    original, revised = pool[:], pool[:]
    for _ in range(rng.randint(0, 6)):
        op = rng.choice("dimsx")
        if op == "d" and revised:
            revised.pop(rng.randrange(len(revised)))
        elif op == "i":
            revised.insert(rng.randint(0, len(revised)), P.sentence(rng))
        elif op == "m" and revised:
            k = rng.randrange(len(revised))
            chars = list(revised[k])
            if chars:  # "x" below may have left an empty piece
                chars[rng.randrange(len(chars))] = rng.choice(P.HAN)
            revised[k] = "".join(chars)
        elif op == "s" and len(revised) > 1:
            revised.insert(rng.randint(0, len(revised) - 1), revised.pop(rng.randrange(len(revised))))
        elif op == "x" and revised:
            k = rng.randrange(len(revised))
            s = revised[k]
            cut = max(1, len(s) // 2)
            revised[k:k + 1] = [s[:cut] + "。", s[cut:]]

    def lay_out(sentences):
        lines, line = [], ""
        for s in sentences:
            line += s
            if rng.random() < 0.4:
                lines.append(line)
                line = ""
        return "\n".join(lines + ([line] if line else []))
    return lay_out(original), lay_out(revised)


class AlignmentAccountsForEverySentence(unittest.TestCase):
    """detail_check.align: every sentence of each side lands in exactly one place (unchanged, moved, changed or
    unsure, deleted or added), and the unchanged pairs keep their order on both sides. Every count in a
    `changes` report rests on this; a sentence listed twice or dropped would make "0 条" mean nothing."""

    def test_each_sentence_once_and_unchanged_in_order(self):
        def prop(pair):
            _, a = detail_check.text_units(pair[0])
            _, b = detail_check.text_units(pair[1])
            al = detail_check.align(a, b)
            seen_a, seen_b = [], []
            for i, j in al["unchanged"] + al["moved"]:
                seen_a.append(i)
                seen_b.append(j)
            for _kind, _score, ia, jb in al["taken"]:
                seen_a.extend(ia)
                seen_b.extend(jb)
            seen_a.extend(al["deleted"])
            seen_b.extend(al["added"])
            self.assertEqual(sorted(seen_a), list(range(len(a))))
            self.assertEqual(sorted(seen_b), list(range(len(b))))
            kept = sorted(al["unchanged"])
            self.assertTrue(all(x[1] < y[1] for x, y in zip(kept, kept[1:])), kept)
        P.check(self, _edited_pair, prop, cases=1000)

    def test_a_text_against_itself_lists_nothing(self):
        def prop(pair):
            report = detail_check.changes(pair[0], pair[0])
            self.assertEqual(report["status"], "NOTHING_LISTED")
            self.assertEqual(report["counts"]["unchanged"], report["counts"]["original"]["sentences"])
        P.check(self, _edited_pair, prop, cases=300)

    @unittest.expectedFailure
    def test_deleted_one_way_is_added_the_other_way(self):
        """Not true, and no page promises it: when a sentence moved and its neighbour was rewritten, the two directions
        may pair the rewritten sentence differently, so one lists it as changed and the other as deleted and added.
        Seen in about 0.5% of the generated pairs (72 of 15,000); each direction by itself accounts for every
        sentence (the test above). This is the shortest pair found."""
        original, revised = "或实结同表件比？\n发体！\n定向。", "品体！\n定向。\n或实结同表件比？"
        forward, backward = detail_check.changes(original, revised), detail_check.changes(revised, original)
        self.assertEqual(sorted(d["text"] for d in forward["deleted"]), sorted(d["text"] for d in backward["added"]))


class SentenceSplitKeepsEveryCharacter(unittest.TestCase):
    """detail_check.split_line cuts a line into sentences without losing, adding or reordering a character (only
    the spaces around a cut go), and never returns an empty sentence."""

    def test_the_pieces_are_the_line(self):
        marks = "。！？!?…”」）"

        def generate(rng):
            return "".join(rng.choice([P.han(rng, 1, 5), rng.choice(marks), "“", "「", " ", "　"])
                           for _ in range(rng.randint(0, 25)))

        def prop(line):
            pieces = detail_check.split_line(line)
            self.assertTrue(all(piece.strip() for piece in pieces))
            self.assertEqual(re.sub(r"\s", "", "".join(pieces)), re.sub(r"\s", "", line))
        P.check(self, generate, prop, cases=2000)


class EveryQuoteIsListedOnce(unittest.TestCase):
    """dialogue_lines.inspect lists every quoted stretch of the chapter exactly once: under one speaker or as
    unattributed. A line listed under two people, or not at all, would hide the very thing the pass is for."""

    def test_speakers_plus_unattributed_is_every_quote(self):
        scene = ("{a}说：“{w}”", "“{w}”{a}问。", "{a}看了{b}一眼：“{w}”", "“{w}”", "{a}和{b}异口同声：“{w}”",
                 "“{w}”{a}说，“{w}”", "「{w}」{a}答。", "{a}没说话。")

        def generate(rng):
            people = P.names(rng, rng.randint(2, 4))
            paragraphs = []
            for _ in range(rng.randint(1, 12)):
                a, b = rng.sample(people, 2)
                paragraphs.append(rng.choice(scene).format(a=a, b=b, w=P.han(rng, 1, 10) + rng.choice("。？！")))
            return people, "\n\n".join(paragraphs)

        def prop(value):
            people, text = value
            report = dialogue_lines.inspect(text, names=people)
            listed = [(i["line"], i["text"]) for items in report["speakers"].values() for i in items]
            listed += [(i["line"], i["text"]) for i in report["unattributed"]]
            expected = []
            for number, line in enumerate(text.split("\n"), 1):
                expected += [(number, m.group()) for m in dialogue_lines.QUOTE.finditer(line)]
            self.assertEqual(sorted(listed), sorted(expected))
        P.check(self, generate, prop, cases=500)


class BlobsAreContentAddressed(unittest.TestCase):
    """learning_loop._write_blob: the same text always gives the same reference and reads back as itself; two
    texts never share a file; a file already under the short name with other bytes is never written over."""

    def test_same_text_same_file_other_text_other_file(self):
        def generate(rng):
            return [P.han(rng, 1, 50) for _ in range(rng.randint(1, 6))], rng.random() < 0.3

        def prop(value):
            texts, squatter = value
            with tempfile.TemporaryDirectory() as folder:
                store = Path(folder)
                blobs = store / "learning-blobs"
                if squatter:
                    blobs.mkdir()
                    taken = blobs / ("%s.txt" % learning_loop._hash(texts[0])[:16])
                    taken.write_bytes(b"someone else's bytes")
                refs = {}
                for text in texts + texts:
                    pointer, _ = learning_loop._write_blob(blobs, store, text)
                    self.assertEqual(refs.setdefault(text, pointer), pointer)
                    self.assertEqual(learning_loop._resolve_blob_text(pointer, store / "store.json"), text)
                paths = {p.rsplit("path:", 1)[1] for p in refs.values()}
                self.assertEqual(len(paths), len(refs))
                if squatter:
                    self.assertEqual(taken.read_bytes(), b"someone else's bytes")
        P.check(self, generate, prop, cases=300)


class ConditionalWritesLoseNothing(unittest.TestCase):
    """project_state.py (locked; only run here): two writers read the same snapshot and each changes some chapter
    keys. The first commit lands. The second, sent with its base, keeps both writers' changes when they touch
    different keys, and is refused with merge_conflict when both set one key to different values; sent without a
    base it is refused with stale_version. A refused commit leaves the file exactly as it was, and each commit that
    changes the data raises the revision by one. The expected outcome is worked out key by key from a plain model of
    a three-way merge and compared with the file."""

    def test_no_update_is_lost_and_no_conflict_is_written(self):
        project_state = load("project_state")

        def generate(rng):
            keys = ["k%d" % n for n in range(6)]
            start = {k: rng.randint(0, 3) for k in rng.sample(keys, rng.randint(0, 6))}
            first = {k: rng.randint(0, 3) for k in rng.sample(keys, rng.randint(1, 3))}
            second = {k: rng.randint(0, 3) for k in rng.sample(keys, rng.randint(1, 3))}
            return start, first, second, rng.random() < 0.8

        def data(chapters):
            return {"characters": {}, "settings": {}, "chapters": chapters}

        def model(start, current, proposed):
            merged, clash = {}, False
            for k in sorted(set(start) | set(current) | set(proposed)):
                b, c, p = (d.get(k, project_state.MISSING) for d in (start, current, proposed))
                value = c if p == b else p if c in (b, p) else None
                if p != b and c not in (b, p):
                    clash = True
                if value is not project_state.MISSING:
                    merged[k] = value
            return merged, clash

        def prop(value):
            start, first, second, with_base = value
            one_data, two_data = {**start, **first}, {**start, **second}
            with tempfile.TemporaryDirectory() as folder:
                path = Path(folder) / "state.json"
                project_state.init_state(path, "book", data(dict(start)))
                snap = project_state.read_state(path)
                project_state.commit_state(path, snap["version"], data(one_data))
                after_one = project_state.read_state(path)
                self.assertEqual(after_one["data"]["chapters"], one_data)
                self.assertEqual(after_one["revision"], int(one_data != start))
                stale = one_data != start
                merged, clash = model(start, one_data, two_data)
                expect_error = "stale_version" if stale and not with_base else \
                    "merge_conflict" if stale and clash else None
                try:
                    project_state.commit_state(path, snap["version"], data(two_data),
                                               base=snap if with_base else None)
                except project_state.StateError as exc:
                    self.assertEqual(exc.code, expect_error)
                    self.assertEqual(project_state.read_state(path), after_one, "a refused commit wrote")
                    return
                self.assertIsNone(expect_error, "the commit should have been refused")
                final = project_state.read_state(path)
                self.assertEqual(final["data"]["chapters"], merged if stale else two_data)
                self.assertEqual(final["revision"], after_one["revision"] + int(final["data"] != after_one["data"]))
                if stale:
                    for k, v in first.items():
                        if second.get(k, start.get(k)) == start.get(k):
                            self.assertEqual(final["data"]["chapters"][k], v, "the first writer's change was lost")
        P.check(self, generate, prop, cases=300)


class StyleCardLibraryIsConsistent(unittest.TestCase):
    """The 83 style cards (data only; not edited here): ids are unique; every layer is a declared layer; every
    conflicts_with names an existing card and is declared on both cards; no card recommends (lexical_shifts,
    kinetic_verbs) a word or pattern on its own blacklist or the global one; the per-layer limits of the
    composition name only declared layers."""

    def test_the_library_holds_together(self):
        library = json.loads((SKILL / "assets" / "style-cards" / "cards.json").read_bytes().decode("utf-8"))
        cards = library["cards"]
        ids = [card["id"] for card in cards]
        self.assertEqual(len(ids), len(set(ids)))
        self.assertEqual(len(cards), 83)
        layers = set(library["layers"])
        self.assertTrue(set(library["composition"]["max_per_layer"]) <= layers)
        self.assertTrue(set(library["composition"]["precedence"]) <= layers)
        by_id = {card["id"]: card for card in cards}
        glob = library["global"]
        global_patterns = [re.compile(p) for p in glob.get("blacklist_patterns", [])]
        for card in cards:
            with self.subTest(card=card["id"]):
                self.assertIn(card["layer"], layers)
                for other in card.get("conflicts_with", []):
                    self.assertIn(other, by_id)
                    self.assertIn(card["id"], by_id[other].get("conflicts_with", []))
                own_patterns = [re.compile(p) for p in card.get("blacklist_patterns", [])]
                for field in ("lexical_shifts", "kinetic_verbs"):
                    for advice in (card.get(field) or {}).values():
                        if not isinstance(advice, str):
                            continue
                        for word in card.get("blacklist", []) + glob.get("blacklist", []):
                            self.assertNotIn(word, advice)
                        for pattern in own_patterns + global_patterns:
                            self.assertIsNone(pattern.search(advice), pattern.pattern)


class ParallelRunIsTheSerialRun(unittest.TestCase):
    """tests/run_tests.py --jobs N loads each module in its own process. Together the workers must load exactly
    the tests the serial run loads: none twice, none left out."""

    def test_the_work_items_cover_the_suite_once(self):
        runner = sys.modules.get("__main__")
        if runner is None or not hasattr(runner, "build_suite"):
            runner = load("run_tests_for_invariant", HERE / "run_tests.py")

        def ids(suite):
            out = []
            for item in suite:
                out.extend(ids(item) if isinstance(item, unittest.TestSuite) else [item.id()])
            return out
        whole = ids(runner.build_suite())
        parts = []
        for item in runner._work_items():
            parts.extend(ids(runner.build_suite(item)))
        self.assertEqual(len(parts), len(set(parts)), "a test is loaded by two workers")
        self.assertEqual(sorted(parts), sorted(whole))


class DownloadableCheckerIsTheShippedChecker(unittest.TestCase):
    """docs/longform-team-workflow.md links tools/check_chapter_handoff.py for download and the package ships
    skills/novel-workshop/scripts/check_chapter_handoff.py. They are one program kept in two places (the link must
    keep working, so the copy stays); a fix made in one place only would give readers of the page an older checker."""

    def test_the_two_copies_are_the_same_bytes(self):
        tools_copy = ROOT / "tools" / "check_chapter_handoff.py"
        if not tools_copy.exists():
            self.skipTest("tools/ is not part of the package being checked")
        self.assertEqual(tools_copy.read_bytes(), (SCRIPTS / "check_chapter_handoff.py").read_bytes())


class ANameEndingInHalfAWordStillSpeaks(unittest.TestCase):
    """Found by SpeakerFollowsTheName (tests/test_properties_fixed_bugs.py) with names drawn from a pool that held 顾:
    renaming 老林 to 老顾 changed the attribution, because "顾问" (adviser) is listed in NOT_SPEECH_BEFORE and
    “……”老顾问。 was read as the noun. Kept as an expected failure in r5.65 work; fixed: a registered name that ends
    where a one-character verb starts, with the tag ending right after the verb, is the speaker. Without a registered
    name there, the word reading stays (顾问, 小说, 学问 are not tags)."""

    def test_the_counterexample(self):
        text = "“几点了？”老顾问。\n\n“几点了？”老林问。"
        report = dialogue_lines.inspect(text, names=["老顾", "老林"])
        self.assertEqual(sorted(report["speakers"]), ["老林", "老顾"])

    def test_every_listed_half_word_works_as_the_end_of_a_name(self):
        def generate(rng):
            verb = rng.choice(sorted(dialogue_lines.NOT_SPEECH_BEFORE))
            last = rng.choice(dialogue_lines.NOT_SPEECH_BEFORE[verb])
            name = rng.choice("老阿小大") + last
            other = "老" + rng.choice("林周岚韩冯")
            line = "“%s%s”" % (P.han(rng, 2, 8), rng.choice("。？！"))
            ending = rng.choice(["。", "：“好。”", "道。", "了一句。", "，转身走了。"])
            return name, other, line, verb, ending

        def prop(value):
            name, other, line, verb, ending = value
            if name == other or name in line or other in line:
                return
            text = "%s%s%s%s\n\n%s%s%s%s" % (line, name, verb, ending, line, other, verb, ending)
            control = dialogue_lines.inspect(line + other + verb + ending, names=[other])
            if not control["speakers"]:
                return  # the verb and ending do not make a tag even after a plain name
            report = dialogue_lines.inspect(text, names=[name, other])
            self.assertIn(name, report["speakers"], text)
            self.assertIn(other, report["speakers"], text)
        P.check(self, generate, prop, cases=300)

    def test_without_a_registered_name_the_word_reading_stays(self):
        for word, verb in (("顾问", "问"), ("小说", "说"), ("学问", "问"), ("知道", "道")):
            text = "他是%s。“走吧。”" % word
            report = dialogue_lines.inspect(text, names=["老林"])
            self.assertEqual(report["speakers"], {}, text)


if __name__ == "__main__":
    unittest.main()
