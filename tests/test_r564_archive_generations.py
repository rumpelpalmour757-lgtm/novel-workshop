"""r5.64: archive-chapters never replaces an existing file with other bytes.

Up to r5.63 a chapter that was archived, reopened, confirmed again and archived again had its second archive written
over the first (learning-history/ch01.json was replaced in place). The first file was the only place that held the
full ledger entries of the first round: the store kept a stub for each (hash and result) that still named ch01.json,
and the file no longer held them. The stage texts and the author's words stayed in the chapter record inside the new
file; what went was each event as it was sent, the first summary, and any field of an event that the chapter gate
does not copy. The same replacement made a store put back from a backup, or a copy of the store beside it, read as
"hash mismatch", and a second archive that was interrupted after writing the file had already lost the first one.

From r5.64 (learning_loop.py, not a locked file; chapter_gate.py is byte for byte r5.63's):

- a file under the chapter's name that holds exactly the bytes to be written is used as it is;
- a file there that holds this chapter with other bytes stays untouched, and the new archive goes to
  <name>-<first 12 hex digits of the new file's SHA-256>.json (the whole SHA-256 when that is taken too); for an id
  longer than 120 characters <name> is the cut name with the id's hash that r5.63 already used, so the new name
  is never too long for the file system;
- the chapter's record names the new file; the stubs of earlier events keep naming the earlier file;
- read-only report: when a chapter is archived, earlier stubs of that chapter whose file does not hold them are
  listed under earlier_events_not_found (stores that already lost a round under r5.62/r5.63). Nothing is changed.

Not brought back: a round already lost under r5.62 or r5.63. Not covered: r5.63's own scripts run on these records
replace ch01.json again (run by hand against a copy of the r5.63 scripts while this version was made; those scripts
are not in the repository). The interruption here is simulated by making the save of the store fail; no process
was killed. Run on Markdown and pure JSON stores with synthetic text, on this machine's platform; the scripts follow
--package-root (NW_PACKAGE_ROOT). Windows and macOS were not run here.

The helpers at the top are also loaded by the other tests/test_r564_*.py files.
"""
import hashlib
import importlib.util
import json
import os
from pathlib import Path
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

spec = importlib.util.spec_from_file_location("r564_generations_learning_loop", SCRIPTS / "learning_loop.py")
loop = importlib.util.module_from_spec(spec)
spec.loader.exec_module(loop)

AUTHOR = {"actor_role": "author", "mode": "human"}
STAGES = ("scope", "outline", "preparation", "draft", "review", "revision", "final")
KINDS = ("markdown", "json")
PROJECT = "syn-r564"
START = "<!-- NOVEL_WORKSHOP_LEARNING_START -->"
END = "<!-- NOVEL_WORKSHOP_LEARNING_END -->"


def sha(value):
    return hashlib.sha256(value if isinstance(value, bytes) else value.encode("utf-8")).hexdigest()


def new_store(folder, kind, project=PROJECT, handoff="host", learning=False, visual=False, quote="合成：这本不看图。"):
    """An empty synthetic store of one kind with the chapter policy configured."""
    folder.mkdir(parents=True, exist_ok=True)
    if kind == "json":
        store = folder / "state.json"
        loop.state.init_state(store, project, None)
    else:
        store = folder / "learning-memory.md"
        payload = {"schema_version": 1, "project_id": project, "revision": 0, "data": {
            "demonstration_learning": {"enabled": False, "loop_enabled": False}, "demonstrations": {},
            "learning_runs": {}, "learning_events": {}}}
        store.write_bytes(("# 合成记录\n\n" + START + "\n```json\n" + json.dumps(payload) + "\n```\n" + END
                           + "\n\n合成：手写的便笺，照原样留着。\n").encode("utf-8"))
    send(store, project=project, event_id="cfg", action="configure", visual_required=visual, teacher_handoff=handoff,
         author_quote=quote, source_ref="合成消息#1", **AUTHOR)
    if learning:
        op(store, "configure", project=project, event_id="cfg-loop", loop_enabled=True, enabled=True,
           max_revisions=3, quote="合成：开始记示范。", source_ref="合成消息#2", **AUTHOR)
    return store


def op(store, name, project=PROJECT, **event):
    _, version = loop.read_store(store)
    return loop.apply_event(store, {"op": name, **event}, project, version)


def send(store, project=PROJECT, **event):
    return op(store, "chapter_gate", project=project, **event)


