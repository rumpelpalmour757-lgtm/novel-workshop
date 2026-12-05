"""r5.63: a path kept in a record is used only when it has the shape the tools write.

Two places in a store name a file: a blob reference ([blob:sha256:<hash> chars:<n> path:<file>], written by compact)
and the history_path of an archived chapter (written by archive-chapters). Both are meant to be relative to the folder
the store lies in. r5.61 and r5.62 joined whatever the record said onto that folder, so an absolute path or one with
".." reached files elsewhere: an archived record without a sha256 made status print another store's chapter, and a
reopen event copied that chapter into this store.

From r5.63 (chapter_gate.py is a locked file; the author approved this edit) a path is used only when, split on "/",
no part is empty, "." or "..", none holds a backslash, a colon or NUL, and none is made of dots and spaces only. The
rule reads the text alone and is applied before any file is touched:

- a blob reference with another kind of path is not followed; the two names built from the hash
  (learning-blobs/<16 hex>.txt, learning-blobs/<64 hex>.txt) are still tried;
- an archived chapter whose history_path is of another kind is never read from that path. Since the author's word of
  2026-12-04 it is not refused outright either: the text after the last "/" is taken as the file name, and when
  that name alone passes the rule the file is looked for in one place, learning-history/<that name> in the store
  folder, and read after the checks below. When it is not there the answer is missing_history and says where to
  copy it; when the name does not pass the rule the store is invalid, as before. (Before that day every such path
  was an invalid store, which locked out archives r5.62 itself had written under a folder with such a name:
  tests/test_r563_store_folders.py.)
- for a path the rule accepts, the second place the gate looks (learning-history/<chapter_id>.json) is tried only
  when that name passes the same rule;
- an archived chapter's record must carry the 64-hex sha256 of its file, and the file must match it.

The rule confines the paths in the record. It does not look at links: a link inside the store folder that points
elsewhere is followed by the operating system as before. Stores written by r5.62 (tests/fixtures/r562-written-stores,
made with r5.62's own learning_loop.py: compact, then archive-chapters --keep-recent 1) read as before.

Run with synthetic text on this machine's platform; the scripts follow --package-root (NW_PACKAGE_ROOT). The rows on
Windows drive letters, UNC paths and device names are decided on the text; what Windows itself does with such names
was not run here.
"""
import hashlib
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
from unittest import mock

sys.dont_write_bytecode = True

ROOT = Path(__file__).resolve().parents[1]
PKG = Path(os.environ.get("NW_PACKAGE_ROOT") or ROOT).resolve()
SCRIPTS = PKG / "skills" / "novel-workshop" / "scripts"
FIXTURES = ROOT / "tests" / "fixtures" / "r562-written-stores"

spec = importlib.util.spec_from_file_location("r563_paths_learning_loop", SCRIPTS / "learning_loop.py")
loop = importlib.util.module_from_spec(spec)
spec.loader.exec_module(loop)
gate = loop.chapter_gate  # the instance learning_loop.py itself loaded

AUTHOR = {"actor_role": "author", "mode": "human"}
STAGES = ("scope", "outline", "preparation", "draft", "review", "revision", "final")
VICTIM_WORDS = "合成：另一本书的章节内容"

