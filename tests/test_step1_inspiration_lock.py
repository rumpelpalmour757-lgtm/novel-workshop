#!/usr/bin/env python3
"""A write to the inspiration library that was killed must not block the next one.

inspiration_write.py used to make LIBRARY.lock with O_EXCL and remove it when the write ended. A write that was
killed left the file, and every later write stopped with "another write holds the lock" until someone deleted it by
hand. The lock is now an operating-system lock on that file, which the system releases when the writer ends. These
tests pin, with made-up entries and real processes:

- a lock file left by a process that is gone (the earlier kind, and the kind a killed writer leaves now) is taken
  over, with a note on stderr, and the write goes through;
- a lock a running process holds still stops the write and leaves the library as it was; once that process lets go
  the write goes through;
- a lock file of the earlier kind is honoured while the process it names runs, and one that does not say who wrote
  it is taken over only when it is old;
- many writers at once are never inside the lock together;
- an empty lock file made a moment ago is not read as nobody's: a writer of the earlier kind makes the file first and
  writes who it is right after;
- where the folder's file system has no system locks the lock file alone is the lock, as before, and a lock file this
  write made but could not fill is not left behind;
- an ordinary adopt and restore work, print no note and leave no lock file.
"""
import datetime
import json
import os
from pathlib import Path
import subprocess
import sys
import tempfile
import time
import unittest

ROOT = Path(os.environ.get("NW_PACKAGE_ROOT", Path(__file__).resolve().parents[1]))
WRITE = ROOT / "skills" / "novel-workshop" / "scripts" / "inspiration_write.py"
LOAD = ("import importlib.util, os, sys, time\n"
        "sys.dont_write_bytecode = True\n"
        "spec = importlib.util.spec_from_file_location('step1_inspiration_write', sys.argv[1])\n"
        "w = importlib.util.module_from_spec(spec)\n"
        "spec.loader.exec_module(w)\n")
# Takes the library's lock, says so, and keeps it until its stdin is closed (or it is killed).
HOLDER = LOAD + ("with w.Lock(sys.argv[2]):\n"
                 "    print('held', flush=True)\n"
                 "    sys.stdin.read()\n")
# A writer of the earlier kind, slowed down between its two steps: makes the lock file with O_EXCL, says so, writes who
# it is a little later, and keeps the file until its stdin is closed. It never asks for a system lock.
EARLIER_WRITER = ("import datetime, os, sys, time\n"
                  "fd = os.open(sys.argv[1], os.O_CREAT | os.O_EXCL | os.O_WRONLY)\n"
                  "print('made', flush=True)\n"
                  "time.sleep(0.4)\n"
                  "os.write(fd, ('%d %s\\n' % (os.getpid(), datetime.datetime.now().isoformat())).encode('ascii'))\n"
                  "sys.stdin.read()\n"
                  "os.close(fd)\n"
                  "os.remove(sys.argv[1])\n")
# As on a file system that has no system locks: asking for one fails with ENOLCK.
NO_OS_LOCKS = ("import errno\n"
               "def refuse(*args, **kwargs):\n"
               "    raise OSError(errno.ENOLCK, 'No locks available')\n"
               "w._plat.lock_fd = refuse\n")
# Takes the lock again and again; inside it, makes a file only one process can make at a time.
RACER = LOAD + ("inside, wins, deadline = sys.argv[2] + '.inside', 0, time.time() + 60\n"
                "while wins < int(sys.argv[3]) and time.time() < deadline:\n"
                "    try:\n"
                "        with w.Lock(sys.argv[2]):\n"
                "            os.close(os.open(inside, os.O_CREAT | os.O_EXCL | os.O_WRONLY))\n"
                "            time.sleep(0.002)\n"
                "            os.remove(inside)\n"
                "            wins += 1\n"
                "    except w.LibraryError:\n"
                "        time.sleep(0.001)\n"
                "    except FileExistsError:\n"
                "        print('two writers inside the lock', flush=True)\n"
                "        sys.exit(9)\n"
                "print(wins, flush=True)\n")


def run(*args):
    proc = subprocess.run([sys.executable, "-I", "-B", str(WRITE), *map(str, args)], capture_output=True, text=True,
                          encoding="utf-8")
    try:
        return proc.returncode, json.loads(proc.stdout), proc.stderr
    except ValueError:
        raise AssertionError(proc.stdout + proc.stderr)


