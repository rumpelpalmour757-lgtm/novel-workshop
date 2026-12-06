"""r5.63: two chapters are never archived to the same file.

archive-chapters (r5.61) wrote each finished chapter to learning-history/<name>.json, where <name> was the chapter id
with every run of characters other than A-Z a-z 0-9 . _ - turned into "_", or "chapter" when nothing was left. Two
ids written entirely in other characters (two Chinese chapter names, say) both became chapter.json: the second
replaced the first, the store kept the sha256 of the first, and the first chapter read as an invalid store from then
on. Ids that differed only in such characters ("ch 01" and "ch_01") met the same way.

From r5.63 (learning_loop.py, not a locked file):

- an id that is already such a plain name keeps the file name r5.61 and r5.62 gave it;
- any other id gets a short hash of the id added to the name;
- a file already there that holds another chapter, or that cannot be read as an archive, is never replaced: the
  chapter goes to the name with the hash, and when no name is free the command stops without replacing anything;
  only a regular file is opened to see what it holds: a folder, a named pipe or a link that leads nowhere under the
  name counts as "not an archive" without being opened (opening a pipe would wait for ever, with the store locked);
- the store keeps each chapter's history_path, so stores archived by r5.61 and r5.62 read as before
  (tests/fixtures/r562-written-stores was written by r5.62's own learning_loop.py).

What this does not bring back: a chapter whose archive file r5.62 already replaced with another chapter's.

Changed in r5.64, with the author's approval (2026-12-05), one case: a file under the chapter's name that holds this
same chapter with other bytes was replaced by the new archive (the case called it "used again"). That replacement
is what lost the first archive of a chapter that was reopened and archived again, so r5.64 never replaces it: the
case now pins that the file stays byte for byte and the chapter goes to a name with a hash of the new file added.
Nothing else in this file was changed (tests/test_r564_archive_generations.py holds the r5.64 cases).

Run on
Markdown and pure JSON stores with synthetic text, on this machine's platform; the scripts follow --package-root
(NW_PACKAGE_ROOT). File systems that fold upper and lower case were not run here.
"""
import hashlib
import importlib.util
import json
import os
from pathlib import Path
import shutil
import stat
import subprocess
import sys
import tempfile
import unittest

sys.dont_write_bytecode = True

ROOT = Path(__file__).resolve().parents[1]
PKG = Path(os.environ.get("NW_PACKAGE_ROOT") or ROOT).resolve()
SCRIPTS = PKG / "skills" / "novel-workshop" / "scripts"
FIXTURES = ROOT / "tests" / "fixtures" / "r562-written-stores"

spec = importlib.util.spec_from_file_location("r563_names_learning_loop", SCRIPTS / "learning_loop.py")
loop = importlib.util.module_from_spec(spec)
spec.loader.exec_module(loop)
gate = loop.chapter_gate  # the instance learning_loop.py itself loaded

AUTHOR = {"actor_role": "author", "mode": "human"}
STAGES = ("scope", "outline", "preparation", "draft", "review", "revision", "final")
KINDS = ("markdown", "json")
PROJECT = "syn-names"


def sha(text):
    return hashlib.sha256(text.encode("utf-8")).hexdigest()


def new_store(folder, kind, project_id=PROJECT):
    folder.mkdir(parents=True, exist_ok=True)
    if kind == "json":
        store = folder / "state.json"
        loop.state.init_state(store, project_id, None)
    else:
        store = folder / "learning-memory.md"
        payload = {"schema_version": 1, "project_id": project_id, "revision": 0, "data": {
            "demonstration_learning": {"enabled": False, "loop_enabled": False}, "demonstrations": {},
            "learning_runs": {}, "learning_events": {}}}
        store.write_bytes(("# 合成记录\n\n<!-- NOVEL_WORKSHOP_LEARNING_START -->\n```json\n" + json.dumps(payload)
                           + "\n```\n<!-- NOVEL_WORKSHOP_LEARNING_END -->\n").encode("utf-8"))
    send(store, project_id, event_id="cfg", action="configure", visual_required=False, teacher_handoff="host",
         author_quote="合成：这本不看图，工坊自己审。", source_ref="合成消息#1", **AUTHOR)
    return store


def send(store, project_id, **event):
    _, version = loop.read_store(store)
    return loop.apply_event(store, {"op": "chapter_gate", **event}, project_id, version)


