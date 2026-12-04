"""r5.63: two checks that were set up and never ran.

1. tests/test_r556_rules.py checks that the commercial package ships none of the author's correction records. It
   first looks at the product name in PACKAGE-MANIFEST.json and skips for any other product. It looked for the name
   packages carried up to r5.60; tools/build_release.py (r5.61 on) writes another, so the check was skipped on every
   package built since. r5.63 lets it accept both. Here: the name the build tool writes is one the check accepts,
   and on an assembled package (--package-root / NW_PACKAGE_ROOT) the check runs and is not skipped.
2. In .github/workflows/ci.yml the step that runs the suite against the built package had no private-term list, so
   the private-word check was skipped in that run. r5.63 gives the step the same secret as the other steps. Only
   the wording of the workflow is checked here; nothing was dispatched.

These say nothing about the writing.
"""
import importlib.util
import os
from pathlib import Path
import re
import sys
import unittest

sys.dont_write_bytecode = True

ROOT = Path(__file__).resolve().parents[1]
PKG = Path(os.environ.get("NW_PACKAGE_ROOT") or ROOT).resolve()
R556 = ROOT / "tests" / "test_r556_rules.py"
THE_CHECK = "TheRecordsLiveInTheSkillFolder.test_the_commercial_package_ships_none_of_them"
SECRET_LINE = "NW_PRIVATE_TERMS_JSON: ${{ secrets.NW_PRIVATE_TERMS_SHA256 }}"


def read(path):
    return Path(path).read_bytes().decode("utf-8")


def run_the_check():
    spec = importlib.util.spec_from_file_location("r563_reads_r556_rules", R556)
    module = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(module)
    result = unittest.TestResult()
    unittest.defaultTestLoader.loadTestsFromName(THE_CHECK, module).run(result)
    return result


def ci_steps():
    text = read(ROOT / ".github" / "workflows" / "ci.yml")
    steps = re.split(r"(?m)^      - ", text.split("\n    steps:\n", 1)[1])
    return [step for step in steps if step.strip()]


class TheProductName(unittest.TestCase):
    def test_the_name_the_build_tool_writes_is_one_the_check_accepts(self):
        written = re.findall(r'"product": "([^"]+)"', read(ROOT / "tools" / "build_release.py"))
        self.assertEqual(len(written), 1, written)
        accepted = re.search(r'for name in \(([^)]*)\)\):\n\s+self\.skipTest\("only the commercial package',
                             read(R556))
        self.assertIsNotNone(accepted, "the product-name condition in tests/test_r556_rules.py changed shape")
        names = re.findall(r'"([^"]+)"', accepted.group(1))
        self.assertIn("商业交付版", names)  # packages up to r5.60
        self.assertTrue(any(name in written[0] for name in names), (written, names))

    def test_on_an_assembled_package_the_check_runs(self):
        result = run_the_check()
        self.assertEqual(result.testsRun, 1)
        self.assertEqual((result.failures, result.errors), ([], []))
        reasons = [reason for _, reason in result.skipped]
        if (PKG / "PACKAGE-MANIFEST.json").is_file():
            self.assertEqual(reasons, [], "the check was skipped on an assembled package")
        else:  # the repository has no manifest: this is the only reason left to skip
            self.assertEqual(reasons, ["not an assembled release"])


class TheCIStepAgainstThePackage(unittest.TestCase):
    def test_every_step_that_runs_the_suite_or_the_build_has_the_list(self):
        steps = [step for step in ci_steps() if "tests/run_tests.py" in step or "tools/build_release.py" in step]
        self.assertEqual(len(steps), 3, [step.splitlines()[0] for step in steps])
        for step in steps:
            with self.subTest(step=step.splitlines()[0]):
                env = step.split("\n        env:\n", 1)
                self.assertEqual(len(env), 2, "the step has no env block")
                self.assertTrue(env[1].startswith("          " + SECRET_LINE + "\n"))

    def test_the_step_against_the_package_is_one_of_them(self):
        steps = [step for step in ci_steps() if "--package-root" in step]
        self.assertEqual(len(steps), 1)
        self.assertIn(SECRET_LINE, steps[0])
        self.assertLess(steps[0].index(SECRET_LINE), steps[0].index("run: |"))

    def test_the_list_itself_is_not_in_the_workflow(self):
        text = read(ROOT / ".github" / "workflows" / "ci.yml")
        self.assertEqual(text.count(SECRET_LINE), 3)
        self.assertNotRegex(text, r"[0-9a-f]{64}")


if __name__ == "__main__":
    unittest.main()
