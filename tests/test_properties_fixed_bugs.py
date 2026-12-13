"""Property tests for bugs that were fixed: each test checks the whole class of inputs a fix was about, not the one
example that showed the bug. Standard library only; the inputs come from tests/_prop.py (fixed seeds, reproducible).

Each class names the fix it guards (docs/versions.md, tests/regression-cases.json) and how the property would have
caught the original bug. Nothing here changes a script: the locked files (tests/test_r562_locks.py and later) are
only read and run.
"""
import importlib.util
import json
import os
from pathlib import Path
import re
import shutil
import subprocess
import sys
import tempfile
import unittest

sys.dont_write_bytecode = True
HERE = Path(__file__).resolve().parent
if str(HERE) not in sys.path:
    sys.path.insert(0, str(HERE))
import _prop as P  # noqa: E402

ROOT = Path(os.environ.get("NW_PACKAGE_ROOT") or HERE.parent).resolve()
SCRIPTS = ROOT / "skills" / "novel-workshop" / "scripts"


def load(name):
    spec = importlib.util.spec_from_file_location("prop_" + name, SCRIPTS / (name + ".py"))
    module = importlib.util.module_from_spec(spec)
    sys.modules[spec.name] = module
    spec.loader.exec_module(module)
    return module


learning_loop = load("learning_loop")
chapter_gate = load("chapter_gate")
dialogue_lines = load("dialogue_lines")
detail_check = load("detail_check")


class TempDir(unittest.TestCase):
    def setUp(self):
        self.tmp = Path(tempfile.mkdtemp(prefix="nw-prop-"))
        self.addCleanup(shutil.rmtree, self.tmp, True)

    def fresh(self, name):
        folder = self.tmp / name
        if folder.exists():
            shutil.rmtree(folder)
        folder.mkdir(parents=True)
        return folder


# ---------------------------------------------------------------------------------------------------------------
# r5.63 (3) and r5.64 (1): archive file names. r5.62 turned every non-ASCII chapter id into chapter.json, so the
# second chapter archived replaced the first; up to r5.63 a chapter archived again replaced its own earlier file.

_ID_PIECES = ("第", "章", "一", "十", "1", "07", "ch", "Ch", "-", "_", ".", "!", " ", "a", "中", "/", ":", "x" * 130)


def _archive_ops(rng):
    ids = []
    while len(ids) < rng.randint(1, 6):
        cid = "".join(rng.choice(_ID_PIECES) for _ in range(rng.randint(1, 4)))
        # A plain id over 200 characters is refused by the file system for its length: a separate fix (r5.64/r5.65)
        # with its own message, tested in tests/test_r565_long_names.py.
        if cid not in ids and not (re.fullmatch(r"[A-Za-z0-9._-]+", cid) and len(cid) > 200):
            ids.append(cid)
    if rng.random() < 0.3:  # an id spelled like another id's hashed archive name
        other = rng.choice(ids)
        safe = re.sub(r"[^A-Za-z0-9._-]+", "_", other).strip("_") or "chapter"
        ids.append("%s-%s" % (safe[:120], learning_loop._hash(other)[:12]))
    return ids, [(rng.choice(ids), rng.randint(0, 3)) for _ in range(rng.randint(1, 12))]


def _document(chapter_id, version):
    return json.dumps({"project_id": "p", "chapter_id": chapter_id, "version": version},
                      ensure_ascii=False).encode("utf-8")