def finish(store, chapter, key, project_id=PROJECT, teacher=False):
    """All seven stages of one chapter, confirmed with synthetic words. key keeps the event ids apart."""
    words = "合成：%s 的正文。" % chapter
    for number, stage in enumerate(STAGES):
        event = {"event_id": "%s-p%d" % (key, number), "chapter_id": chapter, "action": "present", "stage": stage,
                 "content": "%s（%s）" % (words, stage), "source_ref": "合成展示#%d" % number}
        if stage in ("draft", "revision", "final"):
            event["artifact_sha256"] = sha(words)
        if stage == "review" and teacher:
            send(store, project_id, event_id=key + "-return", chapter_id=chapter, action="teacher_return",
                 draft_presentation_id=shown["presentation_id"],
                 draft_presentation_version=shown["presentation_version"], draft_sha256=sha(words),
                 returned_text="合成教师批注：%s 可以再紧一点。" % chapter, source_ref="合成回传", teacher_name="合成教师")
            event["teacher_return_id"] = key + "-return"
        shown = send(store, project_id, **event)
        confirm = {"event_id": "%s-c%d" % (key, number), "chapter_id": chapter, "action": "confirm", "stage": stage,
                   "presentation_id": shown["presentation_id"], "presentation_version": shown["presentation_version"],
                   "author_quote": "定稿。" if stage == "final" else "合成：这一步可以。",
                   "source_ref": "合成确认#%d" % number, **AUTHOR}
        if stage == "final":
            confirm["decision"] = "accept_final_version"
        send(store, project_id, **confirm)


def records(store):
    return loop.read_store(store)[0]["data"]["chapter_confirmations"]


def cli_status(store, chapter):
    result = subprocess.run([sys.executable, "-I", "-B", str(SCRIPTS / "chapter_gate.py"), "status", str(store),
                             "--chapter-id", chapter], capture_output=True, text=True, encoding="utf-8")
    return result.returncode, json.loads(result.stdout or result.stderr)


class Base(unittest.TestCase):
    def setUp(self):
        self.temp = tempfile.TemporaryDirectory()
        self.addCleanup(self.temp.cleanup)
        self.dir = Path(self.temp.name).resolve()
        self.count = 0

    def store_with(self, kind, chapters):
        self.count += 1
        store = new_store(self.dir / ("book-%d" % self.count), kind)
        for number, chapter in enumerate(chapters):
            finish(store, chapter, "k%d" % number)
        return store

    def assertEachReadsBack(self, store, chapters):
        """Every chapter is archived to a file of its own that holds that chapter, and status reads it."""
        held = records(store)
        paths = [held[chapter]["history_path"] for chapter in chapters]
        self.assertEqual(len(set(paths)), len(chapters), paths)
        for chapter, path in zip(chapters, paths):
            self.assertIs(held[chapter]["archived"], True)
            self.assertTrue(gate._plain_relative(path), path)
            document = json.loads((store.parent / path).read_bytes().decode("utf-8"))
            self.assertEqual((document["project_id"], document["chapter_id"]), (PROJECT, chapter))
            code, status = cli_status(store, chapter)
            self.assertEqual((code, status.get("status")), (0, "final_confirmation_recorded"), status)
        return paths


class Names(Base):
    def test_two_ids_written_in_other_characters_get_a_file_each(self):
        for kind in KINDS:
            with self.subTest(store=kind):
                chapters = ["乙", "甲"]  # r5.62: both chapter.json, and the first then read as an invalid store
                store = self.store_with(kind, chapters)
                result = loop.archive_chapters(store, keep_recent=0)
                self.assertEqual(result["archived_chapters"], chapters)
                paths = self.assertEachReadsBack(store, chapters)
                for chapter, path in zip(chapters, paths):
                    self.assertEqual(path, "learning-history/chapter-%s.json" % sha(chapter)[:12])
                self.assertFalse((store.parent / "learning-history" / "chapter.json").exists())

    def test_a_plain_id_keeps_the_name_it_had(self):
        chapters = ["ch01", "v1.ch-02_a"]
        store = self.store_with("markdown", chapters)
        loop.archive_chapters(store, keep_recent=0)
        self.assertEqual(self.assertEachReadsBack(store, chapters),
                         ["learning-history/ch01.json", "learning-history/v1.ch-02_a.json"])

    def test_ids_that_differ_only_in_other_characters(self):
        chapters = ["ch 01", "ch/01", "ch:01", "ch_01"]  # r5.62: all four ch_01.json
        store = self.store_with("markdown", chapters)
        result = loop.archive_chapters(store, keep_recent=0)
        self.assertEqual(result["archived_chapters"], chapters)
        paths = self.assertEachReadsBack(store, chapters)
        self.assertEqual(paths[3], "learning-history/ch_01.json")
        for chapter, path in zip(chapters[:3], paths[:3]):
            self.assertEqual(path, "learning-history/ch_01-%s.json" % sha(chapter)[:12])

    def test_a_long_id_with_other_characters_still_gets_a_name_the_file_system_takes(self):
        # r5.62 archived such an id (the name was the id with "_" for the other characters). With the hash added in
        # full the name ran past the length a file name may have and the whole command stopped.
        chapters = ["x" * 236 + "\u00e9", "x" * 236 + "\u00fc"]
        store = self.store_with("markdown", chapters)
        result = loop.archive_chapters(store, keep_recent=0)
        self.assertEqual(result["archived_chapters"], chapters)
        paths = self.assertEachReadsBack(store, chapters)
        for chapter, path in zip(chapters, paths):
            self.assertEqual(path, "learning-history/%s-%s.json" % ("x" * 120, sha(chapter)[:12]))

    def test_ids_that_differ_only_in_case(self):
        # On a file system that folds case the second finds the first one's file there and takes the hashed name;
        # either way both read back. Only the file system of this machine was run.
        chapters = ["Ch01", "ch01"]
        store = self.store_with("markdown", chapters)
        loop.archive_chapters(store, keep_recent=0)
        self.assertEachReadsBack(store, chapters)

    def test_archiving_in_two_runs_gives_the_same_names(self):
        store = self.store_with("markdown", ["乙", "甲"])
        first = loop.archive_chapters(store, keep_recent=1)
        self.assertEqual(first["archived_chapters"], ["乙"])
        second = loop.archive_chapters(store, keep_recent=0)
        self.assertEqual(second["archived_chapters"], ["甲"])
        self.assertEachReadsBack(store, ["乙", "甲"])


