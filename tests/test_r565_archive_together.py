"""r5.65: store files that share one folder can run archive-chapters at the same moment.

Two store files in one folder write to the same learning-history/. Each has its own lock, so the two runs do not
wait for each other. Up to r5.64 a run looked whether a name was free and then wrote the file with a rename that
replaces: of two runs that both found ch01.json free, the later one replaced the earlier one's file. Both printed
"archived" and exit status 0, and the earlier store's chapter then read as "hash mismatch" (on r5.64's scripts, two
processes, six chapters each: some chapter unreadable in 5 to 11 of 40 rounds, Linux).

From r5.65 (learning_loop.py, not a locked file) the archive file is created in a way the system refuses when the
name exists by then: the bytes go to a temporary file in the folder, and the last step is a hard link to the final
name (where the folder takes no hard links: a rename on Windows, which does not replace there; elsewhere an
exclusive create). A run that finds the name taken chooses again, as r5.64 does for a file that was there from the
start: the same bytes are used as they are, other bytes of this chapter send it to the name with the hash. There
is no lock on the folder and no lock file in it; the only lock is still the store's own.

What is here:

- several processes started together on stores in one folder (the same chapter ids, different text; and copies
  with the same text), round after round, on both kinds of store: every run reports success, every file a store
  names holds what that store wrote, every chapter reads through the chapter gate, the count of files is right;
- the moment itself, laid out in one process: a file appears under the name between the choice and the write;
- the fallbacks, by making the hard link fail;
- a run that dies between the steps (the process exits on the spot): the next run ends normally. Where the folder
  takes no hard links and the system is not Windows, a run that dies while writing leaves an empty file under the
  final name; it is passed over, not replaced, and the next name is used (added after review, round 1);
- the temporary name when another run is reading the file (Windows does not remove it then): the removal is tried
  again for about a second. A stand-in with the removal refused by hand, not Windows (added after review, round 1);
- the other direction: a run that finds the name taken reads the file while the first run is removing its
  temporary name (Windows refuses the read then): the read is tried again for about a second, so copies with the
  same text still share one file. A stand-in with the read refused by hand, not Windows (added after review,
  round 2). The stand-in tests name the system for learning_loop.py both ways, "nt" and "posix", so they take the
  same branch on every system (round 2: one of them would have failed on Windows; found by reading).
- where the folder takes no hard links and the system is not Windows: an error that arrives after the final file is
  whole does not make the tool remove it, because another store with the same text may already point at it (added
  after review, round 3; a stand-in with the error raised by hand).

The processes are started with sys.executable -I -B and wait for a file before they begin, so they start close
together; nothing is forked. How often two runs really overlap depends on the machine: on r5.64's scripts the
first class fails in most runs of this file, not in every one. The single-process tests fail on r5.64 every time,
but for the one where the same bytes appear (r5.64 used that file too).

When this was written (2026-12-06) the tests were run on Linux only (Python 3.13). On Windows and macOS they were
not run; the CI runs them there. Synthetic text; the scripts follow --package-root (NW_PACKAGE_ROOT).
"""
import errno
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
spec = importlib.util.spec_from_file_location("r565_support_for_together",
                                              ROOT / "tests" / "test_r564_archive_generations.py")
support = importlib.util.module_from_spec(spec)
spec.loader.exec_module(support)
loop = support.loop
KINDS, sha, tree, records = support.KINDS, support.sha, support.tree, support.records
LOOP = support.SCRIPTS / "learning_loop.py"

# Waits for the file named last, then runs learning_loop.py as the command line does.
WAIT_THEN_RUN = """
import os, runpy, sys, time
script, go = sys.argv[1], sys.argv[-1]
sys.argv = [script] + sys.argv[2:-1]
deadline = time.monotonic() + 120
while not os.path.exists(go) and time.monotonic() < deadline:
    time.sleep(0.002)
runpy.run_path(script, run_name="__main__")
"""

