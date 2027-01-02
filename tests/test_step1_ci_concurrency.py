"""The CI workflow stops superseded pull-request runs, never a run on main, and holds a read-only token.

A pull request that gets a second push used to keep the first commit's three runners going to the end, although
only the newest commit can be merged. The workflow now puts the runs of one pull request in one group and lets a
newer one stop the older ones. Runs that are not for a pull request (a push to main, the dispatch auto-merge.yml
sends after merging) must each stay alone in a group and must never be stopped: release.yml publishes only a commit
that has a successful run of this workflow, and auto-merge.yml merges only when every run on the head commit
succeeded.

Only the text of the workflow is checked here, the way the neighbouring workflow tests do it. Whether GitHub
stops and keeps the runs as written is seen on GitHub and nowhere else.
"""
from pathlib import Path
import re
import sys
import unittest

sys.dont_write_bytecode = True

ROOT = Path(__file__).resolve().parents[1]
CI = ROOT / ".github" / "workflows" / "ci.yml"
ONLY_FOR_PULL_REQUESTS = "github.event_name == 'pull_request'"


def read(path):
    return Path(path).read_bytes().decode("utf-8")


def top_level(text, key):
    """The lines under a top-level key of the workflow, comments and blank lines left out, stripped."""
    found = re.search(r"(?m)^%s:[ \t]*(.*)$" % re.escape(key), text)
    if not found:
        return None
    lines = [found.group(1).strip()] if found.group(1).strip() else []
    for line in text[found.end():].splitlines():
        if not line.strip() or line.strip().startswith("#"):
            continue
        if not line.startswith((" ", "\t")):
            break
        lines.append(line.strip())
    return lines


def setting(lines, name):
    values = [line.split(":", 1)[1].strip() for line in lines if line.startswith(name + ":")]
    return values[0] if len(values) == 1 else None


class SupersededRuns(unittest.TestCase):
    def setUp(self):
        self.text = read(CI)
        self.block = top_level(self.text, "concurrency")

    def test_the_workflow_has_one_concurrency_block_for_the_whole_run(self):
        self.assertIsNotNone(self.block, "no top-level concurrency block")
        self.assertEqual(len(re.findall(r"(?m)^\s*concurrency:", self.text)), 1)
        self.assertEqual(sorted(line.split(":", 1)[0] for line in self.block), ["cancel-in-progress", "group"])

    def test_only_a_pull_request_run_is_ever_stopped(self):
        cancel = setting(self.block, "cancel-in-progress")
        self.assertIsNotNone(cancel)
        # Decided per run by the event, not switched on for every run: a bare true would stop runs on main.
        self.assertNotIn(cancel.strip("'\""), ("true", "false"))
        self.assertTrue(cancel.startswith("${{") and cancel.endswith("}}"), cancel)
        self.assertEqual(cancel[3:-2].strip(), ONLY_FOR_PULL_REQUESTS)

    def test_one_group_per_pull_request_and_one_per_run_otherwise(self):
        group = setting(self.block, "group")
        self.assertIsNotNone(group)
        self.assertIn("github.workflow", group)  # other workflows on the same pull request are left alone
        self.assertIn("github.event.pull_request.number", group)
        self.assertIn("github.run_id", group)  # a run on main shares its group with no other run
        # The pull-request number is used only for pull-request events, and the two kinds of group cannot have
        # the same name: each carries a prefix of its own.
        self.assertLess(group.index(ONLY_FOR_PULL_REQUESTS), group.index("github.event.pull_request.number"))
        self.assertLess(group.index("github.event.pull_request.number"), group.index("github.run_id"))
        prefixes = re.findall(r"format\('([a-z]+)-\{0\}'", group)
        self.assertEqual(len(prefixes), 2, group)
        self.assertNotEqual(prefixes[0], prefixes[1])
        # Keyed on the branch name, a push to main would share a group with the dispatch from auto-merge.yml.
        for shared in ("github.ref", "github.head_ref", "github.sha"):
            self.assertNotIn(shared, group)

    def test_the_runs_main_needs_are_still_started(self):
        triggers = top_level(self.text, "on")
        self.assertIn("push:", triggers)
        self.assertIn("pull_request:", triggers)
        self.assertIn("workflow_dispatch:", triggers)  # auto-merge.yml dispatches this workflow on main
        self.assertEqual(triggers.count("branches: [main]"), 2)

    def test_the_workflows_that_wait_for_a_run_count_only_a_successful_one(self):
        # A stopped run ends as "cancelled". Neither of the two workflows that read this one's result takes that
        # for a pass.
        merge = read(ROOT / ".github" / "workflows" / "auto-merge.yml")
        self.assertIn("github.event.workflow_run.conclusion == 'success'", merge)
        self.assertIn('all(.workflow_runs[]; .status == "completed" and .conclusion == "success")', merge)
        release = read(ROOT / ".github" / "workflows" / "release.yml")
        self.assertIn("ci.yml/runs?head_sha=$GITHUB_SHA&status=success", release)


class TheToken(unittest.TestCase):
    def setUp(self):
        self.text = read(CI)

    def test_the_token_can_only_read_the_repository(self):
        self.assertEqual(top_level(self.text, "permissions"), ["contents: read"])
        # No job or step widens it again.
        self.assertEqual(len(re.findall(r"(?m)^\s*permissions:", self.text)), 1)
        self.assertNotIn("write", "\n".join(line for line in self.text.splitlines()
                                            if re.match(r"\s*[a-z-]+: (read|write|none)\s*$", line)))

    def test_no_step_uses_the_token_for_more_than_the_checkout(self):
        steps = self.text.split("\n    steps:\n", 1)[1]
        for word in ("github.token", "GITHUB_TOKEN", "GH_TOKEN", "gh api", "gh pr", "gh release", "git push"):
            with self.subTest(word=word):
                self.assertNotIn(word, steps)
        self.assertEqual(re.findall(r"uses: (\S+)", steps), ["actions/checkout@v4", "actions/setup-python@v5"])


class ParsedAsYaml(unittest.TestCase):
    def test_the_workflow_parses_and_says_the_same_to_a_yaml_reader(self):
        try:
            import yaml
        except ImportError:
            self.skipTest("PyYAML is not installed")
        data = yaml.safe_load(read(CI))
        self.assertEqual(data["permissions"], {"contents": "read"})
        self.assertEqual(sorted(data["concurrency"]), ["cancel-in-progress", "group"])
        self.assertEqual(data["concurrency"]["cancel-in-progress"], "${{ %s }}" % ONLY_FOR_PULL_REQUESTS)
        self.assertIsInstance(data["concurrency"]["group"], str)
        self.assertEqual(sorted(data["jobs"]), ["verify"])
        self.assertNotIn("permissions", data["jobs"]["verify"])
        self.assertNotIn("concurrency", data["jobs"]["verify"])
        self.assertEqual(len(data["jobs"]["verify"]["steps"]), 8)


if __name__ == "__main__":
    unittest.main()