def gone_pid():
    """The id of a process that has ended."""
    proc = subprocess.Popen([sys.executable, "-I", "-B", "-c", "pass"])
    proc.wait()
    return proc.pid


class Case(unittest.TestCase):
    def setUp(self):
        self.tmp = tempfile.TemporaryDirectory()
        self.root = Path(self.tmp.name)
        entry = {"id": "T1", "kind": "place", "title": "候选", "status": "candidate", "subjects": ["铺子"],
                 "source": {"type": "text", "ref": "测试用的文字来源"},
                 "observation": {"scope": "author_text", "seen": "柜台在左，楼梯在后", "by": "作者", "date": "2026-10-23"},
                 "use": [], "conflicts": []}
        self.library = self.save("library.json", {"schema": "inspiration-library/2", "book": "测试", "revision": 0,
                                                  "entries": [entry]})
        self.lock = Path(str(self.library) + ".lock")
        self.selection = self.save("sel.json", {
            "schema": "inspiration-selection/1", "decision": {"by": "作者", "date": "2026-10-23", "words": "要布局"},
            "adopt": [{"id": "T1", "take": [{"part": "布局", "scope": "stable"}]}]})

    def tearDown(self):
        self.tmp.cleanup()

    def save(self, name, data):
        path = self.root / name
        path.write_bytes(json.dumps(data, ensure_ascii=False).encode("utf-8"))
        return path

    def adopt(self, revision=0):
        return run("adopt", self.library, "--selection", self.selection, "--if-revision", revision)

    def revision(self):
        return json.loads(self.library.read_text(encoding="utf-8"))["revision"]

    def holder(self):
        proc = subprocess.Popen([sys.executable, "-I", "-B", "-c", HOLDER, str(WRITE), str(self.library)],
                                stdin=subprocess.PIPE, stdout=subprocess.PIPE, stderr=subprocess.PIPE)
        self.addCleanup(self.stop, proc)
        self.assertEqual(proc.stdout.readline().strip(), b"held", "the holder did not take the lock")
        return proc

    @staticmethod
    def stop(proc):
        if proc.poll() is None:
            proc.kill()
        proc.wait()
        for stream in (proc.stdin, proc.stdout, proc.stderr):
            if stream and not stream.closed:
                stream.close()


class OrdinaryWrites(Case):
    def test_adopt_and_restore_leave_no_lock_and_no_note(self):
        code, report, err = self.adopt()
        self.assertEqual((code, report["status"], report["revision"], err), (0, "OK", 1, ""), report)
        self.assertFalse(self.lock.exists())
        code, report, err = run("restore", self.library, "--if-revision", 1, "--revision", 0)
        self.assertEqual((code, report["status"], report["revision"], err), (0, "OK", 2, ""), report)
        self.assertFalse(self.lock.exists())
        code, report, err = run("history", self.library)
        self.assertEqual([r["action"] for r in report["log"]], ["adopt", "restore"])

    def test_a_refused_write_leaves_no_lock(self):
        code, report, err = self.adopt(revision=5)
        self.assertEqual((code, report["status"]), (3, "CONFLICT"))
        self.assertFalse(self.lock.exists())
        self.assertEqual(self.adopt()[0], 0)