# Loads learning_loop.py, makes one step end the process on the spot, and runs archive_chapters.
DIE_AT = """
import importlib.util, os, sys
sys.dont_write_bytecode = True
spec = importlib.util.spec_from_file_location("r565_dies", sys.argv[1])
module = importlib.util.module_from_spec(spec)
spec.loader.exec_module(module)
where = sys.argv[3]
def die(*args, **options):
    os._exit(137)
if where == "before the name is taken":
    os.link = die
elif where == "after the name is taken":
    real_unlink = os.unlink
    os.unlink = lambda path, *a, **k: die() if str(path).endswith(".tmp") else real_unlink(path, *a, **k)
elif where == "while the final name is being written":
    # a folder that takes no hard links; the process ends when the final name has been created and nothing written
    def no_link(*args, **options):
        raise PermissionError(1, "Operation not permitted")
    os.link = no_link
    real_open = os.open
    def open_then_die(path, flags, *a, **k):
        descriptor = real_open(path, flags, *a, **k)
        if os.name != "nt" and str(path).endswith("ch01.json") and flags & os.O_EXCL:
            die()
        return descriptor
    os.open = open_then_die
else:
    module._atomic_bytes = die
    module.state._atomic_write = die
module.archive_chapters(sys.argv[2], keep_recent=0)
"""


class OsNamed:
    """The os module as learning_loop.py sees it, with the os.name given; everything else is the real module. The
    tests below name the system both ways ("nt" and "posix"), so each of them takes the same branch of
    learning_loop.py whichever system the tests themselves run on."""

    def __init__(self, name):
        self.name = name

    def __getattr__(self, item):
        return getattr(os, item)


def gate_reads(store, chapter):
    """The chapter gate's reading of one chapter, in this process (the same function its command line calls)."""
    with loop.chapter_gate.blob_context(store.parent):
        return loop.chapter_gate.status(loop.read_store(store)[0], chapter, store_dir=store.parent).get("status")


class Base(support.Base):
    def folder_with_stores(self, kind, how_many, chapters, same_text=False):
        """One folder with how_many store files of one kind. Each holds the same finished chapter ids; the text
        differs from store to store unless same_text."""
        folder = self.dir / ("shared-%s-%d" % (kind, len(list(self.dir.iterdir()))))
        stores = []
        for number in range(how_many):
            made = support.new_store(self.dir / ("apart-%d-%s-%d" % (number, kind, len(list(self.dir.iterdir())))),
                                     kind)
            for position, chapter in enumerate(chapters):
                support.finish(made, chapter, "s%dk%d" % (0 if same_text else number, position),
                               words="合成：%s 的正文。" % chapter if same_text
                               else "合成：第 %d 份记录里 %s 的正文。" % (number + 1, chapter))
            folder.mkdir(exist_ok=True)
            store = folder / (made.name if number == 0 else "copy%d-%s" % (number, made.name))
            shutil.copyfile(made, store)
            stores.append(store)
        return folder, stores

    def assertEveryStoreReads(self, stores, chapters):
        for store in stores:
            held = records(store)
            for chapter in chapters:
                record = held[chapter]
                self.assertIs(record.get("archived"), True, (store.name, chapter))
                # r5.64 with two runs at once: the file named here held the other store's bytes
                self.assertEqual(sha((store.parent / record["history_path"]).read_bytes()), record["sha256"],
                                 "%s: %s is not the file this store wrote" % (store.name, record["history_path"]))
                self.assertEqual(gate_reads(store, chapter), "final_confirmation_recorded", (store.name, chapter))
            self.assertStubsAreInTheirFiles(store)


