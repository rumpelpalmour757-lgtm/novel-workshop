"""r5.65: an archive file name or path the system refuses for its length ends in the same plain sentence everywhere.

r5.64 turned Linux's "[Errno 36] File name too long" into a plain sentence (code invalid_event, the store not
written). It knew the refusal by one error code, ENAMETOOLONG. Windows does not use that code. The CI's Windows
runner (Python 3.12) gave "[Errno 22] Invalid argument: 'C:\\...'" for a chapter id of 245 characters, the script
passed the system's words on, and r5.64's test took its skip, so nothing was checked there: not the sentence, and not
that the store and the archive folder were left alone.

From r5.65 (learning_loop.py, not a locked file):

- ENAMETOOLONG is read as before (Linux, macOS);
- "Invalid argument" (EINVAL), "No such file or directory" (ENOENT) and the Windows error numbers 3, 123 and 206
  count as "too long" only when the length explains them: the temporary name the file is first written under (the
  final name and 14 more characters) is over 255 characters, or, on Windows, the temporary file's whole path (the
  final path and 14 more characters) is at or over 260, which is a final path of 246 characters or more; and
  the folder itself is there. The same codes on a short name, or any other code on a long one, stay the system's
  own words, as before. Only an error from creating the temporary file is read this way: once that file exists
  the length has fitted, and an error from a later step stays the system's own words;
- the code is still invalid_event, the store is not written and no file is replaced.

What is here:

- the real file system, on whatever system runs the tests: ids of 245 and 252 characters. Refused: the sentence, and
  the store folder with everything below it byte for byte as before. Accepted (a file system that takes such
  names): the chapter is archived and reads. No skip either way;
- the Windows errors, made up: the call that creates the temporary file is made to raise them, so the reading of
  the error is checked on every system. This is a stand-in, not Windows;
- one test only for Windows: a short id in a folder so deep that the temporary file's whole path passes 260
  characters (the archive file's own path is 249).

When this was written (2026-12-06) the tests were run on Linux only (Python 3.13). On Windows and macOS they were
not run; the CI runs them there. Synthetic text; the scripts follow --package-root (NW_PACKAGE_ROOT).
"""
import errno
import importlib.util
import os
from pathlib import Path
import sys
import tempfile
import unittest
from unittest import mock

sys.dont_write_bytecode = True

ROOT = Path(__file__).resolve().parents[1]
spec = importlib.util.spec_from_file_location("r565_support_for_long_names",
                                              ROOT / "tests" / "test_r564_archive_generations.py")
support = importlib.util.module_from_spec(spec)
spec.loader.exec_module(support)
loop = support.loop
KINDS, tree = support.KINDS, support.tree

PLAIN = "longer than this file system takes"
NOT_WRITTEN = "The store was not written and no file was replaced"


def refusing(make_error, when=lambda final_name: True, before=None):
    """tempfile.mkstemp, made to raise make_error(path) where an archive file's temporary file would be created.
    Every other temporary file (the store's own) is created as usual."""
    real = tempfile.mkstemp

    def mkstemp(*args, **options):
        folder, prefix = options.get("dir"), options.get("prefix") or ""
        if folder is not None and Path(folder).name == "learning-history" and when(prefix[1:-1]):
            if before:
                before(Path(folder))
            raise make_error(str(Path(folder) / (prefix + "abcd1234.tmp")))
        return real(*args, **options)

    return mock.patch.object(tempfile, "mkstemp", mkstemp)


def invalid_argument(path):  # the words of the CI's Windows runner
    return OSError(errno.EINVAL, "Invalid argument", path)


def not_found(path):  # a path over the limit on a Windows without long paths
    return FileNotFoundError(errno.ENOENT, "No such file or directory", path)


def windows_number(number, code=errno.ENOENT):
    def make(path):
        error = OSError(code, "合成：系统的原话", path)
        error.winerror = number
        return error
    return make