class ArchiveNamesNeverCollide(TempDir):
    """Any set of chapter ids, archived in any order and any number of times: no file is ever written over, and
    every archived (chapter, version) is held by a file. The r5.62 bug (two Chinese ids, one chapter.json) and the
    r5.63 bug (re-archive in place) both break the first half on the first case that hits them."""

    def test_no_file_is_replaced_and_every_archive_is_kept(self):
        def prop(value):
            ids, ops = value
            folder = self.fresh("history")
            written = {}
            for chapter_id, version in ops:
                doc = _document(chapter_id, version)
                target, same = learning_loop._archive_target(folder, chapter_id, "p", doc)
                if same:
                    self.assertEqual(target.read_bytes(), doc)
                else:
                    self.assertFalse(os.path.lexists(target), "chose a name that is taken: " + target.name)
                    target.write_bytes(doc)
                    written[target] = doc
                for path, data in written.items():
                    self.assertEqual(path.read_bytes(), data, "replaced " + path.name)
            held = {(json.loads(data)["chapter_id"], json.loads(data)["version"]) for data in written.values()}
            for op in ops:
                self.assertIn(op, held)
            self.assertEqual(len(held), len(written), "one archive written twice")
        P.check(self, _archive_ops, prop, cases=300)

    def test_two_different_ids_never_share_a_file(self):
        def prop(value):
            ids, _ = value
            folder = self.fresh("pairs")
            names = {}
            for chapter_id in ids:
                target, same = learning_loop._archive_target(folder, chapter_id, "p", _document(chapter_id, 0))
                self.assertFalse(same)
                target.write_bytes(_document(chapter_id, 0))
                names[chapter_id] = target.name
            self.assertEqual(len(set(names.values())), len(names), names)
        P.check(self, _archive_ops, prop, cases=300)


# ---------------------------------------------------------------------------------------------------------------
# r5.64 (2): compact moved every long string (quotes, reasons, source references) and the chapter then read as an
# invalid record. Only the four body fields may move, and what moved must read back byte for byte.

_KEYS = learning_loop.COMPACT_KEYS + ("quote", "source_ref", "reason", "note", "findings", "teacher")


def _record(rng, depth=0):
    roll = rng.random()
    if depth > 3 or roll < 0.4:
        return P.han(rng, 0, 30) if rng.random() < 0.5 else P.han(rng, 1, 6) * rng.randint(1, 120)
    if roll < 0.7:
        return {rng.choice(_KEYS) + ("" if rng.random() < 0.7 else str(rng.randint(0, 9))): _record(rng, depth + 1)
                for _ in range(rng.randint(0, 4))}
    if roll < 0.85:
        return [_record(rng, depth + 1) for _ in range(rng.randint(0, 4))]
    return rng.choice([None, True, 1, 2.5])


class CompactMovesOnlyBodies(TempDir):
    def test_only_the_four_body_fields_move_and_they_read_back_exactly(self):
        def generate(rng):
            return {"data": _record(rng)}, rng.choice([1, 20, 100, 400])

        def prop(value):
            record, min_chars = value
            original = json.loads(json.dumps(record))
            store = self.fresh("store")
            stats = {"fields_compacted": 0, "blobs_written": 0, "blobs_reused": 0}
            learning_loop._compact_walk(record, store / "learning-blobs", store, min_chars, stats)

            def same_shape(before, after, key=None, in_list=False):
                if isinstance(before, dict):
                    self.assertEqual(sorted(before), sorted(after))
                    for name in before:
                        same_shape(before[name], after[name], name)
                elif isinstance(before, list):
                    self.assertEqual(len(before), len(after))
                    for x, y in zip(before, after):
                        same_shape(x, y, None, True)
                elif before != after:
                    self.assertIn(key, learning_loop.COMPACT_KEYS, "moved a field that is not a body: %r" % key)
                    self.assertFalse(in_list, "moved a list item")
                    self.assertGreaterEqual(len(before), min_chars)
                    self.assertEqual(learning_loop._resolve_blob_text(after, store / "store.json"), before)
            same_shape(original, record)
            again = json.loads(json.dumps(record))
            learning_loop._compact_walk(again, store / "learning-blobs", store, min_chars, stats)
            self.assertEqual(again, record, "a second compact changed the record")
        P.check(self, generate, prop, cases=300)