class SeveralProcessesAtOnce(Base):
    def together(self, stores, go):
        procs = [subprocess.Popen([sys.executable, "-I", "-B", "-c", WAIT_THEN_RUN, str(LOOP), "archive-chapters",
                                   str(store), "--keep-recent", "0", str(go)],
                                  stdout=subprocess.PIPE, stderr=subprocess.PIPE) for store in stores]
        answers = []
        try:
            go.write_bytes(b"")
            for proc in procs:
                out, err = proc.communicate(timeout=240)
                text = (out or err).decode("utf-8", "replace")
                try:
                    answers.append((proc.returncode, json.loads(text)))
                except ValueError:
                    answers.append((proc.returncode, {"not_json": text}))
        finally:
            for proc in procs:
                if proc.poll() is None:
                    proc.kill()
                    proc.communicate()
        return answers

    def rounds(self, kind, how_many, chapters, rounds, same_text=False):
        template, made = self.folder_with_stores(kind, how_many, chapters, same_text)
        for number in range(rounds):
            folder = self.dir / ("round-%s-%d-%d" % (kind, how_many, number))
            shutil.copytree(template, folder)
            stores = [folder / store.name for store in made]
            answers = self.together(stores, self.dir / ("go-%s-%d-%d" % (kind, how_many, number)))
            for code, answer in answers:
                self.assertEqual((code, answer.get("status"), answer.get("archived_chapters")),
                                 (0, "archived", list(chapters)), answer)
            self.assertEveryStoreReads(stores, chapters)
            files = sorted(path.name for path in (folder / "learning-history").iterdir())
            # nothing but archive files is left in the folder: no temporary file, no lock file
            self.assertEqual([name for name in files if not name.endswith(".json") or name.startswith(".")], [])
            if same_text:  # the same bytes: one file for each chapter, used by every store
                self.assertEqual(files, sorted(chapter + ".json" for chapter in chapters))
            else:          # other bytes: a file for each store and chapter; r5.64 left fewer when one was replaced
                self.assertEqual(len(files), how_many * len(chapters), files)
                named = [records(store)[chapter]["history_path"] for store in stores for chapter in chapters]
                self.assertEqual(len(set(named)), len(named))
            if number == rounds - 1:  # and through the chapter gate's own command line
                for store in stores:
                    self.assertReads(store, *chapters)
            shutil.rmtree(folder)

    def test_stores_with_different_text_each_keep_their_own_files(self):
        for kind in KINDS:
            with self.subTest(store=kind):
                self.rounds(kind, 3, ("ch01", "ch02", "ch03", "ch04"), rounds=6)

    def test_two_stores_many_rounds(self):
        for kind in KINDS:
            with self.subTest(store=kind):
                self.rounds(kind, 2, ("ch01", "ch02", "ch03", "ch04", "ch05", "ch06"), rounds=6)

    def test_copies_with_the_same_text_share_one_file_for_each_chapter(self):
        for kind in KINDS:
            with self.subTest(store=kind):
                self.rounds(kind, 3, ("ch01", "ch02"), rounds=3, same_text=True)


def appearing(make_bytes):
    """tempfile.mkstemp, made to put a file under an archive file's final name just before the temporary file is
    created: the moment between choosing the name and writing it. Once."""
    real, seen = tempfile.mkstemp, []

    def mkstemp(*args, **options):
        folder, prefix = options.get("dir"), options.get("prefix") or ""
        if folder is not None and Path(folder).name == "learning-history" and not seen:
            final = Path(folder) / prefix[1:-1]
            if not final.exists():
                final.write_bytes(make_bytes(final.name))
                seen.append(final)
        return real(*args, **options)

    return mock.patch.object(tempfile, "mkstemp", mkstemp), seen