def stage_events(store, chapter, key, stages, words, project=PROJECT, teacher=False, extra=None, source_ref=None,
                 quote="合成：这一步可以。"):
    """Present and confirm the given stages of one chapter. key keeps the event ids apart; extra gives more fields
    for the present event of a stage ({stage: {field: value}})."""
    for stage in stages:
        number = STAGES.index(stage)
        event = {"event_id": "%s-p%d" % (key, number), "chapter_id": chapter, "action": "present", "stage": stage,
                 "content": "%s（%s）" % (words, stage), "source_ref": source_ref or "合成展示#%d" % number}
        if stage in ("draft", "revision", "final"):
            event["artifact_sha256"] = sha(words)
        if stage == "review" and teacher:
            draft = loop.chapter_gate.status(loop.read_store(store)[0], chapter, store_dir=store.parent)
            last = draft["last_valid_confirmation"]
            send(store, project=project, event_id=key + "-return", chapter_id=chapter, action="teacher_return",
                 draft_presentation_id=last["presentation_id"], draft_presentation_version=last["presentation_version"],
                 draft_sha256=last["artifact_sha256"],
                 returned_text=teacher if isinstance(teacher, str) else "合成教师批注：%s 可以再紧一点。" % chapter,
                 source_ref="合成回传", teacher_name="合成教师")
            event["teacher_return_id"] = key + "-return"
        event.update((extra or {}).get(stage, {}))
        shown = send(store, project=project, **event)
        confirm = {"event_id": "%s-c%d" % (key, number), "chapter_id": chapter, "action": "confirm", "stage": stage,
                   "presentation_id": shown["presentation_id"], "presentation_version": shown["presentation_version"],
                   "author_quote": "定稿。" if stage == "final" else quote,
                   "source_ref": "合成确认#%d" % number, **AUTHOR}
        if stage == "final":
            confirm["decision"] = "accept_final_version"
        send(store, project=project, **confirm)


def finish(store, chapter, key, project=PROJECT, teacher=False, words=None, extra=None, source_ref=None,
           quote="合成：这一步可以。", stages=STAGES):
    """All seven stages of one chapter (or the first ones), confirmed with synthetic words."""
    stage_events(store, chapter, key, stages, words or "合成：%s 的正文。" % chapter, project, teacher, extra, source_ref,
                 quote)


def reopen_and_finish(store, chapter, key, project=PROJECT, words=None, reason=None):
    """The author reopens revision; revision and final are presented and confirmed again."""
    send(store, project=project, event_id=key + "-reopen", chapter_id=chapter, action="reopen", stage="revision",
         reason=reason or "合成：再改一遍（%s）。" % key, author_quote="合成：重开修订（%s）。" % key,
         source_ref="合成消息#7", **AUTHOR)
    stage_events(store, chapter, key, ("revision", "final"), words or "合成：%s 重开后的正文（%s）。" % (chapter, key),
                 project)


def data(store):
    return loop.read_store(store)[0]["data"]


def records(store):
    return data(store)["chapter_confirmations"]


def tree(folder):
    """Every file (with its bytes) and folder below folder."""
    return {path.relative_to(folder).as_posix(): path.read_bytes() if path.is_file() else None
            for path in sorted(folder.rglob("*"))}


def cli(script, *args, cwd=None):
    result = subprocess.run([sys.executable, "-I", "-B", str(SCRIPTS / script), *map(str, args)], cwd=cwd,
                            capture_output=True, text=True, encoding="utf-8", timeout=300)
    try:
        answer = json.loads(result.stdout or result.stderr)
    except ValueError:
        answer = {"not_json": result.stdout + result.stderr}
    return result.returncode, answer


def gate_status(store, chapter):
    return cli("chapter_gate.py", "status", store, "--chapter-id", chapter)


def rewrite_store(store, change):
    """Edit the stored JSON by hand (to lay out a record the way an older version left it)."""
    raw = store.read_bytes().decode("utf-8")
    if store.suffix == ".json":
        held = json.loads(raw)
        change(held)
        held["version"] = loop.state._version(held)
        store.write_bytes(json.dumps(held, ensure_ascii=False).encode("utf-8"))
    else:
        start, end = raw.index("```json") + 7, raw.rindex("```")
        held = json.loads(raw[start:end])
        change(held)
        store.write_bytes((raw[:start] + "\n" + json.dumps(held, ensure_ascii=False, indent=2).replace("<", "\\u003c")
                           + "\n" + raw[end:]).encode("utf-8"))


def fail_store_save(store):
    """Make the save of the store file fail while archive files are still written (a simulated interruption
    between the two writes)."""
    real_bytes, real_state = loop._atomic_bytes, loop.state._atomic_write

    def bytes_(path, raw):
        if Path(path).name == store.name:
            raise OSError("合成：写记录时被打断")
        return real_bytes(path, raw)

    def state_(path, payload):
        raise OSError("合成：写记录时被打断")

    return mock.patch.object(loop, "_atomic_bytes", bytes_), mock.patch.object(loop.state, "_atomic_write", state_)