# (path, used?, why). Every row is a decision, not an accident of the implementation.
PATHS = (
    ("learning-blobs/0123456789abcdef.txt", True, "what compact writes"),
    ("learning-history/ch01.json", True, "what archive-chapters writes"),
    ("sub/b/0123456789abcdef.txt", True, "a folder of the user's own inside the store folder"),
    ("0123456789abcdef.txt", True, "a file beside the store"),
    ("learning-history/甲-0123456789ab.json", True, "names need not be ASCII"),
    ("a b/c d.txt", True, "spaces inside a name"),
    ("x./y", True, "a dot at the end of a name that has other characters"),
    ("~/x", True, "a folder literally named ~ inside the store folder; nothing expands it"),
    ("NUL", True, "a plain name; a device of that name is not a regular file and is not read"),
    ("", False, "empty"),
    ("/etc/x", False, "absolute: the first part is empty"),
    ("//srv/share/x", False, "UNC written with slashes"),
    ("\\\\srv\\share\\x", False, "UNC: backslashes"),
    ("\\x", False, "backslash"),
    ("a\\..\\..\\x", False, "backslashes, which Windows reads as separators"),
    ("C:/x", False, "drive letter: a colon"),
    ("C:x", False, "drive-relative: a colon"),
    ("C:\\x", False, "drive letter and backslash"),
    ("name:stream", False, "a colon (an alternate stream on Windows)"),
    ("a/b.txt:ads", False, "a colon in a later part"),
    ("../x", False, "leaves the store folder"),
    ("a/../../x", False, "leaves the store folder after going in"),
    ("a/../b", False, "stays inside, but the tools never write .."),
    ("./a", False, "the tools never write ."),
    ("a/./b", False, "the tools never write ."),
    ("a//b", False, "an empty part"),
    ("a/", False, "an empty last part"),
    (".. ", False, "Windows drops trailing spaces: this is .."),
    ("x/.. ", False, "the same in a later part"),
    ("...", False, "dots only"),
    (" ", False, "spaces only"),
    ("a\0b", False, "NUL"),
)


def sha(data):
    return hashlib.sha256(data if isinstance(data, bytes) else data.encode("utf-8")).hexdigest()


def pointer(digest, path, chars=1):
    return "[blob:sha256:%s chars:%d path:%s]" % (digest, chars, path)


def write_store(folder, project_id, chapters=None):
    folder.mkdir(parents=True, exist_ok=True)
    store = folder / "learning-memory.md"
    payload = {"schema_version": 1, "project_id": project_id, "revision": 0, "data": {
        "demonstration_learning": {"enabled": False, "loop_enabled": False}, "demonstrations": {},
        "learning_runs": {}, "learning_events": {}, "chapter_confirmations": chapters or {}}}
    store.write_bytes(("# 合成记录\n\n<!-- NOVEL_WORKSHOP_LEARNING_START -->\n```json\n"
                       + json.dumps(payload, ensure_ascii=False)
                       + "\n```\n<!-- NOVEL_WORKSHOP_LEARNING_END -->\n").encode("utf-8"))
    return store


def send(store, project_id, **event):
    _, version = loop.read_store(store)
    return loop.apply_event(store, {"op": "chapter_gate", **event}, project_id, version)


def finished_chapter(store, project_id, chapter, words):
    """Seven stages, the workshop reviewing by itself (no teacher return), confirmed with synthetic words."""
    digest = sha(words)
    for number, stage in enumerate(STAGES):
        event = {"event_id": "%s-p%d" % (chapter, number), "chapter_id": chapter, "action": "present", "stage": stage,
                 "content": "%s（%s，%s）" % (words, chapter, stage), "source_ref": "合成展示#%d" % number}
        if stage in ("draft", "revision", "final"):
            event["artifact_sha256"] = digest
        shown = send(store, project_id, **event)
        confirm = {"event_id": "%s-c%d" % (chapter, number), "chapter_id": chapter, "action": "confirm",
                   "stage": stage, "presentation_id": shown["presentation_id"],
                   "presentation_version": shown["presentation_version"],
                   "author_quote": "定稿。" if stage == "final" else "合成：这一步可以。",
                   "source_ref": "合成确认#%d" % number, **AUTHOR}
        if stage == "final":
            confirm["decision"] = "accept_final_version"
        send(store, project_id, **confirm)


def archived_store(folder, project_id="syn-victim", chapter="ch01", words=VICTIM_WORDS):
    store = write_store(folder, project_id)
    send(store, project_id, event_id="cfg", action="configure", visual_required=False, teacher_handoff="host",
         author_quote="合成：这本不看图，工坊自己审。", source_ref="合成消息#1", **AUTHOR)
    finished_chapter(store, project_id, chapter, words)
    result = loop.archive_chapters(store, keep_recent=0)
    assert result["archived_chapters"] == [chapter], result
    record = loop.read_store(store)[0]["data"]["chapter_confirmations"][chapter]
    return store, record