class TheMomentBetweenChoosingAndWriting(Base):
    def test_another_stores_file_of_the_chapter_appears_and_is_not_replaced(self):
        for kind in KINDS:
            with self.subTest(store=kind):
                folder, (store, other) = self.folder_with_stores(kind, 2, ("ch01",))
                apart = self.dir / ("elsewhere-" + kind)
                apart.mkdir()
                shutil.copyfile(other, apart / other.name)
                loop.archive_chapters(apart / other.name, keep_recent=0)
                others = (apart / "learning-history" / "ch01.json").read_bytes()
                patch, seen = appearing(lambda name: others)
                with patch:
                    result = loop.archive_chapters(store, keep_recent=0)
                self.assertEqual((result["status"], result["archived_chapters"]), ("archived", ["ch01"]))
                self.assertEqual([path.name for path in seen], ["ch01.json"])
                self.assertEqual(seen[0].read_bytes(), others)  # r5.64 replaced it here
                record = records(store)["ch01"]
                self.assertEqual(record["history_path"], "learning-history/ch01-%s.json" % record["sha256"][:12])
                self.assertEqual(sorted(path.name for path in (folder / "learning-history").iterdir()),
                                 sorted(["ch01.json", "ch01-%s.json" % record["sha256"][:12]]))
                self.assertEveryStoreReads([store], ["ch01"])
                # the other store, run afterwards, uses the file that appeared: it is its own
                shutil.copyfile(apart / other.name, other)
                self.assertEveryStoreReads([other], ["ch01"])

    def test_a_file_that_is_no_archive_appears_and_is_not_replaced(self):
        for kind in KINDS:
            with self.subTest(store=kind):
                folder, (store,) = self.folder_with_stores(kind, 1, ("ch01",))
                junk = "合成：别的东西。".encode("utf-8")
                patch, seen = appearing(lambda name: junk)
                with patch:
                    loop.archive_chapters(store, keep_recent=0)
                self.assertEqual(seen[0].read_bytes(), junk)
                # passed over as r5.63 and r5.64 pass over such a file: the name with the hash of the id
                self.assertEqual(records(store)["ch01"]["history_path"],
                                 "learning-history/ch01-%s.json" % sha("ch01")[:12])
                self.assertEveryStoreReads([store], ["ch01"])

    def test_the_same_bytes_appear_and_are_used(self):
        for kind in KINDS:
            with self.subTest(store=kind):
                folder, (store,) = self.folder_with_stores(kind, 1, ("ch01",))
                before = store.read_bytes()
                loop.archive_chapters(store, keep_recent=0)
                same = (folder / "learning-history" / "ch01.json").read_bytes()
                shutil.rmtree(folder / "learning-history")
                store.write_bytes(before)
                patch, seen = appearing(lambda name: same)
                with patch:
                    loop.archive_chapters(store, keep_recent=0)
                self.assertEqual(len(seen), 1)
                self.assertEqual(tree(folder / "learning-history"), {"ch01.json": same})  # no second file, nothing left
                self.assertEqual(records(store)["ch01"]["history_path"], "learning-history/ch01.json")
                self.assertEveryStoreReads([store], ["ch01"])

    def test_the_store_is_not_written_when_names_keep_being_taken(self):
        # Every name the chapter can have is taken at the last moment by a file that is not an archive: the
        # command stops with r5.64's "no free name" and replaces nothing.
        store = self.store("markdown", ["ch01"])
        before = store.read_bytes()
        real, taken = tempfile.mkstemp, {}

        def mkstemp(*args, **options):
            folder, prefix = options.get("dir"), options.get("prefix") or ""
            if folder is not None and Path(folder).name == "learning-history":
                final = Path(folder) / prefix[1:-1]
                taken[final.name] = ("合成：占着 %s 的东西。" % final.name).encode("utf-8")
                final.write_bytes(taken[final.name])
            return real(*args, **options)

        with mock.patch.object(tempfile, "mkstemp", mkstemp), self.assertRaises(loop.LoopError) as caught:
            loop.archive_chapters(store, keep_recent=0)
        self.assertEqual(caught.exception.code, "invalid_store")
        self.assertIn("No file was replaced", str(caught.exception))
        self.assertEqual(store.read_bytes(), before)
        self.assertEqual(tree(store.parent / "learning-history"), taken)
        self.assertEqual(len(taken), 3)  # ch01.json, and the two names with the hash of the id