class OsNamedNt:
    """The os module as learning_loop.py sees it, with os.name "nt". Only learning_loop's own name for the module
    is replaced; the locking code keeps the real one."""
    name = "nt"

    def __getattr__(self, item):
        return getattr(os, item)


class Base(support.Base):
    def assertPlainRefusal(self, error, chapter):
        self.assertEqual(error.code, "invalid_event")
        words = str(error)
        self.assertIn("The archive file for chapter " + chapter + " could not be written", words)
        self.assertIn(PLAIN, words)
        self.assertIn(NOT_WRITTEN, words)
        for system_words in ("Errno", "Invalid argument", "No such file", "合成：系统的原话"):
            self.assertNotIn(system_words, words)

    def deep_store(self, kind, chapter):
        """A store whose folder path is 222 characters: every path really written stays under the limits of a
        Windows without long paths, and the archive file's temporary path (41 more) passes 260."""
        pad = 222 - len(str(self.dir)) - 1
        if pad < 8:
            self.skipTest("the temporary folder's own path is too long to lay this out: %d characters"
                          % len(str(self.dir)))
        store = support.new_store(self.dir / ("d" * pad), kind)
        self.assertEqual(len(str(store.parent)), 222)
        support.finish(store, chapter, "deep")
        return store


class TheRealFileSystem(Base):
    def run_it(self, store, chapter):
        """archive-chapters through the command line. None when the name was taken; else the refusal."""
        code, answer = support.cli("learning_loop.py", "archive-chapters", store, "--keep-recent", "0")
        if code == 0:  # a file system that takes this name: then the chapter is archived, and reads
            self.assertIn(chapter, answer["archived_chapters"], answer)
            self.assertReads(store, chapter)
            return None
        self.assertEqual((code, answer.get("code")), (2, "invalid_event"), answer)
        self.assertIn("The archive file for chapter " + chapter + " could not be written", answer["message"])
        self.assertIn(PLAIN, answer["message"])
        self.assertIn(NOT_WRITTEN, answer["message"])
        self.assertNotIn("Errno", answer["message"])
        return answer

    def test_after_a_refusal_the_store_and_the_archive_folder_are_byte_for_byte_as_before(self):
        # 245: the final name (250) would fit and the temporary name does not. 252: the final name does not fit.
        for kind in KINDS:
            for length in (245, 252):
                with self.subTest(store=kind, length=length):
                    chapter = "x" * length
                    store = self.store(kind, ["ch00"])
                    loop.archive_chapters(store, keep_recent=0)  # learning-history/ is there, with one file in it
                    support.finish(store, chapter, "long")
                    before = tree(store.parent)
                    self.assertIn("learning-history/ch00.json", before)
                    if self.run_it(store, chapter) is None:
                        continue
                    self.assertEqual(tree(store.parent), before)  # the store, its lock file, every archive file
                    self.assertReads(store, "ch00")
                    code, status = support.gate_status(store, chapter)  # and the chapter is still whole in the store
                    self.assertEqual((code, status.get("status")), (0, "final_confirmation_recorded"), status)

    def test_a_first_archive_that_is_refused_leaves_at_most_an_empty_folder(self):
        for kind in KINDS:
            with self.subTest(store=kind):
                chapter = "x" * 245
                store = self.store(kind, [chapter])
                before = tree(store.parent)
                if self.run_it(store, chapter) is None:
                    continue
                after = tree(store.parent)
                # learning-history/ is made before the first file is written; nothing is in it
                self.assertEqual({key: value for key, value in after.items() if key != "learning-history"}, before)
                self.assertIsNone(after.get("learning-history"))

    def test_files_written_for_other_chapters_before_the_refusal_stay_and_are_used_again(self):
        chapter = "x" * 245
        store = self.store("markdown", ["ch00", chapter])
        before = store.read_bytes()
        answer = self.run_it(store, chapter)
        if answer is None:
            return
        self.assertIn("archive files this run wrote for other chapters stay", answer["message"])
        self.assertEqual(store.read_bytes(), before)
        files = tree(store.parent / "learning-history")
        self.assertEqual(sorted(files), ["ch00.json"])
        self.assertIsNotNone(self.run_it(store, chapter))  # the same answer again
        self.assertEqual((tree(store.parent / "learning-history"), store.read_bytes()), (files, before))