class Base(unittest.TestCase):
    def setUp(self):
        self.temp = tempfile.TemporaryDirectory()
        self.addCleanup(self.temp.cleanup)
        self.dir = Path(self.temp.name).resolve()
        self.count = 0

    def store(self, kind, chapters=(), **options):
        self.count += 1
        store = new_store(self.dir / ("book-%d-%s" % (self.count, kind)), kind, **options)
        for number, chapter in enumerate(chapters):
            finish(store, chapter, "k%d" % number)
        return store

    def assertReads(self, store, *chapters):
        for chapter in chapters:
            code, status = gate_status(store, chapter)
            self.assertEqual((code, status.get("status")), (0, "final_confirmation_recorded"), status)

    def assertStubsAreInTheirFiles(self, store):
        """Every archived ledger stub is, with the same hash and result, in the file whose path it carries."""
        held = data(store)
        stubs = {key: entry for key, entry in held["learning_events"].items() if entry.get("archived") is True}
        for key, entry in stubs.items():
            document = json.loads((store.parent / entry["history_path"]).read_bytes().decode("utf-8"))
            self.assertEqual(document["chapter_id"], entry["chapter_id"])
            kept = document["chapter_gate_events"].get(key)
            self.assertIsNotNone(kept, "%s is not in %s" % (key, entry["history_path"]))
            self.assertEqual((kept["payload_sha256"], kept["result"]), (entry["payload_sha256"], entry["result"]))
            self.assertIsInstance(kept["event"], dict)
        for chapter, record in held["chapter_confirmations"].items():
            if record.get("archived") is True:
                self.assertEqual(sha((store.parent / record["history_path"]).read_bytes()), record["sha256"])
        return stubs


