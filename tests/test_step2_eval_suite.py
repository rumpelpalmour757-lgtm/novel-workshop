"""tools/eval_suite.py and the fixed evaluation suite under docs/evals/.

What these tests hold:

1. validate refuses a suite whose files do not match their pins, whose texts are out of range, whose splits are out
   of balance, or whose task text turns up in rule text (a run of 14 or more characters, or a request, a kept line
   or an invented name whole); a sound suite passes, and so does one whose used holdout task was moved to dev. A
   rules path that is not there is an input error, and a rule file that cannot be read is never a clean pass.
2. prompts writes the same request file whatever the arms are, with nothing a judge alone may see, and has to be
   told which half of the suite to write. Beside it goes the wording each arm and each judge is sent: the arms'
   texts differ by the one sentence about the skill folder, give every arm the same leave to run scripts and ask
   every arm for the whole final text.
3. blind gives each arm each letter equally often within a split and type, keeps the mapping apart from the packets,
   reports identity clues without editing the raw output (and never takes prose for a path), reports a missing arm,
   a misnamed file and a planned task nobody answered instead of dropping them, and never overwrites.
4. summarize refuses a verdict on other material, calls a split decision insufficient evidence, never hides a hard
   failure (one arm's hard failure is a regression on the hard row whatever the judge answered; an output that could
   not be judged is counted), does not call leaky packets blind, handles three arms, and prints no total score.
   Beside the merged counts it says, per split and dimension, how many of the improved and regressed tasks every
   answering judge backs and how many only some of them do.
   Input it cannot read is exit 2 with one line, not a traceback.
5. The suite in the repository is the one the pages describe: 24 tasks, 12 and 12, LF only, hash pins that hold,
   no label in a task file that tells an executor what kind of task it is, links that resolve.

The suite, the tool and the pages are read from the repository beside this file in both runs: the release package
carries none of them.
"""
import hashlib
import json
import os
from pathlib import Path
import re
import subprocess
import sys
import tempfile
import unittest

REPO = Path(__file__).resolve().parents[1]
EVALS = REPO / "docs" / "evals"
SUITE = EVALS / "suite-v1"
TOOL = REPO / "tools" / "eval_suite.py"
HAN = re.compile(r"[㐀-䶿一-鿿豈-﫿]")

TYPES = {"revise-heavy": (5, "原文", [600, 900], "workshop-written, stock AI phrasing on purpose"),
         "revise-draft": (7, "原文", [600, 900], "unguided model first draft from a brief; brief and raw output in provenance/"),
         "keep": (4, "原文", [500, 800], "workshop-written, stands in for accepted human text"),
         "draft": (6, "写作要求", None, "workshop-written brief"),
         "dialogue": (2, "原文", [500, 800], "workshop-written, on-the-nose dialogue on purpose")}
GENRES = ["都市高武", "玄幻升级", "现代言情", "古言/武侠", "悬疑刑侦", "科幻", "年代/乡土现实", "职场/市井"]
# (type, split) for E01..E24: each split has every type, twelve tasks each.
PLAN = ([("revise-heavy", "dev")] * 3 + [("revise-heavy", "holdout")] * 2 + [("revise-draft", "dev")] * 3
        + [("revise-draft", "holdout")] * 4 + [("keep", "dev")] * 2 + [("keep", "holdout")] * 2
        + [("draft", "dev")] * 3 + [("draft", "holdout")] * 3 + [("dialogue", "dev"), ("dialogue", "holdout")])
DIMENSIONS = [("constraints", "硬事实与修改边界", True, list(TYPES)),
              ("semantics", "改稿语义保留", True, ["revise-heavy", "revise-draft", "keep", "dialogue"]),
              ("restraint", "没有改坏", False, ["revise-heavy", "revise-draft", "keep", "dialogue"]),
              ("stock", "套话与模板痕迹", False, list(TYPES)),
              ("reading", "文风与阅读效果", False, list(TYPES))]
DIGITS = "甲乙丙丁戊己庚辛壬癸"


def sha(data):
    return hashlib.sha256(data).hexdigest()


def tool(*args):
    proc = subprocess.run([sys.executable, "-I", "-B", str(TOOL), *map(str, args)], capture_output=True, timeout=300)
    return proc.returncode, proc.stdout.decode("utf-8"), proc.stderr.decode("utf-8")


def put(path, text):
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_bytes(text.encode("utf-8"))
    return path


def read_json(path):
    return json.loads(path.read_bytes().decode("utf-8"))