# ---------------------------------------------------------------------------------------------------------------
# r5.63 (2): a path kept in a record is used only in the shape the tools write. learning_loop.py keeps its own copy
# of the chapter gate's rule ("so that this script still runs beside an older chapter_gate.py"): the two copies must
# agree, an accepted path never leaves the store folder, and every path the tools write is accepted.

_PATH_PARTS = ("a", "b", "..", ".", "learning-blobs", "learning-history", "x y", " ", ". .", "...", "C:", "c:\\x",
               "\\", "\0", "~", "中文", "", "a.b", "a.", " a")


def _path(rng):
    path = "/".join(rng.choice(_PATH_PARTS) for _ in range(rng.randint(1, 4)))
    return ("/" + path) if rng.random() < 0.2 else path


class RecordPathsStayInsideTheStore(unittest.TestCase):
    def test_the_two_copies_of_the_rule_agree_and_never_let_a_path_out(self):
        def prop(path):
            mine, gate = learning_loop._plain_relative(path), chapter_gate._plain_relative(path)
            self.assertEqual(mine, gate, "learning_loop and chapter_gate disagree")
            if mine:
                normal = os.path.normpath(path.replace("/", os.sep))
                self.assertFalse(os.path.isabs(normal) or normal == ".." or normal.startswith(".." + os.sep))
                self.assertFalse(os.path.splitdrive(normal)[0])
        P.check(self, _path, prop, cases=2000)

    def test_every_path_the_tools_write_is_accepted(self):
        def prop(chapter_id):
            with tempfile.TemporaryDirectory() as folder:
                target, _ = learning_loop._archive_target(Path(folder), chapter_id, "p", b"{}")
                self.assertTrue(learning_loop._plain_relative("learning-history/" + target.name), target.name)
            with tempfile.TemporaryDirectory() as folder:
                pointer, _ = learning_loop._write_blob(Path(folder) / "learning-blobs", Path(folder), chapter_id * 3)
                self.assertTrue(learning_loop._plain_relative(pointer.rsplit("path:", 1)[1].rstrip("]")), pointer)
        P.check(self, lambda rng: "".join(rng.choice(_ID_PIECES[:-1]) for _ in range(rng.randint(1, 5))), prop,
                cases=300)


# ---------------------------------------------------------------------------------------------------------------
# r5.61 -> r5.63 (1): a teacher return kept as a blob reference was checked against the hash in the reference
# without the file being read. Whatever the file holds, the text given back is either the exact text the hash
# names or a refusal; never other bytes.

class BlobTextIsCheckedAgainstTheFile(TempDir):
    def test_a_changed_or_missing_file_is_never_read_as_the_text(self):
        def generate(rng):
            text = P.han(rng, 1, 400)
            change = rng.choice(["none", "flip", "truncate", "append", "missing", "other-text", "crlf"])
            return text, change

        def prop(value):
            text, change = value
            store = self.fresh("store")
            pointer, _ = learning_loop._write_blob(store / "learning-blobs", store, text)
            path = store / pointer.rsplit("path:", 1)[1].rstrip("]")
            raw = path.read_bytes()
            if change == "flip":
                raw = raw[:-1] + bytes([raw[-1] ^ 1])
            elif change == "truncate":
                raw = raw[:-1]
            elif change == "append":
                raw = raw + b"x"
            elif change == "other-text":
                raw = (text + "改").encode("utf-8")
            elif change == "crlf":
                raw = raw.replace(b"\n", b"\r\n") + b"\r\n"
            if change == "missing":
                path.unlink()
            else:
                path.write_bytes(raw)
            intact = change == "none"
            # learning_loop raises when the file does not match; chapter_gate gives the reference back unchanged
            # (its status then lists the return as unreadable, r5.63). Neither may give back any other text.
            try:
                got = learning_loop._resolve_blob_text(pointer, store / "store.json")
            except learning_loop.LoopError:
                self.assertFalse(intact, "learning_loop refused an intact blob")
            else:
                self.assertEqual(got, text, "learning_loop gave back other text")
            got = chapter_gate._resolve_blob_text(pointer, store)
            self.assertEqual(got, text if intact else pointer, "chapter_gate gave back other text")
        P.check(self, generate, prop, cases=200)