class WhereTheFolderTakesNoHardLinks(Base):
    def no_links(self):
        return mock.patch.object(os, "link", mock.Mock(side_effect=PermissionError(
            errno.EPERM, "Operation not permitted")))

    def test_the_archive_is_still_written_and_still_replaces_nothing(self):
        for kind in KINDS:
            with self.subTest(store=kind):
                store = self.store(kind, ["ch01", "ch02"])
                with self.no_links() as link:
                    result = loop.archive_chapters(store, keep_recent=0)
                self.assertEqual(link.call_count, 2)
                self.assertEqual(result["archived_chapters"], ["ch01", "ch02"])
                folder = store.parent / "learning-history"
                self.assertEqual(sorted(path.name for path in folder.iterdir()), ["ch01.json", "ch02.json"])
                self.assertEveryStoreReads([store], ["ch01", "ch02"])
                first = (folder / "ch01.json").read_bytes()
                support.reopen_and_finish(store, "ch01", "r2")
                with self.no_links():
                    loop.archive_chapters(store, keep_recent=0)
                self.assertEqual((folder / "ch01.json").read_bytes(), first)
                self.assertEqual(len(list(folder.iterdir())), 3)
                self.assertEveryStoreReads([store], ["ch01", "ch02"])

    def test_a_file_that_appears_is_not_replaced_there_either(self):
        for kind in KINDS:
            with self.subTest(store=kind):
                folder, (store,) = self.folder_with_stores(kind, 1, ("ch01",))
                junk = "合成：别的东西。".encode("utf-8")
                patch, seen = appearing(lambda name: junk)
                with patch, self.no_links():
                    loop.archive_chapters(store, keep_recent=0)
                self.assertEqual(seen[0].read_bytes(), junk)
                self.assertEqual(records(store)["ch01"]["history_path"],
                                 "learning-history/ch01-%s.json" % sha("ch01")[:12])
                self.assertEqual(len(list((folder / "learning-history").iterdir())), 2)
                self.assertEveryStoreReads([store], ["ch01"])

    def test_a_failure_after_the_bytes_are_whole_does_not_remove_a_file_another_store_already_uses(self):
        # Third review round. On this path the final name is written in place. A failure that comes after the
        # bytes are whole (here: the fsync of the final file reports an error) used to remove the file, although a
        # second store with the same text could have archived onto it in between; that store's chapter then read
        # as "history file missing". Now the name stays.
        for kind in KINDS:
            with self.subTest(store=kind):
                folder, (store, other) = self.folder_with_stores(kind, 2, ("ch01",), same_text=True)
                final = folder / "learning-history" / "ch01.json"
                real_fsync, real_link, state = os.fsync, os.link, {"second": None}

                def link(source, target, *args, **options):
                    if state["second"] is None:  # the first store's run only
                        raise PermissionError(errno.EPERM, "Operation not permitted")
                    return real_link(source, target, *args, **options)

                def fsync(descriptor):
                    real_fsync(descriptor)
                    if state["second"] is not None or not final.exists():
                        return  # the second store's own writes, or the temporary file before the name exists
                    # the final file is whole and on disk: the second store comes by now, then the error arrives
                    state["second"] = "running"
                    state["second"] = loop.archive_chapters(other, keep_recent=0)
                    raise OSError(errno.EIO, "Input/output error (made up)")

                before = store.read_bytes()
                with mock.patch.object(os, "link", link), mock.patch.object(os, "fsync", fsync):
                    with self.assertRaises(loop.LoopError) as caught:
                        loop.archive_chapters(store, keep_recent=0)
                self.assertEqual(caught.exception.code, "invalid_event")
                self.assertIn("made up", str(caught.exception))
                self.assertEqual(store.read_bytes(), before)  # the first store was not written
                self.assertEqual(state["second"]["archived_chapters"], ["ch01"])
                self.assertTrue(final.is_file(), "the file the second store's record names was removed")
                self.assertEqual(records(other)["ch01"]["history_path"], "learning-history/ch01.json")
                self.assertEveryStoreReads([other], ["ch01"])
                # the first store, run again, finds the same bytes there and uses them
                result = loop.archive_chapters(store, keep_recent=0)
                self.assertEqual(result["archived_chapters"], ["ch01"])
                self.assertEqual([path.name for path in (folder / "learning-history").iterdir()
                                  if not path.name.endswith(".tmp")], ["ch01.json"])
                self.assertEveryStoreReads([store, other], ["ch01"])


class TheTemporaryNameWhileAnotherRunReads(Base):
    """After the hard link the temporary name and the final name are one file, and Windows does not remove a name
    of a file some program has open; another store's run may be reading the final name just then. Here the removal
    is made to fail by hand, with learning_loop.py seeing os.name "nt". A stand-in, not Windows (review, round 1)."""

    def run_with(self, store, refusals, nt=True):
        """archive_chapters with the first `refusals` removals of each temporary name refused. -> calls, sleeps"""
        real_unlink, calls, sleeps = os.unlink, [], []

        def unlink(path, *args, **options):
            if str(path).endswith(".tmp") and Path(str(path)).parent.name == "learning-history":
                calls.append(Path(str(path)).name)
                if calls.count(Path(str(path)).name) <= refusals:
                    raise PermissionError(errno.EACCES, "合成：另一个程序正开着这个文件", str(path))
            return real_unlink(path, *args, **options)

        # The name is given both ways. Left alone, learning_loop.py would see the real os.name, and on Windows
        # the "elsewhere" test below would take the Windows branch (40 tries) and fail. Found by reading, in
        # review round 2; not seen on Windows.
        patches = [mock.patch.object(os, "unlink", unlink), mock.patch.object(loop.time, "sleep", sleeps.append),
                   mock.patch.object(loop, "os", OsNamed("nt" if nt else "posix"))]
        for patch in patches:
            patch.start()
        try:
            result = loop.archive_chapters(store, keep_recent=0)
        finally:
            for patch in reversed(patches):
                patch.stop()
        self.assertEqual((result["status"], result["archived_chapters"]), ("archived", ["ch01"]))
        return calls, sleeps

    def test_the_removal_is_tried_again_and_no_temporary_name_is_left(self):
        for kind in KINDS:
            with self.subTest(store=kind):
                store = self.store(kind, ["ch01"])
                calls, sleeps = self.run_with(store, refusals=3)
                self.assertEqual((len(calls), len(sleeps)), (4, 3))
                self.assertLessEqual(max(sleeps), 0.05)
                self.assertEqual(sorted(path.name for path in (store.parent / "learning-history").iterdir()),
                                 ["ch01.json"])
                self.assertEveryStoreReads([store], ["ch01"])

    def test_a_name_that_stays_held_is_given_up_after_about_a_second_and_the_archive_is_whole(self):
        store = self.store("markdown", ["ch01"])
        calls, sleeps = self.run_with(store, refusals=10 ** 6)
        self.assertEqual(len(calls), 40)
        self.assertLessEqual(sum(sleeps), 2.0)
        folder = store.parent / "learning-history"
        names = sorted(path.name for path in folder.iterdir())
        self.assertEqual(len(names), 2)
        self.assertTrue(names[0].startswith(".ch01.json.") and names[0].endswith(".tmp"), names)
        self.assertEqual((folder / names[0]).read_bytes(), (folder / "ch01.json").read_bytes())
        self.assertEveryStoreReads([store], ["ch01"])

    def test_elsewhere_it_is_tried_once_and_nothing_waits(self):
        store = self.store("json", ["ch01"])
        calls, sleeps = self.run_with(store, refusals=10 ** 6, nt=False)
        self.assertEqual((len(calls), sleeps), (1, []))
        self.assertEveryStoreReads([store], ["ch01"])