def cli(store, chapter):
    result = subprocess.run([sys.executable, "-I", "-B", str(SCRIPTS / "chapter_gate.py"), "status", str(store),
                             "--chapter-id", chapter], capture_output=True, text=True, encoding="utf-8")
    return result.returncode, result.stdout + result.stderr


class Touched:
    """Records every path asked for with is_file / read_bytes while it is active."""

    def __enter__(self):
        self.paths = []
        is_file, read_bytes = Path.is_file, Path.read_bytes

        def seen_is_file(path, *args, **kwargs):
            self.paths.append(str(path))
            return is_file(path, *args, **kwargs)

        def seen_read_bytes(path, *args, **kwargs):
            self.paths.append(str(path))
            return read_bytes(path, *args, **kwargs)

        self.patches = [mock.patch.object(Path, "is_file", seen_is_file),
                        mock.patch.object(Path, "read_bytes", seen_read_bytes)]
        for patch in self.patches:
            patch.start()
        return self

    def __exit__(self, *exc):
        for patch in self.patches:
            patch.stop()


class Base(unittest.TestCase):
    def setUp(self):
        self.temp = tempfile.TemporaryDirectory()
        self.addCleanup(self.temp.cleanup)
        self.dir = Path(self.temp.name).resolve()


class TheRule(unittest.TestCase):
    def test_the_table(self):
        for path, used, why in PATHS:
            with self.subTest(path=path, why=why):
                self.assertIs(gate._plain_relative(path), used)

    def test_learning_loop_keeps_the_same_rule(self):
        # learning_loop.py carries its own copy, so that it still runs beside an older chapter_gate.py
        for path, used, why in PATHS:
            with self.subTest(path=path, why=why):
                self.assertIs(loop._plain_relative(path), used)
        for value in (None, 7, b"learning-blobs/x.txt", ["a"]):
            self.assertFalse(gate._plain_relative(value))
            self.assertFalse(loop._plain_relative(value))

    def test_what_the_tools_write_passes(self):
        for kind, name in (("markdown", "learning-memory.md"), ("json", "state.json")):
            raw = (FIXTURES / kind / name).read_bytes().decode("utf-8")
            paths = set(re.findall(r"path:([^\]\"]+)\]", raw))
            paths |= {record["history_path"] for record in
                      json.loads(raw[raw.index("{"):raw.rindex("}") + 1])["data"]["chapter_confirmations"].values()
                      if record.get("archived")}
            self.assertTrue(paths)
            for path in sorted(paths):
                with self.subTest(store=kind, path=path):
                    self.assertTrue(gate._plain_relative(path))