class Generations(Base):
    def test_three_rounds_leave_every_earlier_file_as_it_was(self):
        for kind in KINDS:
            with self.subTest(store=kind):
                store = self.store(kind)
                # a field the chapter gate does not copy into the chapter record: only the ledger entry holds it
                finish(store, "ch01", "a", extra={"scope": {"note_for_the_ledger": "合成：只写在事件里的一句。"}})
                finish(store, "ch02", "b")
                folder = store.parent / "learning-history"
                first = loop.archive_chapters(store, keep_recent=0)
                self.assertEqual(first["archived_chapters"], ["ch01", "ch02"])
                self.assertNotIn("earlier_events_not_found", first)
                kept = {"ch01.json": (folder / "ch01.json").read_bytes()}
                self.assertIn("合成：只写在事件里的一句。", kept["ch01.json"].decode("utf-8"))
                paths = [records(store)["ch01"]["history_path"]]
                self.assertEqual(paths, ["learning-history/ch01.json"])
                for round_ in ("r2", "r3"):
                    reopen_and_finish(store, "ch01", round_)
                    result = loop.archive_chapters(store, keep_recent=0)
                    self.assertEqual((result["status"], result["archived_chapters"], result["events_archived"]),
                                     ("archived", ["ch01"], 5))
                    self.assertNotIn("earlier_events_not_found", result)
                    record = records(store)["ch01"]
                    self.assertEqual(record["history_path"], "learning-history/ch01-%s.json" % record["sha256"][:12])
                    self.assertNotIn(record["history_path"], paths)
                    paths.append(record["history_path"])
                    for name, raw in kept.items():  # r5.63: ch01.json was replaced here
                        self.assertEqual((folder / name).read_bytes(), raw, name)
                    kept[Path(record["history_path"]).name] = (store.parent / record["history_path"]).read_bytes()
                self.assertEqual(sorted(path.name for path in folder.iterdir()), sorted([*kept, "ch02.json"]))
                stubs = self.assertStubsAreInTheirFiles(store)
                self.assertEqual(sorted({entry["history_path"] for entry in stubs.values()}),
                                 sorted(paths + ["learning-history/ch02.json"]))
                self.assertEqual(len([1 for entry in stubs.values() if entry["chapter_id"] == "ch01"]), 14 + 5 + 5)
                self.assertIn("合成：只写在事件里的一句。", (folder / "ch01.json").read_bytes().decode("utf-8"))
                self.assertReads(store, "ch01", "ch02")

    def test_through_the_command_line(self):
        store = self.store("markdown", ["ch01"])
        self.assertEqual(cli("learning_loop.py", "archive-chapters", store, "--keep-recent", "0")[0], 0)
        first = (store.parent / "learning-history" / "ch01.json").read_bytes()
        reopen_and_finish(store, "ch01", "r2")
        code, answer = cli("learning_loop.py", "archive-chapters", store, "--keep-recent", "0")
        self.assertEqual((code, answer["archived_chapters"]), (0, ["ch01"]), answer)
        self.assertEqual((store.parent / "learning-history" / "ch01.json").read_bytes(), first)
        self.assertStubsAreInTheirFiles(store)
        self.assertReads(store, "ch01")

    def test_a_chapter_archived_again_unchanged_uses_the_file_that_is_there(self):
        # The archive document carries no time and no path, so the same chapter gives the same bytes.
        for kind in KINDS:
            with self.subTest(store=kind):
                store = self.store(kind, ["ch01"])
                before = store.read_bytes()
                loop.archive_chapters(store, keep_recent=0)
                files = tree(store.parent / "learning-history")
                store.write_bytes(before)  # the store as it was before the archive run; the file is already there
                result = loop.archive_chapters(store, keep_recent=0)
                self.assertEqual(result["archived_chapters"], ["ch01"])
                self.assertEqual(tree(store.parent / "learning-history"), files)
                self.assertEqual(records(store)["ch01"]["history_path"], "learning-history/ch01.json")
                self.assertReads(store, "ch01")

    def test_custom_folders_and_the_store_folder_itself(self):
        for kind in KINDS:
            for option, prefix in (("kept/archive", "kept/archive/"), (".", "")):
                with self.subTest(store=kind, history_dir=option):
                    store = self.store(kind, ["ch01"])
                    where = store.parent / option
                    loop.archive_chapters(store, history_dir=where, keep_recent=0)
                    first = (where / "ch01.json").read_bytes()
                    reopen_and_finish(store, "ch01", "r2")
                    loop.archive_chapters(store, history_dir=where, keep_recent=0)
                    record = records(store)["ch01"]
                    self.assertEqual(record["history_path"], prefix + "ch01-%s.json" % record["sha256"][:12])
                    self.assertEqual((where / "ch01.json").read_bytes(), first)
                    self.assertFalse((store.parent / "learning-history").exists())
                    self.assertStubsAreInTheirFiles(store)
                    self.assertReads(store, "ch01")

    def test_a_chapter_with_a_teacher_return_and_one_that_was_compacted_first(self):
        for kind in KINDS:
            with self.subTest(store=kind):
                store = self.store(kind, handoff="user_return")
                finish(store, "ch01", "a", teacher=True, words="合成：渡口的灯亮了，船工把缆绳系在桩上。" * 30)
                finish(store, "ch02", "b", teacher="合成教师批注：这一段可以再紧一点。" * 40)
                compacted = loop.compact_store(store)
                self.assertEqual(compacted["status"], "compacted")
                self.assertGreater(compacted["fields_compacted"], 0)
                loop.archive_chapters(store, keep_recent=0)
                kept = tree(store.parent / "learning-history")
                self.assertEqual(sorted(kept), ["ch01.json", "ch02.json"])
                self.assertIn("[blob:sha256:", kept["ch01.json"].decode("utf-8"))
                for chapter in ("ch01", "ch02"):
                    reopen_and_finish(store, chapter, "r2-" + chapter, words="合成：重开以后的正文。" * 60)
                loop.compact_store(store)
                result = loop.archive_chapters(store, keep_recent=0)
                self.assertEqual(result["archived_chapters"], ["ch01", "ch02"])
                after = tree(store.parent / "learning-history")
                self.assertEqual(len(after), 4)
                for name, raw in kept.items():
                    self.assertEqual(after[name], raw, name)
                self.assertStubsAreInTheirFiles(store)
                self.assertReads(store, "ch01", "ch02")


class CopiesAndBackups(Base):
    def test_two_copies_of_one_store_side_by_side_both_read(self):
        # r5.63: the copy's second archive replaced ch01.json, and the other store then read "hash mismatch".
        for kind in KINDS:
            with self.subTest(store=kind):
                store = self.store(kind, ["ch01"])
                loop.archive_chapters(store, keep_recent=0)
                copy = store.with_name("copy-of-" + store.name)
                shutil.copyfile(store, copy)
                reopen_and_finish(copy, "ch01", "in-the-copy")
                loop.archive_chapters(copy, keep_recent=0)
                self.assertReads(store, "ch01")
                self.assertReads(copy, "ch01")
                reopen_and_finish(store, "ch01", "in-the-first")
                loop.archive_chapters(store, keep_recent=0)
                self.assertReads(store, "ch01")
                self.assertReads(copy, "ch01")
                self.assertEqual(len(list((store.parent / "learning-history").iterdir())), 3)
                self.assertStubsAreInTheirFiles(store)
                self.assertStubsAreInTheirFiles(copy)

    def test_a_backup_of_the_store_file_put_back_still_reads(self):
        # r5.63: only a backup of learning-history/ taken at the same moment made the old store file read again.
        for kind in KINDS:
            with self.subTest(store=kind):
                store = self.store(kind, ["ch01"])
                loop.archive_chapters(store, keep_recent=0)
                backup = store.read_bytes()
                reopen_and_finish(store, "ch01", "r2")
                loop.archive_chapters(store, keep_recent=0)
                later = store.read_bytes()
                later_files = tree(store.parent / "learning-history")
                store.write_bytes(backup)
                self.assertReads(store, "ch01")
                reopen_and_finish(store, "ch01", "after-restore")
                loop.archive_chapters(store, keep_recent=0)
                self.assertReads(store, "ch01")
                for name, raw in later_files.items():
                    self.assertEqual((store.parent / "learning-history" / name).read_bytes(), raw, name)
                store.write_bytes(later)  # and the later store still reads from the file it named
                self.assertReads(store, "ch01")