class TheReadWhileAnotherRunRemovesItsTemporaryName(Base):
    """The other direction of the same Windows rule (review, round 2). A run that has just hard-linked the final
    name removes its temporary name straight afterwards; both names are one file, and while the removal is under
    way Windows refuses to open the file for reading. A second store's run that finds the name taken reads it just
    then. Before the change the refused read counted as "cannot be read", the file was passed over as "not an
    archive", and the same bytes were written again under the next name: nothing lost, but copies with the same
    text no longer shared one file. Now the read is tried again on Windows for about a second. Here the read is
    refused by hand, with learning_loop.py seeing os.name "nt" or "posix". A stand-in, not Windows."""

    def second_run(self, refusals, name):
        """Two stores with the same text; the first archives ch01, then the second does, with the first
        `refusals` reads of ch01.json refused. -> the folder, both stores, the reads refused, the sleeps"""
        folder, stores = self.folder_with_stores("markdown" if name == "nt" else "json", 2, ("ch01",),
                                                 same_text=True)
        loop.archive_chapters(stores[0], keep_recent=0)
        first = (folder / "learning-history" / "ch01.json").read_bytes()
        real_read, refused, sleeps = Path.read_bytes, [], []

        def read_bytes(path):
            if path.name == "ch01.json" and path.parent.name == "learning-history" and len(refused) < refusals:
                refused.append(path.name)
                raise PermissionError(errno.EACCES, "合成：另一个程序正在删这个文件的一个名字", str(path))
            return real_read(path)

        with mock.patch.object(Path, "read_bytes", read_bytes), \
                mock.patch.object(loop.time, "sleep", sleeps.append), \
                mock.patch.object(loop, "os", OsNamed(name)):
            result = loop.archive_chapters(stores[1], keep_recent=0)
        self.assertEqual((result["status"], result["archived_chapters"]), ("archived", ["ch01"]))
        self.assertEqual((folder / "learning-history" / "ch01.json").read_bytes(), first)
        self.assertEveryStoreReads(stores, ["ch01"])
        return folder, stores, refused, sleeps

    def names(self, folder):
        return sorted(path.name for path in (folder / "learning-history").iterdir())

    def test_the_read_is_tried_again_and_the_file_is_shared(self):
        folder, stores, refused, sleeps = self.second_run(refusals=2, name="nt")
        self.assertEqual((len(refused), sleeps), (2, [0.025, 0.025]))
        self.assertEqual(self.names(folder), ["ch01.json"])
        self.assertEqual([records(store)["ch01"]["history_path"] for store in stores],
                         ["learning-history/ch01.json"] * 2)

    def test_a_file_that_stays_refused_is_passed_over_after_about_a_second_and_not_replaced(self):
        folder, stores, refused, sleeps = self.second_run(refusals=40, name="nt")
        self.assertEqual((len(refused), len(sleeps)), (40, 39))
        self.assertLessEqual(sum(sleeps), 2.0)
        other = "ch01-%s.json" % sha("ch01")[:12]
        self.assertEqual(self.names(folder), [other, "ch01.json"])
        self.assertEqual(records(stores[1])["ch01"]["history_path"], "learning-history/" + other)

    def test_elsewhere_the_read_is_tried_once_and_nothing_waits(self):
        folder, stores, refused, sleeps = self.second_run(refusals=1, name="posix")
        self.assertEqual((len(refused), sleeps), (1, []))
        self.assertEqual(self.names(folder), ["ch01-%s.json" % sha("ch01")[:12], "ch01.json"])


