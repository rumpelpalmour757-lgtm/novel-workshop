"""nw_cli.py scan-chapter --format text: the places, not only the counts.

What these tests hold:

1. The text output lists each hit under its tool with the line, the quoted words and the rule, and explains a rule
   once however often it hit.
2. A long list is cut off and says how many are left and where to read them.
3. A manuscript that is not UTF-8 gets a reason and a way out in the text output, not a row of None.
4. A clean chapter says so.
5. The JSON output and the exit codes are the ones the scanners give: the text is built from the same report.
"""
import json
import os
from pathlib import Path
import subprocess
import sys
import tempfile
import unittest

ROOT = Path(os.environ.get("NW_PACKAGE_ROOT", Path(__file__).resolve().parents[1]))
CLI = ROOT / "skills" / "novel-workshop" / "scripts" / "nw_cli.py"

HITS = "夜色如墨。她深吸一口气，推开了门。\n\n屋里没有人。她又深吸一口气。。\n"
CLEAN = "她推开门，屋里没有人。\n\n桌上的茶还是热的。\n"


def scan(*args):
    proc = subprocess.run([sys.executable, "-I", "-B", str(CLI), "scan-chapter", *map(str, args)],
                          capture_output=True, timeout=300)
    return proc.returncode, proc.stdout.decode("utf-8"), proc.stderr.decode("utf-8")