class BlobReferences(Base):
    def setUp(self):
        super().setUp()
        self.store_dir = self.dir / "store"
        self.store_dir.mkdir()
        self.text = "合成：存储目录外面的一段文字。"
        self.digest = sha(self.text)
        self.outside = self.dir / "outside.txt"
        self.outside.write_bytes(self.text.encode("utf-8"))

    def test_a_path_outside_the_store_folder_is_not_followed(self):
        for label, path in (("absolute", self.outside.as_posix()), ("dotdot", "../outside.txt"),
                            ("in and out", "learning-blobs/../../outside.txt"),
                            ("backslashes", "..\\outside.txt")):
            ref = pointer(self.digest, path)
            with self.subTest(path=label):
                with Touched() as touched:
                    self.assertEqual(gate._resolve_blob_text(ref, self.store_dir), ref)
                # only the two names built from the hash were looked for, both inside the store folder
                self.assertEqual(sorted(touched.paths),
                                 sorted(str(self.store_dir / "learning-blobs" / (name + ".txt"))
                                        for name in (self.digest[:16], self.digest)))
                with self.assertRaises(loop.LoopError) as caught:
                    loop._resolve_blob_text(ref, self.store_dir / "learning-memory.md")
                self.assertEqual(caught.exception.code, "missing_blob")

    def test_a_path_inside_is_followed_and_the_bytes_must_match(self):
        inside = self.store_dir / "sub" / "b"
        inside.mkdir(parents=True)
        (inside / "note.txt").write_bytes(self.text.encode("utf-8"))
        ref = pointer(self.digest, "sub/b/note.txt")
        self.assertEqual(gate._resolve_blob_text(ref, self.store_dir), self.text)
        self.assertEqual(loop._resolve_blob_text(ref, self.store_dir / "learning-memory.md"), self.text)
        wrong = pointer("1" * 64, "sub/b/note.txt")
        self.assertEqual(gate._resolve_blob_text(wrong, self.store_dir), wrong)

    def test_the_names_built_from_the_hash_are_still_tried(self):
        blobs = self.store_dir / "learning-blobs"
        blobs.mkdir()
        (blobs / (self.digest[:16] + ".txt")).write_bytes(self.text.encode("utf-8"))
        for path in ("../outside-gone.txt", "/nowhere/x.txt", "C:\\x.txt", "x.txt"):
            with self.subTest(path=path):
                ref = pointer(self.digest, path)
                self.assertEqual(gate._resolve_blob_text(ref, self.store_dir), self.text)
                self.assertEqual(loop._resolve_blob_text(ref, self.store_dir / "learning-memory.md"), self.text)

    def test_a_link_inside_the_store_folder_is_followed_as_before(self):
        # Not a guarantee: the limit of the rule. It confines the path in the record, not what the system reads.
        try:
            os.symlink(self.outside, self.store_dir / "link.txt")
        except (OSError, NotImplementedError) as error:
            self.skipTest("cannot make a link here: %s" % error)
        self.assertEqual(gate._resolve_blob_text(pointer(self.digest, "link.txt"), self.store_dir), self.text)

    def test_a_folder_named_tilde_is_a_folder_in_the_store(self):
        home = self.store_dir / "~"
        home.mkdir()
        (home / "x").write_bytes(self.text.encode("utf-8"))
        self.assertEqual(gate._resolve_blob_text(pointer(self.digest, "~/x"), self.store_dir), self.text)

    @unittest.skipIf(os.name == "nt", "NUL is a device on Windows; a file of that name cannot be made there")
    def test_a_file_named_like_a_windows_device_is_a_plain_file_here(self):
        (self.store_dir / "NUL").write_bytes(self.text.encode("utf-8"))
        self.assertEqual(gate._resolve_blob_text(pointer(self.digest, "NUL"), self.store_dir), self.text)