class FilesAlreadyThere(Base):
    def planted(self, store, name, data):
        folder = store.parent / "learning-history"
        folder.mkdir(exist_ok=True)
        (folder / name).write_bytes(data)
        return folder / name

    def test_a_file_that_holds_another_chapter_is_not_replaced(self):
        other = json.dumps({"schema_version": 1, "project_id": PROJECT, "chapter_id": "another",
                            "chapter": {"note": "合成：别的章"}}, ensure_ascii=False).encode("utf-8")
        for label, data in (("another chapter", other),
                            ("another project", other.replace(PROJECT.encode(), b"syn-elsewhere")
                             .replace(b'"another"', b'"ch01"')),
                            ("not an archive", "合成：不是 JSON。".encode("utf-8")), ("empty", b"")):
            with self.subTest(file=label):
                store = self.store_with("markdown", ["ch01"])
                planted = self.planted(store, "ch01.json", data)
                loop.archive_chapters(store, keep_recent=0)
                self.assertEqual(planted.read_bytes(), data)
                self.assertEqual(self.assertEachReadsBack(store, ["ch01"]),
                                 ["learning-history/ch01-%s.json" % sha("ch01")[:12]])

    def test_a_file_nested_too_deep_to_parse_counts_as_not_an_archive(self):
        # Reading it as JSON ends in RecursionError, not ValueError; the command must not end in a traceback.
        data = b"[" * 200000 + b"]" * 200000
        store = self.store_with("markdown", ["ch01"])
        planted = self.planted(store, "ch01.json", data)
        result = subprocess.run([sys.executable, "-I", "-B", str(SCRIPTS / "learning_loop.py"), "archive-chapters",
                                 str(store), "--keep-recent", "0"], capture_output=True, text=True, encoding="utf-8")
        self.assertEqual(result.returncode, 0, result.stderr[-400:])
        self.assertNotIn("Traceback", result.stderr)
        self.assertEqual(json.loads(result.stdout)["archived_chapters"], ["ch01"])
        self.assertEqual(planted.read_bytes(), data)
        self.assertEqual(self.assertEachReadsBack(store, ["ch01"]),
                         ["learning-history/ch01-%s.json" % sha("ch01")[:12]])

    @unittest.skipUnless(hasattr(os, "mkfifo"), "no named pipes on this platform")
    def test_a_named_pipe_under_the_name_is_not_opened(self):
        # Opening it for reading waits until something writes to it: the command would hang with the store locked
        # (r5.62 did not look at what was there, it replaced it). The time limit turns such a hang into a failure.
        store = self.store_with("markdown", ["ch01"])
        folder = store.parent / "learning-history"
        folder.mkdir()
        try:
            os.mkfifo(folder / "ch01.json")
        except (OSError, NotImplementedError) as error:
            self.skipTest("cannot make a named pipe here: %s" % error)
        result = subprocess.run([sys.executable, "-I", "-B", str(SCRIPTS / "learning_loop.py"), "archive-chapters",
                                 str(store), "--keep-recent", "0"], capture_output=True, text=True, encoding="utf-8",
                                timeout=120)
        self.assertEqual(result.returncode, 0, result.stderr[-400:])
        self.assertEqual(json.loads(result.stdout)["archived_chapters"], ["ch01"])
        self.assertTrue(stat.S_ISFIFO(os.lstat(folder / "ch01.json").st_mode))
        self.assertEqual(self.assertEachReadsBack(store, ["ch01"]),
                         ["learning-history/ch01-%s.json" % sha("ch01")[:12]])

    def test_a_folder_or_a_link_that_leads_nowhere_under_the_name_is_left_alone(self):
        for label in ("folder", "dangling link"):
            with self.subTest(entry=label):
                store = self.store_with("markdown", ["ch01"])
                folder = store.parent / "learning-history"
                folder.mkdir()
                if label == "folder":
                    (folder / "ch01.json").mkdir()
                else:
                    try:
                        os.symlink(folder / "nowhere.json", folder / "ch01.json")
                    except (OSError, NotImplementedError) as error:
                        self.skipTest("cannot make a link here: %s" % error)
                loop.archive_chapters(store, keep_recent=0)
                self.assertTrue(os.path.lexists(folder / "ch01.json"))
                self.assertFalse((folder / "ch01.json").is_file())
                self.assertFalse((folder / "nowhere.json").exists())
                self.assertEqual(self.assertEachReadsBack(store, ["ch01"]),
                                 ["learning-history/ch01-%s.json" % sha("ch01")[:12]])

    def test_the_chapters_own_file_with_other_bytes_is_kept_and_not_replaced(self):
        # r5.63 pinned the opposite here (test_the_chapters_own_file_left_by_an_interrupted_run_is_used_again: the
        # file was replaced and the chapter read from learning-history/ch01.json). Changed in r5.64: a file that
        # holds this chapter with other bytes may be the only copy of an earlier archive, so it is left as it is.
        store = self.store_with("markdown", ["ch01"])
        data = json.dumps({"project_id": PROJECT, "chapter_id": "ch01"}).encode("utf-8")
        planted = self.planted(store, "ch01.json", data)
        loop.archive_chapters(store, keep_recent=0)
        self.assertEqual(planted.read_bytes(), data)
        self.assertEqual(self.assertEachReadsBack(store, ["ch01"]),
                         ["learning-history/ch01-%s.json" % records(store)["ch01"]["sha256"][:12]])

    def test_with_no_free_name_the_command_stops_and_replaces_nothing(self):
        store = self.store_with("markdown", ["ch 01"])
        digest = sha("ch 01")
        planted = [self.planted(store, name, b"{}") for name in
                   ("ch_01-%s.json" % digest[:12], "ch_01-%s.json" % digest)]
        before = store.read_bytes()
        with self.assertRaises(loop.LoopError) as caught:
            loop.archive_chapters(store, keep_recent=0)
        self.assertEqual(caught.exception.code, "invalid_store")
        self.assertIn("No file was replaced", str(caught.exception))
        self.assertEqual(store.read_bytes(), before)
        self.assertEqual([path.read_bytes() for path in planted], [b"{}", b"{}"])
        self.assertEqual(cli_status(store, "ch 01")[1]["status"], "final_confirmation_recorded")