class AWriterThatIsGone(Case):
    def test_a_lock_file_of_the_earlier_kind_from_a_dead_process_is_taken_over(self):
        self.lock.write_bytes(("%d %s\n" % (gone_pid(), datetime.datetime.now().isoformat())).encode("ascii"))
        code, report, err = self.adopt()
        self.assertEqual((code, report["status"], self.revision()), (0, "OK", 1), report)
        self.assertIn(self.lock.name, err)
        self.assertFalse(self.lock.exists())

    def test_restore_goes_through_after_a_dead_process_left_its_lock(self):
        self.assertEqual(self.adopt()[0], 0)
        self.lock.write_bytes(("%d %s\n" % (gone_pid(), datetime.datetime.now().isoformat())).encode("ascii"))
        code, report, err = run("restore", self.library, "--if-revision", 1, "--revision", 0)
        self.assertEqual((code, report["status"], self.revision()), (0, "OK", 2), report)
        self.assertIn(self.lock.name, err)
        self.assertFalse(self.lock.exists())

    def test_a_killed_writer_does_not_block_the_next_write(self):
        holder = self.holder()
        self.assertEqual(self.adopt()[0], 2)
        holder.kill()
        holder.wait()
        self.assertTrue(self.lock.exists(), "a killed writer cannot remove its lock file")
        code, report, err = self.adopt()
        self.assertEqual((code, report["status"], self.revision()), (0, "OK", 1), report)
        self.assertIn(self.lock.name, err)
        self.assertFalse(self.lock.exists())
        # and the write after that is an ordinary one
        code, report, err = run("restore", self.library, "--if-revision", 1, "--revision", 0)
        self.assertEqual((code, err), (0, ""), report)

    def test_a_lock_file_that_names_nobody_is_taken_over_only_when_old(self):
        self.lock.write_bytes(b"not written by this script")
        code, report, err = self.adopt()
        self.assertEqual((code, report["status"], self.revision()), (2, "ERROR", 0), report)
        self.assertIn("holds the lock", report["error"])
        self.assertEqual(self.lock.read_bytes(), b"not written by this script")
        long_ago = time.time() - 2 * 60 * 60
        os.utime(str(self.lock), (long_ago, long_ago))
        code, report, err = self.adopt()
        self.assertEqual((code, report["status"], self.revision()), (0, "OK", 1), report)
        self.assertIn(self.lock.name, err)
        self.assertFalse(self.lock.exists())


class AWriterAtWork(Case):
    def test_a_lock_held_by_a_running_process_stops_the_write(self):
        holder = self.holder()
        before = self.library.read_bytes()
        for _ in range(2):  # refused every time, not only the first
            code, report, err = self.adopt()
            self.assertEqual((code, report["status"]), (2, "ERROR"), report)
            self.assertIn("holds the lock", report["error"])
            self.assertEqual(self.library.read_bytes(), before)
            self.assertTrue(self.lock.exists())
        code, report, err = run("restore", self.library, "--if-revision", 0, "--revision", 0)
        self.assertEqual(code, 2, report)
        holder.stdin.close()
        self.assertEqual(holder.wait(), 0, holder.stderr.read())
        self.assertFalse(self.lock.exists())
        code, report, err = self.adopt()
        self.assertEqual((code, report["status"], self.revision(), err), (0, "OK", 1, ""), report)

    def test_a_lock_file_of_the_earlier_kind_from_a_running_process_stops_the_write(self):
        # Made the way the script made it before: the file alone, naming its process; this test process is running.
        line = ("%d %s\n" % (os.getpid(), datetime.datetime.now().isoformat())).encode("ascii")
        self.lock.write_bytes(line)
        long_ago = time.time() - 2 * 60 * 60
        for _ in range(2):  # fresh, then old: its process runs, so it is never taken over
            code, report, err = self.adopt()
            self.assertEqual((code, report["status"], self.revision()), (2, "ERROR", 0), report)
            self.assertIn("holds the lock", report["error"])
            self.assertEqual(self.lock.read_bytes(), line)
            os.utime(str(self.lock), (long_ago, long_ago))

    def test_writers_at_once_are_never_inside_the_lock_together(self):
        rounds = 25
        procs = [subprocess.Popen([sys.executable, "-I", "-B", "-c", RACER, str(WRITE), str(self.library), str(rounds)],
                                  stdout=subprocess.PIPE, stderr=subprocess.PIPE) for _ in range(6)]
        results = [(p.communicate(), p.returncode) for p in procs]
        for (stdout, stderr), code in results:
            self.assertEqual((code, stdout.decode().strip()), (0, str(rounds)), stderr.decode())
        self.assertFalse(self.lock.exists())
        self.assertFalse(Path(str(self.library) + ".inside").exists())


