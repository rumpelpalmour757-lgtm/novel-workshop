"""What tests/run_tests.py itself promises about a run: which tests it runs, and what it says at the end.

A failed run used to end with totals only, so finding the failed test meant reading the whole log; a mistyped option
was dropped and the full run that followed looked like the run that was asked for. Checked here on a copy of
run_tests.py in a folder of its own, next to a few small test modules written for the purpose (one of them fails on
purpose), in both ways of running: one process per module (--jobs 2) and everything in one process (--jobs 1).
"""
from pathlib import Path
import re
import shutil
import subprocess
import sys
import tempfile
import unittest

sys.dont_write_bytecode = True  # never leave __pycache__ inside the package under test
HERE = Path(__file__).resolve().parent

PROBE_ONE = '''import unittest


class Probe(unittest.TestCase):
    def test_passes(self):
        self.assertTrue(True)

    def test_fails(self):
        self.assertEqual(1, 2, "probe-marker-of-the-failure")

    def test_errors(self):
        raise RuntimeError("probe-marker-of-the-error")

    @unittest.skip("probe-reason-for-skipping")
    def test_skipped(self):
        pass
'''

PROBE_TWO = '''import time
import unittest


class Probe(unittest.TestCase):
    def test_slow(self):
        time.sleep(0.3)

    def test_quick(self):
        pass
'''

BOTH_WAYS = (("--jobs", "2"), ("--jobs", "1"))