class ARunThatDies(Base):
    def die(self, store, where, expect=137):
        result = subprocess.run([sys.executable, "-I", "-B", "-c", DIE_AT, str(LOOP), str(store), where],
                                capture_output=True, timeout=240)
        self.assertEqual(result.returncode, expect, result.stderr.decode("utf-8", "replace"))

    def test_without_hard_links_a_run_that_dies_while_writing_leaves_the_name_used_and_nothing_is_replaced(self):
        # Not Windows: there the fallback is a rename, the final name appears whole, and this run just ends
        # normally. Elsewhere the final name is created first and written afterwards, so a run that dies between
        # the two leaves an empty file under the final name. Later runs pass over it (it is not an archive), never
        # replace or remove it, and use the chapter's next name. Found in review, round 1; the notes say so.
        for kind in KINDS:
            with self.subTest(store=kind):
                store = self.store(kind, ["ch01"])
                before = store.read_bytes()
                folder = store.parent / "learning-history"
                if os.name == "nt":
                    self.die(store, "while the final name is being written", expect=0)
                    self.assertEqual(sorted(path.name for path in folder.iterdir()), ["ch01.json"])
                    self.assertEveryStoreReads([store], ["ch01"])
                    continue
                self.die(store, "while the final name is being written")
                self.assertEqual(store.read_bytes(), before)
                names = sorted(path.name for path in folder.iterdir())
                self.assertEqual(["a temporary file" if name.startswith(".ch01.json.") and name.endswith(".tmp")
                                  else name for name in names], ["a temporary file", "ch01.json"])
                self.assertEqual((folder / "ch01.json").read_bytes(), b"")
                self.assertEqual(gate_reads(store, "ch01"), "final_confirmation_recorded")
                kept = tree(folder)
                code, answer = support.cli("learning_loop.py", "archive-chapters", store, "--keep-recent", "0")
                self.assertEqual((code, answer.get("status")), (0, "archived"), answer)
                after = tree(folder)
                for name, raw in kept.items():
                    self.assertEqual(after[name], raw, name)
                other = "ch01-%s.json" % sha("ch01")[:12]
                self.assertEqual(sorted(after), sorted(set(kept) | {other}))
                self.assertEqual(records(store)["ch01"]["history_path"], "learning-history/" + other)
                self.assertEveryStoreReads([store], ["ch01"])

    def test_the_next_run_ends_normally_wherever_the_last_one_died(self):
        for kind in KINDS:
            for where, left in (("before the name is taken", ["a temporary file"]),
                                ("after the name is taken", ["a temporary file", "ch01.json"]),
                                ("before the store is saved", ["ch01.json"])):
                with self.subTest(store=kind, died=where):
                    store = self.store(kind, ["ch01"])
                    before = store.read_bytes()
                    self.die(store, where)
                    self.assertEqual(store.read_bytes(), before)  # the store was not written
                    folder = store.parent / "learning-history"
                    names = sorted(path.name for path in folder.iterdir())
                    self.assertEqual(["a temporary file" if name.startswith(".ch01.json.") and name.endswith(".tmp")
                                      else name for name in names], left)
                    self.assertEqual(gate_reads(store, "ch01"), "final_confirmation_recorded")
                    kept = tree(folder)
                    code, answer = support.cli("learning_loop.py", "archive-chapters", store, "--keep-recent", "0")
                    self.assertEqual((code, answer.get("status"), answer.get("archived_chapters")),
                                     (0, "archived", ["ch01"]), answer)
                    after = tree(folder)
                    for name, raw in kept.items():  # what the dead run left is not touched, not even its temporary
                        self.assertEqual(after[name], raw, name)
                    self.assertEqual(sorted(after), sorted(set(kept) | {"ch01.json"}))
                    self.assertEqual(records(store)["ch01"]["history_path"], "learning-history/ch01.json")
                    self.assertEveryStoreReads([store], ["ch01"])
                    self.assertReads(store, "ch01")


if __name__ == "__main__":
    unittest.main()