# ---------------------------------------------------------------------------------------------------------------
# r5.63 (4): compact --blobs-dir / archive-chapters --history-dir outside the store folder were written to and
# reported success; the chapter then read as invalid. A folder is either inside the store folder with a path a
# record can carry, or refused before anything is written.

class FoldersOutsideTheStoreAreRefused(TempDir):
    def test_an_accepted_folder_is_inside_and_a_refused_one_is_not_created(self):
        parts = ("..", ".", "blobs", "中文", "a b", "x:y", "...", "deep")

        def generate(rng):
            return [rng.choice(parts) for _ in range(rng.randint(1, 4))], rng.random() < 0.3

        def prop(value):
            pieces, through_link = value
            base = self.fresh("case")
            store = base / "book"
            store.mkdir()
            (base / "elsewhere").mkdir()
            if through_link and hasattr(os, "symlink"):
                try:
                    os.symlink(str(base / "elsewhere"), str(store / "deep"), target_is_directory=True)
                except OSError:
                    pass
            option = str(store.joinpath(*pieces))
            before = sorted(str(p) for p in base.rglob("*"))
            try:
                target, relative = learning_loop._store_subdir(option, store, "learning-blobs", "--blobs-dir")
            except learning_loop.LoopError as exc:
                self.assertEqual(exc.code, "outside_store")
                self.assertEqual(sorted(str(p) for p in base.rglob("*")), before, "a refusal wrote something")
                return
            inside = Path(os.path.abspath(target)).resolve()
            self.assertTrue(inside == store.resolve() or store.resolve() in inside.parents, (option, inside))
            self.assertTrue(relative == "" or learning_loop._plain_relative(relative), relative)
        P.check(self, generate, prop, cases=300)


# ---------------------------------------------------------------------------------------------------------------
# Regression case T (tests/regression-cases.json): the reader took one speaker's line for another's. Attribution
# must follow the names, not their spelling: renaming the people consistently renames the speakers and nothing else.

_SCENE = ("{a}说：“{w}”", "“{w}”{a}问。", "{a}看了{b}一眼：“{w}”", "“{w}”", "{a}把杯子放下。“{w}”",
          "{a}和{b}异口同声：“{w}”", "{a}没说话。", "“{w}”{a}说，“{w}”")


def _scene(rng):
    people = P.names(rng, rng.randint(2, 4))
    paragraphs = []
    for _ in range(rng.randint(1, 10)):
        a, b = rng.sample(people, 2)
        paragraphs.append(rng.choice(_SCENE).format(a=a, b=b, w=P.han(rng, 2, 10) + rng.choice("。？！")))
    return people, "\n\n".join(paragraphs)


def _lines(report):
    out = [(speaker, item["line"], item["text"]) for speaker, items in report["speakers"].items() for item in items]
    return out + [(None, item["line"], item["text"]) for item in report["unattributed"]]


class SpeakerFollowsTheName(unittest.TestCase):
    def test_renaming_the_people_renames_the_speakers_only(self):
        def generate(rng):
            people, text = _scene(rng)
            renamed = people[:]
            rng.shuffle(renamed)
            return people, renamed, text

        def prop(value):
            people, renamed, text = value
            mapping = dict(zip(people, renamed))
            text2 = re.sub("|".join(map(re.escape, sorted(people, key=len, reverse=True))),
                           lambda m: mapping[m.group()], text)
            first = dialogue_lines.inspect(text, names=people)
            second = dialogue_lines.inspect(text2, names=renamed)
            expected = sorted((mapping.get(s) or "", line) for s, line, _ in _lines(first))
            self.assertEqual(sorted((s or "", line) for s, line, _ in _lines(second)), expected)
        P.check(self, generate, prop, cases=300)