class TextOutput(unittest.TestCase):
    def setUp(self):
        tmp = tempfile.TemporaryDirectory()
        self.addCleanup(tmp.cleanup)
        self.tmp = Path(tmp.name)

    def write(self, name, text, encoding="utf-8"):
        path = self.tmp / name
        path.write_bytes(text.encode(encoding))
        return path

    def findings(self, report, tool):
        return next(s for s in report["steps"] if s["tool"] == tool)["output"]["findings"]

    def test_every_hit_is_listed_with_line_quote_and_rule(self):
        chapter = self.write("hits.md", HITS)
        code, out, err = scan(chapter, "--deai", "--format", "text")
        self.assertEqual(code, 0, out + err)
        report = json.loads(scan(chapter, "--deai")[1])
        prose = self.findings(report, "prose_lint.py")
        punct = self.findings(report, "punctuation_lint.py")
        self.assertTrue(prose and punct, "the sample has to hit both scanners")
        lines = out.splitlines()
        for tool, quote_key in (("prose_lint.py", "quote"), ("punctuation_lint.py", "match")):
            for finding in self.findings(report, tool):
                with self.subTest(tool=tool, rule=finding["rule"], line=finding["line"]):
                    self.assertTrue(any("第 %d 行" % finding["line"] in row and finding[quote_key] in row
                                        and finding["rule"] in row for row in lines), out)
        for tool in ("prose_lint.py", "punctuation_lint.py"):
            self.assertTrue(any(tool in row for row in lines), tool + " has no heading")
        # the counts the text always had are still there
        self.assertIn("- prose_findings: %d" % len(prose), lines)
        self.assertIn("- punctuation_findings: %d" % len(punct), lines)

    def test_a_rule_is_explained_once_however_often_it_hits(self):
        chapter = self.write("hits.md", HITS)
        out = scan(chapter, "--deai", "--format", "text")[1]
        prose = self.findings(json.loads(scan(chapter, "--deai")[1]), "prose_lint.py")
        repeated = [f for f in prose if f["rule"] == "stock-reaction"]
        self.assertGreaterEqual(len(repeated), 2, "the sample has to hit one rule twice")
        self.assertEqual(out.count(repeated[0]["message"]), 1)
        for finding in prose:
            self.assertLessEqual(out.count(finding["message"]), 1)

    def test_a_long_list_is_cut_off_and_says_so(self):
        chapter = self.write("long.md", "\n\n".join("他深吸一口气，第%d次推开了门。" % i for i in range(70)) + "\n")
        code, out, _ = scan(chapter, "--deai", "--format", "text")
        self.assertEqual(code, 0)
        total = len(self.findings(json.loads(scan(chapter, "--deai")[1]), "prose_lint.py"))
        self.assertGreater(total, 50)
        shown = [row for row in out.splitlines() if "「深吸一口气」" in row]
        self.assertEqual(len(shown), 50)
        self.assertIn("其余 %d 处" % (total - 50), out)
        self.assertIn("--format json", out)
        self.assertIn("- prose_findings: %d" % total, out)  # the count is of all of them, not of the ones shown

    def test_a_manuscript_that_is_not_utf8_gets_a_reason_and_a_way_out(self):
        chapter = self.write("gbk.md", HITS, encoding="gbk")
        code, out, _ = scan(chapter, "--deai", "--format", "text")
        self.assertEqual(code, 1)
        self.assertNotIn("None", out)
        self.assertIn("UTF-8", out)
        self.assertIn("另存为", out)
        for tool in ("prose_lint.py", "punctuation_lint.py", "dialogue_lines.py", "chapter_stats.py"):
            self.assertIn(tool, out)
        self.assertIn("hard_blocked: True", out)

    def test_a_clean_chapter_lists_nothing(self):
        chapter = self.write("clean.md", CLEAN)
        code, out, _ = scan(chapter, "--format", "text")
        self.assertEqual(code, 0)
        self.assertNotIn("「", out)
        self.assertNotIn("None", out)
        self.assertIn("- prose_findings: 0", out)
        self.assertIn("没有", out)

    def test_the_closing_line_is_not_the_english_one_of_the_json(self):
        chapter = self.write("clean.md", CLEAN)
        report = json.loads(scan(chapter)[1])
        out = scan(chapter, "--format", "text")[1]
        self.assertNotIn(report["limits"], out)
        self.assertFalse(out.rstrip().splitlines()[-1].isascii())

    def test_strict_marks_the_hits_it_does_not_count(self):
        chapter = self.write("adverbs.md", "他缓缓地、轻轻地、微微地、静静地、慢慢地推开了门。。\n")
        code, out, _ = scan(chapter, "--deai", "--strict", "--format", "text")
        report = json.loads(scan(chapter, "--deai", "--strict")[1])
        strict = report["summary"]["strict"]
        self.assertGreater(strict["count_only_hits"], 0, "the sample has to give a count-only hit")
        self.assertGreater(strict["open_hits"], 0, "the sample has to give an open hit")
        self.assertEqual(code, 1)
        marked = [row for row in out.splitlines() if "--strict 不计" in row]
        self.assertEqual(len(marked), strict["count_only_hits"] + strict["switched_off_hits"])

    def test_the_comparison_with_the_original_lists_what_the_revision_brought_in(self):
        original = self.write("original.md", "她推开门。\n")
        chapter = self.write("revised.md", "她推开门。。\n")
        code, out, _ = scan(chapter, "--original", original, "--format", "text")
        introduced = next(s for s in json.loads(scan(chapter, "--original", original)[1])["steps"]
                          if s["tool"] == "punctuation_lint.py")["output"]["introduced"]
        self.assertTrue(introduced)
        for finding in introduced:
            self.assertTrue(any("第 %d 行" % finding["line"] in row and finding["rule"] in row
                                for row in out.splitlines()), out)
        self.assertIn("detail_check.py", out)