class RunnerCase(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.tmp = Path(tempfile.mkdtemp(prefix="nw-runner-"))
        cls.tests = cls.tmp / "pkg" / "tests"
        cls.tests.mkdir(parents=True)
        shutil.copyfile(HERE / "run_tests.py", cls.tests / "run_tests.py")
        (cls.tests / "test_probe_one.py").write_bytes(PROBE_ONE.encode("utf-8"))
        (cls.tests / "test_probe_two.py").write_bytes(PROBE_TWO.encode("utf-8"))

    @classmethod
    def tearDownClass(cls):
        shutil.rmtree(cls.tmp, ignore_errors=True)

    def runner(self, *args):
        """(exit code, everything printed) of the copied run_tests.py; -X utf8 so the text reads the same on any
        system code page."""
        proc = subprocess.run([sys.executable, "-I", "-B", "-X", "utf8", str(self.tests / "run_tests.py"), *args],
                              capture_output=True, text=True, encoding="utf-8", errors="replace", cwd=str(self.tmp))
        return proc.returncode, proc.stdout + proc.stderr

    def ran(self, text):
        """The number of tests in the closing total (run one process per module, each module prints its own
        total first; the last one counts the whole run)."""
        found = re.findall(r"^Ran (\d+) tests? in", text, flags=re.M)
        self.assertTrue(found, text)
        return int(found[-1])


class UnknownArguments(RunnerCase):
    def test_an_unknown_option_is_refused_and_nothing_runs(self):
        for way in BOTH_WAYS:
            with self.subTest(way=way):
                code, text = self.runner("-k", "test_probe_two", "--bogus", *way)
                self.assertEqual(code, 2, text)
                self.assertIn("--bogus", text)
                self.assertIn("usage", text)
                self.assertNotIn("Ran ", text)

    def test_a_stray_word_is_refused(self):
        code, text = self.runner("test_probe_two")
        self.assertEqual(code, 2, text)
        self.assertNotIn("Ran ", text)

    def test_the_options_in_use_still_work(self):
        code, text = self.runner("--package-root", str(self.tmp / "pkg"), "-v", "-j", "2", "-k", "test_probe_two")
        self.assertEqual(code, 0, text)
        self.assertEqual(self.ran(text), 2)
        self.assertIn("test_slow", text)  # -v names each test as it runs


class FailedTestsAreNamed(RunnerCase):
    def test_the_list_at_the_end_names_each_failed_test_and_what_it_said(self):
        for way in BOTH_WAYS:
            with self.subTest(way=way):
                code, text = self.runner("-k", "test_probe_", *way)
                self.assertEqual(code, 1, text)
                self.assertEqual(self.ran(text), 6)
                self.assertIn("失败清单", text)
                listed = text.split("失败清单", 1)[1]
                self.assertIn("test_probe_one.Probe.test_fails", listed)
                self.assertIn("probe-marker-of-the-failure", listed)
                self.assertIn("test_probe_one.Probe.test_errors", listed)
                self.assertIn("probe-marker-of-the-error", listed)
                for passed in ("test_passes", "test_slow", "test_quick", "test_skipped"):
                    self.assertNotIn(passed, listed)
                # The totals still close the run, after the list.
                self.assertRegex(listed.strip().splitlines()[-1], r"^FAILED \(.*failures=1.*errors=1.*skipped=1")

    def test_the_reason_for_a_skip_is_given(self):
        for way in BOTH_WAYS:
            with self.subTest(way=way):
                code, text = self.runner("-k", "test_probe_one", *way)
                self.assertEqual(code, 1, text)
                self.assertIn("probe-reason-for-skipping", text)

    def test_a_run_that_passes_has_no_such_list_and_ends_with_ok(self):
        for way in BOTH_WAYS:
            with self.subTest(way=way):
                code, text = self.runner("-k", "test_probe_two", *way)
                self.assertEqual(code, 0, text)
                self.assertNotIn("失败清单", text)
                self.assertEqual(text.strip().splitlines()[-1], "OK")


class RunByName(RunnerCase):
    def test_only_the_matching_tests_run(self):
        for way in BOTH_WAYS:
            with self.subTest(way=way):
                code, text = self.runner("-k", "test_probe_two", *way)
                self.assertEqual((code, self.ran(text)), (0, 2), text)
                code, text = self.runner("-k", "Probe.test_slow", "-v", *way)
                self.assertEqual((code, self.ran(text)), (0, 1), text)
                self.assertIn("test_slow", text)
                self.assertNotIn("test_quick", text)

    def test_a_test_runs_when_it_matches_any_of_the_patterns(self):
        for way in BOTH_WAYS:
            with self.subTest(way=way):
                code, text = self.runner("-k", "test_quick", "-k", "one.Probe.test_passes", *way)
                self.assertEqual((code, self.ran(text)), (0, 2), text)

    def test_a_pattern_that_matches_nothing_is_not_a_pass(self):
        for way in BOTH_WAYS:
            with self.subTest(way=way):
                code, text = self.runner("-k", "no_such_test_anywhere_zzz", *way)
                self.assertNotEqual(code, 0, text)
                self.assertIn("no_such_test_anywhere_zzz", text)
                self.assertNotIn("Ran ", text)
                self.assertNotRegex(text, r"(?m)^OK")

    def test_a_module_that_cannot_be_imported_is_not_hidden_by_a_pattern(self):
        broken = self.tests / "test_probe_broken.py"
        broken.write_bytes(b"import no_such_module_for_the_probe\n")
        try:
            for way in BOTH_WAYS:
                with self.subTest(way=way):
                    code, text = self.runner("-k", "test_probe_two", *way)
                    self.assertEqual(code, 1, text)
                    self.assertIn("test_probe_broken", text.split("失败清单", 1)[1])
        finally:
            broken.unlink()


class SlowestTests(RunnerCase):
    def test_the_slowest_test_is_listed_when_asked(self):
        for way in BOTH_WAYS:
            with self.subTest(way=way):
                code, text = self.runner("-k", "test_probe_two", "--durations", "1", *way)
                self.assertEqual(code, 0, text)
                lines = [line for line in text.splitlines() if re.match(r"^\s+\d+\.\d+s\s+\S", line)]
                self.assertEqual(len(lines), 1, text)
                self.assertIn("test_probe_two.Probe.test_slow", lines[0])
                self.assertGreaterEqual(float(lines[0].split("s", 1)[0]), 0.25)

    def test_nothing_is_listed_unless_asked(self):
        code, text = self.runner("-k", "test_probe_two", "-j", "2")
        self.assertEqual(code, 0, text)
        self.assertEqual([line for line in text.splitlines() if re.match(r"^\s+\d+\.\d+s\s+\S", line)], [])


if __name__ == "__main__":
    unittest.main()