class AStoreArchivedByR562(Base):
    def test_its_file_is_kept_when_a_new_chapter_would_take_the_same_name(self):
        # r5.62 archived "ch 02" to ch_02.json. A chapter whose id is ch_02 would take that name under this version.
        for kind, name in (("markdown", "learning-memory.md"), ("json", "state.json")):
            with self.subTest(store=kind):
                shutil.copytree(FIXTURES / kind, self.dir / kind)
                store = self.dir / kind / name
                old_file = store.parent / "learning-history" / "ch_02.json"
                old_bytes = old_file.read_bytes()
                finish(store, "ch_02", "new", project_id="syn-r562", teacher=True)
                result = loop.archive_chapters(store, keep_recent=0)
                self.assertEqual(result["archived_chapters"], ["ch03", "ch_02"])
                held = records(store)
                self.assertEqual(held["ch 02"]["history_path"], "learning-history/ch_02.json")
                self.assertEqual(old_file.read_bytes(), old_bytes)
                self.assertEqual(held["ch_02"]["history_path"], "learning-history/ch_02-%s.json" % sha("ch_02")[:12])
                for chapter in ("ch 02", "ch03", "ch_02"):
                    code, status = cli_status(store, chapter)
                    self.assertEqual((code, status.get("status")), (0, "final_confirmation_recorded"), status)


if __name__ == "__main__":
    unittest.main()
