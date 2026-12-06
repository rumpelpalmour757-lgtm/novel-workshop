"""r5.65: what the two workflows install, and which runners the CI uses.

Up to r5.64 neither workflow installed anything, and the 69 tests that need Pillow (67) or PyYAML (2) were skipped
on every CI runner and in the release workflow; they had only ever run on one Linux machine. From r5.65 both
workflows run `python -m pip install pillow pyyaml` before the first test command, with no version pinned, and the
CI has a third runner, macos-latest (Python 3.12 like the other two). On that runner one more step names the
temporary folder by its real path: install.py refuses a destination with a link on its path, and the default
temporary folder of macOS is under /var, a link to /private/var.

Only the text of the workflows is checked here. Whether the steps work on GitHub, and what the tests that now run
for the first time on the Windows and macOS runners do there, is seen in the CI log and nowhere else; when this was
written (2026-12-06) neither had run. A hosted runner is not a real Windows or macOS machine. This says nothing
about the writing.
"""
from pathlib import Path
import re
import sys
import unittest

sys.dont_write_bytecode = True

ROOT = Path(__file__).resolve().parents[1]
INSTALL = "python -m pip install pillow pyyaml"


def read(rel):
    return (ROOT / rel).read_bytes().decode("utf-8")


def commands(text):
    """The lines of a workflow that are not comments, stripped."""
    return [line.strip() for line in text.splitlines() if line.strip() and not line.strip().startswith("#")]


class TheWorkflows(unittest.TestCase):
    def test_both_install_the_two_libraries_before_the_first_test_command(self):
        for rel in (".github/workflows/ci.yml", ".github/workflows/release.yml"):
            with self.subTest(workflow=rel):
                lines = commands(read(rel))
                installs = [line for line in lines if "pip" in line and "install" in line]
                self.assertEqual(installs, ["run: " + INSTALL])  # one step, the same in both, nothing pinned
                first_test = min(number for number, line in enumerate(lines) if "tests/run_tests.py" in line)
                self.assertLess(lines.index("run: " + INSTALL), first_test)
                self.assertNotIn("requirements", read(rel))

    def test_the_install_step_runs_under_bash_like_the_other_steps(self):
        for rel in (".github/workflows/ci.yml", ".github/workflows/release.yml"):
            with self.subTest(workflow=rel):
                step = [part for part in read(rel).split("      - name: ") if INSTALL in part]
                self.assertEqual(len(step), 1)
                self.assertIn("shell: bash", step[0])

    def test_the_ci_has_three_runners_on_one_python(self):
        text = read(".github/workflows/ci.yml")
        self.assertEqual(re.findall(r"^\s+os: \[(.*)\]$", text, re.M), ["ubuntu-latest, windows-latest, macos-latest"])
        self.assertEqual(re.findall(r"^\s+python-version: \[(.*)\]$", text, re.M), ['"3.12"'])
        self.assertIn("fail-fast: false", text)  # one runner failing does not hide the others' results

    def test_on_macos_the_temporary_folder_is_named_by_its_real_path(self):
        # install.py (locked) refuses a destination with a link on its path, and macOS's temporary folder is under
        # /var, a link. The step changes where the tests' temporary folders are named, not the tests.
        text = read(".github/workflows/ci.yml")
        step = [part for part in text.split("      - name: ") if "GITHUB_ENV" in part]
        self.assertEqual(len(step), 1)
        self.assertIn("if: runner.os == 'macOS'", step[0])
        self.assertIn('run: echo "TMPDIR=$(cd "${TMPDIR:-/tmp}" && pwd -P)" >> "$GITHUB_ENV"', step[0])
        self.assertLess(text.index("GITHUB_ENV"), text.index("python -I -B tests/run_tests.py -v"))
        self.assertNotIn("GITHUB_ENV", read(".github/workflows/release.yml"))  # the release is built on Linux

    def test_the_release_workflow_still_builds_on_linux_only(self):
        text = read(".github/workflows/release.yml")
        self.assertEqual(re.findall(r"runs-on: (.*)", text), ["ubuntu-latest"])
        self.assertNotIn("macos", text)


if __name__ == "__main__":
    unittest.main()