class ArchivedChapters(Base):
    def setUp(self):
        super().setUp()
        self.victim, self.record = archived_store(self.dir / "victim")
        self.history = self.victim.parent / self.record["history_path"]
        self.assertTrue(self.history.is_file())
        self.assertIn(VICTIM_WORDS, self.history.read_bytes().decode("utf-8"))

    def planted(self, name, history_path, sha256="real", chapter="ch01"):
        """Another store whose record for the chapter points at the first store's archive file."""
        record = {"archived": True, "chapter_id": chapter, "project_id": "syn-victim", "history_path": history_path}
        if sha256 is not None:
            record["sha256"] = self.record["sha256"] if sha256 == "real" else sha256
        return write_store(self.dir / name, "syn-victim", {chapter: record})

    def outside_paths(self):
        return (("absolute", self.history.as_posix()), ("dotdot", "../victim/" + self.record["history_path"]),
                ("in and out", "learning-history/../../victim/" + self.record["history_path"]),
                ("backslashes", "..\\victim\\learning-history\\ch01.json"))

    def test_the_tool_written_record_reads(self):
        self.assertEqual(self.record["history_path"], "learning-history/ch01.json")
        self.assertRegex(self.record["sha256"], r"^[0-9a-f]{64}$")
        code, out = cli(self.victim, "ch01")
        self.assertEqual(code, 0, out)
        self.assertEqual(json.loads(out)["status"], "final_confirmation_recorded")

    def test_a_history_path_outside_the_store_folder_is_never_read_from_there(self):
        for label, path in self.outside_paths():
            for sha256 in ("real", None):  # r5.62 read the file when the record carried no sha256, or the right one
                with self.subTest(path=label, sha256=sha256):
                    store = self.planted("planted-%s-%s" % (label.replace(" ", "-"), sha256), path, sha256)
                    # the name after the last "/" is plain for the first three; the fourth has no "/" at all
                    by_name = label != "backslashes"
                    expected = ("missing_history" if sha256 else "invalid_store") if by_name else "invalid_store"
                    code, out = cli(store, "ch01")
                    self.assertEqual(code, 2, out)
                    error = json.loads(out)
                    self.assertEqual(error["code"], expected)
                    if not by_name:
                        self.assertIn("history_path must stay inside the store folder", error["message"])
                    elif sha256 is None:
                        self.assertIn("must carry the sha256 of its history file", error["message"])
                    else:
                        self.assertIn("ch01.json is not there", error["message"])
                        self.assertIn("Copy the chapter's archive file into learning-history/", error["message"])
                        self.assertNotIn(path, error["message"])  # the path that is not used is not repeated
                    self.assertNotIn(VICTIM_WORDS, out)
                    self.assertNotIn("定稿", out)
                    payload = loop.read_store(store)[0]
                    with Touched() as touched:
                        with self.assertRaises(gate.GateError) as caught:
                            gate.status(payload, "ch01", store_dir=store.parent)
                    self.assertEqual(caught.exception.code, expected)
                    # the file the path names exists and has the right hash; it is not asked for. The one place
                    # looked at is learning-history/<name> in this store's folder, and only once the record has
                    # passed the checks made on its text.
                    self.assertEqual(touched.paths, [str(store.parent / "learning-history" / "ch01.json")]
                                     if expected == "missing_history" else [])

    def test_such_a_record_reads_only_a_matching_file_in_learning_history(self):
        other, other_record = archived_store(self.dir / "other", chapter="ch02", words="合成：同一本书的另一章")
        for label, path in self.outside_paths()[:3]:
            with self.subTest(path=label):
                store = self.planted("fallback-" + label.replace(" ", "-"), path, "real")
                folder = store.parent / "learning-history"
                folder.mkdir()
                # beside the store, where a plain bare name would be read from: not looked at for such a path
                shutil.copyfile(self.history, store.parent / "ch01.json")
                self.assertEqual(json.loads(cli(store, "ch01")[1])["code"], "missing_history")
                # the right name with other bytes
                (folder / "ch01.json").write_bytes(self.history.read_bytes() + b"\n")
                code, out = cli(store, "ch01")
                self.assertEqual((code, json.loads(out)["code"]), (2, "invalid_store"))
                self.assertIn("hash mismatch", out)
                # another chapter's archive under this name
                shutil.copyfile(other.parent / other_record["history_path"], folder / "ch01.json")
                code, out = cli(store, "ch01")
                self.assertEqual((code, json.loads(out)["code"]), (2, "invalid_store"))
                self.assertIn("hash mismatch", out)
                # the file itself: found by its name, checked against the sha256 in the record, read
                shutil.copyfile(self.history, folder / "ch01.json")
                payload = loop.read_store(store)[0]
                with Touched() as touched:
                    status = gate.status(payload, "ch01", store_dir=store.parent)
                self.assertEqual(status["status"], "final_confirmation_recorded")
                self.assertEqual(set(touched.paths), {str(folder / "ch01.json")})
                code, out = cli(store, "ch01")
                self.assertEqual((code, json.loads(out)["status"]), (0, "final_confirmation_recorded"), out)

    def test_a_matching_hash_does_not_carry_another_chapter_in(self):
        # the record names ch01 of this project; a file whose bytes match the sha256 in the record but which holds
        # another chapter, or the same chapter id of another project, is refused on what it holds
        other, other_record = archived_store(self.dir / "other", chapter="ch02", words="合成：同一本书的另一章")
        foreign, foreign_record = archived_store(self.dir / "foreign", project_id="syn-foreign")
        for label, source, record in (("another chapter", other, other_record),
                                      ("another project", foreign, foreign_record)):
            with self.subTest(file=label):
                store = self.planted("payload-" + label.replace(" ", "-"), "/gone/ch01.json", record["sha256"])
                (store.parent / "learning-history").mkdir()
                shutil.copyfile(source.parent / record["history_path"], store.parent / "learning-history" / "ch01.json")
                code, out = cli(store, "ch01")
                self.assertEqual((code, json.loads(out)["code"]), (2, "invalid_store"))
                self.assertIn("Invalid archived chapter payload", out)

    def test_a_name_that_is_not_plain_is_an_invalid_store(self):
        for number, path in enumerate(("", "/", "learning-history/", "/abs/", "h:1/..", "h:1/.", "h:1/...", "h:1/ ",
                                       "h:1/c:1.json", "h:1/a\\b.json", "..", "C:\\x\\ch01.json", "c:ch01.json",
                                       "h:1/ch01.json\0")):
            with self.subTest(path=path):
                store = self.planted("name-%d" % number, path, "real")
                (store.parent / "learning-history").mkdir()
                shutil.copyfile(self.history, store.parent / "learning-history" / "ch01.json")
                payload = loop.read_store(store)[0]
                with Touched() as touched:
                    with self.assertRaises(gate.GateError) as caught:
                        gate.status(payload, "ch01", store_dir=store.parent)
                self.assertEqual(caught.exception.code, "invalid_store")
                self.assertIn("history_path must stay inside the store folder", str(caught.exception))
                self.assertEqual(touched.paths, [])

    def test_a_reopen_event_does_not_copy_the_other_chapter_into_this_store(self):
        for label, path in self.outside_paths():
            for sha256 in (None, "real"):
                with self.subTest(path=label, sha256=sha256):
                    store = self.planted("reopen-%s-%s" % (label.replace(" ", "-"), sha256), path, sha256)
                    before = store.read_bytes()
                    with self.assertRaises(loop.LoopError) as caught:
                        send(store, "syn-victim", event_id="reopen-1", chapter_id="ch01", action="reopen",
                             stage="final", reason="合成：重开。", author_quote="合成：重开终稿。",
                             source_ref="合成消息#9")
                    self.assertEqual(caught.exception.code, "missing_history"
                                     if sha256 and label != "backslashes" else "invalid_store")
                    self.assertEqual(store.read_bytes(), before)
                    self.assertNotIn(VICTIM_WORDS.encode("utf-8"), store.read_bytes())
                    self.assertFalse((store.parent / "learning-history").exists())

    def test_the_second_place_is_tried_only_for_a_plain_chapter_id(self):
        # the gate also looks for learning-history/<chapter_id>.json; a chapter id must not steer that elsewhere
        chapter = "../../victim/learning-history/ch01"
        store = self.planted("by-chapter-id", "gone.json", "real", chapter=chapter)
        payload = loop.read_store(store)[0]
        with Touched() as touched:
            with self.assertRaises(gate.GateError) as caught:
                gate.status(payload, chapter, store_dir=store.parent)
        self.assertEqual(caught.exception.code, "missing_history")
        self.assertEqual(touched.paths, [str(store.parent / "gone.json")])
        # for a plain id the second place still works: the file is found there and must match the sha256
        store = self.planted("second-place", "moved-away.json", "real")
        (store.parent / "learning-history").mkdir()
        shutil.copyfile(self.history, store.parent / "learning-history" / "ch01.json")
        code, out = cli(store, "ch01")
        self.assertEqual(code, 0, out)
        self.assertEqual(json.loads(out)["status"], "final_confirmation_recorded")

    def test_an_archived_record_must_carry_the_sha256_of_its_file(self):
        real = self.record["sha256"]
        for label, value in (("missing", None), ("empty", ""), ("short", real[:63]), ("upper case", real.upper()),
                             ("not hex", "g" * 64), ("a number", 7), ("with a space", real + " ")):
            with self.subTest(sha256=label):
                store = self.planted("sha-" + label.replace(" ", "-"), "learning-history/ch01.json", value)
                (store.parent / "learning-history").mkdir()
                shutil.copyfile(self.history, store.parent / "learning-history" / "ch01.json")
                code, out = cli(store, "ch01")
                self.assertEqual(code, 2, out)
                error = json.loads(out)
                self.assertEqual(error["code"], "invalid_store")
                self.assertIn("must carry the sha256 of its history file", error["message"])
                self.assertNotIn(VICTIM_WORDS, out)

    def test_a_changed_or_missing_history_file_reads_as_before(self):
        store = self.planted("changed", "learning-history/ch01.json", "real")
        (store.parent / "learning-history").mkdir()
        target = store.parent / "learning-history" / "ch01.json"
        target.write_bytes(self.history.read_bytes() + b"\n")
        code, out = cli(store, "ch01")
        self.assertEqual((code, json.loads(out)["code"]), (2, "invalid_store"))
        self.assertIn("hash mismatch", out)
        target.unlink()
        code, out = cli(store, "ch01")
        self.assertEqual((code, json.loads(out)["code"]), (2, "missing_history"))
        # a file that is not JSON, with the sha256 of its bytes: the decode error is reported as it was in r5.62
        target.write_bytes("合成：不是 JSON。".encode("utf-8"))
        store = self.planted("not-json", "learning-history/ch01.json", sha(target.read_bytes()))
        (store.parent / "learning-history").mkdir()
        shutil.copyfile(target, store.parent / "learning-history" / "ch01.json")
        code, out = cli(store, "ch01")
        self.assertEqual((code, json.loads(out)["code"]), (2, "invalid_store"))
        self.assertNotIn("Traceback", out)