class Interrupted(Base):
    def test_a_second_archive_stopped_before_the_store_is_saved_loses_nothing(self):
        for kind in KINDS:
            with self.subTest(store=kind):
                store = self.store(kind, ["ch01"])
                loop.archive_chapters(store, keep_recent=0)
                first = (store.parent / "learning-history" / "ch01.json").read_bytes()
                reopen_and_finish(store, "ch01", "r2")
                before = store.read_bytes()
                one, two = fail_store_save(store)
                with one, two, self.assertRaises(loop.LoopError):
                    loop.archive_chapters(store, keep_recent=0)
                self.assertEqual(store.read_bytes(), before)
                files = tree(store.parent / "learning-history")
                self.assertEqual(files["ch01.json"], first)  # r5.63: already replaced at this point
                self.assertEqual(len(files), 2)
                self.assertReads(store, "ch01")
                result = loop.archive_chapters(store, keep_recent=0)  # the run again: the same file, not a third
                self.assertEqual(result["archived_chapters"], ["ch01"])
                self.assertEqual(tree(store.parent / "learning-history"), files)
                self.assertStubsAreInTheirFiles(store)
                self.assertReads(store, "ch01")

    def test_a_first_archive_stopped_and_the_chapter_changed_since_leaves_the_stopped_file_unused(self):
        for kind in KINDS:
            with self.subTest(store=kind):
                store = self.store(kind, ["ch01"])
                before = store.read_bytes()
                one, two = fail_store_save(store)
                with one, two, self.assertRaises(loop.LoopError):
                    loop.archive_chapters(store, keep_recent=0)
                self.assertEqual(store.read_bytes(), before)
                left = (store.parent / "learning-history" / "ch01.json").read_bytes()
                reopen_and_finish(store, "ch01", "r2")
                loop.archive_chapters(store, keep_recent=0)
                record = records(store)["ch01"]
                self.assertEqual(record["history_path"], "learning-history/ch01-%s.json" % record["sha256"][:12])
                self.assertEqual((store.parent / "learning-history" / "ch01.json").read_bytes(), left)
                # every event of the chapter is in the new file: none had been turned into a stub
                self.assertEqual(len(self.assertStubsAreInTheirFiles(store)), 14 + 5)
                self.assertReads(store, "ch01")


