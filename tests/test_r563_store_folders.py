"""r5.63: compact and archive-chapters refuse a folder outside the store folder before writing anything.

compact --blobs-dir and archive-chapters --history-dir (r5.61) took any folder. The record keeps a path relative to
the folder the store lies in, and the chapter gate reads nothing outside that folder. With a folder elsewhere, r5.61
and r5.62 wrote the files there, kept only the bare file name in the record and reported success; the chapter then
read as an invalid store (stage text that could not be found) or as missing history.

From r5.63 (learning_loop.py, not a locked file) such a folder is refused up front, with the reason, and nothing is
written: not the files, not the folder, not the store. A folder of the user's own inside the store folder works as
before, and so does leaving the option out. A folder whose name the gate could not read back from a record (a colon or
backslash in it, or made only of dots and spaces; for --blobs-dir also "]", where a reference ends) is refused the
same way, and the message names that cause.

A store that r5.62 already compacted or archived into a folder elsewhere is not repaired by this version: its files
have to be put back inside (blobs into learning-blobs/ in the store folder, where they are found by their hash names;
archive files beside the store file, which is where the bare name in the record points). Two tests walk through that
with a store shaped the way r5.62 left it.

One kind of store that r5.62 wrote and read no longer reads, and this is deliberate (the path rule of
tests/test_r563_pointer_paths.py): a folder inside the store folder whose name carries a colon or a backslash, or is
made only of dots and spaces ("...", ". ."), which only systems other than Windows allow. r5.62 wrote that name into
the records. Under r5.63 the compacted chapters read again once the files are put into learning-blobs/. An archived
chapter under such a folder was at first an invalid store wherever its file was put; the author chose on 2026-12-04
to have it read from the default folder instead (one more approved edit to chapter_gate.py): the path in the record
is still never used, the file is looked for by its own name in learning-history/ in the store folder, and it is read
only when its bytes match the sha256 in the record and it holds that chapter. Until the file is copied there the
answer is missing_history, with where to copy it; an older file of the same name already in learning-history/ is
a hash mismatch until the right file replaces it. The last class pins this on Markdown and pure JSON stores shaped
by hand the way r5.62 left them, and walks on: the author reopens the chapter, confirms it again, and it is archived
again, this time under learning-history/.

The value of the two options is read as r5.62 read it: against the working directory, with nothing expanded. A value
that starts with "~" ("~", "~/texts", "~name" whether or not the system knows a user of that name) is a folder of
that name; it is not turned into a home folder and must not end in a traceback.

A folder that is, or lies under, a link that loops ends in the JSON error, never in a traceback (up to Python 3.12
resolving such a path raises RuntimeError, which the command did not catch in the first draft); nothing is written.

Changed in r5.64, with the author's approval (2026-12-05), two tests of the last class (six cases over the store
kinds and folder names). Both relied on archive-chapters replacing learning-history/ch01.json when a reopened
chapter is archived again; that replacement lost the first archive, and r5.64 writes the new archive beside the old
file under a name with a hash of the new file added (tests/test_r564_archive_generations.py).
test_an_older_file_of_the_same_name_in_learning_history_must_be_replaced still pins what the chapter gate does with
an older file of the same name (a hash mismatch until the author puts the right file there); only the way the
r5.62 shape is laid out changed, since the second archive no longer lands on ch01.json by itself.
test_the_author_can_reopen_such_a_chapter_and_it_is_archived_again_in_the_default_folder now expects the new name
and that the file the author copied in stays byte for byte. Nothing else in this file was changed.

Run on Markdown and pure JSON stores with synthetic text, on this machine's platform; the scripts follow
--package-root (NW_PACKAGE_ROOT). Windows was not run here.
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

spec = importlib.util.spec_from_file_location("r563_folders_learning_loop", SCRIPTS / "learning_loop.py")
loop = importlib.util.module_from_spec(spec)
spec.loader.exec_module(loop)

AUTHOR = {"actor_role": "author", "mode": "human"}
STAGES = ("scope", "outline", "preparation", "draft", "review", "revision", "final")
KINDS = ("markdown", "json")
PROJECT = "syn-folders"


def sha(text):
    return hashlib.sha256(text.encode("utf-8")).hexdigest()


def send(store, **event):
    _, version = loop.read_store(store)
    return loop.apply_event(store, {"op": "chapter_gate", **event}, PROJECT, version)


def new_store(folder, kind, chapters=("ch01", "ch02")):
    """Finished chapters whose stage texts are long enough for compact to move them out."""
    folder.mkdir(parents=True, exist_ok=True)
    if kind == "json":
        store = folder / "state.json"
        loop.state.init_state(store, PROJECT, None)
    else:
        store = folder / "learning-memory.md"
        payload = {"schema_version": 1, "project_id": PROJECT, "revision": 0, "data": {
            "demonstration_learning": {"enabled": False, "loop_enabled": False}, "demonstrations": {},
            "learning_runs": {}, "learning_events": {}}}
        store.write_bytes(("# 合成记录\n\n<!-- NOVEL_WORKSHOP_LEARNING_START -->\n```json\n" + json.dumps(payload)
                           + "\n```\n<!-- NOVEL_WORKSHOP_LEARNING_END -->\n").encode("utf-8"))
    send(store, event_id="cfg", action="configure", visual_required=False, teacher_handoff="host",
         author_quote="合成：这本不看图，工坊自己审。", source_ref="合成消息#1", **AUTHOR)
    for index, chapter in enumerate(chapters):
        words = ("合成（%s）：渡口的灯亮了，船工把缆绳系在桩上。" % chapter) * 20
        for number, stage in enumerate(STAGES):
            event = {"event_id": "k%d-p%d" % (index, number), "chapter_id": chapter, "action": "present",
                     "stage": stage, "content": "%s（%s）" % (words, stage), "source_ref": "合成展示#%d" % number}
            if stage in ("draft", "revision", "final"):
                event["artifact_sha256"] = sha(words)
            shown = send(store, **event)
            confirm = {"event_id": "k%d-c%d" % (index, number), "chapter_id": chapter, "action": "confirm",
                       "stage": stage, "presentation_id": shown["presentation_id"],
                       "presentation_version": shown["presentation_version"],
                       "author_quote": "定稿。" if stage == "final" else "合成：这一步可以。",
                       "source_ref": "合成确认#%d" % number, **AUTHOR}
            if stage == "final":
                confirm["decision"] = "accept_final_version"
            send(store, **confirm)
    return store


def tree(folder):
    """Every file (with its bytes) and folder below folder."""
    return {path.relative_to(folder).as_posix(): path.read_bytes() if path.is_file() else None
            for path in folder.rglob("*")}


def tool(script, *args, cwd=None):
    result = subprocess.run([sys.executable, "-I", "-B", str(SCRIPTS / script), *map(str, args)], cwd=cwd,
                            capture_output=True, text=True, encoding="utf-8")
    return result.returncode, json.loads(result.stdout or result.stderr)


def gate_status(store, chapter):
    return tool("chapter_gate.py", "status", store, "--chapter-id", chapter)


def paths_in(store):
    """The blob paths and history paths the store keeps."""
    raw = store.read_bytes().decode("utf-8")
    held = json.loads(raw[raw.index("{"):raw.rindex("}") + 1])["data"]["chapter_confirmations"]
    return (sorted(set(re.findall(r"path:([^\]\"]+)\]", raw))),
            sorted(record["history_path"] for record in held.values() if record.get("archived")))


class Base(unittest.TestCase):
    def setUp(self):
        self.temp = tempfile.TemporaryDirectory()
        self.addCleanup(self.temp.cleanup)
        self.dir = Path(self.temp.name).resolve()

    def assertBothRead(self, store, chapters=("ch01", "ch02")):
        for chapter in chapters:
            code, status = gate_status(store, chapter)
            self.assertEqual((code, status.get("status")), (0, "final_confirmation_recorded"), status)


class OutsideIsRefused(Base):
    def test_blobs_dir_outside_the_store_folder(self):
        for kind in KINDS:
            with self.subTest(store=kind):
                store = new_store(self.dir / kind / "store", kind)
                outside = self.dir / kind / "elsewhere"
                before = tree(self.dir)
                with self.assertRaises(loop.LoopError) as caught:
                    loop.compact_store(store, blobs_dir=outside)
                self.assertEqual(caught.exception.code, "outside_store")
                for phrase in ("--blobs-dir must be a folder inside the store folder", "Nothing was written",
                               "would read as invalid"):
                    self.assertIn(phrase, str(caught.exception))
                code, error = tool("learning_loop.py", "compact", store, "--blobs-dir", outside)
                self.assertEqual((code, error["status"], error["code"]), (2, "error", "outside_store"))
                self.assertEqual(tree(self.dir), before)  # no file, no folder, the store untouched
                self.assertBothRead(store)

    def test_history_dir_outside_the_store_folder(self):
        for kind in KINDS:
            with self.subTest(store=kind):
                store = new_store(self.dir / kind / "store", kind)
                outside = self.dir / kind / "elsewhere"
                before = tree(self.dir)
                with self.assertRaises(loop.LoopError) as caught:
                    loop.archive_chapters(store, history_dir=outside, keep_recent=0)
                self.assertEqual(caught.exception.code, "outside_store")
                self.assertIn("--history-dir must be a folder inside the store folder", str(caught.exception))
                code, error = tool("learning_loop.py", "archive-chapters", store, "--history-dir", outside,
                                   "--keep-recent", "0")
                self.assertEqual((code, error["status"], error["code"]), (2, "error", "outside_store"))
                self.assertEqual(tree(self.dir), before)
                self.assertBothRead(store)

    def test_a_sibling_whose_name_starts_like_the_store_folder(self):
        store = new_store(self.dir / "store", "markdown", chapters=("ch01",))
        before = tree(self.dir)
        for outside in (self.dir / "store-2", self.dir, self.dir / "store" / ".." / "elsewhere"):
            with self.subTest(folder=outside.name):
                with self.assertRaises(loop.LoopError) as caught:
                    loop.compact_store(store, blobs_dir=outside)
                self.assertEqual(caught.exception.code, "outside_store")
        self.assertEqual(tree(self.dir), before)

    def test_a_link_inside_the_store_folder_that_leads_elsewhere(self):
        store = new_store(self.dir / "store", "markdown", chapters=("ch01",))
        (self.dir / "elsewhere").mkdir()
        try:
            os.symlink(self.dir / "elsewhere", store.parent / "linked", target_is_directory=True)
        except (OSError, NotImplementedError) as error:
            self.skipTest("cannot make a link here: %s" % error)
        before = tree(self.dir)
        for call in (lambda: loop.compact_store(store, blobs_dir=store.parent / "linked"),
                     lambda: loop.archive_chapters(store, history_dir=store.parent / "linked", keep_recent=0)):
            with self.assertRaises(loop.LoopError) as caught:
                call()
            self.assertEqual(caught.exception.code, "outside_store")
        self.assertEqual(tree(self.dir), before)

    def test_a_folder_name_a_record_could_not_carry(self):
        store = new_store(self.dir / "store", "markdown", chapters=("ch01",))
        before = tree(self.dir)
        with self.assertRaises(loop.LoopError) as caught:  # a reference ends at the first ]
            loop.compact_store(store, blobs_dir=store.parent / "notes]old")
        self.assertEqual(caught.exception.code, "outside_store")
        self.assertIn("a colon, ] or backslash in it, and none made only of dots and spaces", str(caught.exception))
        if os.name != "nt":  # Windows has no folder names with a colon or backslash, or made only of dots and spaces
            for name in ("a:b", "a\\b", "...", ". .", " ", "kept/..."):
                for call in (lambda: loop.compact_store(store, blobs_dir=store.parent / name),
                             lambda: loop.archive_chapters(store, history_dir=store.parent / name, keep_recent=0)):
                    with self.subTest(folder=name):
                        with self.assertRaises(loop.LoopError) as caught:
                            call()
                        self.assertEqual(caught.exception.code, "outside_store")
                        for phrase in ("whose path from there a record can carry", "or backslash in it, and none "
                                       "made only of dots and spaces", "would read as invalid", "Nothing was written"):
                            self.assertIn(phrase, str(caught.exception))
        self.assertEqual(tree(self.dir), before)
        # ] only matters inside a blob reference; an archive folder may carry it
        loop.archive_chapters(store, history_dir=store.parent / "notes]old", keep_recent=0)
        self.assertBothRead(store, ("ch01",))


class InsideWorks(Base):
    def test_the_default_folders(self):
        for kind in KINDS:
            with self.subTest(store=kind):
                store = new_store(self.dir / kind, kind)
                self.assertEqual(loop.compact_store(store)["status"], "compacted")
                self.assertEqual(loop.archive_chapters(store, keep_recent=1)["archived_chapters"], ["ch01"])
                blobs, history = paths_in(store)
                self.assertTrue(blobs and all(path.startswith("learning-blobs/") for path in blobs), blobs)
                self.assertEqual(history, ["learning-history/ch01.json"])
                self.assertBothRead(store)

    def test_folders_of_the_users_own_inside_the_store_folder(self):
        for kind in KINDS:
            with self.subTest(store=kind):
                store = new_store(self.dir / kind, kind)
                folder = store.parent
                result = loop.compact_store(store, blobs_dir=folder / "kept" / "texts")
                self.assertEqual(result["status"], "compacted")
                result = loop.archive_chapters(store, history_dir=folder / "kept" / "chapters", keep_recent=1)
                self.assertEqual(result["archived_chapters"], ["ch01"])
                blobs, history = paths_in(store)
                self.assertTrue(blobs and all(path.startswith("kept/texts/") for path in blobs), blobs)
                self.assertEqual(history, ["kept/chapters/ch01.json"])
                self.assertTrue((folder / history[0]).is_file())
                self.assertFalse((folder / "learning-blobs").exists())
                self.assertFalse((folder / "learning-history").exists())
                self.assertBothRead(store)

    def test_the_store_folder_itself(self):
        store = new_store(self.dir / "store", "markdown")
        loop.compact_store(store, blobs_dir=store.parent)
        loop.archive_chapters(store, history_dir=store.parent, keep_recent=1)
        blobs, history = paths_in(store)
        self.assertTrue(blobs and all("/" not in path for path in blobs), blobs)
        self.assertEqual(history, ["ch01.json"])
        self.assertBothRead(store)

    def test_through_the_command_line(self):
        store = new_store(self.dir / "store", "markdown")
        code, result = tool("learning_loop.py", "compact", store, "--blobs-dir", store.parent / "kept")
        self.assertEqual((code, result["status"]), (0, "compacted"))
        code, result = tool("learning_loop.py", "archive-chapters", store, "--history-dir", store.parent / "kept")
        self.assertEqual((code, result["status"], result["archived_chapters"]), (0, "archived", ["ch01"]))
        self.assertBothRead(store)

    def test_a_value_that_starts_with_a_tilde_is_a_folder_of_that_name(self):
        # r5.62 did not expand "~" in these options, and neither does r5.63 (its first draft did: "~name" then became
        # some user's home folder wherever the system knew, or made up, such a user, and a command that worked under
        # r5.62 was refused). Run in the store folder the value names a folder there; run elsewhere, one outside.
        user = os.environ.get("USERNAME") or os.environ.get("USER") or "root"
        number = 0
        for name in ("~", "~/texts", "~syn-texts-0", "~" + user):
            for flags in (("compact", "--blobs-dir"), ("archive-chapters", "--keep-recent", "0", "--history-dir")):
                with self.subTest(value=name, command=flags[0]):
                    number += 1
                    here = self.dir / ("t%d" % number)
                    store = new_store(here / "store", "markdown", chapters=("ch01",))
                    before = tree(here)
                    code, result = tool("learning_loop.py", flags[0], store, *flags[1:], name, cwd=here)
                    self.assertEqual((code, result.get("code")), (2, "outside_store"), result)
                    self.assertIn(str(here / name.split("/")[0]), result["message"])  # not a home folder
                    self.assertEqual(tree(here), before)
                    code, result = tool("learning_loop.py", flags[0], store, *flags[1:], name, cwd=store.parent)
                    self.assertEqual((code, result["status"]),
                                     (0, "compacted" if flags[0] == "compact" else "archived"), result)
                    self.assertTrue(any((store.parent / name).iterdir()))
                    blobs, history = paths_in(store)
                    self.assertTrue(blobs + history)
                    self.assertTrue(all(path.startswith(name + "/") for path in blobs + history), (blobs, history))
                    self.assertBothRead(store, ("ch01",))

    def test_default_folders_that_are_links_to_a_folder_elsewhere(self):
        # a store folder whose learning-blobs/ and learning-history/ are links (a synced folder, say): the option is
        # left out, nothing is refused, and the record names the folders by their names inside the store folder
        store = new_store(self.dir / "store", "markdown", chapters=("ch 01", "ch02"))
        for name in ("learning-blobs", "learning-history"):
            (self.dir / ("real-" + name)).mkdir()
            try:
                os.symlink(self.dir / ("real-" + name), store.parent / name, target_is_directory=True)
            except (OSError, NotImplementedError) as error:
                self.skipTest("cannot make a link here: %s" % error)
        loop.compact_store(store)
        loop.archive_chapters(store, keep_recent=0)
        blobs, history = paths_in(store)
        self.assertTrue(all(path.startswith("learning-blobs/") for path in blobs), blobs)
        self.assertTrue(all(path.startswith("learning-history/") for path in history), history)
        self.assertTrue(any((self.dir / "real-learning-history").iterdir()))
        self.assertBothRead(store, ("ch 01", "ch02"))


class AFolderUnderALinkThatLoops(Base):
    def looped(self, name):
        store = new_store(self.dir / name / "store", "markdown", chapters=("ch01",))
        try:
            os.symlink("loop-b", store.parent / "loop-a")
            os.symlink("loop-a", store.parent / "loop-b")
        except (OSError, NotImplementedError) as error:
            self.skipTest("cannot make a link here: %s" % error)
        return store

    def test_the_command_line_ends_in_the_json_error(self):
        # Python up to 3.12 raises RuntimeError when it resolves such a path, later versions do not, and the folder
        # then cannot be made; either way: exit code 2, the JSON error, no traceback, nothing written.
        store = self.looped("cli")
        before = tree(self.dir / "cli")
        for flags, folder in ((("compact", "--blobs-dir"), "loop-a"), (("compact", "--blobs-dir"), "loop-a/x"),
                              (("archive-chapters", "--keep-recent", "0", "--history-dir"), "loop-a"),
                              (("archive-chapters", "--keep-recent", "0", "--history-dir"), "loop-a/x")):
            with self.subTest(command=flags[0], folder=folder):
                result = subprocess.run([sys.executable, "-I", "-B", str(SCRIPTS / "learning_loop.py"), flags[0],
                                         str(store), *flags[1:], str(store.parent / folder)],
                                        capture_output=True, text=True, encoding="utf-8")
                self.assertEqual(result.returncode, 2, result.stderr[-400:])
                self.assertNotIn("Traceback", result.stderr)
                error = json.loads(result.stderr)
                self.assertEqual(error["status"], "error")
                self.assertIn(error["code"], ("outside_store", "invalid_event"))
                self.assertEqual(tree(self.dir / "cli"), before)
        self.assertBothRead(store, ("ch01",))

    def test_a_store_path_under_the_home_of_a_user_the_system_does_not_know(self):
        # Working out the store folder comes first now; "~name/..." with no such user must end in the JSON error too.
        for flags in (("compact",), ("archive-chapters",)):
            with self.subTest(command=flags[0]):
                result = subprocess.run([sys.executable, "-I", "-B", str(SCRIPTS / "learning_loop.py"), flags[0],
                                         "~syn-no-such-user-0/learning-memory.md"], cwd=self.dir,
                                        capture_output=True, text=True, encoding="utf-8")
                self.assertEqual(result.returncode, 2, result.stderr[-400:])
                self.assertNotIn("Traceback", result.stderr)
                self.assertEqual(json.loads(result.stderr)["status"], "error")
        self.assertEqual(tree(self.dir), {})

    def test_a_path_that_cannot_be_resolved_is_refused_on_every_python(self):
        # The same on a Python that does not raise by itself: resolving is made to fail the way Python 3.12 fails.
        store = new_store(self.dir / "store", "markdown", chapters=("ch01",))
        before = tree(self.dir)
        real = Path.resolve

        def failing(error):
            def resolve(path, *args, **kwargs):
                if path.name == "looped":
                    raise error
                return real(path, *args, **kwargs)
            return resolve

        for error in (RuntimeError("Symlink loop from 'looped'"), OSError(40, "synthetic: too many links")):
            for call in (lambda: loop.compact_store(store, blobs_dir=store.parent / "looped"),
                         lambda: loop.archive_chapters(store, history_dir=store.parent / "looped", keep_recent=0)):
                with self.subTest(error=type(error).__name__):
                    with mock.patch.object(Path, "resolve", failing(error)):
                        with self.assertRaises(loop.LoopError) as caught:
                            call()
                    self.assertEqual(caught.exception.code, "outside_store")
                    self.assertIn("cannot be worked out", str(caught.exception))
                    self.assertIn("Nothing was written", str(caught.exception))
        self.assertEqual(tree(self.dir), before)
        self.assertBothRead(store, ("ch01",))


class AStoreR562LeftWithFilesElsewhere(Base):
    """r5.62 kept the bare file name in the record when the folder lay outside. Shaped by hand here from a store
    this version compacted and archived: the files are moved out and the paths in the store cut down to the names."""

    def left_by_r562(self, blobs=False, history=False):
        store = new_store(self.dir / "store", "markdown")
        loop.compact_store(store)
        loop.archive_chapters(store, keep_recent=1)
        self.assertBothRead(store)
        outside = self.dir / "elsewhere"
        outside.mkdir()
        raw = store.read_bytes().decode("utf-8")
        if blobs:
            shutil.move(str(store.parent / "learning-blobs"), str(outside / "blobs"))
            raw = raw.replace("path:learning-blobs/", "path:")
        if history:
            shutil.move(str(store.parent / "learning-history"), str(outside / "history"))
            raw = raw.replace('"history_path": "learning-history/', '"history_path": "')
        store.write_bytes(raw.encode("utf-8"))
        return store, outside

    def test_blobs_elsewhere_read_as_invalid_until_the_files_are_put_into_learning_blobs(self):
        store, outside = self.left_by_r562(blobs=True)
        code, error = gate_status(store, "ch02")
        self.assertEqual((code, error["code"]), (2, "invalid_store"))
        # compacting again does not help: the store holds only references, there is nothing left to move out
        code, result = tool("learning_loop.py", "compact", store)
        self.assertEqual((code, result["status"]), (0, "unchanged"))
        self.assertEqual(gate_status(store, "ch02")[0], 2)
        shutil.copytree(outside / "blobs", store.parent / "learning-blobs")
        code, status = gate_status(store, "ch02")
        self.assertEqual((code, status.get("status")), (0, "final_confirmation_recorded"), status)

    def test_archives_elsewhere_read_as_missing_until_the_files_are_put_beside_the_store(self):
        store, outside = self.left_by_r562(history=True)
        code, error = gate_status(store, "ch01")
        self.assertEqual((code, error["code"]), (2, "missing_history"))
        for path in (outside / "history").iterdir():
            shutil.copyfile(path, store.parent / path.name)
        self.assertBothRead(store)


@unittest.skipIf(os.name == "nt", "Windows has no folder names with a colon or a backslash, or of dots and spaces only")
class AStoreR562LeftInAFolderWhoseNameTheRuleRefuses(Base):
    """r5.62 took such a folder inside the store folder and wrote its name into the records; r5.63 uses no path with
    a colon or a backslash in a name, or with a name made only of dots and spaces. Shaped by hand here from a store
    this version compacted and archived: the two folders are renamed and the paths in the store rewritten, which is
    what r5.62's records looked like. (Checked by hand against stores r5.62's own scripts wrote, Markdown and pure
    JSON, for each kind of name; r5.62's scripts are not in the repository.) Such a path is never used; the archive
    file is read from learning-history/ by its own name once it is copied there."""

    NAMES = (("texts 12:30", "chapters 12:30"), ("texts\\old", "chapters\\old"), ("...", ". ."),
             ("kept/ ", "kept/...."))

    def left_by_r562(self, number, blobs_name, history_name, kind="markdown"):
        store = new_store(self.dir / ("store-%d-%s" % (number, kind)), kind)
        loop.compact_store(store)
        loop.archive_chapters(store, keep_recent=1)
        self.assertBothRead(store)
        raw = store.read_bytes().decode("utf-8")
        if kind == "json":
            raw = json.dumps(json.loads(raw), ensure_ascii=False)
        for old, new in (("learning-blobs", blobs_name), ("learning-history", history_name)):
            (store.parent / new).parent.mkdir(exist_ok=True)
            (store.parent / old).rename(store.parent / new)
        for old, new in (("path:learning-blobs/", "path:" + json.dumps(blobs_name)[1:-1] + "/"),
                         ('"history_path": "learning-history/', '"history_path": "' + json.dumps(history_name)[1:-1]
                          + "/")):
            self.assertIn(old, raw)
            raw = raw.replace(old, new)
        if kind == "json":  # a pure JSON store carries the hash of its own content
            held = json.loads(raw)
            held["version"] = loop.state._version(held)
            raw = json.dumps(held, ensure_ascii=False)
        store.write_bytes(raw.encode("utf-8"))
        blobs, history = paths_in(store)
        self.assertEqual(history, [history_name + "/ch01.json"])
        self.assertTrue(all((store.parent / path).is_file() for path in history))
        return store

    def test_compacted_chapters_read_again_once_the_files_are_in_learning_blobs(self):
        for number, (blobs_name, history_name) in enumerate(self.NAMES):
            with self.subTest(folder=blobs_name):
                store = self.left_by_r562(number, blobs_name, history_name)
                code, error = gate_status(store, "ch02")  # compacted, kept in the store
                self.assertEqual((code, error["code"]), (2, "invalid_store"))
                shutil.copytree(store.parent / blobs_name, store.parent / "learning-blobs")
                code, status = gate_status(store, "ch02")
                self.assertEqual((code, status.get("status")), (0, "final_confirmation_recorded"), status)

    def test_an_archived_chapter_reads_once_its_file_is_in_learning_history(self):
        # The path in the record is never used. The file is looked for by its own name in learning-history/ and read
        # only when it matches the sha256 in the record (the author's choice of 2026-12-04).
        for kind in KINDS:
            for number, (blobs_name, history_name) in enumerate(self.NAMES):
                with self.subTest(kind=kind, folder=history_name):
                    store = self.left_by_r562(number, blobs_name, history_name, kind)
                    shutil.copytree(store.parent / blobs_name, store.parent / "learning-blobs")
                    left = store.parent / history_name / "ch01.json"
                    kept = store.read_bytes()
                    # where r5.62 left it: the file is there, with the right hash, and is not read from there
                    code, error = gate_status(store, "ch01")
                    self.assertEqual((code, error["code"]), (2, "missing_history"), error)
                    self.assertIn("ch01.json is not there", error["message"])
                    self.assertIn("Copy the chapter's archive file into learning-history/ under that same file name",
                                  error["message"])
                    self.assertIn("the record stays as it is", error["message"])
                    self.assertNotIn(history_name, error["message"])
                    # beside the store is not the place either
                    shutil.copyfile(left, store.parent / "ch01.json")
                    self.assertEqual(gate_status(store, "ch01")[1]["code"], "missing_history")
                    # the right name with other bytes
                    (store.parent / "learning-history").mkdir()
                    target = store.parent / "learning-history" / "ch01.json"
                    target.write_bytes(left.read_bytes() + b"\n")
                    code, error = gate_status(store, "ch01")
                    self.assertEqual((code, error["code"]), (2, "invalid_store"))
                    self.assertIn("hash mismatch", error["message"])
                    # the file itself, and the folder r5.62 wrote taken away: read from learning-history/
                    shutil.copyfile(left, target)
                    shutil.rmtree(store.parent / history_name)
                    self.assertBothRead(store)
                    self.assertEqual(store.read_bytes(), kept)  # reading changed nothing in the store

    def test_an_older_file_of_the_same_name_in_learning_history_must_be_replaced(self):
        # r5.62 could leave this by itself: ch01 archived to the default folder, reopened, confirmed again, archived
        # again into a folder of such a name. The first learning-history/ch01.json stays where it was. The fallback
        # then finds a file of the right name with other bytes: a hash mismatch, not the hint about copying. The
        # file from the folder r5.62 wrote must take its place.
        for kind in KINDS:
            with self.subTest(kind=kind):
                store = new_store(self.dir / ("stale-" + kind), kind)
                loop.archive_chapters(store, keep_recent=1)
                first = (store.parent / "learning-history" / "ch01.json").read_bytes()
                send(store, event_id="again-0", chapter_id="ch01", action="reopen", stage="revision",
                     reason="合成：再改一遍。", author_quote="合成：重开修订。", source_ref="合成消息#7", **AUTHOR)
                words = "合成（ch01，重开后）：渡口的灯又亮了一回。" * 20
                for number, stage in ((5, "revision"), (6, "final")):
                    shown = send(store, event_id="again-p%d" % number, chapter_id="ch01", action="present",
                                 stage=stage, content="%s（%s）" % (words, stage), source_ref="合成展示#%d" % number,
                                 artifact_sha256=sha(words))
                    confirm = dict(event_id="again-c%d" % number, chapter_id="ch01", action="confirm", stage=stage,
                                   presentation_id=shown["presentation_id"],
                                   presentation_version=shown["presentation_version"],
                                   author_quote="定稿。" if stage == "final" else "合成：这一步可以。",
                                   source_ref="合成确认#%d" % number, **AUTHOR)
                    if stage == "final":
                        confirm["decision"] = "accept_final_version"
                    send(store, **confirm)
                self.assertEqual(loop.archive_chapters(store, keep_recent=1)["archived_chapters"], ["ch01"])
                self.assertBothRead(store)
                # r5.64: the second archive no longer replaces ch01.json; it lies beside it under a name with a
                # hash of the new file (up to r5.63 it took the place of the first, which this test relied on).
                second_path = paths_in(store)[1][0]
                self.assertNotEqual(second_path, "learning-history/ch01.json")
                self.assertEqual((store.parent / "learning-history" / "ch01.json").read_bytes(), first)
                # shape it the way r5.62 left it: the second archive under "h:1" as ch01.json, the first one still
                # in place in learning-history/
                (store.parent / "h:1").mkdir()
                (store.parent / second_path).rename(store.parent / "h:1" / "ch01.json")
                second = (store.parent / "h:1" / "ch01.json").read_bytes()
                self.assertNotEqual(first, second)
                raw = store.read_bytes().decode("utf-8")
                if kind == "json":
                    raw = json.dumps(json.loads(raw), ensure_ascii=False)
                self.assertIn('"history_path": "%s"' % second_path, raw)
                raw = raw.replace('"history_path": "%s"' % second_path, '"history_path": "h:1/ch01.json"')
                if kind == "json":
                    held = json.loads(raw)
                    held["version"] = loop.state._version(held)
                    raw = json.dumps(held, ensure_ascii=False)
                store.write_bytes(raw.encode("utf-8"))
                self.assertEqual(sorted(path.name for path in (store.parent / "learning-history").iterdir()),
                                 ["ch01.json"])
                code, error = gate_status(store, "ch01")
                self.assertEqual((code, error["code"]), (2, "invalid_store"), error)
                self.assertIn("hash mismatch", error["message"])
                self.assertNotIn("Copy the chapter's archive file", error["message"])
                code, status = gate_status(store, "ch02")  # the other chapter is not held up
                self.assertEqual((code, status.get("status")), (0, "final_confirmation_recorded"), status)
                (store.parent / "learning-history" / "ch01.json").write_bytes(second)
                self.assertBothRead(store)

    def test_two_chapters_whose_files_carry_one_name_cannot_both_sit_in_learning_history(self):
        # r5.62 named the file after the chapter id with other characters turned into "_": "ch 1" and "ch_1" both
        # gave ch_1.json. Archived in two runs into two folders of such names, r5.62 read both. Both records now
        # lead to learning-history/ch_1.json, so only one reads at a time and the other is a hash mismatch (the
        # wrong file is never taken). The way out that is pinned here: copy one, the author reopens and confirms
        # that chapter again, it is archived again (under a name of its own), then the other file is copied.
        chapters = ("ch 1", "ch_1")
        for kind in KINDS:
            with self.subTest(kind=kind):
                store = new_store(self.dir / ("clash-" + kind), kind, chapters)
                loop.archive_chapters(store, keep_recent=0)
                self.assertBothRead(store, chapters)
                raw = store.read_bytes().decode("utf-8")
                if kind == "json":
                    raw = json.dumps(json.loads(raw), ensure_ascii=False)
                names = sorted(set(re.findall(r'"history_path": "learning-history/([^"]+)"', raw)))
                self.assertEqual(len(names), 2)
                self.assertEqual(names[1], "ch_1.json")  # "ch_1" keeps the plain name, "ch 1" got a longer one
                history = store.parent / "learning-history"
                for folder, name in (("h:1", names[0]), ("h:2", names[1])):
                    (store.parent / folder).mkdir()
                    (history / name).rename(store.parent / folder / "ch_1.json")
                    raw = raw.replace('"history_path": "learning-history/%s"' % name,
                                      '"history_path": "%s/ch_1.json"' % folder)
                if kind == "json":
                    held = json.loads(raw)
                    held["version"] = loop.state._version(held)
                    raw = json.dumps(held, ensure_ascii=False)
                store.write_bytes(raw.encode("utf-8"))
                self.assertEqual(paths_in(store)[1], ["h:1/ch_1.json", "h:2/ch_1.json"])
                self.assertEqual(list(history.iterdir()), [])

                def answers():
                    found = []
                    for chapter in chapters:
                        code, answer = gate_status(store, chapter)
                        found.append((code, answer.get("code") or answer.get("status")))
                    return found

                read, refused = (0, "final_confirmation_recorded"), (2, "invalid_store")
                self.assertEqual(answers(), [(2, "missing_history")] * 2)
                shutil.copyfile(store.parent / "h:2" / "ch_1.json", history / "ch_1.json")
                self.assertEqual(answers(), [refused, read])
                self.assertIn("hash mismatch", gate_status(store, "ch 1")[1]["message"])
                shutil.copyfile(store.parent / "h:1" / "ch_1.json", history / "ch_1.json")
                self.assertEqual(answers(), [read, refused])
                self.assertIn("hash mismatch", gate_status(store, "ch_1")[1]["message"])
                # the way out
                send(store, event_id="again-0", chapter_id="ch 1", action="reopen", stage="revision",
                     reason="合成：再改一遍。", author_quote="合成：重开修订。", source_ref="合成消息#7", **AUTHOR)
                words = "合成（ch 1，重开后）：渡口的灯又亮了一回。" * 20
                for number, stage in ((5, "revision"), (6, "final")):
                    shown = send(store, event_id="again-p%d" % number, chapter_id="ch 1", action="present",
                                 stage=stage, content="%s（%s）" % (words, stage), source_ref="合成展示#%d" % number,
                                 artifact_sha256=sha(words))
                    confirm = dict(event_id="again-c%d" % number, chapter_id="ch 1", action="confirm", stage=stage,
                                   presentation_id=shown["presentation_id"],
                                   presentation_version=shown["presentation_version"],
                                   author_quote="定稿。" if stage == "final" else "合成：这一步可以。",
                                   source_ref="合成确认#%d" % number, **AUTHOR)
                    if stage == "final":
                        confirm["decision"] = "accept_final_version"
                    send(store, **confirm)
                self.assertEqual(loop.archive_chapters(store, keep_recent=0)["archived_chapters"], ["ch 1"])
                self.assertEqual(paths_in(store)[1], ["h:2/ch_1.json", "learning-history/" + names[0]])
                self.assertEqual(answers(), [read, refused])
                shutil.copyfile(store.parent / "h:2" / "ch_1.json", history / "ch_1.json")
                self.assertEqual(answers(), [read, read])

    def test_a_record_whose_file_name_is_not_plain_stays_an_invalid_store(self):
        store = self.left_by_r562(0, *self.NAMES[0])
        raw = store.read_bytes().decode("utf-8")
        self.assertIn("chapters 12:30/ch01.json", raw)
        store.write_bytes(raw.replace("chapters 12:30/ch01.json", "chapters 12:30/ch:01.json").encode("utf-8"))
        shutil.copytree(store.parent / "chapters 12:30", store.parent / "learning-history")
        shutil.copyfile(store.parent / "learning-history" / "ch01.json",
                        store.parent / "learning-history" / "ch:01.json")
        code, error = gate_status(store, "ch01")
        self.assertEqual((code, error["code"]), (2, "invalid_store"))
        self.assertIn("history_path must stay inside the store folder", error["message"])
        self.assertIn("no colon or backslash in a name, and no name made only of dots and spaces", error["message"])

    def test_the_author_can_reopen_such_a_chapter_and_it_is_archived_again_in_the_default_folder(self):
        for kind in KINDS:
            for number, (blobs_name, history_name) in enumerate(self.NAMES[:2]):
                with self.subTest(kind=kind, folder=history_name):
                    store = self.left_by_r562(number, blobs_name, history_name, kind)
                    shutil.copytree(store.parent / blobs_name, store.parent / "learning-blobs")
                    kept = store.read_bytes()
                    reopen = dict(event_id="again-0", chapter_id="ch01", action="reopen", stage="revision",
                                  reason="合成：再改一遍。", author_quote="合成：重开修订。", source_ref="合成消息#7",
                                  **AUTHOR)
                    with self.assertRaises(loop.LoopError) as caught:  # before the file is copied: nothing saved
                        send(store, **reopen)
                    self.assertEqual(caught.exception.code, "missing_history")
                    self.assertEqual(store.read_bytes(), kept)
                    (store.parent / "learning-history").mkdir()
                    shutil.copyfile(store.parent / history_name / "ch01.json",
                                    store.parent / "learning-history" / "ch01.json")
                    self.assertEqual(send(store, **reopen)["current_stage"], "revision")
                    words = "合成（ch01，重开后）：渡口的灯又亮了一回。" * 20
                    for number_, stage in ((5, "revision"), (6, "final")):
                        shown = send(store, event_id="again-p%d" % number_, chapter_id="ch01", action="present",
                                     stage=stage, content="%s（%s）" % (words, stage), source_ref="合成展示#%d" % number_,
                                     artifact_sha256=sha(words))
                        confirm = dict(event_id="again-c%d" % number_, chapter_id="ch01", action="confirm", stage=stage,
                                       presentation_id=shown["presentation_id"],
                                       presentation_version=shown["presentation_version"],
                                       author_quote="定稿。" if stage == "final" else "合成：这一步可以。",
                                       source_ref="合成确认#%d" % number_, **AUTHOR)
                        if stage == "final":
                            confirm["decision"] = "accept_final_version"
                        send(store, **confirm)
                    self.assertBothRead(store)
                    result = loop.archive_chapters(store, keep_recent=1)
                    self.assertEqual(result["archived_chapters"], ["ch01"])
                    # r5.64: the file the author copied in is not replaced (r5.63 pinned
                    # ["learning-history/ch01.json"] here); the new archive has a hash of its own bytes in its name.
                    held = loop.read_store(store)[0]["data"]["chapter_confirmations"]["ch01"]
                    self.assertEqual(paths_in(store)[1], ["learning-history/ch01-%s.json" % held["sha256"][:12]])
                    self.assertEqual((store.parent / "learning-history" / "ch01.json").read_bytes(),
                                     (store.parent / history_name / "ch01.json").read_bytes())
                    shutil.rmtree(store.parent / history_name)
                    self.assertBothRead(store)
                    saved = send(store, event_id="next-1", chapter_id="ch03", action="present", stage="scope",
                                 content="合成：下一章的范围。", source_ref="合成展示#9")
                    self.assertEqual(saved["chapter_id"], "ch03")

    def test_the_other_chapters_go_on_while_the_file_is_not_there(self):
        for number, (blobs_name, history_name) in enumerate(self.NAMES):
            with self.subTest(folder=history_name):
                store = self.left_by_r562(number, blobs_name, history_name)
                shutil.copytree(store.parent / blobs_name, store.parent / "learning-blobs")
                self.assertEqual(gate_status(store, "ch01")[1]["code"], "missing_history")
                code, status = gate_status(store, "ch02")
                self.assertEqual((code, status.get("status")), (0, "final_confirmation_recorded"), status)
                saved = send(store, event_id="next-1", chapter_id="ch03", action="present", stage="scope",
                             content="合成：下一章的范围。", source_ref="合成展示#9")
                self.assertEqual(saved["chapter_id"], "ch03")
                result = loop.archive_chapters(store, keep_recent=0)
                self.assertEqual(result["archived_chapters"], ["ch02"])
                self.assertEqual(gate_status(store, "ch02")[0], 0)


if __name__ == "__main__":
    unittest.main()