class AnEmptyLockFile(Case):
    def test_one_made_a_moment_ago_by_a_writer_of_the_earlier_kind_is_not_taken(self):
        proc = subprocess.Popen([sys.executable, "-I", "-B", "-c", EARLIER_WRITER, str(self.lock)],
                                stdin=subprocess.PIPE, stdout=subprocess.PIPE, stderr=subprocess.PIPE)
        self.addCleanup(self.stop, proc)
        self.assertEqual(proc.stdout.readline().strip(), b"made")
        code, report, err = self.adopt()  # starts while the file is still empty
        self.assertEqual((code, report["status"], self.revision()), (2, "ERROR", 0), report)
        self.assertIn("holds the lock", report["error"])
        self.assertIn("is running", report["error"])
        self.assertTrue(self.lock.exists())
        proc.stdin.close()
        self.assertEqual(proc.wait(), 0, proc.stderr.read())
        code, report, err = self.adopt()
        self.assertEqual((code, report["status"], self.revision(), err), (0, "OK", 1, ""), report)

    def test_one_nobody_filled_is_taken_without_a_note(self):
        self.lock.write_bytes(b"")
        a_minute_ago = time.time() - 60
        os.utime(str(self.lock), (a_minute_ago, a_minute_ago))
        started = time.time()
        code, report, err = self.adopt()
        self.assertEqual((code, report["status"], self.revision(), err), (0, "OK", 1, ""), report)
        self.assertFalse(self.lock.exists())
        self.lock.write_bytes(b"")  # made just now and never filled: taken too, after the moment it is given
        code, report, err = run("restore", self.library, "--if-revision", 1, "--revision", 0)
        self.assertEqual((code, report["status"], self.revision(), err), (0, "OK", 2, ""), report)
        self.assertFalse(self.lock.exists())
        self.assertLess(time.time() - started, 30)


class NoSystemLocks(Case):
    def script(self, body):
        proc = subprocess.run([sys.executable, "-I", "-B", "-c", LOAD + body, str(WRITE), str(self.library)],
                              capture_output=True, text=True, encoding="utf-8")
        self.assertEqual(proc.returncode, 0, proc.stdout + proc.stderr)
        return proc.stdout.split()

    def test_the_lock_file_alone_is_the_lock(self):
        out = self.script(NO_OS_LOCKS + (
            "for _ in range(2):\n"
            "    with w.Lock(sys.argv[2]) as lock:\n"
            "        print(lock.os_locked, os.path.exists(sys.argv[2] + '.lock'), "
            "open(sys.argv[2] + '.lock').read().split()[0] == str(os.getpid()))\n"
            "    print(os.path.exists(sys.argv[2] + '.lock'))\n"))
        self.assertEqual(out, ["False", "True", "True", "False"] * 2)

    def test_a_writer_without_a_system_lock_still_keeps_others_out(self):
        proc = subprocess.Popen([sys.executable, "-I", "-B", "-c", LOAD + NO_OS_LOCKS + HOLDER[len(LOAD):], str(WRITE),
                                 str(self.library)], stdin=subprocess.PIPE, stdout=subprocess.PIPE, stderr=subprocess.PIPE)
        self.addCleanup(self.stop, proc)
        self.assertEqual(proc.stdout.readline().strip(), b"held", "the holder did not take the lock")
        code, report, err = self.adopt()
        self.assertEqual((code, report["status"], self.revision()), (2, "ERROR", 0), report)
        self.assertIn("holds the lock", report["error"])
        proc.stdin.close()
        self.assertEqual(proc.wait(), 0, proc.stderr.read())
        self.assertFalse(self.lock.exists())
        code, report, err = self.adopt()
        self.assertEqual((code, report["status"], self.revision(), err), (0, "OK", 1, ""), report)

    def test_a_lock_file_that_could_not_be_filled_is_not_left_behind(self):
        out = self.script(
            "import errno\n"
            "real = os.write\n"
            "def full(fd, data):\n"
            "    raise OSError(errno.ENOSPC, 'No space left on device')\n"
            "for _ in range(2):\n"
            "    os.write = full\n"
            "    try:\n"
            "        with w.Lock(sys.argv[2]):\n"
            "            print('inside')\n"
            "    except w.LibraryError:\n"
            "        print('busy')\n"
            "    except OSError as error:\n"
            "        print('failed' if error.errno == errno.ENOSPC else 'other')\n"
            "    os.write = real\n"
            "    print(os.path.exists(sys.argv[2] + '.lock'))\n"
            "with w.Lock(sys.argv[2]):\n"
            "    print('inside')\n")
        self.assertEqual(out, ["failed", "False"] * 2 + ["inside"])


if __name__ == "__main__":
    unittest.main()