class Names(Base):
    def twice(self, store, chapter):
        loop.archive_chapters(store, keep_recent=0)
        first_path = records(store)[chapter]["history_path"]
        first = (store.parent / first_path).read_bytes()
        reopen_and_finish(store, chapter, "r2")
        loop.archive_chapters(store, keep_recent=0)
        record = records(store)[chapter]
        self.assertNotEqual(record["history_path"], first_path)
        self.assertEqual((store.parent / first_path).read_bytes(), first)
        self.assertStubsAreInTheirFiles(store)
        self.assertReads(store, chapter)
        return first_path, record

    def test_long_ids_are_archived_twice_wherever_they_were_archived_once(self):
        # A file name takes 255 bytes here, and writing a file needs 14 more for the temporary name, so a plain id
        # of up to 236 characters is archived under its own name. The second name is built on the cut name.
        for length in (120, 121, 200, 235, 236):
            with self.subTest(length=length):
                chapter = "x" * length
                store = self.store("markdown", [chapter])
                try:
                    first_path, record = self.twice(store, chapter)
                except (loop.LoopError, OSError) as error:
                    if "longer than this file system takes" in str(error):
                        self.skipTest("this file system does not take a name of %d characters" % (length + 5))
                    # Not run on Windows. There a path over the system's limit is refused with other words (a path
                    # that "cannot be found", a WinError), and the folder used here is already deep; the first
                    # archive of an id this long is the same as in r5.63, so the subtest is skipped, not failed.
                    if os.name == "nt" and length > 121:
                        self.skipTest("this system refused the long path: " + str(error)[:80])
                    raise
                self.assertEqual(first_path, "learning-history/%s.json" % chapter)
                stem = chapter if length <= 120 else "%s-%s" % (chapter[:120], sha(chapter)[:12])
                self.assertEqual(record["history_path"], "learning-history/%s-%s.json" % (stem, record["sha256"][:12]))
                self.assertLessEqual(len(Path(record["history_path"]).name), 151)

    def test_a_long_id_with_other_characters(self):
        chapter = "x" * 236 + "é"
        store = self.store("json", [chapter])
        first_path, record = self.twice(store, chapter)
        stem = "%s-%s" % ("x" * 120, sha(chapter)[:12])
        self.assertEqual(first_path, "learning-history/%s.json" % stem)
        self.assertEqual(record["history_path"], "learning-history/%s-%s.json" % (stem, record["sha256"][:12]))

    def test_a_name_the_file_system_refuses_ends_in_plain_words(self):
        chapter = "x" * 245  # r5.63 gave "[Errno 36] File name too long: ..." here; the id cannot be archived either way
        store = self.store("markdown", [chapter])
        before = store.read_bytes()
        code, answer = cli("learning_loop.py", "archive-chapters", store, "--keep-recent", "0")
        if code == 0:
            # r5.65: no skip here either. A file system that takes a name of 250 characters and its temporary name
            # (none of the CI's three is expected to): then the chapter is archived, and reads through the gate.
            self.assertIn(chapter, answer["archived_chapters"], answer)
            code, status = gate_status(store, chapter)
            self.assertEqual((code, status.get("status")), (0, "final_confirmation_recorded"), status)
            return
        self.assertEqual((code, answer.get("code")), (2, "invalid_event"), answer)
        self.assertNotIn("Errno 36", answer["message"])
        self.assertNotIn("File name too long", answer["message"])
        # r5.65: no skip here any more. r5.64 skipped when the system reported the refusal in other words; the
        # Windows runner did ("[Errno 22] Invalid argument"), so there the test said nothing. learning_loop.py now
        # knows those words too (tests/test_r565_long_names.py), and the sentence is asserted on every system.
        self.assertIn("longer than this file system takes", answer["message"])
        self.assertIn("The store was not written", answer["message"])
        self.assertEqual(store.read_bytes(), before)

    def test_ids_that_look_like_another_chapters_later_name(self):
        for kind in KINDS:
            with self.subTest(store=kind):
                store = self.store(kind, ["ch01", "ch01.2"])
                loop.archive_chapters(store, keep_recent=0)
                reopen_and_finish(store, "ch01", "r2")
                # work out the name the second archive of ch01 will get, and finish a chapter of exactly that id
                payload, _ = loop.read_store(store)
                with loop.chapter_gate.blob_context(store.parent):
                    summary = loop.chapter_gate.status(payload, "ch01", store_dir=store.parent)
                events = payload["data"]["learning_events"]
                document = {"schema_version": 1, "project_id": PROJECT, "chapter_id": "ch01", "summary": summary,
                            "chapter": payload["data"]["chapter_confirmations"]["ch01"],
                            "chapter_gate_events": {key: events[key] for key in sorted(events)
                                                    if events[key].get("archived") is not True
                                                    and events[key].get("op") == "chapter_gate"
                                                    and events[key]["event"].get("chapter_id") == "ch01"}}
                raw = json.dumps(document, ensure_ascii=False, sort_keys=True, indent=2).encode("utf-8") + b"\n"
                twin = "ch01-%s" % sha(raw)[:12]
                (store.parent / "learning-history" / (twin + ".json")).write_bytes("合成：别的东西。".encode("utf-8"))
                kept = tree(store.parent / "learning-history")
                result = loop.archive_chapters(store, keep_recent=0)
                self.assertEqual(result["archived_chapters"], ["ch01"])
                record = records(store)["ch01"]
                self.assertEqual(record["sha256"], sha(raw))  # the prediction above was the document written
                self.assertEqual(record["history_path"], "learning-history/ch01-%s.json" % sha(raw))
                for name, old in kept.items():
                    self.assertEqual((store.parent / "learning-history" / name).read_bytes(), old, name)
                self.assertStubsAreInTheirFiles(store)
                self.assertReads(store, "ch01", "ch01.2")

    def test_with_both_later_names_taken_the_command_stops_and_replaces_nothing(self):
        store = self.store("markdown", ["ch01"])
        loop.archive_chapters(store, keep_recent=0)
        reopen_and_finish(store, "ch01", "r2")
        folder = store.parent / "learning-history"
        real = loop._hash
        fixed = "ab" * 32

        def hash_(value):  # every archive document "hashes" to the same value, so both later names can be taken
            return fixed if isinstance(value, bytes) and b'"chapter_gate_events"' in value else real(value)

        for name in ("ch01-%s.json" % fixed[:12], "ch01-%s.json" % fixed):
            (folder / name).write_bytes(b"{}")
        kept, before = tree(folder), store.read_bytes()
        with mock.patch.object(loop, "_hash", hash_), self.assertRaises(loop.LoopError) as caught:
            loop.archive_chapters(store, keep_recent=0)
        self.assertEqual(caught.exception.code, "invalid_store")
        self.assertIn("No file was replaced", str(caught.exception))
        self.assertEqual((tree(folder), store.read_bytes()), (kept, before))