# ---------------------------------------------------------------------------------------------------------------
# Regression case W: a polish added a line of dialogue that the original did not have, and the literal keep/avoid
# checks still passed. detail_check changes must list every quoted line put in as new and every one taken out as
# gone, wherever it stands.

class NewDialogueIsAlwaysListed(unittest.TestCase):
    def test_an_inserted_line_is_new_and_a_removed_line_is_gone(self):
        def generate(rng):
            _, text = _scene(rng)
            paragraphs = text.split("\n\n")
            line = "“%s%s”" % (P.han(rng, 4, 12, P.SPEECH_SAFE_HAN + "海港灯塔"), rng.choice("。？！"))
            where = rng.randint(0, len(paragraphs))
            alone = rng.random() < 0.5
            revised = paragraphs[:where] + [line if alone else "她抬起头：" + line] + paragraphs[where:]
            return "\n\n".join(paragraphs), "\n\n".join(revised), line

        def prop(value):
            original, revised, line = value
            if line in original:
                return
            forward = detail_check.changes(original, revised)
            self.assertIn(line, [item["text"] for item in forward["dialogue"]["new"]])
            backward = detail_check.changes(revised, original)
            self.assertIn(line, [item["text"] for item in backward["dialogue"]["gone"]])
        P.check(self, generate, prop, cases=200)


# ---------------------------------------------------------------------------------------------------------------
# r5.25 (Windows): the read-only tools must not change their answer with the line endings or a byte-order mark
# a Windows editor leaves. The one field allowed to differ is the SHA-256 of the raw file bytes.

_TOOLS = {
    "dialogue_lines": ["dialogue_lines.py", "{f}", "--format", "json", "--exchanges", "--long-lines"],
    "prose_lint": ["prose_lint.py", "{f}", "--hint", "all", "--format", "json"],
    "punctuation_lint": ["punctuation_lint.py", "{f}", "--format", "json"],
    "check_chapter_handoff": ["check_chapter_handoff.py", "{f}"],
    "detail_check": ["detail_check.py", "changes", "{f}", "{g}", "--format", "json"],
    "style_cards": ["style_cards.py", "match", "--file", "{f}"],
}
_RAW_HASH = re.compile(r'"sha256": "[0-9a-f]{64}"')


class LineEndingsDoNotChangeTheAnswer(TempDir):
    def run_tool(self, tool, text, other):
        folder = self.fresh("run")
        (folder / "ch.md").write_bytes(text)
        (folder / "other.md").write_bytes(other)
        args = [a.format(f=folder / "ch.md", g=folder / "other.md") for a in _TOOLS[tool]]
        proc = subprocess.run([sys.executable, "-I", "-B", str(SCRIPTS / args[0])] + args[1:], cwd=folder,
                              capture_output=True)
        out = proc.stdout.decode("utf-8", "replace").replace(str(folder), "<dir>")
        return proc.returncode, _RAW_HASH.sub('"sha256": "<raw bytes>"', out)

    def test_lf_crlf_and_bom_give_the_same_answer(self):
        def generate(rng):
            return _scene(rng)[1] + "\n\n" + P.sentence(rng) + "\n", _scene(rng)[1] + "\n"

        def prop(value):
            text, other = value
            for tool in _TOOLS:
                base = self.run_tool(tool, text.encode("utf-8"), other.encode("utf-8"))
                self.assertIn(base[0], (0, 1), tool + " failed on LF input")
                crlf = self.run_tool(tool, text.replace("\n", "\r\n").encode("utf-8"),
                                     other.replace("\n", "\r\n").encode("utf-8"))
                bom = self.run_tool(tool, b"\xef\xbb\xbf" + text.encode("utf-8"), b"\xef\xbb\xbf" + other.encode("utf-8"))
                self.assertEqual(crlf, base, tool + ": CRLF changed the answer")
                self.assertEqual(bom, base, tool + ": a byte-order mark changed the answer")
        P.check(self, generate, prop, cases=8)


if __name__ == "__main__":
    unittest.main()