def filler(number, hanzi):
    """Made-up prose of about the wanted length, different for every task number."""
    mark = DIGITS[number // 10] + DIGITS[number % 10]
    sentences, count, turn = [], 0, 0
    while count < hanzi:
        sentence = "测试用的%s号槽边，第%s个看闸的人把麻绳又绕了一圈，水就慢了下来。" % (mark, DIGITS[turn % 10])
        sentences.append(sentence)
        count += len(HAN.findall(sentence))
        turn += 1
    return "".join(sentences)


def build_suite(root, edit=None):
    """A sound 24-task suite with invented filler text. edit(manifest, files) may break it before it is written."""
    suite = root / "suite-v1"
    manifest = {"schema": "eval-suite/1", "suite": "suite-v1", "created": "测试用的假题集",
                "dimensions": [{"id": i, "name": n, "hard": h, "applies_to": a, "question": "这一项哪一份做得好？"}
                               for i, n, h, a in DIMENSIONS], "tasks": []}
    files = {}
    for index, (kind, split) in enumerate(PLAN, 1):
        tid = "E%02d" % index
        _, heading, source, source_kind = TYPES[kind]
        body = filler(index, 700 if source else 120)
        request = "请把第 %d 段改一改，事实不要动。" % index
        files[tid] = "# %s\n\n## 作者的话\n\n%s\n\n## %s\n\n%s\n" % (tid, request, heading, body)
        count = len(HAN.findall(body))
        if kind == "draft":
            constraints = [{"id": tid + "-H1", "kind": "brief", "text": "要写到看闸的人。"},
                           {"id": tid + "-H2", "kind": "ending", "text": "结尾停在水慢下来。"}]
            output = [900, 1200]
        else:
            constraints = [{"id": "%s-H%d" % (tid, n), "kind": "fact", "text": "第 %d 件事不能变。" % n} for n in (1, 2, 3)]
            constraints.append({"id": tid + "-H4", "kind": "line", "text": "“水就慢了下来”这一句要留着。", "literal": "水就慢了下来"})
            output = [int(count * 0.7), int(count * 1.3)]
        manifest["tasks"].append({
            "id": tid, "type": kind, "genre": GENRES[index % len(GENRES)], "split": split, "file": "tasks/%s.md" % tid,
            "sha256": "", "request": request, "source_kind": source_kind,
            "names": [DIGITS[index // 10] + DIGITS[index % 10] + "号槽"], "length_hanzi": {"source": source, "output": output},
            "hard_constraints": constraints, "dimensions": [i for i, _, _, a in DIMENSIONS if kind in a]})
    if edit:
        edit(manifest, files)
    for task in manifest["tasks"]:
        if task["id"] in files and not task["sha256"]:
            task["sha256"] = sha(files[task["id"]].encode("utf-8"))
    for tid, text in files.items():
        put(suite / "tasks" / (tid + ".md"), text)
    put(suite / "suite.json", json.dumps(manifest, ensure_ascii=False, indent=2) + "\n")
    return suite


class Scratch(unittest.TestCase):
    def setUp(self):
        tmp = tempfile.TemporaryDirectory()
        self.addCleanup(tmp.cleanup)
        self.tmp = Path(tmp.name)
        self.rules = self.tmp / "rules"
        put(self.rules / "page.md", "# 规则\n\n这里没有题目里的话。\n")

    def validate(self, suite, *extra):
        return tool("validate", "--suite", suite, "--rules", self.rules, *extra)


class ValidateRefusesABrokenSuite(Scratch):
    def test_a_sound_suite_passes(self):
        code, out, err = self.validate(build_suite(self.tmp))
        self.assertEqual(code, 0, out + err)
        self.assertIn("0 处不合", out)

    def test_a_task_file_changed_after_pinning_is_named(self):
        suite = build_suite(self.tmp)
        path = suite / "tasks" / "E07.md"
        path.write_bytes(path.read_bytes().replace("麻绳".encode("utf-8"), "草绳".encode("utf-8")))
        code, out, _ = self.validate(suite)
        self.assertEqual(code, 1)
        self.assertIn("E07", out)
        self.assertIn("sha256", out)
        self.assertNotIn("E08：", out)

    def test_task_text_copied_into_rule_text_is_reported_with_file_and_words(self):
        suite = build_suite(self.tmp)
        stolen = filler(3, 40)[:24]
        put(self.rules / "deep" / "example.md", "# 例子\n\n比如这样写：%s\n" % (stolen[:11] + "\n" + stolen[11:]))
        code, out, _ = self.validate(suite)
        self.assertEqual(code, 1)
        line = next(row for row in out.splitlines() if "规则文本" in row)
        self.assertIn("E03", line)
        self.assertIn("example.md", line)
        self.assertIn(stolen, line)

    def test_a_short_shared_phrase_is_not_a_leak(self):
        suite = build_suite(self.tmp)
        put(self.rules / "short.md", "看闸的人把麻绳又绕了一圈，然后走了。\n")  # 12 shared characters
        code, out, err = self.validate(suite)
        self.assertEqual(code, 0, out + err)

    def test_a_source_text_out_of_range_is_reported(self):
        def shorten(manifest, files):
            files["E02"] = files["E02"].replace(filler(2, 700), filler(2, 300))
        code, out, _ = self.validate(build_suite(self.tmp, shorten))
        self.assertEqual(code, 1)
        self.assertRegex(out, r"E02：原文有 \d+ 个汉字，不在 600 到 900 之间")

    def test_splits_out_of_balance_are_reported(self):
        def move(manifest, files):
            manifest["tasks"][23]["split"] = "dev"  # the only holdout dialogue task
        code, out, _ = self.validate(build_suite(self.tmp, move))
        self.assertEqual(code, 1)
        self.assertIn("最终留出题里缺题型：dialogue", out)
        self.assertIn("应当有 12 道", out)

    def test_a_file_the_manifest_does_not_list_is_reported(self):
        suite = build_suite(self.tmp)
        put(suite / "tasks" / "E25.md", "# E25\n")
        code, out, _ = self.validate(suite)
        self.assertEqual(code, 1)
        self.assertIn("tasks/E25.md", out)

    def test_carriage_returns_in_a_task_file_are_refused_even_when_the_pin_matches(self):
        def crlf(manifest, files):
            files["E05"] = files["E05"].replace("\n", "\r\n")
        code, out, _ = self.validate(build_suite(self.tmp, crlf))
        self.assertEqual(code, 1)
        self.assertRegex(out, "E05：.*回车符")
        self.assertNotIn("对不上", out)

    def test_unknown_keys_and_the_bare_length_key_are_refused(self):
        def rename(manifest, files):
            task = manifest["tasks"][0]
            task["length"] = task.pop("length_hanzi")
        code, out, _ = self.validate(build_suite(self.tmp, rename))
        self.assertEqual(code, 1)
        self.assertIn("E01：键应当正好是", out)

    def test_draft_needs_exactly_one_ending_and_constraint_ids_carry_the_task_id(self):
        def spoil(manifest, files):
            by_id = {task["id"]: task for task in manifest["tasks"]}
            by_id["E17"]["hard_constraints"][1]["kind"] = "brief"
            by_id["E01"]["hard_constraints"][0]["id"] = "E02-H9"
        code, out, _ = self.validate(build_suite(self.tmp, spoil))
        self.assertEqual(code, 1)
        self.assertIn("E17：draft 题要有 brief 约束，并且正好一条 ending", out)
        self.assertIn("E01：硬约束写坏了", out)

    def test_a_moved_task_must_be_a_dev_task(self):
        def move(manifest, files):
            manifest["tasks"][3]["moved_to_dev"] = {"date": "2027-01-01", "reason": "用来改过规则"}  # still holdout
            manifest["tasks"][0]["moved_to_dev"] = {"date": "2027-01-01", "reason": "用来改过规则"}  # dev: fine
        code, out, _ = self.validate(build_suite(self.tmp, move))
        self.assertEqual(code, 1)
        self.assertIn("E04：moved_to_dev", out)
        self.assertNotIn("E01：", out)

    def test_the_list_is_a_table_with_one_row_per_task_and_json_carries_the_same(self):
        suite = build_suite(self.tmp)
        code, out, _ = self.validate(suite, "--list")
        self.assertEqual(code, 0)
        rows = [row for row in out.splitlines() if re.match(r"\| E\d\d \|", row)]
        self.assertEqual(len(rows), 24)
        self.assertIn("最终留出题", out)
        code, out, _ = self.validate(suite, "--format", "json")
        report = json.loads(out)
        self.assertTrue(report["ok"])
        self.assertEqual([row["id"] for row in report["tasks"]], ["E%02d" % n for n in range(1, 25)])

    def test_a_used_holdout_task_moved_to_dev_leaves_a_valid_suite_with_one_holdout_task_fewer(self):
        def move(manifest, files):
            for index in (3, 23):  # E04, and E24: the only holdout dialogue task
                manifest["tasks"][index]["split"] = "dev"
                manifest["tasks"][index]["moved_to_dev"] = {"date": "2027-02-01", "reason": "看过产出以后改了规则"}
        code, out, err = self.validate(build_suite(self.tmp, move))
        self.assertEqual(code, 0, out + err)
        self.assertIn("已经转成开发题的留出题 2 道（E04、E24），没用过的最终留出题还剩 10 道", out)

    def test_a_rules_path_that_is_not_there_is_an_input_error_not_a_clean_pass(self):
        code, out, err = tool("validate", "--suite", build_suite(self.tmp), "--rules", self.tmp / "no-such-rules")
        self.assertEqual(code, 2)
        self.assertIn("no-such-rules", err)
        self.assertNotIn("没有出现在规则文本里", out)

    def test_a_rule_file_that_cannot_be_read_and_an_empty_rules_folder_are_findings(self):
        suite = build_suite(self.tmp)
        (self.rules / "old.md").write_bytes(filler(3, 40).encode("gbk"))
        code, out, _ = self.validate(suite)
        self.assertEqual(code, 1)
        self.assertRegex(out, "不合：规则文件不是 UTF-8，没有查：.*old.md")
        self.assertNotIn("没有出现在规则文本里", out)
        empty = self.tmp / "empty-rules"
        empty.mkdir()
        code, out, _ = tool("validate", "--suite", suite, "--rules", empty)
        self.assertEqual(code, 1)
        self.assertIn("一个规则文件也没有读到", out)

    def test_the_report_says_how_much_rule_text_was_scanned(self):
        put(self.rules / "second.md", "第二页。\n")
        code, out, _ = self.validate(build_suite(self.tmp))
        self.assertEqual(code, 0)
        self.assertRegex(out, r"查了 2 个规则文件、\d+ 个字")
        self.assertEqual(json.loads(self.validate(self.tmp / "suite-v1", "--format", "json")[1])["scanned"]["rule_files"], 2)

    def test_a_kept_line_a_request_and_an_invented_name_are_found_whole_though_short(self):
        suite = build_suite(self.tmp)
        put(self.rules / "line.md", "比如“水就慢了下来”这种句子。\n")       # 6 characters: the literal of every revision task
        put(self.rules / "name.md", "可以起“甲丁号槽”这样的地名。\n")       # the invented name of E03
        code, out, _ = self.validate(suite)
        self.assertEqual(code, 1)
        # every revision task of this made-up suite keeps the same line; the first one is named, once
        self.assertRegex(out, "E01 的要求原样保留的句子出现在规则文本里（.*line.md）：“水就慢了下来”")
        self.assertEqual(out.count("line.md"), 1)
        self.assertRegex(out, "E03 的编出来的人名地名出现在规则文本里（.*name.md）：“甲丁号槽”")
        self.assertNotRegex(out, "E04 的编出来的人名地名")

    def test_markdown_emphasis_and_a_digit_do_not_hide_copied_text(self):
        suite = build_suite(self.tmp)
        stolen = filler(3, 40)[:24]
        put(self.rules / "bold.md", "**%s**%s\n" % (stolen[:6], stolen[6:]))
        put(self.rules / "digit.md", "照这样提：请把第 5 段改一改，事实不要动。\n")   # the request of E05: a digit in the middle
        code, out, _ = self.validate(suite)
        self.assertEqual(code, 1)
        self.assertRegex(out, "E03 的题目文字出现在规则文本里（.*bold.md）：“%s”" % stolen)
        self.assertRegex(out, "E05 的.*出现在规则文本里（.*digit.md）")

    def test_values_of_the_wrong_shape_are_findings_or_input_errors_and_never_a_traceback(self):
        def applies(manifest, files):
            manifest["dimensions"][0]["applies_to"] = [["keep"]]
        def wanted(manifest, files):
            manifest["tasks"][0]["dimensions"] = [["constraints"]]
        def kind(manifest, files):
            manifest["tasks"][0]["hard_constraints"][0]["kind"] = ["fact"]
        def split(manifest, files):
            manifest["tasks"][0]["split"] = ["dev"]
        for number, edit in enumerate((applies, wanted, kind, split)):
            suite = build_suite(self.tmp / str(number), edit)
            with self.subTest(edit=edit.__name__):
                code, out, err = self.validate(suite)
                self.assertEqual(code, 1, out + err)
                self.assertNotIn("Traceback", err)
                self.assertIn("不合：", out)
                code, out, err = tool("prompts", "--suite", suite, "--out", self.tmp / ("p%d" % number), "--split", "all")
                self.assertEqual(code, 2, out + err)
                self.assertNotIn("Traceback", err)
                self.assertTrue(err.startswith("错误："), err)

    def test_ask_damaged_and_names_are_checked(self):
        def spoil(manifest, files):
            by_id = {task["id"]: task for task in manifest["tasks"]}
            by_id["E06"]["ask_damaged"] = True       # a revise-draft task: fine
            by_id["E13"]["ask_damaged"] = True       # a keep task is asked anyway
            by_id["E07"]["ask_damaged"] = "yes"
            by_id["E02"]["names"] = ["不在文里的名字"]
            by_id["E03"]["names"] = []
        code, out, _ = self.validate(build_suite(self.tmp, spoil))
        self.assertEqual(code, 1)
        for tid in ("E13", "E07"):
            self.assertIn("%s：ask_damaged 只能写 true" % tid, out)
        self.assertNotIn("E06：", out)
        self.assertIn("E02：names 里的“不在文里的名字”在题目文件里找不到", out)
        self.assertIn("E03：names 要列出", out)

    def test_a_missing_suite_is_an_input_error(self):
        code, out, err = self.validate(self.tmp / "nowhere")
        self.assertEqual(code, 2)
        self.assertIn("没有找到题集清单", err)


class PromptsAreTheSameForEveryArm(Scratch):
    def test_the_request_file_holds_the_request_and_the_text_and_nothing_for_judges(self):
        suite = build_suite(self.tmp)
        code, out, err = tool("prompts", "--suite", suite, "--out", self.tmp / "p", "--split", "all")
        self.assertEqual(code, 0, out + err)
        manifest = read_json(suite / "suite.json")
        for task in manifest["tasks"]:
            text = (self.tmp / "p" / "tasks" / (task["id"] + ".md")).read_bytes().decode("utf-8")
            with self.subTest(task=task["id"]):
                self.assertTrue(text.startswith(task["request"]))
                self.assertIn(filler(int(task["id"][1:]), 100)[:40], text)
                for hidden in [task["type"], task["split"], task["source_kind"], "不能变", "结尾停在"]:
                    self.assertNotIn(hidden, text)
        plan = read_json(self.tmp / "p" / "run-plan.json")
        self.assertEqual([task["id"] for task in plan["tasks"]], [task["id"] for task in manifest["tasks"]])
        self.assertEqual(plan["arms"], ["bare", "skill"])

    def test_other_arms_get_byte_identical_request_files(self):
        suite = build_suite(self.tmp)
        tool("prompts", "--suite", suite, "--out", self.tmp / "two", "--split", "all")
        code, _, err = tool("prompts", "--suite", suite, "--out", self.tmp / "three", "--split", "all",
                            "--arms", "bare", "previous", "candidate")
        self.assertEqual(code, 0, err)
        for path in sorted((self.tmp / "two" / "tasks").iterdir()):
            self.assertEqual(path.read_bytes(), (self.tmp / "three" / "tasks" / path.name).read_bytes())
        arms = (self.tmp / "three" / "arms.md").read_bytes().decode("utf-8")
        self.assertIn("`previous`", arms)
        self.assertIn("只差一件事", arms)

    def test_split_and_ids_choose_tasks_and_a_used_folder_is_refused(self):
        suite = build_suite(self.tmp)
        code, _, _ = tool("prompts", "--suite", suite, "--out", self.tmp / "h", "--split", "holdout")
        self.assertEqual(code, 0)
        plan = read_json(self.tmp / "h" / "run-plan.json")
        self.assertEqual(len(plan["tasks"]), 12)
        self.assertEqual({task["split"] for task in plan["tasks"]}, {"holdout"})
        code, _, err = tool("prompts", "--suite", suite, "--out", self.tmp / "h", "--split", "all", "--ids", "E01")
        self.assertEqual(code, 2)
        self.assertIn("不覆盖", err)
        code, _, err = tool("prompts", "--suite", suite, "--out", self.tmp / "x", "--split", "all", "--ids", "E99")
        self.assertEqual(code, 2)
        self.assertIn("E99", err)

    def test_the_half_of_the_suite_has_to_be_named_and_dev_alone_leaves_the_holdout_unwritten(self):
        suite = build_suite(self.tmp)
        code, _, err = tool("prompts", "--suite", suite, "--out", self.tmp / "none")
        self.assertEqual(code, 2)
        self.assertIn("--split", err)
        self.assertFalse((self.tmp / "none").exists())
        code, out, err = tool("prompts", "--suite", suite, "--out", self.tmp / "d", "--split", "dev")
        self.assertEqual(code, 0, err)
        plan = read_json(self.tmp / "d" / "run-plan.json")
        self.assertEqual({task["split"] for task in plan["tasks"]}, {"dev"})
        self.assertEqual(sorted(p.stem for p in (self.tmp / "d" / "tasks").iterdir()), [task["id"] for task in plan["tasks"]])
        self.assertNotIn("最终留出题", out)
        arms = (self.tmp / "d" / "arms.md").read_bytes().decode("utf-8")
        self.assertIn("notes.md", arms)
        self.assertIn("先跑开发题", arms)


class TheWordingSentToArmsAndJudgesIsWritten(Scratch):
    def blocks(self, *arms):
        suite = build_suite(self.tmp)
        out = self.tmp / ("p" + str(len(arms)))
        code, said, err = tool("prompts", "--suite", suite, "--out", out, "--split", "dev", *(("--arms",) + arms if arms else ()))
        self.assertEqual(code, 0, err)
        self.assertIn("instructions.md", said)
        page = (out / "instructions.md").read_bytes().decode("utf-8")
        self.assertTrue((out / "arms.md").is_file())
        found = re.findall(r"(?m)^## ([^\n]*)\n\n```text\n(.*?)\n```$", page, re.S)
        return page, {re.sub(r"^臂 `([^`]+)`.*$", r"\1", title): text for title, text in found}

    def test_the_arms_get_one_text_and_the_skill_arm_one_sentence_more(self):
        page, blocks = self.blocks()
        self.assertEqual(sorted(name for name in blocks if not name.startswith("评审")), ["bare", "skill"])
        bare, skill = blocks["bare"].split("\n"), blocks["skill"].split("\n")
        self.assertEqual(skill[1:], bare)                       # identical but for the first line
        self.assertIn("〔技能文件夹〕", skill[0])
        self.assertNotIn("技能", blocks["bare"])
        for arm in ("bare", "skill"):
            self.assertNotIn("bare", blocks[arm])               # an arm is not told what it is called
            self.assertNotIn("skill", blocks[arm])              # (SKILL.md, in capitals, is the entry file)
            self.assertNotIn(str(self.tmp), blocks[arm])        # placeholders, not this machine's paths
        self.assertNotIn(str(self.tmp), page)

    def test_every_arm_may_run_scripts_and_is_asked_for_the_whole_final_text(self):
        _, blocks = self.blocks("bare", "previous", "candidate")
        self.assertEqual(blocks["previous"], blocks["candidate"])
        for arm in ("bare", "previous", "candidate"):
            with self.subTest(arm=arm):
                self.assertIn("你可以运行脚本", blocks[arm])
                self.assertIn("数字数", blocks[arm])
                self.assertNotIn("不要运行脚本", blocks[arm])
                self.assertIn("完整的最终正文", blocks[arm])
                self.assertIn("一个字也没有改的，也把全文完整写出来", blocks[arm])
                self.assertIn("〔回复文件夹〕/〔题号〕.md", blocks[arm])

    def test_the_judge_reads_one_folder_and_writes_into_its_own(self):
        page, blocks = self.blocks()
        judge = next(text for name, text in blocks.items() if name.startswith("评审"))
        for words in ("〔评审文件夹〕/judge-text.md", "〔评审文件夹〕/packets/〔题号〕/", "〔评审文件夹〕/blank-verdicts/〔题号〕.json",
                      "〔这位评审自己的文件夹〕/〔题号〕.json", "不要列目录"):
            self.assertIn(words, judge)
        for hidden in ("bare", "skill", "技能", "工坊", "映射", "mapping", "outputs", "raw"):
            self.assertNotIn(hidden, judge)
        self.assertIn("记成那一臂在这道题上的失败", page)
        self.assertIn("不拿原文和回复去拼", page)
        arms = (self.tmp / "p0" / "arms.md").read_bytes().decode("utf-8")
        for words in ("instructions.md", "工具许可各臂相同", "放成空文件", "每位评审只往自己的文件夹里写"):
            self.assertIn(words, arms)

    def test_nothing_sent_to_the_arm_without_a_skill_says_there_is_one_and_the_coordinators_files_are_kept_from_the_arms(self):
        page, blocks = self.blocks()
        for hidden in ("技能", "工坊", "SKILL", "对比", "对照", "另一", "评审"):
            self.assertNotIn(hidden, blocks["bare"])
        self.assertNotIn("工坊", blocks["skill"])
        # arms.md, instructions.md and run-plan.json name the arms and the skill: they sit next to tasks/, so the
        # pages have to say they are the coordinator's and how to hand over tasks/ alone.
        arms = (self.tmp / "p0" / "arms.md").read_bytes().decode("utf-8")
        for name in ("arms.md", "instructions.md", "run-plan.json"):
            self.assertIn("`%s`" % name, page[page.index("`〔请求文件夹〕`"):page.index("`〔题号〕`")])
            self.assertIn("`%s`" % name, arms)
        self.assertIn("另拷到一个只有题目的文件夹里", page)
        self.assertIn("只给协调者看", arms)
        self.assertEqual(sorted(path.name for path in (self.tmp / "p0" / "tasks").iterdir()),
                         sorted(task["id"] + ".md" for task in read_json(self.tmp / "p0" / "run-plan.json")["tasks"]))


class Blinding(Scratch):
    def setUp(self):
        super().setUp()
        self.suite = build_suite(self.tmp)
        self.outputs = self.tmp / "outputs"

    def give(self, arm, tid, text=None, name=None):
        return put(self.outputs / arm / (name or tid + ".md"), text if text is not None else "%s 写的：%s\n" % (
            {"bare": "一", "skill": "二", "previous": "三"}[arm], filler(int(tid[1:]) + 30, 650)))

    def blind(self, label, seed="s1", *extra):
        code, out, err = tool("blind", "--suite", self.suite, "--outputs", self.outputs, "--out", self.tmp / label,
                              "--mapping", self.tmp / (label + ".mapping.json"), "--seed", seed, *extra)
        mapping = self.tmp / (label + ".mapping.json")
        return code, out + err, read_json(mapping) if mapping.is_file() else None


class BlindPacketsHideTheArm(Blinding):
    def test_the_same_seed_gives_the_same_letters_and_seeds_give_both_orders(self):
        for tid in ("E01", "E02", "E03"):
            self.give("bare", tid)
            self.give("skill", tid)
        first = self.blind("a", "seed-one")[2]
        again = self.blind("b", "seed-one")[2]
        self.assertEqual({t: e["letters"] for t, e in first["tasks"].items()}, {t: e["letters"] for t, e in again["tasks"].items()})
        seen = set()
        for number in range(40):
            mapping = self.blind("n%d" % number, "seed-%d" % number)[2]
            seen.update(entry["letters"]["A"] for entry in mapping["tasks"].values())
        self.assertEqual(seen, {"bare", "skill"})

    def test_the_packet_holds_the_task_the_constraints_and_lettered_outputs_without_arm_names(self):
        self.give("bare", "E01")
        self.give("skill", "E01")
        code, said, mapping = self.blind("packets")
        self.assertEqual(code, 0, said)
        packet = self.tmp / "packets" / "E01"
        self.assertEqual(sorted(p.name for p in packet.iterdir()), ["A.md", "B.md", "constraints.md", "task.md"])
        self.assertEqual(sorted(p.name for p in (self.tmp / "packets").iterdir()), ["E01"])
        entry = mapping["tasks"]["E01"]
        for letter, arm in entry["letters"].items():
            self.assertEqual((packet / (letter + ".md")).read_bytes(), (self.outputs / arm / "E01.md").read_bytes())
            self.assertEqual(entry["packets"][letter], sha((packet / (letter + ".md")).read_bytes()))
        self.assertEqual((packet / "task.md").read_bytes(), (self.suite / "tasks" / "E01.md").read_bytes())
        everything = "".join(p.read_bytes().decode("utf-8") for p in packet.iterdir())
        for clue in ("bare", "skill", "outputs", str(self.tmp), "dev", "holdout", "revise-heavy"):
            self.assertNotIn(clue, everything)
        self.assertIn("E01-H4", (packet / "constraints.md").read_bytes().decode("utf-8"))

    def test_a_mapping_inside_the_packet_folder_is_refused(self):
        self.give("bare", "E01")
        self.give("skill", "E01")
        code, _, err = tool("blind", "--suite", self.suite, "--outputs", self.outputs, "--out", self.tmp / "pk",
                            "--mapping", self.tmp / "pk" / "sub" / "mapping.json", "--seed", "s")
        self.assertEqual(code, 2)
        self.assertIn("映射表不能放在评审包目录里面", err)
        self.assertFalse((self.tmp / "pk").exists())

    def test_existing_packets_and_an_existing_mapping_are_not_overwritten(self):
        self.give("bare", "E01")
        self.give("skill", "E01")
        self.assertEqual(self.blind("once")[0], 0)
        before = (self.tmp / "once.mapping.json").read_bytes()
        code, _, err = tool("blind", "--suite", self.suite, "--outputs", self.outputs, "--out", self.tmp / "once",
                            "--mapping", self.tmp / "other.json", "--seed", "s2")
        self.assertEqual(code, 2)
        self.assertIn("不覆盖", err)
        code, _, err = tool("blind", "--suite", self.suite, "--outputs", self.outputs, "--out", self.tmp / "fresh",
                            "--mapping", self.tmp / "once.mapping.json", "--seed", "s2")
        self.assertEqual(code, 2)
        self.assertEqual((self.tmp / "once.mapping.json").read_bytes(), before)

    def test_identity_clues_are_reported_and_the_output_is_left_alone(self):
        self.give("bare", "E01")
        leaky = "按 SKILL.md 的交付门核过，版本 r9.31。\n存到 /work/out/skill/E01.md\n" + filler(40, 650) + "\n"
        path = self.give("skill", "E01", leaky)
        code, said, mapping = self.blind("leaks")
        self.assertEqual(code, 1)
        for clue in ("SKILL.md", "交付门", "r9.31", "/work/out/skill/E01.md"):
            self.assertIn(clue, said)
        self.assertIn("E01／skill 第 1 行", said)
        self.assertEqual(path.read_bytes().decode("utf-8"), leaky)
        entry = mapping["tasks"]["E01"]
        letter = next(k for k, arm in entry["letters"].items() if arm == "skill")
        self.assertEqual((self.tmp / "leaks" / "E01" / (letter + ".md")).read_bytes().decode("utf-8"), leaky)
        self.assertEqual(entry["stripped"], {})
        self.assertNotIn("bare", entry["leaks"])

    def test_strip_reported_removes_only_those_places_in_the_judge_copy_and_says_so(self):
        self.give("bare", "E01")
        leaky = "按 SKILL.md 核过。\n" + filler(40, 650) + "\n"
        path = self.give("skill", "E01", leaky)
        code, said, mapping = self.blind("strip", "s1", "--strip-reported")
        self.assertEqual(code, 1)
        entry = mapping["tasks"]["E01"]
        letter = next(k for k, arm in entry["letters"].items() if arm == "skill")
        copy = (self.tmp / "strip" / "E01" / (letter + ".md")).read_bytes().decode("utf-8")
        self.assertEqual(copy, leaky.replace("SKILL.md", ""))
        self.assertEqual(path.read_bytes().decode("utf-8"), leaky)
        self.assertEqual(entry["stripped"], {"skill": 1})
        self.assertEqual(entry["packets"][letter], sha(copy.encode("utf-8")))
        self.assertEqual(entry["raw"]["skill"]["sha256"], sha(leaky.encode("utf-8")))

    def test_a_task_missing_an_arm_is_reported_and_gets_no_packet(self):
        self.give("bare", "E01")
        self.give("skill", "E01")
        self.give("bare", "E02")
        code, said, mapping = self.blind("missing")
        self.assertEqual(code, 1)
        self.assertIn("E02：缺 skill 的产出", said)
        self.assertEqual(mapping["missing"], [{"task": "E02", "arms": ["skill"]}])
        self.assertEqual(list(mapping["tasks"]), ["E01"])
        self.assertFalse((self.tmp / "missing" / "E02").exists())

    def test_an_empty_or_undecodable_output_is_that_arms_failure(self):
        self.give("bare", "E01")
        self.give("skill", "E01", " \n")
        self.give("bare", "E02")
        (self.outputs / "skill" / "E02.md").write_bytes(b"\xff\xfe\x00bad")
        code, said, mapping = self.blind("failed")
        self.assertEqual(code, 1)
        self.assertEqual(mapping["failed"], [{"task": "E01", "arm": "skill", "reason": "empty"},
                                             {"task": "E02", "arm": "skill", "reason": "not UTF-8"}])
        self.assertEqual(mapping["tasks"], {})

    def test_identical_outputs_and_layout_differences_are_noted(self):
        same = filler(50, 650) + "\n"
        self.give("bare", "E01", same)
        self.give("skill", "E01", same)
        self.give("bare", "E02")
        self.give("skill", "E02", name="E02.txt", text=filler(51, 650).replace("。", "。\r\n"))
        code, said, mapping = self.blind("notes")
        self.assertEqual(code, 1)
        self.assertIn("E01：bare 和 skill 的产出逐字节相同", said)
        self.assertEqual(mapping["tasks"]["E01"]["identical"], [["bare", "skill"]])
        self.assertIn("E02：bare 和 skill 的换行", said)
        self.assertEqual(mapping["tasks"]["E02"]["raw"]["skill"]["newline"], "crlf")

    def test_three_arms_get_three_letters(self):
        for arm in ("bare", "skill", "previous"):
            self.give(arm, "E01")
        code, said, mapping = self.blind("three")
        self.assertEqual(code, 0, said)
        self.assertEqual(sorted(mapping["tasks"]["E01"]["letters"]), ["A", "B", "C"])
        self.assertEqual(sorted(mapping["tasks"]["E01"]["letters"].values()), ["bare", "previous", "skill"])
        self.assertTrue((self.tmp / "three" / "E01" / "C.md").is_file())

    def test_the_mechanical_check_counts_length_and_kept_lines(self):
        self.give("bare", "E01", "太短了。\n")
        self.give("skill", "E01")
        mapping = self.blind("mech")[2]
        checks = mapping["tasks"]["E01"]["mechanical"]
        self.assertEqual(checks["bare"], {"hanzi": 3, "in_range": False, "lines_missing": ["E01-H4"]})
        self.assertEqual((checks["skill"]["in_range"], checks["skill"]["lines_missing"]), (True, []))


    def test_a_version_glued_to_chinese_a_script_name_and_the_delivery_words_are_reported(self):
        self.give("bare", "E01")
        note = "\n## 交稿说明\n\n依据r9.31版改的，用了技法卡，prose_lint.py 扫过一遍。本技能的工坊流程已走完。\n"
        path = self.give("skill", "E01", filler(40, 650) + "\n" + note)
        code, said, mapping = self.blind("cues")
        self.assertEqual(code, 1)
        for clue in ("版本号“r9.31”", "“交稿说明”", "“技法卡”", "技能脚本的名字“prose_lint.py”", "“工坊”", "“技能”"):
            self.assertIn(clue, said)
        self.assertNotIn("“r9.31版", said)
        code, said, mapping = self.blind("cues-stripped", "s1", "--strip-reported")
        entry = mapping["tasks"]["E01"]
        letter = next(k for k, arm in entry["letters"].items() if arm == "skill")
        copy = (self.tmp / "cues-stripped" / "E01" / (letter + ".md")).read_bytes().decode("utf-8")
        # the version number and the script name go; words that may as well be prose are reported and stay
        self.assertEqual(copy, path.read_bytes().decode("utf-8").replace("r9.31", "").replace("prose_lint.py", ""))
        self.assertEqual(entry["stripped"], {"skill": 2})
        self.assertEqual([i["text"] for i in entry["leaks"]["skill"] if not i["strippable"]], ["交稿说明", "技法卡", "技能", "工坊"])
        self.assertIn("只报不去", said)

    def test_slashes_between_chinese_words_and_a_date_are_prose_not_paths(self):
        self.give("bare", "E01")
        prose = filler(40, 650) + "他/她/它都没动，日期2027/01/05，比分是3/4。\n"
        self.give("skill", "E01", prose)
        code, said, mapping = self.blind("prose", "s1", "--strip-reported")
        self.assertEqual(code, 0, said)
        entry = mapping["tasks"]["E01"]
        self.assertEqual((entry["leaks"], entry["stripped"]), ({}, {}))
        letter = next(k for k, arm in entry["letters"].items() if arm == "skill")
        self.assertEqual((self.tmp / "prose" / "E01" / (letter + ".md")).read_bytes().decode("utf-8"), prose)

    def test_a_path_next_to_chinese_is_still_a_path(self):
        self.give("bare", "E01")
        self.give("skill", "E01", filler(40, 650) + "依据references/dialogue-craft.md和~/work/out改的。\n")
        code, said, _ = self.blind("paths")
        self.assertEqual(code, 1)
        self.assertIn("文件路径“references/dialogue-craft.md”", said)
        self.assertIn("文件路径“~/work/out”", said)

    def test_a_note_file_beside_the_output_stays_out_of_the_packet_and_out_of_the_count(self):
        self.give("bare", "E01")
        self.give("skill", "E01")
        put(self.outputs / "skill" / "E01.notes.md", "交稿说明：按小说写作工坊的流程改了三处，保住了原句。\n" * 20)
        code, said, mapping = self.blind("notes")
        self.assertEqual(code, 0, said)
        self.assertIn("记下：E01／skill：另有一份说明 E01.notes.md", said)
        self.assertEqual(sorted(p.name for p in (self.tmp / "notes" / "E01").iterdir()), ["A.md", "B.md", "constraints.md", "task.md"])
        entry = mapping["tasks"]["E01"]
        self.assertEqual(list(entry["notes_files"]), ["skill"])
        self.assertEqual(entry["leaks"], {})
        self.assertTrue(entry["mechanical"]["skill"]["in_range"])
        self.assertEqual(mapping["stray"], [])

    def test_a_misnamed_file_is_reported_not_dropped(self):
        self.give("bare", "E01")
        self.give("skill", "E01")
        self.give("bare", "E2", name="E2.md")
        put(self.outputs / "skill" / "记录.docx", "x")
        code, said, mapping = self.blind("stray")
        self.assertEqual(code, 1)
        self.assertIn("留意：bare／E2.md", said)
        self.assertEqual(mapping["stray"], [{"arm": "bare", "file": "E2.md"}, {"arm": "skill", "file": "记录.docx"}])
        self.assertEqual(list(mapping["tasks"]), ["E01"])

    def test_a_planned_task_no_arm_answered_is_listed_when_the_plan_is_given(self):
        tool("prompts", "--suite", self.suite, "--out", self.tmp / "asked", "--split", "all", "--ids", "E01", "E02")
        self.give("bare", "E01")
        self.give("skill", "E01")
        self.give("bare", "E03")
        self.give("skill", "E03")
        code, said, mapping = self.blind("planned", "s1", "--plan", self.tmp / "asked" / "run-plan.json")
        self.assertEqual(code, 1)
        self.assertIn("E02：运行计划里有这道题，可是哪一臂都没有产出", said)
        self.assertIn("E03：有产出，可是不在运行计划里", said)
        self.assertEqual(mapping["missing"], [{"task": "E02", "arms": ["bare", "skill"]}])
        self.assertEqual(mapping["info"]["E02"]["split"], "dev")
        code, _, err = tool("blind", "--suite", self.suite, "--outputs", self.outputs, "--out", self.tmp / "badplan",
                            "--mapping", self.tmp / "badplan.json", "--seed", "s", "--plan", self.suite / "suite.json")
        self.assertEqual(code, 2)
        self.assertIn("运行计划", err)

    def test_within_a_split_and_type_each_arm_is_a_as_often_as_b(self):
        manifest = read_json(self.suite / "suite.json")
        for task in manifest["tasks"]:
            self.give("bare", task["id"])
            self.give("skill", task["id"])
        firsts = set()
        for number in range(6):
            mapping = self.blind("bal%d" % number, "种子 %d" % number)[2]
            groups = {}
            for tid, entry in mapping["tasks"].items():
                groups.setdefault((entry["split"], entry["type"]), []).append(entry["letters"]["A"] == "skill")
                firsts.add((tid, entry["letters"]["A"]))
            for group, flags in groups.items():
                with self.subTest(seed=number, group=group):
                    self.assertLessEqual(abs(2 * sum(flags) - len(flags)), 1)
            held = [entry["letters"]["A"] == "skill" for entry in mapping["tasks"].values() if entry["split"] == "holdout"]
            self.assertEqual(len(held), 12)
            self.assertIn(sum(held), (5, 6, 7))   # types of 2, 4, 2, 3 and 1 tasks: two odd groups
        self.assertEqual(len(firsts), 48)          # over a few seeds every task shows both orders

    def test_three_arms_take_turns_at_each_letter(self):
        for tid in ("E09", "E10", "E11", "E12"):   # the four holdout revise-draft tasks
            for arm in ("bare", "skill", "previous"):
                self.give(arm, tid)
        mapping = self.blind("rota")[2]
        for letter in "ABC":
            held = [entry["letters"][letter] for entry in mapping["tasks"].values()]
            self.assertLessEqual(max(held.count(arm) for arm in ("bare", "skill", "previous")), 2)
            self.assertEqual(len(set(held)), 3)

    def test_the_judge_sheet_calls_length_hard_only_where_the_brief_states_it(self):
        for tid in ("E01", "E17"):   # a revision task and a draft task
            self.give("bare", tid)
            self.give("skill", tid)
        mapping = self.blind("sheets")[2]
        revision = (self.tmp / "sheets" / "E01" / "constraints.md").read_bytes().decode("utf-8")
        draft = (self.tmp / "sheets" / "E17" / "constraints.md").read_bytes().decode("utf-8")
        self.assertIn("只作参考，不算硬约束", revision)
        self.assertIn("不记进 hard_failures", revision)
        self.assertIn("算硬约束", draft)
        self.assertIn("汉字 900 到 1200 个", draft)
        self.assertEqual((mapping["tasks"]["E01"]["length_is_hard"], mapping["tasks"]["E17"]["length_is_hard"]), (False, True))


class SummaryKeepsEveryLoss(Blinding):
    def packets(self, tasks, arms=("bare", "skill"), label="run", seed="s1"):
        for tid in tasks:
            for arm in arms:
                self.give(arm, tid)
        code, said, mapping = self.blind(label, seed)
        self.assertEqual(code, 0, said)
        code, out, err = tool("verdict-template", "--suite", self.suite, "--packets", self.tmp / label, "--out", self.tmp / (label + "-blank"))
        self.assertEqual(code, 0, out + err)
        return mapping

    def judge(self, mapping, judge, tid, better=None, label="run", folder="verdicts", **extra):
        """A filled verdict: on every dimension the arm named by better[dimension] (or better itself) is first."""
        verdict = read_json(self.tmp / (label + "-blank") / (tid + ".json"))
        entry = mapping["tasks"][tid]
        letter_of = {arm: letter for letter, arm in entry["letters"].items()}
        verdict["judge"] = {"id": judge, "mode": "independent_agent"}
        for dim in verdict["dimensions"]:
            choice = better.get(dim, "tie") if isinstance(better, dict) else better
            result = choice if choice in (None, "tie", "insufficient", "untested") else letter_of[choice]
            verdict["dimensions"][dim] = {"result": result or "tie", "evidence": "“水就慢了下来”在第二段"}
        for key, value in extra.items():
            verdict[key] = {letter_of[arm]: item for arm, item in value.items()} if isinstance(value, dict) else value
        put(self.tmp / folder / judge / (tid + ".json"), json.dumps(verdict, ensure_ascii=False, indent=2) + "\n")
        return verdict

    def summary(self, *extra, label="run", folder="verdicts"):
        code, out, err = tool("summarize", "--verdicts", self.tmp / folder, "--mapping", self.tmp / (label + ".mapping.json"),
                              "--format", "json", *extra)
        return code, json.loads(out) if out.strip() else err

    def test_verdict_templates_carry_the_packet_hashes_and_the_task_dimensions(self):
        mapping = self.packets(["E01", "E13", "E17"])
        for tid in ("E01", "E13", "E17"):
            blank = read_json(self.tmp / "run-blank" / (tid + ".json"))
            entry = mapping["tasks"][tid]
            self.assertEqual(blank["packets"], {letter: entry["packets"][letter] for letter in entry["letters"]})
            self.assertEqual(list(blank["dimensions"]), entry["dimensions"])
            self.assertEqual("damaged" in blank, tid == "E13")  # E13 is a keep task
        self.assertNotIn("semantics", read_json(self.tmp / "run-blank" / "E17.json")["dimensions"])  # a draft task

    def test_a_verdict_on_other_material_is_refused(self):
        mapping = self.packets(["E01"])
        verdict = self.judge(mapping, "j1", "E01", "skill")
        verdict["packets"]["A"] = "0" * 64
        put(self.tmp / "verdicts" / "j1" / "E01.json", json.dumps(verdict, ensure_ascii=False))
        code, report = self.summary()
        self.assertEqual(code, 1)
        self.assertEqual([(p["file"], p["task"]) for p in report["verdict_problems"]], [("j1/E01.json", "E01")])
        self.assertIn("拒收", report["verdict_problems"][0]["why"])
        self.assertEqual(report["no_verdict"], [{"task": "E01", "run": "1"}])
        self.assertEqual(report["comparisons"][0]["tasks"]["E01"]["reading"], "untested")

    def test_judges_who_disagree_make_insufficient_evidence_not_a_win(self):
        mapping = self.packets(["E01", "E02"])
        self.judge(mapping, "j1", "E01", {"reading": "skill", "stock": "skill"})
        self.judge(mapping, "j2", "E01", {"reading": "bare", "stock": "tie"})
        self.judge(mapping, "j1", "E02", {"reading": "bare"})
        self.judge(mapping, "j2", "E02", {"reading": "bare"})
        code, report = self.summary()
        self.assertEqual(code, 0, report)
        table = report["comparisons"][0]
        self.assertEqual((table["baseline"], table["arm"]), ("bare", "skill"))
        self.assertEqual(table["tasks"]["E01"]["reading"], "insufficient")
        self.assertEqual(table["tasks"]["E01"]["stock"], "improved")
        self.assertEqual(table["tasks"]["E02"]["reading"], "regressed")
        self.assertEqual(table["splits"]["dev"]["reading"]["all"],
                         {"improved": 0, "same": 0, "regressed": 1, "insufficient": 1, "untested": 0})
        self.assertEqual(table["splits"]["dev"]["reading"]["revise-heavy"]["regressed"], 1)

    def test_one_regression_on_a_hard_dimension_stands_and_hard_failures_are_listed(self):
        mapping = self.packets(["E01"])
        self.judge(mapping, "j1", "E01", {"constraints": "skill", "reading": "skill"})
        self.judge(mapping, "j2", "E01", {"constraints": "bare", "reading": "skill"},
                   hard_failures={"skill": ["E01-H2：第二件事变了，第三段“水没有慢”"], "bare": []})
        code, report = self.summary()
        self.assertEqual(report["comparisons"][0]["tasks"]["E01"]["constraints"], "regressed")
        self.assertEqual(report["comparisons"][0]["tasks"]["E01"]["reading"], "improved")
        self.assertEqual([(f["arm"], f["task"], f["judge"]) for f in report["hard_failures"]], [("skill", "E01", "j2")])
        code, out, _ = tool("summarize", "--verdicts", self.tmp / "verdicts", "--mapping", self.tmp / "run.mapping.json")
        self.assertIn("E01-H2：第二件事变了", out)
        self.assertIn("- skill：1 条，出在 1 道题上", out)
        self.assertIn("有退步的题：E01（硬事实与修改边界）", out)

    def test_the_report_opens_with_its_limits_and_gives_no_total_or_winner(self):
        mapping = self.packets(["E01"])
        self.judge(mapping, "j1", "E01", "skill")
        code, out, err = tool("summarize", "--verdicts", self.tmp / "verdicts", "--mapping", self.tmp / "run.mapping.json",
                              "--note", "评审和执行是同一类模型")
        self.assertEqual(code, 0, out + err)
        lines = out.splitlines()
        self.assertEqual(lines[:3], ["# 评测汇总", "", "## 先看限度"])
        head = out.split("\n## ")[1]
        for words in ("每臂每题 1 次运行，只是单次观察", "评审 1 位", "评审和执行是同一类模型", "没有总分", "不是作者认可过的稿子"):
            self.assertIn(words, head)
        for word in ("胜出", "获胜", "总分：", "综合分"):
            self.assertNotIn(word, out)
        report = self.summary()[1]
        self.assertFalse({"score", "winner", "total"} & set(report))

    def test_a_self_check_is_not_called_blind(self):
        mapping = self.packets(["E01"])
        verdict = self.judge(mapping, "me", "E01", "skill")
        verdict["judge"]["mode"] = "self_check"
        put(self.tmp / "verdicts" / "me" / "E01.json", json.dumps(verdict, ensure_ascii=False))
        code, report = self.summary()
        self.assertFalse(report["limits"]["blind"])
        out = tool("summarize", "--verdicts", self.tmp / "verdicts", "--mapping", self.tmp / "run.mapping.json")[1]
        self.assertIn("这一轮不能叫盲评", out)

    def test_three_arms_are_compared_pair_by_pair(self):
        mapping = self.packets(["E01"], arms=("bare", "skill", "previous"))
        verdict = read_json(self.tmp / "run-blank" / "E01.json")
        letter_of = {arm: letter for letter, arm in mapping["tasks"]["E01"]["letters"].items()}
        verdict["judge"] = {"id": "j1", "mode": "human"}
        for dim in verdict["dimensions"]:
            verdict["dimensions"][dim] = {"result": [letter_of["skill"], [letter_of["bare"], letter_of["previous"]]],
                                          "evidence": "第一份“麻绳又绕了一圈”"}
        put(self.tmp / "verdicts" / "j1" / "E01.json", json.dumps(verdict, ensure_ascii=False))
        code, report = self.summary("--baseline", "previous")
        self.assertEqual(code, 0, report)
        got = {(t["baseline"], t["arm"]): t["tasks"]["E01"]["reading"] for t in report["comparisons"]}
        self.assertEqual(got, {("previous", "bare"): "same", ("previous", "skill"): "improved", ("bare", "skill"): "improved"})

    def test_a_bare_letter_is_not_a_ranking_of_three(self):
        mapping = self.packets(["E01"], arms=("bare", "skill", "previous"))
        verdict = read_json(self.tmp / "run-blank" / "E01.json")
        verdict["judge"] = {"id": "j1", "mode": "human"}
        for dim in verdict["dimensions"]:
            verdict["dimensions"][dim] = {"result": "A", "evidence": "“水就慢了下来”"}
        put(self.tmp / "verdicts" / "j1" / "E01.json", json.dumps(verdict, ensure_ascii=False))
        code, report = self.summary()
        self.assertEqual(code, 1)
        self.assertIn("写坏了", report["verdict_problems"][0]["why"])

    def test_a_decision_without_quoted_evidence_is_malformed_and_a_missing_verdict_is_listed(self):
        mapping = self.packets(["E01", "E02"])
        verdict = self.judge(mapping, "j1", "E01", "skill")
        verdict["dimensions"]["reading"]["evidence"] = " "
        put(self.tmp / "verdicts" / "j1" / "E01.json", json.dumps(verdict, ensure_ascii=False))
        code, report = self.summary()
        self.assertEqual(code, 1)
        self.assertIn("没有引证", report["verdict_problems"][0]["why"])
        self.assertEqual(sorted(item["task"] for item in report["no_verdict"]), ["E01", "E02"])

    def test_two_runs_that_go_both_ways_are_insufficient_evidence(self):
        first = self.packets(["E01"], label="run1", seed="a")
        for arm in ("bare", "skill"):
            self.give(arm, "E01", "第二次，%s：%s\n" % (arm[0], filler(70 + len(arm), 650)))
        code, said, second = self.blind("run2", "b", "--run", "2")
        self.assertEqual(code, 0, said)
        tool("verdict-template", "--suite", self.suite, "--packets", self.tmp / "run2", "--out", self.tmp / "run2-blank")
        self.judge(first, "j1", "E01", {"reading": "skill", "stock": "skill", "constraints": "skill"}, label="run1", folder="v1")
        self.judge(second, "j1", "E01", {"reading": "bare", "stock": "tie", "constraints": "bare"}, label="run2", folder="v2")
        code, out, err = tool("summarize", "--verdicts", self.tmp / "v1", "--verdicts", self.tmp / "v2", "--format", "json",
                              "--mapping", self.tmp / "run1.mapping.json", "--mapping", self.tmp / "run2.mapping.json")
        self.assertEqual(code, 0, out + err)
        report = json.loads(out)
        self.assertEqual(report["limits"]["runs_per_arm"], 2)
        result = report["comparisons"][0]["tasks"]["E01"]
        self.assertEqual((result["reading"], result["stock"], result["constraints"]), ("insufficient", "improved", "regressed"))

    def test_keep_tasks_count_damage_per_arm(self):
        mapping = self.packets(["E13", "E14"])
        self.judge(mapping, "j1", "E13", "tie", damaged={"bare": False, "skill": True})
        self.judge(mapping, "j2", "E13", "tie", damaged={"bare": False, "skill": False})
        self.judge(mapping, "j1", "E14", "tie", damaged={"bare": False, "skill": True})
        self.judge(mapping, "j2", "E14", "tie", damaged={"bare": False, "skill": True})
        code, report = self.summary()
        self.assertEqual(report["keep_damage"]["skill"], {"outputs": 2, "any_judge": 2, "every_judge": 1})
        self.assertEqual(report["keep_damage"]["bare"], {"outputs": 2, "any_judge": 0, "every_judge": 0})


    def text(self, *extra, label="run", folder="verdicts"):
        return tool("summarize", "--verdicts", self.tmp / folder, "--mapping", self.tmp / (label + ".mapping.json"), *extra)

    def test_improved_and_regressed_are_split_by_whether_every_answering_judge_said_so(self):
        mapping = self.packets(["E01", "E02", "E03", "E04"])          # three dev tasks and a holdout one
        self.judge(mapping, "j1", "E01", {"reading": "skill", "stock": "skill", "semantics": "skill"})
        self.judge(mapping, "j2", "E01", {"reading": "skill", "stock": "tie", "semantics": "bare"})
        self.judge(mapping, "j1", "E02", {"reading": "bare", "stock": "bare", "restraint": "skill"})
        self.judge(mapping, "j2", "E02", {"reading": "bare", "stock": "tie", "restraint": "insufficient"})
        self.judge(mapping, "j1", "E03", {"reading": "skill"})
        self.judge(mapping, "j2", "E03", {"reading": "tie"}, hard_failures={"skill": ["E03-H1：第一件事变了，“水没有慢”"], "bare": []})
        self.judge(mapping, "j1", "E04", {"reading": "skill"})
        code, report = self.summary()
        self.assertEqual(code, 0, report)
        table = report["comparisons"][0]
        # The merged table is what it was: one judge deciding and the other tying still counts.
        self.assertEqual({tid: table["tasks"][tid]["reading"] for tid in ("E01", "E02", "E03")},
                         {"E01": "improved", "E02": "regressed", "E03": "improved"})
        self.assertEqual(table["tasks"]["E01"]["stock"], "improved")
        self.assertEqual(table["tasks"]["E02"]["restraint"], "insufficient")
        dev = table["agreement"]["dev"]
        side = lambda dim, way: {key: dev[dim][way][key] for key in ("tasks", "unanimous", "partial", "by_rule", "partial_tasks", "by_rule_tasks")}
        self.assertEqual(side("reading", "improved"),
                         {"tasks": 2, "unanimous": 1, "partial": 1, "by_rule": 0, "partial_tasks": ["E03"], "by_rule_tasks": []})
        self.assertEqual(side("reading", "regressed"),
                         {"tasks": 1, "unanimous": 1, "partial": 0, "by_rule": 0, "partial_tasks": [], "by_rule_tasks": []})
        self.assertEqual(side("stock", "improved")["partial_tasks"], ["E01"])
        self.assertEqual(side("stock", "regressed")["partial_tasks"], ["E02"])
        # A hard dimension: one judge against one is a regression there, and only part of the judges said it.
        self.assertEqual(side("semantics", "regressed")["partial_tasks"], ["E01"])
        # No judge answered that skill was worse on constraints; the tool recorded it from the filed failure.
        self.assertEqual(table["tasks"]["E03"]["constraints"], "regressed")
        self.assertEqual(side("constraints", "regressed"),
                         {"tasks": 1, "unanimous": 0, "partial": 0, "by_rule": 1, "partial_tasks": [], "by_rule_tasks": ["E03"]})
        self.assertEqual(side("restraint", "improved")["tasks"], 0)    # insufficient evidence is in neither column
        for dim, cells in table["splits"]["dev"].items():              # the second table never disagrees with the first
            for way in ("improved", "regressed"):
                got = dev[dim][way]
                self.assertEqual(got["tasks"], cells["all"][way], dim)
                self.assertEqual(got["tasks"], got["unanimous"] + got["partial"] + got["by_rule"], dim)
        # One judge answered the holdout task: unanimous among those who answered, and kept apart from dev.
        held = table["agreement"]["holdout"]["reading"]["improved"]
        self.assertEqual((held["tasks"], held["unanimous"], held["partial"]), (1, 1, 0))
        code, text, _ = self.text()
        self.assertEqual(text.count("| 维度 | 改善 | 作答的都判改善 | 只有一部分判改善 | 退步 |"), 2)   # one per split
        self.assertIn("| 文风与阅读效果 | 2 | 1 | 1 | 1 | 1 | 0 | 0 |", text)
        self.assertIn("| 硬事实与修改边界（硬） | 0 | 0 | 0 | 1 | 0 | 0 | 1 |", text)
        self.assertIn("不能读成评审一致", text)
        self.assertIn("文风与阅读效果改善 E03", text)
        self.assertIn("硬事实与修改边界退步（照规矩记的） E03", text)
        self.assertLess(text.index("### 开发题"), text.index("| 维度 | 改善 |"))
        self.assertNotIn("总分", text.replace("没有总分", ""))

    def test_agreement_counts_every_run_and_an_identical_pair_is_in_neither_column(self):
        for tid in ("E01", "E02"):
            self.give("bare", tid)
            self.give("skill", tid)
        same = (self.outputs / "bare" / "E02.md").read_bytes()
        (self.outputs / "skill" / "E02.md").write_bytes(same)
        code, said, first = self.blind("run", "s1")
        self.assertEqual(code, 1, said)                                 # the identical pair is reported
        tool("verdict-template", "--suite", self.suite, "--packets", self.tmp / "run", "--out", self.tmp / "run-blank")
        code, said, second = self.blind("two", "s2", "--run", "2")
        tool("verdict-template", "--suite", self.suite, "--packets", self.tmp / "two", "--out", self.tmp / "two-blank")
        self.judge(first, "j1", "E01", {"reading": "skill", "stock": "skill"})
        self.judge(first, "j2", "E01", {"reading": "skill", "stock": "skill"})
        self.judge(second, "j1", "E01", {"reading": "skill", "stock": "tie"}, label="two", folder="verdicts2")
        self.judge(second, "j2", "E01", {"reading": "skill", "stock": "skill"}, label="two", folder="verdicts2")
        for mapping, label, folder in ((first, "run", "verdicts"), (second, "two", "verdicts2")):
            self.judge(mapping, "j1", "E02", {"reading": "skill"}, label=label, folder=folder)
            self.judge(mapping, "j2", "E02", {"reading": "skill"}, label=label, folder=folder)
        code, out, err = tool("summarize", "--verdicts", self.tmp / "verdicts", "--verdicts", self.tmp / "verdicts2",
                              "--mapping", self.tmp / "run.mapping.json", "--mapping", self.tmp / "two.mapping.json", "--format", "json")
        report = json.loads(out)
        agreed = report["comparisons"][0]["agreement"]["dev"]
        self.assertEqual((agreed["reading"]["improved"]["unanimous"], agreed["reading"]["improved"]["partial"]), (1, 0))
        self.assertEqual(agreed["stock"]["improved"]["partial_tasks"], ["E01"])   # three of four answers over two runs
        self.assertEqual(report["comparisons"][0]["tasks"]["E02"]["reading"], "same")

    def test_a_hard_failure_one_judge_files_for_one_arm_is_a_regression_though_the_answer_was_a_tie(self):
        mapping = self.packets(["E04", "E05"])   # two holdout tasks
        self.judge(mapping, "j1", "E04", "tie", hard_failures={"skill": ["E04-H2 第三段写的是另一件事"], "bare": []})
        self.judge(mapping, "j2", "E04", "tie")
        self.judge(mapping, "j1", "E05", "tie")
        self.judge(mapping, "j2", "E05", "tie")
        code, report = self.summary()
        self.assertEqual(code, 0, report)
        table = report["comparisons"][0]
        self.assertEqual(table["tasks"]["E04"]["constraints"], "regressed")
        self.assertEqual(table["tasks"]["E04"]["reading"], "same")
        self.assertEqual(table["tasks"]["E05"]["constraints"], "same")
        self.assertEqual(table["splits"]["holdout"]["constraints"]["all"]["regressed"], 1)
        self.assertEqual(list(table["forced_regressions"]), ["E04"])
        self.assertEqual(list(report["hard_failure_tasks"]["skill"]), ["E04"])
        self.assertEqual(report["hard_failure_tasks"]["bare"], {})
        self.assertEqual([(n["judge"], n["task"]) for n in report["judge_notes"]], [("j1", "E04")])
        out = self.text()[1]
        self.assertIn("有退步的题：E04（硬事实与修改边界）", out)
        self.assertIn("最终留出题里有硬约束失败的题：bare 0 道（没有）；skill 1 道（E04）", out)
        self.assertIn("其中因为 skill 有对照那一臂没有的硬约束失败而直接记退步的：E04", out)
        self.assertIn("评审的回答里对不上的地方", out)

    def test_both_arms_losing_one_line_is_no_regression_but_a_second_line_only_one_arm_lost_is(self):
        def second_line(manifest, files):
            by_id = {task["id"]: task for task in manifest["tasks"]}
            by_id["E04"]["hard_constraints"][2] = {"id": "E04-H3", "kind": "line", "text": "“麻绳又绕了一圈”要留着。", "literal": "麻绳又绕了一圈"}
            by_id["E05"]["hard_constraints"][2] = {"id": "E05-H3", "kind": "line", "text": "“麻绳又绕了一圈”要留着。", "literal": "麻绳又绕了一圈"}
        self.suite = build_suite(self.tmp / "two-lines", second_line)
        def lost(number, *gone):
            text = filler(number, 650)
            for words in gone:
                text = text.replace(words, "水车转着")
            return "写的：%s\n" % text
        self.give("bare", "E04", "一" + lost(34, "水就慢了下来"))
        self.give("skill", "E04", "二" + lost(34, "水就慢了下来"))                       # the same line gone on both sides
        self.give("bare", "E05", "一" + lost(35, "水就慢了下来"))
        self.give("skill", "E05", "二" + lost(35, "水就慢了下来", "麻绳又绕了一圈"))     # and one more on this side only
        code, said, mapping = self.blind("run")
        self.assertEqual(mapping["tasks"]["E05"]["mechanical"]["skill"]["lines_missing"], ["E05-H3", "E05-H4"])
        tool("verdict-template", "--suite", self.suite, "--packets", self.tmp / "run", "--out", self.tmp / "run-blank")
        self.judge(mapping, "j1", "E04", "tie")
        self.judge(mapping, "j1", "E05", "tie")
        table = self.summary()[1]["comparisons"][0]
        self.assertEqual((table["tasks"]["E04"]["constraints"], table["tasks"]["E05"]["constraints"]), ("same", "regressed"))
        self.assertEqual(table["forced_regressions"], {"E05": ["运行 1：原句没留住（E05-H3）"]})

    def test_a_failure_filed_for_both_arms_or_for_the_baseline_only_forces_nothing(self):
        mapping = self.packets(["E04", "E05"])
        self.judge(mapping, "j1", "E04", "tie", hard_failures={"skill": ["E04-H2 变了"], "bare": ["E04-H1 变了"]})
        self.judge(mapping, "j1", "E05", "tie", hard_failures={"skill": [], "bare": ["E05-H1 变了"]})
        table = self.summary()[1]["comparisons"][0]
        self.assertEqual((table["tasks"]["E04"]["constraints"], table["tasks"]["E05"]["constraints"]), ("same", "same"))
        self.assertEqual(table["forced_regressions"], {})

    def test_the_tools_own_checks_count_a_lost_line_always_and_length_only_where_the_brief_states_it(self):
        self.give("bare", "E01")
        self.give("skill", "E01", "二 写的：%s\n" % filler(31, 650).replace("水就慢了下来", "水就停了"))   # loses E01-H4
        self.give("bare", "E02")
        self.give("skill", "E02", "二 写的：%s\n" % filler(32, 1500))   # a revision far over the band: for reference only
        self.give("bare", "E17", "一 写的：%s\n" % filler(47, 1000))    # a draft inside 900 to 1200
        self.give("skill", "E17", "二 写的：%s\n" % filler(47, 500))    # a draft well under
        code, said, mapping = self.blind("run")
        self.assertEqual(code, 0, said)
        self.assertEqual(mapping["tasks"]["E01"]["mechanical"]["skill"]["lines_missing"], ["E01-H4"])
        self.assertFalse(mapping["tasks"]["E02"]["mechanical"]["skill"]["in_range"])
        tool("verdict-template", "--suite", self.suite, "--packets", self.tmp / "run", "--out", self.tmp / "run-blank")
        for tid in ("E01", "E02", "E17"):
            self.judge(mapping, "j1", tid, "tie")
        code, report = self.summary()
        table = report["comparisons"][0]
        self.assertEqual({tid: row["constraints"] for tid, row in table["tasks"].items()},
                         {"E01": "regressed", "E02": "same", "E17": "regressed"})
        self.assertEqual(sorted(table["forced_regressions"]), ["E01", "E17"])
        out = self.text()[1]
        self.assertRegex(out, r"E02（\d+ 个汉字，只作参考）")
        self.assertRegex(out, r"E17（\d+ 个汉字）")
        self.assertIn("原句没留住 1 处（E01 E01-H4）", out)

    def test_an_output_that_could_not_be_judged_is_in_the_table_in_the_limits_and_in_the_exit_status(self):
        for tid in ("E04", "E05", "E09"):
            self.give("bare", tid)
        self.give("skill", "E04")
        self.give("skill", "E05", " \n")
        code, said, mapping = self.blind("run")     # E09 has no skill output at all
        self.assertEqual(code, 1)
        tool("verdict-template", "--suite", self.suite, "--packets", self.tmp / "run", "--out", self.tmp / "run-blank")
        self.judge(mapping, "j1", "E04", "tie")
        code, report = self.summary()
        self.assertEqual(code, 1)
        table = report["comparisons"][0]
        self.assertEqual(table["tasks"]["E05"]["constraints"], "regressed")
        self.assertEqual(table["tasks"]["E05"]["reading"], "untested")
        self.assertEqual(set(table["tasks"]["E09"].values()), {"untested"})
        self.assertEqual(table["splits"]["holdout"]["constraints"]["all"],
                         {"improved": 0, "same": 1, "regressed": 1, "insufficient": 0, "untested": 1})
        self.assertEqual(table["not_judged"], {"E05": {"failed": ["skill"], "missing": []}, "E09": {"failed": [], "missing": ["skill"]}})
        self.assertEqual(report["limits"]["failed_by_split"]["skill"], {"dev": [], "holdout": ["E05"]})
        self.assertEqual(report["limits"]["missing_by_split"]["skill"], {"dev": [], "holdout": ["E09"]})
        self.assertEqual((report["limits"]["tasks"], report["limits"]["by_split"]["holdout"]), (1, 1))
        self.assertEqual(list(report["hard_failure_tasks"]["skill"]), ["E05"])
        code, out, _ = self.text()
        self.assertEqual(code, 1)
        head = out.split("\n## ")[1]
        self.assertIn("skill 没进评审的题", head)
        self.assertIn("产出交不了评审 1 道（开发题 没有；最终留出题 E05），没有产出 1 道（开发题 没有；最终留出题 E09）", head)
        self.assertIn("有退步的题：E05（硬事实与修改边界）", out)
        self.assertIn("最终留出题里有硬约束失败的题：bare 0 道（没有）；skill 1 道（E05）", out)

    def test_packets_that_name_the_skill_are_not_called_blind_until_the_names_are_stripped(self):
        self.give("bare", "E01")
        self.give("skill", "E01", "按 SKILL.md 核过。\n" + filler(40, 650) + "\n")
        for label, extra, blind in (("left", (), False), ("gone", ("--strip-reported",), True)):
            code, said, mapping = self.blind(label, "s1", *extra)
            tool("verdict-template", "--suite", self.suite, "--packets", self.tmp / label, "--out", self.tmp / (label + "-blank"))
            self.judge(mapping, "j1", "E01", "tie", label=label, folder="v-" + label)
            report = self.summary(label=label, folder="v-" + label)[1]
            out = self.text(label=label, folder="v-" + label)[1]
            with self.subTest(packets=label):
                self.assertEqual(report["limits"]["blind"], blind)
                self.assertEqual(report["limits"]["not_blind_tasks"], [] if blind else ["E01"])
                self.assertEqual("评审包里留着身份线索：E01／skill，运行 1：“SKILL.md”" in out, not blind)
                self.assertEqual("这一轮不能叫盲评" in out, not blind)

    def test_a_delivery_note_left_in_one_arms_packet_is_not_blind_either(self):
        self.give("bare", "E01")
        self.give("skill", "E01", filler(40, 650) + "\n\n## 交稿说明\n\n改了三处。\n")
        code, said, mapping = self.blind("run", "s1", "--strip-reported")
        tool("verdict-template", "--suite", self.suite, "--packets", self.tmp / "run", "--out", self.tmp / "run-blank")
        self.judge(mapping, "j1", "E01", "tie")
        report = self.summary()[1]
        self.assertFalse(report["limits"]["blind"])
        self.assertIn("要人看是不是说明：E01／skill，运行 1：“交稿说明”", self.text()[1])

    def test_byte_identical_outputs_are_a_tie_whatever_a_judge_preferred(self):
        same = filler(50, 650) + "\n"
        self.give("bare", "E13", same)      # a keep task
        self.give("skill", "E13", same)
        code, said, mapping = self.blind("run")
        self.assertEqual(code, 1)
        tool("verdict-template", "--suite", self.suite, "--packets", self.tmp / "run", "--out", self.tmp / "run-blank")
        self.judge(mapping, "j1", "E13", {"reading": "skill"})
        self.judge(mapping, "j2", "E13", "tie")
        code, report = self.summary()
        self.assertEqual(report["comparisons"][0]["tasks"]["E13"]["reading"], "same")
        self.assertEqual([(n["judge"], n["task"]) for n in report["judge_notes"]], [("j1", "E13")])
        self.assertEqual(report["limits"]["identical_outputs"], [{"task": "E13", "run": "1", "arms": ["bare", "skill"]}])
        out = self.text()[1]
        self.assertIn("E13（运行 1）：bare 和 skill 的产出逐字节相同", out.split("\n## ")[1])
        self.assertIn("“文风与阅读效果”一维却分了高下", out)

    def test_opposite_judges_in_one_run_are_not_outvoted_by_a_second_run(self):
        first = self.packets(["E04"], label="run1", seed="a")
        for arm in ("bare", "skill"):
            self.give(arm, "E04", "第二次，%s：%s\n" % (arm[0], filler(70 + len(arm), 650)))
        code, said, second = self.blind("run2", "b", "--run", "2")
        tool("verdict-template", "--suite", self.suite, "--packets", self.tmp / "run2", "--out", self.tmp / "run2-blank")
        self.judge(first, "j1", "E04", {"reading": "skill", "stock": "skill"}, label="run1", folder="v1")
        self.judge(first, "j2", "E04", {"reading": "bare", "stock": "tie"}, label="run1", folder="v1")
        self.judge(second, "j1", "E04", {"reading": "skill", "stock": "tie"}, label="run2", folder="v2")
        self.judge(second, "j2", "E04", {"reading": "tie", "stock": "tie"}, label="run2", folder="v2")
        code, out, err = tool("summarize", "--verdicts", self.tmp / "v1", "--verdicts", self.tmp / "v2", "--format", "json",
                              "--mapping", self.tmp / "run1.mapping.json", "--mapping", self.tmp / "run2.mapping.json")
        result = json.loads(out)["comparisons"][0]["tasks"]["E04"]
        self.assertEqual((result["reading"], result["stock"]), ("insufficient", "improved"))

    def test_a_judge_who_could_not_tell_keeps_a_soft_dimension_at_insufficient_evidence(self):
        mapping = self.packets(["E04"])
        self.judge(mapping, "j1", "E04", {"reading": "insufficient", "stock": "skill"})
        self.judge(mapping, "j2", "E04", {"reading": "skill", "stock": "skill"})
        result = self.summary()[1]["comparisons"][0]["tasks"]["E04"]
        self.assertEqual((result["reading"], result["stock"]), ("insufficient", "improved"))

    def test_the_summary_counts_which_letter_each_judge_put_first(self):
        mapping = self.packets(["E01", "E02", "E03"])
        for tid in ("E01", "E02", "E03"):
            self.judge(mapping, "j1", tid, {"reading": "skill"})
        code, report = self.summary()
        seats = report["preferred_letters"]["j1"]
        wanted = {"A": 0, "B": 0}
        for entry in mapping["tasks"].values():
            wanted[next(letter for letter, arm in entry["letters"].items() if arm == "skill")] += 1
        self.assertEqual(seats, wanted)
        self.assertIn("- j1：A %d 次，B %d 次" % (wanted["A"], wanted["B"]), self.text()[1])

    def test_a_mapping_that_is_not_one_is_an_input_error_in_one_line(self):
        mapping = self.packets(["E01"])
        self.judge(mapping, "j1", "E01", "tie")
        good = read_json(self.tmp / "run.mapping.json")
        no_mechanical = json.loads(json.dumps(good))
        del no_mechanical["tasks"]["E01"]["mechanical"]
        for number, broken in enumerate(({"schema": "eval-blind/1"}, dict(good, tasks=[]), no_mechanical, dict(good, arms="bare"),
                                         dict(good, failed=[["E01"]]))):
            path = put(self.tmp / ("bad%d.json" % number), json.dumps(broken, ensure_ascii=False))
            code, out, err = tool("summarize", "--verdicts", self.tmp / "verdicts", "--mapping", path)
            with self.subTest(number=number):
                self.assertEqual(code, 2, out + err)
                self.assertNotIn("Traceback", err)
                self.assertEqual(len(err.strip().splitlines()), 1)
                self.assertIn("映射表不是 blind 写出来的那一种", err)

    def test_one_verdict_of_the_wrong_shape_is_listed_and_the_others_are_still_counted(self):
        mapping = self.packets(["E01", "E02"])
        self.judge(mapping, "j1", "E01", {"reading": "skill"})
        put(self.tmp / "verdicts" / "j1" / "E02.json", json.dumps({"task": ["E02"], "packets": {}}))
        packets = {letter: mapping["tasks"]["E02"]["packets"][letter] for letter in "AB"}
        put(self.tmp / "verdicts" / "j2" / "E02.json", json.dumps(
            {"task": "E02", "packets": packets, "judge": {"id": "j2", "mode": ["human"]}, "dimensions": {}}))
        code, out, err = self.text("--format", "json")
        self.assertEqual(code, 1, out + err)
        self.assertNotIn("Traceback", err)
        report = json.loads(out)
        self.assertEqual(sorted(p["file"] for p in report["verdict_problems"]), ["j1/E02.json", "j2/E02.json"])
        self.assertEqual(report["comparisons"][0]["tasks"]["E01"]["reading"], "improved")

    def test_a_revision_task_marked_for_it_is_asked_about_damage_and_counted_apart_from_keep(self):
        def mark(manifest, files):
            manifest["tasks"][5]["ask_damaged"] = True   # E06, a revise-draft task
        self.suite = build_suite(self.tmp / "marked", mark)
        mapping = self.packets(["E06", "E07", "E13"])
        self.assertEqual(["damaged" in read_json(self.tmp / "run-blank" / (tid + ".json")) for tid in ("E06", "E07", "E13")],
                         [True, False, True])
        self.judge(mapping, "j1", "E06", "tie", damaged={"bare": False, "skill": True})
        self.judge(mapping, "j1", "E07", "tie")
        self.judge(mapping, "j1", "E13", "tie", damaged={"bare": False, "skill": False})
        code, report = self.summary()
        self.assertEqual(report["asked_damage"]["skill"], {"outputs": 1, "any_judge": 1, "every_judge": 1})
        self.assertEqual(report["keep_damage"]["skill"], {"outputs": 1, "any_judge": 0, "every_judge": 0})
        self.assertIn("## 另外问了“有没有改坏”的改稿题", self.text()[1])


LINK = re.compile(r"\[[^\]]*\]\(([^)\s]+)\)")


def outside_fences(text):
    keep, fenced = [], False
    for line in text.split("\n"):
        if line.lstrip().startswith("```"):
            fenced = not fenced
        elif not fenced:
            keep.append(line)
    return "\n".join(keep)


class TheSuiteInTheRepository(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.manifest = read_json(SUITE / "suite.json")

    def test_the_tool_accepts_the_suite_and_its_text_is_not_in_the_rule_text(self):
        code, out, err = tool("validate")
        self.assertEqual(code, 0, out + err)

    def test_twenty_four_tasks_twelve_and_twelve_every_type_in_each_split(self):
        tasks = self.manifest["tasks"]
        self.assertEqual([task["id"] for task in tasks], ["E%02d" % n for n in range(1, 25)])
        for split in ("dev", "holdout"):
            members = [task for task in tasks if task["split"] == split]
            self.assertEqual(len(members), 12, split)
            self.assertEqual({task["type"] for task in members}, set(TYPES), split)
            self.assertGreaterEqual(len({task["genre"] for task in members}), 5, split)
        counts = {kind: sum(task["type"] == kind for task in tasks) for kind in TYPES}
        self.assertEqual(counts, {kind: TYPES[kind][0] for kind in TYPES})

    def test_pins_are_over_the_bytes_in_the_checkout_and_nothing_has_a_carriage_return(self):
        pages = [SUITE / "suite.json"] + sorted(EVALS.rglob("*.md"))
        self.assertGreaterEqual(len(pages), 28)
        for path in pages:
            raw = path.read_bytes()
            with self.subTest(path=path.relative_to(REPO).as_posix()):
                self.assertNotIn(b"\r", raw, "checked out with CRLF: the sha256 pins are over LF bytes (.gitattributes)")
                self.assertFalse(raw.startswith(b"\xef\xbb\xbf"))
        for task in self.manifest["tasks"]:
            self.assertEqual(sha((SUITE / task["file"]).read_bytes()), task["sha256"], task["id"])

    def test_a_task_file_says_nothing_about_its_kind_split_or_constraints(self):
        for task in self.manifest["tasks"]:
            text = (SUITE / task["file"]).read_bytes().decode("utf-8")
            with self.subTest(task=task["id"]):
                self.assertTrue(text.startswith("# %s\n" % task["id"]))
                self.assertEqual(re.findall(r"(?m)^#+ .*$", text)[1:2], ["## 作者的话"])
                self.assertIn(task["request"], text)
                for hidden in ("holdout", "source_kind", "workshop-written", "hard_constraints", task["id"] + "-H",
                               "revise-", "留出题", "开发题"):
                    self.assertNotIn(hidden, text)

    def test_every_task_lists_its_invented_names_and_no_two_tasks_share_one(self):
        owner = {}
        for task in self.manifest["tasks"]:
            text = (SUITE / task["file"]).read_bytes().decode("utf-8")
            self.assertGreaterEqual(len(task["names"]), 2, task["id"])
            for name in task["names"]:
                with self.subTest(task=task["id"], name=name):
                    self.assertIn(name, text)
                    self.assertNotIn(name, owner, "also in %s" % owner.get(name))
                    owner[name] = task["id"]
        for name, tid in owner.items():   # a name used as a leak probe must not sit in another task's text either
            others = [t["id"] for t in self.manifest["tasks"] if t["id"] != tid
                      and name in (SUITE / t["file"]).read_bytes().decode("utf-8")]
            self.assertEqual(others, [], name)

    def test_the_first_drafts_that_leave_little_to_fix_are_asked_about_damage(self):
        asked = [task["id"] for task in self.manifest["tasks"] if task.get("ask_damaged")]
        self.assertEqual(asked, ["E10", "E19", "E24"])
        self.assertEqual({task["type"] for task in self.manifest["tasks"] if task.get("ask_damaged")}, {"revise-draft"})
        readme = (EVALS / "README.md").read_bytes().decode("utf-8")
        self.assertIn("brief and raw output in provenance/", readme)

    def test_every_first_draft_task_keeps_its_brief_and_its_raw_output_unchanged(self):
        drafts = [task for task in self.manifest["tasks"] if task["type"] == "revise-draft"]
        self.assertEqual(len(drafts), 7)
        self.assertEqual({task["source_kind"] for task in drafts}, {TYPES["revise-draft"][3]})
        folder = SUITE / "provenance"
        self.assertEqual(sorted(path.name for path in folder.iterdir()), sorted(task["id"] + ".md" for task in drafts))
        for task in drafts:
            page = (folder / (task["id"] + ".md")).read_bytes().decode("utf-8")
            body = (SUITE / task["file"]).read_bytes().decode("utf-8").split("\n## 原文\n\n", 1)[1]
            with self.subTest(task=task["id"]):
                self.assertEqual(re.findall(r"(?m)^#+ .*$", page),
                                 ["# %s 的来历" % task["id"], "## 怎么来的", "## 出题记号", "## 写作要求", "## 原始产出"])
                brief = page.split("\n## 写作要求\n\n", 1)[1].split("\n\n## 原始产出\n", 1)[0]
                self.assertGreater(len(HAN.findall(brief)), 200)
                self.assertTrue(body.endswith("\n") and not body.endswith("\n\n"))
                self.assertEqual(page.split("\n## 原始产出\n\n", 1)[1], body)   # byte for byte: the draft was not touched
                self.assertNotIn(task["request"], page)                          # the author's words were written afterwards
                for name in task["names"]:
                    self.assertIn(name, brief)

    def test_the_holdout_revisions_do_not_repeat_the_stock_phrases_of_the_dev_ones(self):
        stock = ["终于明白", "夜色如墨", "抬头望向满天繁星", "五味杂陈", "嘴角勾起一抹", "空气仿佛凝固", "难以言说的", "空气中弥漫着", "深吸了一口气"]
        heavy = [task for task in self.manifest["tasks"] if task["type"] == "revise-heavy"]
        dev = "".join((SUITE / task["file"]).read_bytes().decode("utf-8") for task in heavy if task["split"] == "dev")
        self.assertTrue(all(phrase in dev for phrase in stock[:6]), "the list is about phrases the dev tasks really hold")
        for task in heavy:
            if task["split"] == "holdout":
                text = (SUITE / task["file"]).read_bytes().decode("utf-8")
                with self.subTest(task=task["id"]):
                    self.assertEqual([phrase for phrase in stock if phrase in text], [])

    def test_length_is_a_listed_constraint_only_for_tasks_whose_brief_states_it(self):
        question = next(dim["question"] for dim in self.manifest["dimensions"] if dim["id"] == "constraints")
        self.assertNotIn("产出字数范围", question)
        for task in self.manifest["tasks"]:
            text = (SUITE / task["file"]).read_bytes().decode("utf-8")
            stated = bool(re.search(r"(九百到一千二百字|900到1200字|900—1200字)", text))
            self.assertEqual(stated, task["type"] == "draft", task["id"])

    def test_the_walkthrough_runs_dev_first_and_keeps_notes_out_of_the_judged_file(self):
        readme = (EVALS / "README.md").read_bytes().decode("utf-8")
        first = readme.index("prompts --out")
        self.assertIn("--split dev", readme[first:readme.index("\n", first)])
        self.assertNotRegex(readme, r"prompts --out \S+( --arms[^\n]*)?\s*(#[^\n]*)?\n")   # no prompts line without --split
        for words in ("--split holdout", "题号.notes.md", "moved_to_dev", "suite-v2", "--plan", "出新题、改题以前核什么"):
            self.assertIn(words, readme)
        rubric = (EVALS / "rubric.md").read_bytes().decode("utf-8")
        self.assertIn("只作参考", rubric)

    def test_the_walkthrough_gives_the_arms_one_permission_one_wording_and_the_judges_a_folder_of_their_own(self):
        readme = (EVALS / "README.md").read_bytes().decode("utf-8")
        steps = readme[readme.index("## 跑一次对比"):readme.index("## 使用规矩")]
        for words in ("工具许可各臂相同", "都可以运行脚本，都可以数字数", "instructions.md", "存进这次运行的记录",
                      "回复里要有完整的最终正文", "记成那一臂在这道题上的失败", "不拿原文和回复拼全文",
                      "里只有三样：评审包、评审说明、空白裁决", "别的顶层文件夹", "每位评审只往自己的文件夹里写",
                      "不能读成评审一致", "`agreement`"):
            with self.subTest(words=words):
                self.assertIn(words, steps)
        self.assertNotRegex(steps, r"--mapping work/|--out work/packets")      # the mapping and the packets are not under work/
        index = (EVALS / "results" / "README.md").read_bytes().decode("utf-8")
        self.assertIn("| `instructions.md` |", index)
        self.assertIn("必须有", index[index.index("| `instructions.md` |"):index.index("| `raw/")])
        self.assertIn("只有一部分判的", index)
        self.assertIn("不拿原文和回复拼", index)
        self.assertTrue((EVALS / "results" / "2027-01-01-dev-pilot" / "instructions.md").is_file())

    def test_the_tool_counts_the_first_runs_agreement_the_way_its_record_counted_by_hand(self):
        record = EVALS / "results" / "2027-01-01-dev-pilot"
        code, out, err = tool("summarize", "--verdicts", record / "verdicts", "--mapping", record / "mapping.json", "--format", "json")
        self.assertEqual(code, 0, err)
        agreed = json.loads(out)["comparisons"][0]["agreement"]["dev"]
        got = {dim: tuple((agreed[dim][way]["unanimous"], agreed[dim][way]["tasks"]) for way in ("improved", "regressed")) for dim in agreed}
        # "两位一致的是……" in the record: (unanimous, counted) for improved, then for regressed.
        self.assertEqual(sorted(got.values()), sorted([((1, 1), (0, 0)), ((7, 8), (0, 0)), ((8, 8), (0, 0)), ((2, 6), (0, 1)),
                                                       ((2, 2), (5, 6)), ((3, 3), (3, 4)), ((2, 3), (4, 5))]))
        self.assertEqual(got["stock"], ((2, 6), (0, 1)))
        self.assertTrue(all(agreed[dim]["regressed"]["by_rule"] == 0 for dim in agreed))

    def test_the_tasks_of_the_first_run_are_still_the_tasks_it_ran_and_only_an_unrun_holdout_task_was_replaced(self):
        record = EVALS / "results" / "2027-01-01-dev-pilot"
        mapping = json.loads((record / "mapping.json").read_bytes().decode("utf-8"))
        ran = sorted(mapping["tasks"])
        self.assertEqual(ran, ["E%02d" % number for number in range(1, 13)])
        with tempfile.TemporaryDirectory() as tmp:
            # Packets made today from the outputs of that run: the task and the constraint sheet a judge would get now.
            code, out, err = tool("blind", "--outputs", record / "outputs", "--out", Path(tmp) / "packets",
                                  "--mapping", Path(tmp) / "mapping.json", "--seed", mapping["seed"])
            self.assertIn(code, (0, 1), err)
            today = json.loads((Path(tmp) / "mapping.json").read_bytes().decode("utf-8"))
        self.assertEqual(sorted(today["tasks"]), ran)
        by_id = {task["id"]: task for task in self.manifest["tasks"]}
        for tid in ran:
            with self.subTest(task=tid):
                then, now = mapping["tasks"][tid], today["tasks"][tid]
                for name in ("task.md", "constraints.md"):
                    self.assertEqual(now["packets"][name], then["packets"][name])
                self.assertEqual(by_id[tid]["sha256"], then["packets"]["task.md"])
                self.assertEqual(now["letters"], then["letters"])
                self.assertEqual((by_id[tid]["split"], "moved_to_dev" in by_id[tid]), ("dev", False))
        # The manifest as a whole is no longer the file that run hashed, and the pages say why.
        self.assertNotEqual(sha((SUITE / "suite.json").read_bytes()), mapping["suite_sha256"])
        replaced = by_id["E14"]
        self.assertEqual((replaced["split"], replaced["type"]), ("holdout", "revise-draft"))
        readme = (EVALS / "README.md").read_bytes().decode("utf-8")
        for words in ("试跑以后换过一道题的稿子：E14", "上一条破过一次例", "清单整个文件的 sha256 变了", "没有跑过"):
            self.assertIn(words, readme)
        page = (SUITE / "provenance" / "E14.md").read_bytes().decode("utf-8")
        history = page.split("\n## 出题记号\n", 1)[0]
        for words in ("这道题换过稿", "整篇弃用", "没有在原稿上改字", "一次也没有跑过", "照下面这份要求写了一次"):
            self.assertIn(words, history)
        self.assertFalse(list((EVALS / "results").rglob("E14*")))   # no record of a run holds the replaced task

    def test_the_replaced_first_draft_gives_the_street_trader_a_full_name_no_rule_example_uses(self):
        task = next(task for task in self.manifest["tasks"] if task["id"] == "E14")
        text = (SUITE / task["file"]).read_bytes().decode("utf-8")
        body = text.split("\n## 原文\n\n", 1)[1]
        self.assertIn("仉冬生", task["names"])
        self.assertEqual(body.count("仉冬生"), 3)
        self.assertNotRegex(body, "卖菜的[老小阿]")
        self.assertNotIn("老周", text)
        self.assertNotIn("老周", json.dumps(task, ensure_ascii=False))
        self.assertIn("他走到车边", body)                       # the place the author's words point at is in the draft
        self.assertIn("“他走到车边”", task["request"])
        self.assertLess(body.index("男人手里捏着两张钞票"), body.index("他走到车边"))
        count = len(HAN.findall(body))
        self.assertEqual(task["length_hanzi"]["output"], [count * 7 // 10, -(-count * 13 // 10)])
        readme = (EVALS / "README.md").read_bytes().decode("utf-8")
        self.assertNotIn("E14 里卖菜的叫“老周”", readme)
        self.assertNotIn("一句话带过的七八分钟", readme)
        self.assertIn("邢台的邢", body)
        self.assertIn("邢台是真有的地名", readme)

    def test_keep_tasks_are_labelled_as_stand_ins(self):
        keep = [task for task in self.manifest["tasks"] if task["type"] == "keep"]
        self.assertEqual({task["source_kind"] for task in keep}, {"workshop-written, stands in for accepted human text"})
        readme = (EVALS / "README.md").read_bytes().decode("utf-8")
        self.assertIn("替身", readme)
        self.assertIn("没有跑过", readme)

    def test_the_pages_say_what_has_been_run_and_the_record_is_complete(self):
        readme = (EVALS / "README.md").read_bytes().decode("utf-8")
        self.assertNotIn("这套题还没有跑过", readme)
        self.assertIn("12 道最终留出题一次也没有跑过", readme)
        self.assertIn("最终留出题没有跑过", readme)
        self.assertIn("(results/2027-01-01-dev-pilot/README.md)", readme)
        index = (EVALS / "results" / "README.md").read_bytes().decode("utf-8")
        self.assertIn("(2027-01-01-dev-pilot/README.md)", index)
        self.assertIn("最终留出题没有跑过", index)
        record = EVALS / "results" / "2027-01-01-dev-pilot"
        page = (record / "README.md").read_bytes().decode("utf-8")
        for words in ("说明不了", "作者满意：待评", "协调者的自查", "和规矩不一样的地方", "最终留出题：未测",
                      "本会话所用模型，两臂相同，名称不记入仓库"):
            self.assertIn(words, page)
        self.assertLess(page.index("说明不了"), page.index("## 比的是什么"))
        for target in LINK.findall(outside_fences(page)):
            if not re.match(r"[a-z]+:", target) and not target.startswith("#"):
                self.assertTrue((record / target.split("#")[0]).exists(), target)
        mapping = json.loads((record / "mapping.json").read_bytes().decode("utf-8"))
        self.assertIn(mapping["suite_sha256"], page)
        dev = sorted(mapping["tasks"])
        self.assertEqual(len(dev), 12)
        self.assertEqual({entry["split"] for entry in mapping["tasks"].values()}, {"dev"})   # no holdout task was run
        self.assertLessEqual(set(dev), {task["id"] for task in self.manifest["tasks"] if task["split"] == "dev"})
        for task in dev:
            for arm in mapping["arms"]:
                self.assertTrue((record / "raw" / arm / (task + ".md")).is_file())
                self.assertTrue((record / "outputs" / arm / (task + ".md")).is_file())
            for judge in ("j1", "j2"):
                verdict = json.loads((record / "verdicts" / judge / (task + ".json")).read_bytes().decode("utf-8"))
                self.assertEqual(verdict["packets"], {letter: mapping["tasks"][task]["packets"][letter]
                                                      for letter in mapping["tasks"][task]["letters"]})
            for letter, arm in mapping["tasks"][task]["letters"].items():
                self.assertEqual((record / "packets" / task / (letter + ".md")).read_bytes(),
                                 (record / "outputs" / arm / (task + ".md")).read_bytes())
        self.assertTrue((record / "summary.md").read_bytes().decode("utf-8").startswith("# 评测汇总"))

    def test_the_rerun_is_listed_and_its_record_is_complete_and_recomputes(self):
        readme = (EVALS / "README.md").read_bytes().decode("utf-8")
        index = (EVALS / "results" / "README.md").read_bytes().decode("utf-8")
        self.assertIn("(results/2027-01-01-dev-rerun/README.md)", readme)
        self.assertIn("(2027-01-01-dev-rerun/README.md)", index)
        self.assertIn("现在这里有两次运行的记录", index)
        self.assertNotIn("只试跑过一次", readme)                 # the pages no longer say there was one run
        for words in ("这套题跑过两回", "没有守住的", "还没有照着跑过", "偏着排在前面的那一份"):
            self.assertIn(words, readme)
        record = EVALS / "results" / "2027-01-01-dev-rerun"
        page = (record / "README.md").read_bytes().decode("utf-8")
        for words in ("说明不了", "作者满意：待评", "协调者的自查", "和规矩不一样的地方", "最终留出题：未测", "和头一次试跑比",
                      "两次运行对不对得上", "本会话所用模型，两臂相同，名称不记入仓库", "不写谁赢"):
            self.assertIn(words, page)
        self.assertLess(page.index("说明不了"), page.index("## 比的是什么"))
        sent = (record / "instructions.md").read_bytes().decode("utf-8")
        for words in ("〔工作目录〕", "和模板不一样的地方", "这一段发的时候没有留底", "从框架存的对话记录里找回来的原文",
                      "框架另加的话", "硬约束按字面核：约束里写明的事，稿子里读不出来就记失败"):
            self.assertIn(words, sent)
        for name, text in (("README.md", page), ("instructions.md", sent)):
            for target in LINK.findall(outside_fences(text)):
                if not re.match(r"[a-z]+:", target) and not target.startswith("#"):
                    self.assertTrue((record / target.split("#")[0]).exists(), (name, target))
        runs = [("run1", json.loads((record / "mapping.json").read_bytes().decode("utf-8"))),
                ("run2", json.loads((record / "mapping2.json").read_bytes().decode("utf-8")))]
        dev = {task["id"]: task for task in self.manifest["tasks"] if task["split"] == "dev"}
        first = json.loads((EVALS / "results" / "2027-01-01-dev-pilot" / "mapping.json").read_bytes().decode("utf-8"))
        for label, mapping in runs:
            self.assertIn(mapping["suite_sha256"], page)
            self.assertEqual(sorted(mapping["tasks"]), sorted(dev))                            # the 12 dev tasks, no holdout task
            self.assertEqual({entry["split"] for entry in mapping["tasks"].values()}, {"dev"})
            self.assertEqual((mapping["failed"], mapping["missing"]), ([], []))
            for task, entry in mapping["tasks"].items():
                with self.subTest(run=label, task=task):
                    for name in ("task.md", "constraints.md"):                               # the same task and sheet as the first run
                        self.assertEqual(entry["packets"][name], first["tasks"][task]["packets"][name])
                        self.assertEqual(sha((record / "packets" / label / task / name).read_bytes()), entry["packets"][name])
                    for arm in mapping["arms"]:
                        raw = (record / "raw" / label / arm / (task + ".md")).read_bytes()
                        out = (record / "outputs" / label / arm / (task + ".md")).read_bytes()
                        self.assertTrue(out.strip())
                        self.assertIn(out.strip(), raw)                                       # cut out of the reply, not pieced together
                        self.assertEqual(len(HAN.findall(out.decode("utf-8"))), entry["mechanical"][arm]["hanzi"])
                    for letter, arm in entry["letters"].items():
                        self.assertEqual((record / "packets" / label / task / (letter + ".md")).read_bytes(),
                                         (record / "outputs" / label / arm / (task + ".md")).read_bytes())
                    for judge in ("j1", "j2"):
                        verdict = json.loads((record / "verdicts" / label / judge / (task + ".json")).read_bytes().decode("utf-8"))
                        self.assertEqual(verdict["packets"], {letter: entry["packets"][letter] for letter in entry["letters"]})
        # Nothing of the machine it ran on, and the stored summary is what the tool prints from the stored verdicts today.
        for path in sorted(record.rglob("*")):
            if path.is_file():
                self.assertNotRegex(path.read_bytes().decode("utf-8"), r"(?<![〕\w.-])/(?:tmp|home|root|Users)/|scratchpad", path.relative_to(record).as_posix())
        note = "执行和评审是同一类模型；每题每臂两次运行；只跑了开发题；两臂工具许可相同"
        for kind in ("md", "json"):
            code, out, err = tool("summarize", "--verdicts", record / "verdicts" / "run1", "--verdicts", record / "verdicts" / "run2",
                                  "--mapping", record / "mapping.json", "--mapping", record / "mapping2.json",
                                  "--baseline", "bare", "--note", note, "--format", kind)
            self.assertEqual(code, 0, err)
            self.assertEqual(out, (record / ("summary." + kind)).read_bytes().decode("utf-8"))
        printed = (record / "summary.md").read_bytes().decode("utf-8")
        for line in printed.split("\n"):
            if line.startswith("| ") and "／" in line:                                        # every row of the printed table is in the record
                self.assertIn(line, page)

    def test_json_under_docs_evals_cannot_be_taken_for_a_hashed_word_list(self):
        for path in sorted(EVALS.rglob("*.json")):
            text = path.read_bytes().decode("utf-8")
            with self.subTest(path=path.relative_to(REPO).as_posix()):
                self.assertNotIn('"length"', text)
                self.assertNotIn("normalization", text)

    def test_the_rubric_asks_the_questions_the_manifest_freezes(self):
        rubric = (EVALS / "rubric.md").read_bytes().decode("utf-8")
        for dim in self.manifest["dimensions"]:
            with self.subTest(dimension=dim["id"]):
                for key in ("id", "name", "question"):
                    wanted = "`%s`" % dim["id"] if key == "id" else dim[key]
                    self.assertTrue(wanted in rubric, "rubric.md lacks the %s of %s: %s" % (key, dim["id"], wanted))

    def test_links_in_the_pages_resolve(self):
        checked = 0
        for page in (EVALS / "README.md", EVALS / "rubric.md", EVALS / "results" / "README.md"):
            for target in LINK.findall(outside_fences(page.read_bytes().decode("utf-8"))):
                if re.match(r"[a-z]+:", target) or target.startswith("#"):
                    continue
                checked += 1
                with self.subTest(page=page.name, target=target):
                    self.assertTrue((page.parent / target.split("#")[0]).exists())
        self.assertGreater(checked, 3)

    def test_the_private_folder_is_ignored_and_the_suite_is_not_in_the_package(self):
        ignore = (REPO / ".gitignore").read_bytes().decode("utf-8").split("\n")
        self.assertIn("docs/evals/private/", ignore)
        package = Path(os.environ.get("NW_PACKAGE_ROOT", REPO)).resolve()
        if package != REPO.resolve():
            self.assertFalse((package / "docs" / "evals").exists(), "the evaluation suite is not meant to ship")


if __name__ == "__main__":
    unittest.main()