class RecordsOlderVersionsLeft(Base):
    def test_a_file_the_author_copied_in_for_an_r562_record_is_not_replaced(self):
        # r5.62 wrote "h:1/ch01.json" into the record; r5.63 reads such a chapter from learning-history/ch01.json
        # once the author has copied the file there. Reopened and archived again, r5.63 replaced that copy.
        for kind in KINDS:
            with self.subTest(store=kind):
                store = self.store(kind, ["ch01"])
                loop.archive_chapters(store, keep_recent=0)

                def as_r562_left_it(held):
                    held["data"]["chapter_confirmations"]["ch01"]["history_path"] = "h:1/ch01.json"
                    for entry in held["data"]["learning_events"].values():
                        if entry.get("archived") is True:
                            entry["history_path"] = "h:1/ch01.json"

                rewrite_store(store, as_r562_left_it)
                copied = (store.parent / "learning-history" / "ch01.json").read_bytes()
                self.assertReads(store, "ch01")
                reopen_and_finish(store, "ch01", "r2")
                result = loop.archive_chapters(store, keep_recent=0)
                self.assertEqual(result["archived_chapters"], ["ch01"])
                self.assertNotIn("earlier_events_not_found", result)  # the copied file holds the 14 earlier entries
                self.assertEqual((store.parent / "learning-history" / "ch01.json").read_bytes(), copied)
                record = records(store)["ch01"]
                self.assertEqual(record["history_path"], "learning-history/ch01-%s.json" % record["sha256"][:12])
                self.assertReads(store, "ch01")

    def test_the_stores_r562_wrote_keep_their_files_through_two_more_rounds(self):
        for kind, name in (("markdown", "learning-memory.md"), ("json", "state.json")):
            with self.subTest(store=kind):
                shutil.copytree(FIXTURES / kind, self.dir / kind)
                store = self.dir / kind / name
                written_by_r562 = tree(store.parent / "learning-history")
                self.assertTrue(written_by_r562)
                archived = sorted(key for key, record in records(store).items() if record.get("archived") is True)
                self.assertTrue(archived)
                for round_ in ("r2", "r3"):
                    for chapter in archived:
                        reopen_and_finish(store, chapter, "%s-%s" % (round_, sha(chapter)[:6]), project="syn-r562")
                    result = loop.archive_chapters(store, keep_recent=0)
                    self.assertTrue(set(archived) <= set(result["archived_chapters"]), result)
                    self.assertNotIn("earlier_events_not_found", result)
                    for path, raw in written_by_r562.items():
                        self.assertEqual((store.parent / "learning-history" / path).read_bytes(), raw, path)
                self.assertStubsAreInTheirFiles(store)
                for chapter in records(store):
                    code, status = gate_status(store, chapter)
                    self.assertEqual((code, status.get("status")), (0, "final_confirmation_recorded"), status)