class WhoSpeaksWithoutANameList(unittest.TestCase):
    """The places of "谁在说" depend on the names the dialogue scanner had. The text must not state that a line does not
    say who speaks when the scanner only had no name, or missed one, to sort it by."""

    def setUp(self):
        tmp = tempfile.TemporaryDirectory()
        self.addCleanup(tmp.cleanup)
        self.tmp = Path(tmp.name)

    def scan_text(self, text, *args):
        path = self.tmp / "ch.md"
        path.write_bytes(text.encode("utf-8"))
        code, out, err = scan(path, *args, "--format", "text")
        self.assertEqual(code, 0, out + err)
        step = next(s for s in json.loads(scan(path, *args)[1])["steps"] if s["tool"] == "dialogue_lines.py")
        return out, step["output"]

    def section(self, out):
        rows = out.splitlines()
        start = next(i for i, row in enumerate(rows) if "dialogue_lines.py（" in row)
        return rows[start:rows.index("", start)]

    def test_no_name_found_lists_no_place_and_says_why(self):
        # 高 and 于 are characters a found name may not have: nobody is found, though every line names its speaker
        text = "“你来了。”高明说。\n\n“来了。”于洋说，“路上堵。”\n\n“坐吧。”高明说。\n\n“好。”于洋说。\n"
        out, report = self.scan_text(text)
        self.assertEqual(report["name_list"]["source"], "none")
        self.assertTrue(report["attribution_review"]["runs"], "the sample has to give a run in the JSON")
        self.assertNotIn("[谁在说]", out)
        self.assertNotIn("没写明说话人", out)
        section = self.section(out)
        self.assertEqual(len(section), 2, section)
        for word in ("--names", "没有按人分栏", "不表示"):
            self.assertIn(word, section[1])
        # with the names the same chapter has nothing to list and nothing to explain
        out, report = self.scan_text(text, "--names", "高明,于洋")
        self.assertNotIn("name_list", report)
        self.assertNotIn("dialogue_lines.py（", out)

    def test_the_stored_sample_whose_lines_all_name_their_speaker(self):
        # The sample is read from the repository beside this test: the built package does not carry this demo.
        sample = Path(__file__).resolve().parents[1] / "demo" / "02-deai-hints" / "before.md"
        code, out, err = scan(sample, "--format", "text")
        self.assertEqual(code, 0, out + err)
        self.assertNotIn("没写明说话人", out)

    def test_names_the_scanner_found_itself_are_told_with_the_places(self):
        text = ("“走。”老郝说。\n\n“不走。”高明说。\n\n“走。”老郝说。\n\n“不走。”高明说。\n\n“走吧。”高明说。\n\n"
                "“行。”高明说。\n")
        out, report = self.scan_text(text)
        self.assertEqual(report["name_list"]["auto_detected"], ["老郝"])
        section = self.section(out)
        for word in ("自动", "老郝", "--names", "不表示原文没写"):
            self.assertIn(word, section[1])
        places = [row for row in section if "[谁在说]" in row and "第 " in row]
        self.assertEqual(len(places), 1)
        self.assertIn("第 7–11 行", places[0])
        self.assertIn("没分到人", places[0])
        self.assertNotIn("没写明说话人", out)
        # given the names, the place is gone and so is the note
        out, report = self.scan_text(text, "--names", "老郝,高明")
        self.assertNotIn("自动", out)
        self.assertNotIn("[谁在说]", out)

    def test_given_names_keep_the_wording_and_a_name_not_in_the_text_is_named(self):
        text = "“走。”老郝说。\n\n“不走。”\n\n“走。”\n\n“不走。”\n\n“走吧。”\n"
        out, report = self.scan_text(text, "--names", "老郝")
        self.assertNotIn("name_list", report)
        self.assertIn("连着 4 句没写明说话人", out)
        self.assertNotIn("--names", out)
        out, report = self.scan_text(text, "--names", "老郝,小满")
        self.assertEqual(report["name_list"]["not_found"], ["小满"])
        self.assertIn("连着 4 句没写明说话人", out)
        named = [row for row in self.section(out) if "小满" in row]
        self.assertEqual(len(named), 1)
        self.assertIn("一次也没出现", named[0])
        out, report = self.scan_text(text, "--names", "小满")
        self.assertNotIn("[谁在说]", out)
        self.assertIn("没有按人分栏", out)