class StoresWrittenByR562(Base):
    """The fixtures were written by r5.62's learning_loop.py; nothing here was made by the code under test."""

    def copy(self, kind):
        target = self.dir / kind
        shutil.copytree(FIXTURES / kind, target)
        return target / ("state.json" if kind == "json" else "learning-memory.md")

    def test_archived_and_compacted_chapters_read(self):
        for kind, chapters in (("markdown", ("ch01", "ch 02", "ch03")), ("json", ("ch 02", "ch03"))):
            with self.subTest(store=kind):
                store = self.copy(kind)
                records = loop.read_store(store)[0]["data"]["chapter_confirmations"]
                # r5.62 named the file after the id with other characters turned into "_"
                self.assertEqual(records["ch 02"]["history_path"], "learning-history/ch_02.json")
                self.assertRegex(records["ch 02"]["sha256"], r"^[0-9a-f]{64}$")
                self.assertNotIn("archived", records["ch03"])
                for chapter in chapters:
                    code, out = cli(store, chapter)
                    self.assertEqual(code, 0, out)
                    status = json.loads(out)
                    self.assertEqual(status["status"], "final_confirmation_recorded")
                    self.assertNotIn("record_problems", status)
                    self.assertNotIn("text_unreadable", out)
                self.assertEqual(loop.status(store)["project_id"], "syn-r562")

    def test_the_kept_chapter_archives_under_this_version_and_the_old_ones_stay_readable(self):
        for kind in ("markdown", "json"):
            with self.subTest(store=kind):
                store = self.copy(kind)
                result = loop.archive_chapters(store, keep_recent=0)
                self.assertEqual(result["archived_chapters"], ["ch03"])
                records = loop.read_store(store)[0]["data"]["chapter_confirmations"]
                self.assertEqual(records["ch03"]["history_path"], "learning-history/ch03.json")
                for chapter in ("ch 02", "ch03"):
                    code, out = cli(store, chapter)
                    self.assertEqual(code, 0, out)
                    self.assertEqual(json.loads(out)["status"], "final_confirmation_recorded")


if __name__ == "__main__":
    unittest.main()