class EarlierEventsNotFound(Base):
    """The read-only report. A store that lost a round under r5.63 is laid out by hand: the second archive is moved
    over ch01.json and the paths in the store are rewritten, which gives the files and the record r5.63's own
    archive-chapters leaves (compared once, by hand, with what a copy of the r5.63 scripts wrote)."""

    def lost_a_round(self, kind):
        store = self.store(kind, ["ch01", "ch02"])
        loop.archive_chapters(store, keep_recent=0)
        reopen_and_finish(store, "ch01", "r2")
        loop.archive_chapters(store, keep_recent=0)
        second = records(store)["ch01"]["history_path"]
        os.replace(store.parent / second, store.parent / "learning-history" / "ch01.json")

        def as_r563_left_it(held):
            held["data"]["chapter_confirmations"]["ch01"]["history_path"] = "learning-history/ch01.json"
            for entry in held["data"]["learning_events"].values():
                if entry.get("history_path") == second:
                    entry["history_path"] = "learning-history/ch01.json"

        rewrite_store(store, as_r563_left_it)
        self.assertReads(store, "ch01", "ch02")
        return store

    def test_a_store_that_lost_a_round_is_told_so_when_the_chapter_is_archived_again(self):
        for kind in KINDS:
            with self.subTest(store=kind):
                store = self.lost_a_round(kind)
                reopen_and_finish(store, "ch01", "r3")
                files = tree(store.parent / "learning-history")
                stubs_before = {key: entry for key, entry in data(store)["learning_events"].items()
                                if entry.get("archived") is True}
                result = loop.archive_chapters(store, keep_recent=0)
                self.assertEqual(result["archived_chapters"], ["ch01"])
                report = result["earlier_events_not_found"]
                self.assertEqual([(item["chapter_id"], item["history_path"]) for item in report],
                                 [("ch01", "learning-history/ch01.json")])
                first_round = sorted(["k0-p%d" % n for n in range(7)] + ["k0-c%d" % n for n in range(7)])
                self.assertEqual(report[0]["event_ids"], first_round)  # not the five of the second round
                self.assertIn("does not hold them", report[0]["note"])
                self.assertIn("nothing was changed or deleted", report[0]["note"])
                after = tree(store.parent / "learning-history")
                for name, raw in files.items():  # read-only: every file as it was, one new file
                    self.assertEqual(after[name], raw, name)
                self.assertEqual(len(after), len(files) + 1)
                held = data(store)["learning_events"]
                for key, entry in stubs_before.items():  # and every earlier stub as it was
                    self.assertEqual(held[key], entry)
                self.assertReads(store, "ch01", "ch02")

    def test_it_is_said_only_for_the_chapter_being_archived(self):
        store = self.lost_a_round("markdown")
        finish(store, "ch03", "k3")
        result = loop.archive_chapters(store, keep_recent=0)
        self.assertEqual(result["archived_chapters"], ["ch03"])
        self.assertNotIn("earlier_events_not_found", result)

    def test_a_file_that_is_gone_or_is_not_an_archive_gives_a_plain_entry(self):
        for label, expected in (("gone", "was not found"), ("not an archive", "cannot be read as an archive"),
                                ("nested too deep", "cannot be read as an archive")):
            with self.subTest(file=label):
                store = self.store("markdown", ["ch01"])
                loop.archive_chapters(store, keep_recent=0)
                reopen_and_finish(store, "ch01", "r2")  # the record is whole again; the first file is no longer needed
                first = store.parent / "learning-history" / "ch01.json"
                if label == "gone":
                    first.unlink()
                elif label == "not an archive":
                    first.write_bytes("合成：不是 JSON。".encode("utf-8"))
                else:
                    first.write_bytes(b"[" * 200000 + b"]" * 200000)
                code, answer = cli("learning_loop.py", "archive-chapters", store, "--keep-recent", "0")
                self.assertEqual((code, answer.get("archived_chapters")), (0, ["ch01"]), answer)
                report = answer["earlier_events_not_found"]
                self.assertEqual(len(report), 1)
                self.assertEqual(len(report[0]["event_ids"]), 14)
                self.assertIn(expected, report[0]["note"])
                self.assertReads(store, "ch01")

    def test_a_hash_that_is_not_text_in_the_earlier_file_does_not_stop_the_command(self):
        # A report that changes nothing must not be able to stop archive-chapters either. With a list or an object
        # where an entry's hash should be (a damaged or hand-edited file), the entry counts as not held.
        for kind in KINDS:
            for label, junk in (("a list", ["x"]), ("an object", {"a": 1})):
                with self.subTest(store=kind, hash=label):
                    store = self.store(kind, ["ch01"])
                    loop.archive_chapters(store, keep_recent=0)
                    reopen_and_finish(store, "ch01", "r2")
                    first = store.parent / "learning-history" / "ch01.json"
                    document = json.loads(first.read_bytes().decode("utf-8"))
                    damaged = sorted(document["chapter_gate_events"])[0]
                    document["chapter_gate_events"][damaged]["payload_sha256"] = junk
                    first.write_bytes(json.dumps(document, ensure_ascii=False).encode("utf-8"))
                    raw = first.read_bytes()
                    code, answer = cli("learning_loop.py", "archive-chapters", store, "--keep-recent", "0")
                    self.assertEqual((code, answer.get("archived_chapters")), (0, ["ch01"]), answer)
                    report = answer["earlier_events_not_found"]
                    self.assertEqual([item["event_ids"] for item in report], [[damaged]])
                    self.assertIn("does not hold them", report[0]["note"])
                    self.assertEqual(first.read_bytes(), raw)
                    self.assertReads(store, "ch01")

    def test_a_sound_store_has_no_such_key(self):
        for kind in KINDS:
            with self.subTest(store=kind):
                store = self.store(kind, ["ch01", "ch02"])
                result = loop.archive_chapters(store, keep_recent=0)
                self.assertEqual(sorted(result), ["after_bytes", "archived_chapters", "before_bytes",
                                                  "events_archived", "history_dir", "kept_finalized_chapters",
                                                  "status", "version", "warnings"])  # the keys r5.63 printed


if __name__ == "__main__":
    unittest.main()