class StepsThatStopped(unittest.TestCase):
    def test_each_reason_keeps_its_own_raw_error(self):
        with tempfile.TemporaryDirectory() as tmp:
            bad, chapter = Path(tmp) / "bad.json", Path(tmp) / "ch.md"
            bad.write_bytes(b"{bad")
            chapter.write_bytes(CLEAN.encode("utf-8"))
            args = (chapter, "--prose-rules", bad, "--punct-rules", Path(tmp) / "nofile.json", "--voices", bad)
            code, out, _ = scan(*args, "--format", "text")
            steps = {s["tool"]: s for s in json.loads(scan(*args)[1])["steps"]}
        self.assertEqual(code, 1)
        raws = [row for row in out.splitlines() if row.lstrip().startswith("原始报错")]
        self.assertEqual(len(raws), 2, out)
        json_error = next(row for row in raws if "Expecting" in row)
        missing = next(row for row in raws if "nofile.json" in row)
        self.assertIn("prose_lint.py", json_error)
        self.assertIn("dialogue_lines.py", json_error)
        self.assertNotIn("punctuation_lint.py", json_error)
        self.assertIn("punctuation_lint.py", missing)
        self.assertNotIn("prose_lint.py", missing)
        self.assertEqual(steps["punctuation_lint.py"]["returncode"], 2)

    def test_one_reason_for_all_is_told_once(self):
        with tempfile.TemporaryDirectory() as tmp:
            chapter = Path(tmp) / "gbk.md"
            chapter.write_bytes(HITS.encode("gbk"))
            out = scan(chapter, "--format", "text")[1]
        groups = [row for row in out.splitlines() if row.startswith("- ") and "：" in row and ".py" in row]
        self.assertEqual(len(groups), 1, out)
        raws = [row for row in out.splitlines() if row.lstrip().startswith("原始报错")]
        for tool in ("prose_lint.py", "punctuation_lint.py", "dialogue_lines.py", "chapter_stats.py"):
            self.assertIn(tool, groups[0])
            self.assertEqual(sum(tool in row for row in raws), 1 if len(raws) > 1 else 0, out)


class JsonAndExitCodesStay(unittest.TestCase):
    def setUp(self):
        tmp = tempfile.TemporaryDirectory()
        self.addCleanup(tmp.cleanup)
        self.tmp = Path(tmp.name)

    def test_json_keeps_its_shape_and_the_text_run_gives_the_same_exit_code(self):
        cases = {"hits.md": (HITS, "utf-8", ("--deai",)), "gbk.md": (HITS, "gbk", ("--deai",)),
                 "clean.md": (CLEAN, "utf-8", ()), "strict.md": (HITS, "utf-8", ("--strict",))}
        for name, (text, encoding, flags) in cases.items():
            with self.subTest(case=name):
                path = self.tmp / name
                path.write_bytes(text.encode(encoding))
                code, out, _ = scan(path, *flags)
                report = json.loads(out)
                self.assertEqual(sorted(report), ["command", "limits", "steps", "summary"])
                self.assertEqual(sorted(set(report["summary"]) - {"strict"}),
                                 ["dialogue_lines", "handoff_status", "hard_blocked", "manuscript",
                                  "prose_findings", "punctuation_findings", "stats_findings"])
                self.assertEqual(scan(path, *flags, "--format", "text")[0], code)
        gbk = json.loads(scan(self.tmp / "gbk.md", "--deai")[1])["summary"]
        self.assertIsNone(gbk["prose_findings"])  # unknown stays null in the JSON; only the text words it
        self.assertTrue(gbk["hard_blocked"])

    def test_a_missing_manuscript_still_ends_with_2(self):
        code, out, err = scan(self.tmp / "nope.md", "--format", "text")
        self.assertEqual(code, 2)
        self.assertEqual(json.loads(err)["status"], "error")


if __name__ == "__main__":
    unittest.main()