class WindowsWordsMadeUp(Base):
    """The errors are raised by a stand-in for the call that creates the temporary file. Not Windows itself."""

    def test_the_errors_windows_gives_for_a_long_name_end_in_the_plain_sentence(self):
        errors = (("Errno 22, as on the CI's Windows runner", invalid_argument),
                  ("no such file", not_found),
                  ("Windows error 206", windows_number(206)),
                  ("Windows error 123", windows_number(123, errno.EINVAL)),
                  ("Windows error 3", windows_number(3)),
                  ("a Windows error number under another code", windows_number(206, errno.EIO)))
        for kind in KINDS:
            for label, make in errors:
                with self.subTest(store=kind, error=label):
                    chapter = "x" * 245
                    store = self.store(kind, ["ch00"])
                    loop.archive_chapters(store, keep_recent=0)
                    support.finish(store, chapter, "long")
                    before = tree(store.parent)
                    with refusing(make), self.assertRaises(loop.LoopError) as caught:
                        loop.archive_chapters(store, keep_recent=0)
                    self.assertPlainRefusal(caught.exception, chapter)
                    self.assertIn("its name (250 characters", str(caught.exception))
                    self.assertEqual(tree(store.parent), before)

    def test_the_same_errors_on_a_short_name_stay_the_systems_own_words(self):
        # EINVAL and ENOENT mean many things. With a name that is not long they are not "too long".
        for label, make in (("Errno 22", invalid_argument), ("no such file", not_found),
                            ("Windows error 123", windows_number(123, errno.EINVAL)),
                            ("Windows error 206", windows_number(206))):
            with self.subTest(error=label):
                store = self.store("markdown", ["ch01"])
                before = store.read_bytes()
                with refusing(make), self.assertRaises(loop.LoopError) as caught:
                    loop.archive_chapters(store, keep_recent=0)
                self.assertEqual(caught.exception.code, "invalid_event")
                self.assertNotIn(PLAIN, str(caught.exception))
                self.assertIn(str(make("x")).split(":")[0], str(caught.exception))  # the system's words, passed on
                self.assertEqual(store.read_bytes(), before)
                self.assertEqual(list((store.parent / "learning-history").iterdir()), [])

    def test_other_errors_on_a_long_name_stay_the_systems_own_words(self):
        for label, make in (("no permission", lambda path: PermissionError(errno.EACCES, "Permission denied", path)),
                            ("disk full", lambda path: OSError(errno.ENOSPC, "No space left on device", path))):
            with self.subTest(error=label):
                store = self.store("json", ["x" * 245])
                before = store.read_bytes()
                with refusing(make), self.assertRaises(loop.LoopError) as caught:
                    loop.archive_chapters(store, keep_recent=0)
                self.assertEqual(caught.exception.code, "invalid_event")
                self.assertNotIn(PLAIN, str(caught.exception))
                self.assertEqual(store.read_bytes(), before)

    def test_no_such_file_because_the_folder_went_away_is_not_a_long_name(self):
        store = self.store("markdown", ["x" * 245])
        before = store.read_bytes()
        with refusing(not_found, before=lambda folder: folder.rmdir()), self.assertRaises(loop.LoopError) as caught:
            loop.archive_chapters(store, keep_recent=0)
        self.assertNotIn(PLAIN, str(caught.exception))
        self.assertIn("No such file", str(caught.exception))
        self.assertEqual(store.read_bytes(), before)

    def test_a_path_over_260_counts_on_windows_and_only_there(self):
        # "over 260" is the temporary file's path: the archive file's own path is 14 shorter (249 here)
        for kind in KINDS:
            with self.subTest(store=kind):
                store = self.deep_store(kind, "ch01")
                before = store.read_bytes()
                target = store.parent / "learning-history" / "ch01.json"
                self.assertGreaterEqual(len(str(target)) + 14, 260)
                with refusing(not_found), mock.patch.object(loop, "os", OsNamedNt()), \
                        self.assertRaises(loop.LoopError) as caught:
                    loop.archive_chapters(store, keep_recent=0)
                self.assertPlainRefusal(caught.exception, "ch01")
                self.assertIn("at the end of a path this long (%d characters in all)" % len(str(target)),
                              str(caught.exception))
                self.assertEqual(store.read_bytes(), before)
                if os.name != "nt":  # elsewhere a path of this length is nothing special: the system's words
                    with refusing(not_found), self.assertRaises(loop.LoopError) as caught:
                        loop.archive_chapters(store, keep_recent=0)
                    self.assertNotIn(PLAIN, str(caught.exception))
                    self.assertEqual(store.read_bytes(), before)

    def test_an_error_after_the_temporary_file_exists_is_not_read_as_a_long_path(self):
        # The temporary file is 14 characters longer than the archive file and lies in the same folder. Once it
        # has been created the length fits, so "Invalid argument" or "No such file" from a later step (the hard
        # link, the rename) is something else, however long the path is. Found in review, round 1.
        store = self.deep_store("markdown", "ch01")
        before = store.read_bytes()
        real_rename = os.rename

        def rename(old, new, *args, **options):
            if str(old).endswith(".tmp") and Path(str(old)).parent.name == "learning-history":
                raise not_found(str(old))
            return real_rename(old, new, *args, **options)

        with mock.patch.object(os, "link", mock.Mock(side_effect=invalid_argument("x"))), \
                mock.patch.object(os, "rename", rename), mock.patch.object(loop, "os", OsNamedNt()), \
                self.assertRaises(loop.LoopError) as caught:
            loop.archive_chapters(store, keep_recent=0)
        self.assertEqual(caught.exception.code, "invalid_event")
        self.assertNotIn(PLAIN, str(caught.exception))
        self.assertIn("No such file", str(caught.exception))
        self.assertEqual(store.read_bytes(), before)
        self.assertEqual(list((store.parent / "learning-history").iterdir()), [])

    def test_a_short_path_with_no_such_file_is_not_a_long_path_on_windows_either(self):
        store = self.store("markdown", ["ch01"])
        if len(str(store.parent / "learning-history" / "ch01.json")) + 14 >= 260:
            self.skipTest("the temporary folder's own path is too long to lay this out")
        with refusing(not_found), mock.patch.object(loop, "os", OsNamedNt()), \
                self.assertRaises(loop.LoopError) as caught:
            loop.archive_chapters(store, keep_recent=0)
        self.assertNotIn(PLAIN, str(caught.exception))


@unittest.skipUnless(os.name == "nt", "the 260-character path limit is Windows's")
class ADeepFolderOnWindows(Base):
    """Nothing made up: a short id, and a folder deep enough for the temporary file's path to pass 260 characters. A Windows
    with long paths switched on takes it; one without refuses it. Written without a Windows at hand."""

    def test_it_is_archived_or_refused_in_the_plain_sentence(self):
        for kind in KINDS:
            with self.subTest(store=kind):
                store = self.deep_store(kind, "ch01")
                before = tree(store.parent)
                try:
                    result = loop.archive_chapters(store, keep_recent=0)
                except loop.LoopError as error:
                    self.assertPlainRefusal(error, "ch01")
                    after = tree(store.parent)
                    self.assertEqual({key: value for key, value in after.items() if key != "learning-history"},
                                     before)
                    self.assertIsNone(after.get("learning-history"))
                    continue
                self.assertEqual(result["archived_chapters"], ["ch01"])
                with loop.chapter_gate.blob_context(store.parent):
                    status = loop.chapter_gate.status(loop.read_store(store)[0], "ch01", store_dir=store.parent)
                self.assertEqual(status["status"], "final_confirmation_recorded")


if __name__ == "__main__":
    unittest.main()
