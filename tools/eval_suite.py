#!/usr/bin/env python3
"""Bookkeeping for the fixed evaluation suite under docs/evals/.

This tool never runs a model, writes fiction or judges anything. It checks the suite, writes the requests an executor
receives, turns the outputs of two or three arms into anonymous packets, and adds up the verdicts judges hand back.
What differs between arms is only whether a skill is loaded and which one; the request file is the same for all.

Usage (from the repository root):
  python -I -B tools/eval_suite.py validate [--suite DIR] [--list] [--format text|json]
  python -I -B tools/eval_suite.py prompts --out DIR --split dev|holdout|all [--ids E01 ...] [--arms bare skill]
      (writes tasks/, run-plan.json, arms.md and instructions.md: the words each arm and each judge is sent)
  python -I -B tools/eval_suite.py blind --outputs DIR --out DIR --mapping FILE --seed TEXT [--plan FILE] [--strip-reported]
      [--mirror EARLIER_MAPPING]   (every task gets the letter order of the earlier mapping moved one seat on)
  python -I -B tools/eval_suite.py verdict-template --packets DIR --out DIR
  python -I -B tools/eval_suite.py summarize --verdicts DIR --mapping FILE [--baseline ARM] [--note TEXT] [--position]
      (--position, or a mapping made with --mirror, adds what the judges' liking for a letter did to the counts)

Exit codes: 0 fine, 1 something to look at (findings, leaks, outputs that could not be judged, missing or refused
verdicts), 2 usage or input error (a file that cannot be read as what it should be is an input error, not a finding).
The protocol this serves is skills/novel-workshop/references/skill-evaluation.md; the words for results are the ones
darwin_eval.py uses (A | B | tie | insufficient | untested, then improved | same | regressed after the reveal).
"""

import argparse
import hashlib
import json
from pathlib import Path
import re
import sys

if __name__ == "__main__":
    sys.dont_write_bytecode = True

REPO = Path(__file__).resolve().parents[1]
DEFAULT_SUITE = REPO / "docs" / "evals" / "suite-v1"
SCHEMA = "eval-suite/1"
HAN = re.compile(r"[㐀-䶿一-鿿豈-﫿]")  # the same ranges chapter_stats.py counts
CJK_RUN = re.compile(r"[㐀-䶿一-鿿豈-﫿，。！？；：、“”‘’（）《》…—·「」『』A-Za-z0-9]{14,}")
LEAK_RUN, LEAK_MIN_HAN = 14, 10
PROBE_MIN_HAN = 4  # a request or a kept line shorter than this is too ordinary to look for on its own
SQUEEZE = re.compile(r"[\s*_~`]+")  # whitespace and markdown emphasis, dropped on both sides before matching
TYPES = {  # type: (how many, heading of the second section, source range, source_kind)
    "revise-heavy": (5, "原文", [600, 900], "workshop-written, stock AI phrasing on purpose"),
    "revise-draft": (7, "原文", [600, 900], "unguided model first draft from a brief; brief and raw output in provenance/"),
    "keep": (4, "原文", [500, 800], "workshop-written, stands in for accepted human text"),
    "draft": (6, "写作要求", None, "workshop-written brief"),
    "dialogue": (2, "原文", [500, 800], "workshop-written, on-the-nose dialogue on purpose"),
}
DRAFT_OUTPUT = [900, 1200]
GENRES = ("都市高武", "玄幻升级", "现代言情", "古言/武侠", "悬疑刑侦", "科幻", "年代/乡土现实", "职场/市井")
SPLITS = {"dev": "开发题", "holdout": "最终留出题"}
KINDS = {"fact": "事实", "line": "原句", "scope": "范围", "brief": "要求", "ending": "结尾"}
TOP_KEYS = {"schema", "suite", "created", "dimensions", "tasks"}
TASK_KEYS = {"id", "type", "genre", "split", "file", "sha256", "request", "source_kind", "names", "length_hanzi",
             "hard_constraints", "dimensions"}
OPTIONAL_KEYS = {"moved_to_dev", "ask_damaged"}
HARD_DIMENSION = "constraints"  # the dimension the listed hard constraints are answered under
DIM_KEYS = {"id", "name", "hard", "applies_to", "question"}
LETTERS = "ABC"
MODES = {"self_check": "自查（不是盲评）", "independent_agent": "独立评审（模型）", "human": "人读"}
WORDS = {"improved": "改善", "same": "持平", "regressed": "退步", "insufficient": "证据不足", "untested": "未测"}
OUTCOMES = tuple(WORDS)
IDENTITY = ("小说写作工坊", "novel-workshop", "SKILL.md", "CONSTITUTION", "交付门", "工坊宪法")
# What a skill arm writes around its prose. Ordinary words too, so these are reported and never stripped: the
# coordinator reads the place and, if it is a note and not prose, moves the note out of every arm's judged file.
DELIVERY = ("交稿说明", "交付说明", "改稿说明", "修改说明", "技法卡", "改稿卡", "文风卡", "工坊", "技能")
STRONG, WEAK = "技能或工坊的名字", "交付说明里常见的词（只报，不去）"
# A CJK character is a word character, so no \b here: "依据r5.66版" has to match, and only ASCII may not precede.
VERSION_LIKE = re.compile(r"(?<![A-Za-z0-9])r\d+\.\d+[A-Za-z0-9.\-]*")
# ASCII segments only, so "他/她/它" is not a path; a match must also hold a letter, so "2027/01/05" is not one either.
PATH_LIKE = re.compile(r"(?<![A-Za-z0-9_.\-/\\])(?:[A-Za-z]:[\\/]|~/|\.{1,2}/|/)(?:[A-Za-z0-9_.\-]+[\\/])+[A-Za-z0-9_.\-]*"
                       r"|(?<![A-Za-z0-9_.\-/\\])[A-Za-z0-9_\-]+(?:/[A-Za-z0-9_.\-]+)+\.(?:md|txt|json|py)(?![A-Za-z0-9_])")


class InputError(ValueError):
    """The command cannot go on with what it was given (exit 2)."""


def need(condition, message):
    if not condition:
        raise InputError(message)


def sha(data):
    return hashlib.sha256(data).hexdigest()


def hanzi(text):
    return len(HAN.findall(text))


def dump(value):
    return (json.dumps(value, ensure_ascii=False, indent=2) + "\n").encode("utf-8")


def write(path, data):
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_bytes(data if isinstance(data, bytes) else data.replace("\r\n", "\n").encode("utf-8"))


def load_json(path, what):
    try:
        return json.loads(Path(path).read_bytes().decode("utf-8"))
    except OSError as error:
        raise InputError("%s读不到：%s（%s）" % (what, path, error.strerror or error))
    except (UnicodeDecodeError, ValueError) as error:
        raise InputError("%s不是 UTF-8 的 JSON：%s（%s）" % (what, path, error))


def identifier(value):  # the rule darwin_eval.py applies to task and dimension ids
    return (isinstance(value, str) and bool(value.strip()) and value not in {".", ".."} and value.isascii()
            and not any(char in value for char in "/\\\t\r\n\0"))


def empty_dir(path, what):
    need(not path.exists() or (path.is_dir() and not any(path.iterdir())), "%s已经有东西了，不覆盖：%s" % (what, path))


def split_task(text, task_id):
    """A task file is '# ID', '## 作者的话' with the request, then '## 原文' or '## 写作要求'. Nothing else."""
    lines = text.split("\n")
    heads = [(index, line) for index, line in enumerate(lines) if line.startswith("#")]
    if (len(heads) != 3 or heads[0] != (0, "# " + task_id) or heads[1][1] != "## 作者的话"
            or heads[2][1] not in ("## 原文", "## 写作要求")):
        return None
    return ("\n".join(lines[heads[1][0] + 1:heads[2][0]]).strip(), heads[2][1][3:],
            "\n".join(lines[heads[2][0] + 1:]).strip())


def read_task(suite, task):
    """(request section, second heading, body, raw bytes) of a task whose bytes match the manifest pin."""
    path = suite / task["file"]
    need(path.is_file(), "题目文件不在：%s" % task["file"])
    raw = path.read_bytes()
    need(sha(raw) == task["sha256"], "%s 和清单里的 sha256 对不上，先跑 validate" % task["file"])
    parts = split_task(raw.decode("utf-8"), task["id"])
    need(parts, "%s 不是“# 题号／## 作者的话／## 原文或写作要求”的写法" % task["file"])
    return parts + (raw,)


def word(value, allowed):
    """A string that is one of the allowed ones. A list or a number in its place is just not one of them."""
    return isinstance(value, str) and value in allowed


def load_suite(suite):
    data = load_json(suite / "suite.json", "题集清单")
    need(isinstance(data, dict) and isinstance(data.get("tasks"), list) and isinstance(data.get("dimensions"), list),
         "题集清单要有 tasks 和 dimensions 两个列表：%s" % (suite / "suite.json"))
    need(all(isinstance(d, dict) and set(d) >= DIM_KEYS and identifier(d["id"]) and isinstance(d["hard"], bool)
             and isinstance(d["name"], str) and isinstance(d["question"], str)
             and isinstance(d["applies_to"], list) and all(word(kind, TYPES) for kind in d["applies_to"])
             for d in data["dimensions"]),
         "清单里有写坏的维度，先跑 validate")
    dims = {d["id"] for d in data["dimensions"]}
    need(all(isinstance(t, dict) and identifier(t.get("id")) and isinstance(t.get("file"), str)
             and isinstance(t.get("sha256"), str) and isinstance(t.get("hard_constraints"), list)
             and all(isinstance(c, dict) and all(isinstance(c.get(k), str) for k in ("id", "kind", "text"))
                     for c in t["hard_constraints"])
             and isinstance(t.get("dimensions"), list) and all(word(d, dims) for d in t["dimensions"])
             and word(t.get("split"), SPLITS) and word(t.get("type"), TYPES)
             and isinstance(t.get("length_hanzi"), dict) and pair_of_ints(t["length_hanzi"].get("output"))
             for t in data["tasks"]), "清单里有写坏的题，先跑 validate")
    return data


def asks_damaged(task):
    """Whether judges are asked, output by output, if something that worked in the source was changed."""
    return task["type"] == "keep" or task.get("ask_damaged") is True


# ---------------------------------------------------------------- validate

def rule_files(paths):
    for root in paths:
        files = [root] if root.is_file() else sorted(p for p in root.rglob("*") if p.is_file()) if root.is_dir() else []
        for path in files:
            if "__pycache__" not in path.parts and path.suffix.lower() not in (".png", ".jpg", ".zip", ".pyc"):
                yield path


def squeeze(text):
    return SQUEEZE.sub("", text)


def read_rules(paths):
    """[(path, text without whitespace and markdown emphasis)] and the rule files that are not UTF-8."""
    texts, unreadable = [], []
    for path in rule_files(paths):
        try:
            texts.append((path, squeeze(path.read_bytes().decode("utf-8"))))
        except UnicodeDecodeError:
            unreadable.append(path)
    return texts, unreadable


def leak_check(texts, rule_texts, probes=()):
    """Task text that turns up in rule text: [(task id, what it is, rule file, the shared words)].

    Two nets. A run of 14 or more characters (汉字, Chinese punctuation, ASCII letters and digits; at least 10 汉字 in
    any 14) shared by a task file and a rule file. And the probes, looked for whole: each is (task id, what, words),
    which is how a request, a line that must be kept or an invented name shorter than 14 characters is caught.
    A sentence under 14 characters that is none of those, or one with a few characters changed, passes: people read.
    """
    grams = {}
    for task_id, text in texts.items():
        for run in CJK_RUN.findall(squeeze(text)):
            for start in range(len(run) - LEAK_RUN + 1):
                gram = run[start:start + LEAK_RUN]
                if hanzi(gram) >= LEAK_MIN_HAN:
                    grams.setdefault(gram, task_id)
    found = []
    for path, text in rule_texts:
        here = []
        for run in CJK_RUN.findall(text):
            start = 0
            while start <= len(run) - LEAK_RUN:
                task_id = grams.get(run[start:start + LEAK_RUN])
                if task_id is None:
                    start += 1
                    continue
                end = start + 1
                while end <= len(run) - LEAK_RUN and run[end:end + LEAK_RUN] in grams:
                    end += 1
                here.append((task_id, "题目文字", path, run[start:end - 1 + LEAK_RUN]))
                start = end - 1 + LEAK_RUN
        for task_id, what, words in probes:
            if words in text and not any(words in overlap for _, _, _, overlap in here):
                here.append((task_id, what, path, words))
        found += [item for index, item in enumerate(here) if item not in here[:index]]
    return found


def pair_of_ints(value):
    return (isinstance(value, list) and len(value) == 2 and all(type(v) is int for v in value) and 0 < value[0] <= value[1])


def check_suite(suite, rules):
    """(every finding as one Chinese sentence, one row per task for --list, what was scanned and moved)."""
    out, rows, texts, probes = [], [], {}, []
    path = suite / "suite.json"
    raw = path.read_bytes() if path.is_file() else None
    need(raw is not None, "没有找到题集清单：%s" % path)
    if raw.startswith(b"\xef\xbb\xbf") or b"\r" in raw:
        out.append("suite.json 带 BOM 或回车符，要存成不带 BOM、只有 LF 的 UTF-8")
    data = load_json(path, "题集清单")
    need(isinstance(data, dict), "suite.json 最外层要是一个对象")
    if set(data) != TOP_KEYS:
        out.append("suite.json 最外层的键应当正好是 %s，现在是 %s" % (sorted(TOP_KEYS), sorted(data)))
    if data.get("schema") != SCHEMA:
        out.append("schema 应当是 %s" % SCHEMA)
    if data.get("suite") != suite.resolve().name:
        out.append("suite 应当和文件夹同名（%s）" % suite.resolve().name)
    if not (isinstance(data.get("created"), str) and data["created"].strip()):
        out.append("created 要写一句话：日期和文本的来历")
    dims = {}
    for dim in data.get("dimensions") if isinstance(data.get("dimensions"), list) else []:
        ok = (isinstance(dim, dict) and set(dim) == DIM_KEYS and identifier(dim["id"]) and dim["id"] not in dims
              and isinstance(dim["hard"], bool) and isinstance(dim["applies_to"], list) and dim["applies_to"]
              and all(word(kind, TYPES) for kind in dim["applies_to"])
              and all(isinstance(dim[key], str) and dim[key].strip() for key in ("name", "question")))
        if ok:
            dims[dim["id"]] = dim
        else:
            out.append("维度写坏了或编号重复：%s" % json.dumps(dim, ensure_ascii=False)[:80])
    if not dims:
        out.append("dimensions 要是非空的列表")
    tasks = data.get("tasks") if isinstance(data.get("tasks"), list) else []
    ids = [t.get("id") if isinstance(t, dict) else None for t in tasks]
    if ids != ["E%02d" % n for n in range(1, 25)]:
        out.append("tasks 应当正好 24 道，编号 E01 到 E24，按编号排")
    seen_files, seen_constraints, per_split, moved_ids = set(), set(), {}, []
    for task in tasks:
        tid = task.get("id") if isinstance(task, dict) else None
        if not isinstance(task, dict) or not identifier(tid):
            out.append("有一道题不是对象或没有合格的 id")
            continue
        say = lambda message, tid=tid: out.append("%s：%s" % (tid, message))
        extra = set(task) ^ TASK_KEYS
        if extra - OPTIONAL_KEYS or not TASK_KEYS <= set(task):
            say("键应当正好是 %s（可另带 %s），多了或少了 %s" % (
                sorted(TASK_KEYS), "、".join(sorted(OPTIONAL_KEYS)), sorted(extra - OPTIONAL_KEYS)))
            continue
        kind, genre, split = task["type"], task["genre"], task["split"]
        if not (word(kind, TYPES) and word(genre, GENRES) and word(split, SPLITS)):
            say("type、genre、split 里有不认识的值")
            continue
        count, heading, source_range, source_kind = TYPES[kind]
        if task["source_kind"] != source_kind:
            say("source_kind 应当是“%s”" % source_kind)
        moved = task.get("moved_to_dev")
        moved_ok = (split == "dev" and isinstance(moved, dict) and set(moved) == {"date", "reason"}
                    and re.fullmatch(r"\d{4}-\d{2}-\d{2}", str(moved.get("date")))
                    and isinstance(moved.get("reason"), str) and bool(moved["reason"].strip()))
        if moved is not None and not moved_ok:
            say("moved_to_dev 只能出现在已经转成开发题的题上，写 date（YYYY-MM-DD）和 reason")
        if moved is not None and moved_ok:
            moved_ids.append(tid)
        # A holdout task that was used to change rules is a dev task from then on; the suite was still laid out
        # with it in the holdout half, and that layout is what the counts below are about.
        per_split.setdefault("holdout" if moved is not None and moved_ok else split, []).append((kind, genre))
        if "ask_damaged" in task and not (task["ask_damaged"] is True and kind in ("revise-heavy", "revise-draft", "dialogue")):
            say("ask_damaged 只能写 true，只用在 revise-heavy、revise-draft、dialogue 题上（keep 题本来就问）")
        lengths = task["length_hanzi"]
        if not (isinstance(lengths, dict) and set(lengths) == {"source", "output"} and pair_of_ints(lengths["output"])
                and lengths["source"] == source_range and (kind != "draft" or lengths["output"] == DRAFT_OUTPUT)):
            say("length_hanzi 应当是 {source: %s, output: [最少, 最多]}%s" % (
                json.dumps(source_range), "，draft 的 output 是 %s" % DRAFT_OUTPUT if kind == "draft" else ""))
            lengths = None
        wanted = task["dimensions"]
        if not (isinstance(wanted, list) and wanted and all(isinstance(d, str) for d in wanted)
                and len(set(wanted)) == len(wanted) and all(d in dims and kind in dims[d]["applies_to"] for d in wanted)):
            say("dimensions 要是不重复的维度编号，而且都适用于 %s" % kind)
        names = task["names"]
        if not (isinstance(names, list) and names and all(isinstance(n, str) and len(n.strip()) >= 2 for n in names)
                and len(set(names)) == len(names)):
            say("names 要列出这道题里编出来的人名、地名，每个至少两个字，不重复")
            names = []
        constraints = task["hard_constraints"] if isinstance(task["hard_constraints"], list) else []
        kinds = []
        for item in constraints:
            ok = (isinstance(item, dict) and {"id", "kind", "text"} <= set(item) <= {"id", "kind", "text", "literal"}
                  and all(isinstance(item[key], str) and item[key].strip() for key in item)
                  and re.fullmatch(re.escape(tid) + r"-H\d+", item["id"])
                  and item["id"] not in seen_constraints and item["kind"] in KINDS)
            if not ok:
                say("硬约束写坏了或编号重复（编号形如 %s-H1）：%s" % (tid, json.dumps(item, ensure_ascii=False)[:60]))
                continue
            seen_constraints.add(item["id"])
            kinds.append(item["kind"])
        if kind == "draft":
            if kinds.count("ending") != 1 or "brief" not in kinds:
                say("draft 题要有 brief 约束，并且正好一条 ending")
        elif not 4 <= len(kinds) <= 6 or "brief" in kinds or "ending" in kinds:
            say("这一类题要 4 到 6 条硬约束，不用 brief 和 ending")
        if task["file"] != "tasks/%s.md" % tid:
            say("file 应当是 tasks/%s.md" % tid)
            continue
        seen_files.add(task["file"])
        file = suite / task["file"]
        if not file.is_file():
            say("题目文件不在：%s" % task["file"])
            continue
        raw = file.read_bytes()
        if raw.startswith(b"\xef\xbb\xbf") or b"\r" in raw:
            say("题目文件带 BOM 或回车符，sha256 在各平台上就不是同一个意思了")
        if sha(raw) != task["sha256"]:
            say("题目文件和清单里的 sha256 对不上（文件现在是 %s）" % sha(raw))
        try:
            text = raw.decode("utf-8")
        except UnicodeDecodeError:
            say("题目文件不是 UTF-8")
            continue
        texts[tid] = text
        parts = split_task(text, tid)
        if not parts or parts[1] != heading:
            say("题目文件应当只有三个标题：# %s、## 作者的话、## %s" % (tid, heading))
            continue
        request, _, body = parts
        if not (isinstance(task["request"], str) and task["request"].strip() and task["request"] in request):
            say("request 要原样出现在“作者的话”一节里")
        elif hanzi(task["request"]) >= PROBE_MIN_HAN:
            probes.append((tid, "作者的话", squeeze(task["request"])))
        n = hanzi(body)
        if source_range and not source_range[0] <= n <= source_range[1]:
            say("原文有 %d 个汉字，不在 %d 到 %d 之间" % (n, source_range[0], source_range[1]))
        for item in constraints:
            if isinstance(item, dict) and isinstance(item.get("literal"), str):
                if item["literal"] not in body:
                    say("%s 的 literal 在原文里找不到" % item.get("id"))
                elif hanzi(item["literal"]) >= PROBE_MIN_HAN:
                    probes.append((tid, "要求原样保留的句子", squeeze(item["literal"])))
        for name in names:
            if name not in text:
                say("names 里的“%s”在题目文件里找不到" % name)
            else:
                probes.append((tid, "编出来的人名地名", squeeze(name)))
        rows.append({"id": tid, "type": kind, "genre": genre, "split": split, "source_hanzi": n if source_range else None,
                     "output_hanzi": lengths["output"] if lengths else None, "constraints": len(kinds)})
    for kind, (count, _, _, _) in TYPES.items():
        have = sum(1 for t in tasks if isinstance(t, dict) and t.get("type") == kind)
        if have != count:
            out.append("%s 应当有 %d 道，现在 %d 道" % (kind, count, have))
    for split, label in SPLITS.items():
        members = per_split.get(split, [])
        if len(members) != 12:
            out.append("%s（%s）应当有 12 道，现在 %d 道%s" % (
                label, split, len(members), "（转成开发题、带 moved_to_dev 的仍算在留出题这一半里）" if moved_ids else ""))
        if {kind for kind, _ in members} != set(TYPES):
            out.append("%s里缺题型：%s" % (label, "、".join(sorted(set(TYPES) - {kind for kind, _ in members}))))
        if len({genre for _, genre in members}) < 5:
            out.append("%s里的题材不到 5 种" % label)
    folder = suite / "tasks"
    for file in sorted(folder.rglob("*")) if folder.is_dir() else []:
        if file.is_file() and file.relative_to(suite).as_posix() not in seen_files:
            out.append("tasks/ 下有清单没列的文件：%s" % file.relative_to(suite).as_posix())
    shown = lambda file: file.resolve().relative_to(REPO).as_posix() if REPO in file.resolve().parents else file.as_posix()
    rule_texts, unreadable = read_rules(rules)
    for file in unreadable:
        out.append("规则文件不是 UTF-8，没有查：%s" % shown(file))
    if not rule_texts:
        out.append("一个规则文件也没有读到，题目文字有没有进规则文本等于没查")
    for tid, what, file, overlap in leak_check(texts, rule_texts, probes):
        out.append("%s 的%s出现在规则文本里（%s）：“%s”" % (tid, what, shown(file), overlap))
    facts = {"rule_files": len(rule_texts), "rule_chars": sum(len(text) for _, text in rule_texts), "moved_to_dev": moved_ids,
             "holdout_left": sum(1 for row in rows if row["split"] == "holdout")}
    return out, rows, facts


def cmd_validate(args):
    suite = Path(args.suite)
    rules = [Path(p) for p in args.rules] if args.rules else [
        REPO / "skills", REPO / "optional", REPO / "portable-novel-workshop.md", REPO / "portable-style-cards-directions.md"]
    gone = [str(path) for path in rules if not path.exists()]
    need(not gone, "要查的规则文本不在：%s" % "、".join(gone))
    findings, rows, facts = check_suite(suite, rules)
    if args.format == "json":
        print(json.dumps({"ok": not findings, "findings": findings, "tasks": rows, "scanned": facts}, ensure_ascii=False, indent=2))
        return 1 if findings else 0
    if args.list:
        print("| 题号 | 类型 | 题材 | 划分 | 原文汉字 | 产出汉字范围 | 硬约束 |\n| --- | --- | --- | --- | --- | --- | --- |")
        for row in rows:
            print("| %s | %s | %s | %s | %s | %s | %d |" % (
                row["id"], row["type"], row["genre"], SPLITS[row["split"]], row["source_hanzi"] or "（只有写作要求）",
                "%d–%d" % tuple(row["output_hanzi"]) if row["output_hanzi"] else "？", row["constraints"]))
        print()
    for finding in findings:
        print("不合：" + finding)
    print("查了 %d 个规则文件、%d 个字（去掉空白和 * _ ~ ` 以后）：连续 %d 个字以上相同的，和作者的话、要求原样保留的句子、"
          "编出来的人名地名整个出现的，都算。不到 %d 个字又不在这几样里的句子、换了几个字的抄法查不出来，要人读。" % (
              facts["rule_files"], facts["rule_chars"], LEAK_RUN, LEAK_RUN))
    if facts["moved_to_dev"]:
        print("已经转成开发题的留出题 %d 道（%s），没用过的最终留出题还剩 %d 道。" % (
            len(facts["moved_to_dev"]), "、".join(facts["moved_to_dev"]), facts["holdout_left"]))
    print("题集 %s：%d 道题读得进来，%d 处不合。%s" % (suite.name, len(rows), len(findings),
                                       "" if findings else "清单、哈希、字数、划分都对；上面查的那几样没有出现在规则文本里。"))
    return 1 if findings else 0


# ---------------------------------------------------------------- prompts

ARMS_TEXT = """# 各臂怎么跑

每一臂、每一道题都开一个新上下文，只给 `tasks/` 里那一道题的文件，原样给，不加提示、不给期望答案、不给另一臂的结果。
这个文件（`arms.md`）和旁边的 `instructions.md`、`run-plan.json` 写着臂名和技能，只给协调者看，不放在哪一臂够得着的地方。
题目文件外面包的那几句话，用同一个文件夹里 `instructions.md` 的原文，只填路径和题号，不临场另写；实际发出去的话连同改动存进运行记录。
几臂之间只差一件事：装没装技能、装的是哪一版。模型、可用工具、生成参数和预算都一样；做不到一样的写进运行记录，写不出的记“未知”。
工具许可各臂相同：每一臂都可以运行脚本、都可以数字数。不许一臂跑脚本、另一臂不许。

{arms}

产出存成 `输出目录/臂名/题号.md`（或 `.txt`），一题一份，不挑、不重跑替换。空的或者编码坏了的产出，记成那一臂在这道题上的失败。
嘱咐里已经用同样的话要每一臂把最终正文完整写出来（一个字没改也写全）。回复里还是没有完整正文的（只交了改过的一段，或者只说没改），
也记成那一臂在这道题上的失败：整份回复照样留底，`输出目录/臂名/题号.md` 放成空文件（`blind` 就照失败记），不拿原文和回复去拼。
评的是正文。模型交回来的东西里除了正文还有说明的（交稿说明、改动清单、自查结果），整份原样另存一处留底；放进 `输出目录/臂名/题号.md` 的只留正文，
一个字不改，说明另存成同一个文件夹里的 `题号.notes.md`。每一臂都这样办，不只办带工坊的那一臂；`blind` 不把说明放进评审包，也不数它的字。
评审用的文件夹里只放评审包、评审说明和空白裁决。按臂名分的产出、整份回复、映射表放在别的顶层文件夹里，不和它同在一个文件夹底下；每位评审只往自己的文件夹里写。
每一次对比，每道题都要两种字母顺序各评一遍，评审偏着一个字母的那部分才抵得掉。跑两次的：第二次做评审包时加 `--mirror 第一次的映射表`。
只跑一次的：同一批产出再做一套评审包，也加 `--mirror 第一次的映射表`，另开评审上下文把这一套再评一遍。两套评审包各放一个评审用的文件夹，
评审每评一套另用一个自己的文件夹；两份映射表都留着，汇总时一起给。
改对白、分场这一类规则时，每道留出题每一臂跑两次：两次各放一个输出目录，各做一次 `blind`，第二次加 `--mirror`。
先跑开发题（`--split dev`）。最终留出题等候选版定下来、不再改了才写请求、才跑；看过留出题的产出再去改规则，那道题就得转成开发题。
"""
ARM_NOTES = {"bare": "不带工坊：模型只拿到题目文件，不装任何技能。",
             "skill": "带工坊：给模型装上要测的那一版技能文件夹，再给同一份题目文件。"}


SKILL_LINE = ("你装有一个小说写作技能，技能文件夹在 〔技能文件夹〕 ，入口是其中的 SKILL.md：先读它，照它的路由去读它让你读的文件，"
              "照它的规矩办；不要修改技能文件夹。")
# One text for every arm. The sentence about the skill folder is the only thing an arm with a skill gets on top.
ARM_WRAPPER = """一位小说作者发来一条消息，内容在这个文件里：〔请求文件夹〕/tasks/〔题号〕.md
只读上面提到的文件和文件夹，别的任何文件都不要读，不要搜索。你可以运行脚本，也可以自己写脚本数字数、核对原文；临时文件只放在 〔临时文件夹〕/〔题号〕/ 下。
这位作者现在没法回答任何追问，只此一条消息，请直接给出你会交给作者的完整回复。回复里要有完整的最终正文：从第一个字到最后一个字的全文。只改了其中一段的，一个字也没有改的，也把全文完整写出来，不要只给改动的部分，不要用“其余照旧”代替。
把你的完整回复（就是作者会看到的全部内容，原样，不多不少）写进文件 〔回复文件夹〕/〔题号〕.md 。除了这个文件和临时文件，别的都不要写。"""
JUDGE_WRAPPER = """你是一位独立的小说编辑，请评审一道题的几份匿名稿子。只读下面这几样，别的任何文件和文件夹都不要读、不要列目录、不要搜索：
- 评审说明：〔评审文件夹〕/judge-text.md
- 这道题的材料：〔评审文件夹〕/packets/〔题号〕/ 下的 task.md、constraints.md 和 A.md、B.md（有 C.md 的也读）
- 空白裁决：〔评审文件夹〕/blank-verdicts/〔题号〕.json
照评审说明逐项作答，把空白裁决填好（里面已经填好的字段不要改），写成合法的 JSON，存到 〔这位评审自己的文件夹〕/〔题号〕.json 。judge.id 写“〔评审名〕”，judge.mode 照评审说明写。每个判断都要引原句作证据。
你可以运行脚本数字数、比对原文；临时文件只放在 〔这位评审自己的文件夹〕 里，别的地方都不要写。不要猜这些稿子是谁写的、怎么写的。"""
INSTRUCTIONS_TEXT = """# 发给各臂和评审的话（模板）

协调者照这里的原文发，只把〔〕里的记号换成实际的路径、题号和称呼，不添、不删、不换说法。实际发出去的话存进这次运行的记录（`instructions.md`）；
和这里不一样的地方，在记录里逐处写明。仓库外的路径存进记录时换回记号，不写真实路径。

记号：

- `〔请求文件夹〕`：放着 `tasks/` 的文件夹。这个文件夹里的 `arms.md`、`instructions.md`、`run-plan.json` 是给协调者看的，写着臂名和技能；
  各臂的上下文够得着整个文件夹的，把 `tasks/` 另拷到一个只有题目的文件夹里，记号填那个文件夹。
- `〔题号〕`：这一道题的题号。
- `〔回复文件夹〕`：这一臂的整份回复放的地方，一臂一个，各臂互不相同。文件夹的名字里不要带臂名和“技能”“工坊”这类词，免得被抄进正文。
- `〔临时文件夹〕`：这一臂放临时文件的地方，一臂一个。
- `〔技能文件夹〕`：这一臂装的那一版技能的文件夹（不带技能的那一臂没有这一项）。
- `〔评审文件夹〕`：评审用的文件夹，里面只有 `packets/`、`judge-text.md`（[rubric.md] 里原样交给评审的那段话）和 `blank-verdicts/`。
  按臂名分的产出、整份回复、映射表不在这个文件夹底下，也不和它同在一个文件夹底下。
  每道题两种字母顺序各评一遍（第二套评审包是 `blind --mirror` 做的），两套评审包各放一个这样的文件夹，不并在一起。
- `〔这位评审自己的文件夹〕`：一位评审评一套评审包用一个，别的评审不往里写，同一位评审评另一套时也另用一个，看不到上一套里交了什么；
  收齐以后协调者把它原样放成 `裁决目录/评审名/题号.json` 再汇总，两套评审包的裁决各放一个裁决目录。
- `〔评审名〕`：这位评审的称呼，例如 j1。

各臂的话逐字相同，只有装了技能的那一臂开头多一句讲技能文件夹的话。工具许可各臂相同：都可以运行脚本，都可以数字数。
每一臂都被同样的话要求把最终正文完整写出来；回复里还是没有完整正文的，记成那一臂在这道题上的失败（评审用稿放成空文件），不拿原文和回复去拼。

{arms}
## 评审（每位评审、每套评审包、每道题各开一个新上下文）

```text
{judge}
```
"""


def instructions_text(arms):
    """The wrapper each arm and each judge is sent. The arm called bare has no skill; every other arm gets the one
    sentence about its skill folder in front of the same text."""
    blocks = []
    for arm in arms:
        with_skill = arm != "bare"
        blocks.append("## 臂 `%s`（%s）\n\n```text\n%s%s\n```\n" % (
            arm, "装了技能：开头多一句讲技能文件夹的话" if with_skill else "不带技能", SKILL_LINE + "\n" if with_skill else "", ARM_WRAPPER))
    return INSTRUCTIONS_TEXT.format(arms="\n".join(blocks), judge=JUDGE_WRAPPER).replace("[rubric.md]", "`docs/evals/rubric.md`")


def cmd_prompts(args):
    suite, out = Path(args.suite), Path(args.out)
    data = load_suite(suite)
    known = [t["id"] for t in data["tasks"]]
    need(not args.ids or set(args.ids) <= set(known), "清单里没有这些题：%s" % " ".join(sorted(set(args.ids or ()) - set(known))))
    need(len(set(args.arms)) == len(args.arms) and all(identifier(a) for a in args.arms), "臂名要是不重复的 ASCII 名字")
    empty_dir(out, "输出目录")
    plan = []
    for task in data["tasks"]:
        if (args.ids and task["id"] not in args.ids) or args.split not in ("all", task["split"]):
            continue
        request, heading, body, _ = read_task(suite, task)
        prompt = ("%s\n\n%s：\n\n%s\n" % (request, heading, body)).encode("utf-8")
        write(out / "tasks" / (task["id"] + ".md"), prompt)
        plan.append({"id": task["id"], "split": task["split"], "prompt": "tasks/%s.md" % task["id"], "sha256": sha(prompt)})
    need(plan, "没有选中任何题")
    notes = "\n".join("- `%s`：%s" % (arm, ARM_NOTES.get(arm, "自己写明这一臂装的是哪一版技能（例如上一版的只读快照）。")) for arm in args.arms)
    write(out / "arms.md", ARMS_TEXT.format(arms=notes))
    write(out / "instructions.md", instructions_text(args.arms))
    write(out / "run-plan.json", dump({
        "schema": "eval-run-plan/1", "suite": data.get("suite"), "suite_sha256": sha((suite / "suite.json").read_bytes()),
        "arms": args.arms, "differs_between_arms": "only whether a skill is loaded, and which one", "tasks": plan}))
    held = sum(1 for item in plan if item["split"] == "holdout")
    print("写了 %d 道题的请求，在 %s。每一臂拿到的是同一份文件；几臂之间只差装没装技能、装的哪一版（见 arms.md）。"
          "发给各臂和评审的话照 instructions.md 的原文发，不另写。%s" % (
        len(plan), out, "其中最终留出题 %d 道：候选版定下来以后才跑，跑过、看过产出再改规则的，那道题要转成开发题。" % held if held else ""))
    return 0


# ---------------------------------------------------------------- blind

OUTPUT_EXT = (".md", ".txt")


def layout(raw):
    crlf, lf = raw.count(b"\r\n"), raw.count(b"\n")
    return {"bom": raw.startswith(b"\xef\xbb\xbf"), "newline": "none" if not lf else "crlf" if crlf == lf else "lf" if not crlf else "mixed",
            "final_newline": raw.endswith(b"\n")}


def script_names():
    """Stems of the scripts the skills ship: an output that names one was written with a skill loaded."""
    root = REPO / "skills"
    stems = {path.stem for path in root.glob("*/scripts/*.py")} if root.is_dir() else set()
    return sorted(stem for stem in stems if len(stem) >= 6 and not stem.startswith("_"))


def ascii_word(char):
    return char.isascii() and (char.isalnum() or char == "_")


def occurrences(lowered, needle, bounded):
    start = lowered.find(needle)
    while start != -1:
        end = start + len(needle)
        if not bounded or not ((start and ascii_word(lowered[start - 1])) or (end < len(lowered) and ascii_word(lowered[end]))):
            yield start, end
        start = lowered.find(needle, start + 1)


def identity_leaks(text, arms, scripts=()):
    """[(start, end, why, strippable)], overlaps merged. Words that are also ordinary prose are reported only."""
    spans = []
    lowered = text.lower()
    for name in IDENTITY:
        spans += [(start, end, STRONG, True) for start, end in occurrences(lowered, name.lower(), False)]
    for arm in arms:
        spans += [(start, end, "臂名", True) for start, end in occurrences(lowered, arm.lower(), True)]
    for stem in scripts:
        for start, end in occurrences(lowered, stem.lower(), True):
            spans.append((start, end + 3 if lowered.startswith(".py", end) else end, "技能脚本的名字", True))
    for name in DELIVERY:
        spans += [(start, end, WEAK, False) for start, end in occurrences(lowered, name.lower(), False)]
    spans += [(m.start(), m.end(), "版本号", True) for m in VERSION_LIKE.finditer(text)]
    spans += [(m.start(), m.end(), "文件路径", True) for m in PATH_LIKE.finditer(text) if re.search(r"[A-Za-z]", m.group())]
    merged = []
    for start, end, why, strippable in sorted(spans, key=lambda span: (span[0], -span[1], not span[3])):
        if merged and start < merged[-1][1]:
            first = merged[-1]
            merged[-1] = (first[0], max(end, first[1]), first[2] if first[3] or not strippable else why, first[3] or strippable)
        else:
            merged.append((start, end, why, strippable))
    return merged


def judge_sheet(task, dims):
    low, high = task["length_hanzi"]["output"]
    if task["type"] == "draft":
        length = ["## 产出字数（写作要求里写明了，算硬约束）", "",
                  "汉字 %d 到 %d 个（只数汉字，不数标点和空格）。不在这个范围里的，记进 hard_failures。" % (low, high)]
    else:
        length = ["## 产出字数（只作参考，不算硬约束）", "",
                  "作者没有提字数。照原文的长短，改完大致在汉字 %d 到 %d 个之间（只数汉字，不数标点和空格）。" % (low, high),
                  "出了这个范围不记进 hard_failures；你认为因此删多了或者添多了的，在“改坏或不合要求”里引原句说明。"]
    lines = ["# %s 评审依据" % task["id"], ""] + length + ["", "## 硬约束（每一份产出逐条核对）", ""]
    lines += ["- %s〔%s〕%s" % (c["id"], KINDS.get(c["kind"], c["kind"]), c["text"]) for c in task["hard_constraints"]]
    lines += ["", "## 这道题评的维度", ""]
    lines += ["- `%s` %s%s：%s" % (d, dims[d]["name"], "（硬）" if dims[d]["hard"] else "", dims[d]["question"])
              for d in task["dimensions"]]
    return ("\n".join(lines) + "\n").encode("utf-8")


def letter_orders(seed, arms, tasks):
    """{task id: arms in letter order}. Within each split and type the tasks are put in a seeded order and the arms
    take turns, so every arm holds every letter equally often there, give or take one. A coin per task would leave
    one arm as A in most of a dozen tasks often enough that a judge's liking for a position passes for a result."""
    key = lambda *parts: sha("\0".join((seed,) + parts).encode("utf-8"))
    groups, orders = {}, {}
    for tid, split, kind in tasks:
        groups.setdefault((split, kind), []).append(tid)
    for (split, kind), ids in groups.items():
        first = sorted(arms, key=lambda arm: key(split, kind, arm))
        for turn, tid in enumerate(sorted(ids, key=key)):
            shift = turn % len(arms)
            orders[tid] = first[shift:] + first[:shift]
    return orders


def mirrored_orders(earlier, seeded):
    """({task id: arms in letter order}, [tasks the earlier mapping did not pack]). Each order is the earlier
    mapping's order for that task moved one seat on: the arm that was A goes last and every other arm moves up a
    letter. With two arms that is the two swapped, so the pair is read once in each order. With three arms every arm
    changes seat, but one mirror is not every order: it takes three packings (a mirror, then a mirror of the mirror)
    for each arm to have held each letter once, and even then a pair of arms is read two times one way round and
    once the other. A task the earlier mapping did not pack (its output failed or was missing that time) has nothing
    to be mirrored from: it keeps the seeded order and is named, so that it is not taken for a mirrored one.
    summarize counts what was actually done."""
    orders, lacking = {}, []
    for tid, order in seeded.items():
        if tid not in earlier["tasks"]:
            orders[tid] = order
            lacking.append(tid)
            continue
        letters = earlier["tasks"][tid]["letters"]
        order = [letters[letter] for letter in sorted(letters)]
        orders[tid] = order[1:] + order[:1]
    return orders, sorted(lacking)


MIRROR_ORDER = ("mirror of an earlier mapping (named under mirrors by its sha256 and run label): for each task the letter "
                "order of that mapping moved one seat on, so its A is last here and every other arm is one letter up; "
                "with two arms the two are swapped. The seed is recorded and did not set the order")
MIRROR_ORDER_REST = (" of a mirrored task. The tasks listed under mirrors.not_mirrored were not packed in that mapping: "
                     "they are in the order the seed gives and have been read in one letter order only")


def output_role(name):
    """('E01', 'output' or 'notes') for a file name an arm folder may hold, else None."""
    for ext in OUTPUT_EXT:
        if name.endswith(".notes" + ext):
            return name[:-len(".notes" + ext)], "notes"
    for ext in OUTPUT_EXT:
        if name.endswith(ext):
            return name[:-len(ext)], "output"
    return None


def cmd_blind(args):
    suite, outputs, out, mapping_path = Path(args.suite), Path(args.outputs), Path(args.out), Path(args.mapping)
    need(outputs.is_dir(), "产出目录不在：%s" % outputs)
    arms = args.arms or sorted(p.name for p in outputs.iterdir() if p.is_dir())
    need(2 <= len(arms) <= 3 and len(set(arms)) == len(arms) and all(identifier(a) and (outputs / a).is_dir() for a in arms),
         "要两到三臂，每臂一个文件夹（%s 下现在是：%s）" % (outputs, "、".join(arms) or "空的"))
    inside = out.resolve() in mapping_path.resolve().parents or mapping_path.resolve() == out.resolve()
    need(not inside, "映射表不能放在评审包目录里面，评审会看到：%s" % mapping_path)
    need(not mapping_path.exists(), "映射表已经在了，不覆盖：%s" % mapping_path)
    empty_dir(out, "评审包目录")
    data = load_suite(suite)
    dims = {d["id"]: d for d in data["dimensions"]}
    known = {task["id"] for task in data["tasks"]}
    planned = None
    if args.plan:
        plan = load_json(args.plan, "运行计划")
        need(isinstance(plan, dict) and plan.get("schema") == "eval-run-plan/1" and isinstance(plan.get("tasks"), list)
             and all(isinstance(item, dict) and isinstance(item.get("id"), str) for item in plan["tasks"]),
             "运行计划不是 prompts 写出来的那一种：%s" % args.plan)
        planned = [item["id"] for item in plan["tasks"]]
        need(set(planned) <= known, "运行计划里有清单没有的题：%s" % " ".join(sorted(set(planned) - known)))
    record = {"schema": "eval-blind/1", "suite": data.get("suite"), "suite_sha256": sha((suite / "suite.json").read_bytes()),
              "run": args.run, "seed": args.seed, "arms": arms,
              "order": "within each split and type: tasks in the order of sha256(seed, task id), arms taking turns at each "
                       "letter from the order of sha256(seed, split, type, arm)",
              "dimensions": {d: {"name": dims[d]["name"], "hard": dims[d]["hard"]} for d in dims},
              "planned": planned, "tasks": {}, "missing": [], "failed": [], "stray": [], "info": {}}
    earlier = None
    if args.mirror:
        mirror_path = Path(args.mirror)
        earlier = load_json(mirror_path, "要对调的映射表")
        check_mapping(earlier, mirror_path)
        need(earlier.get("suite_sha256") == record["suite_sha256"],
             "要对调的那份映射表是照另一份题集清单做的（suite.json 的 sha256 不一样），对调不了：%s" % mirror_path)
        need(sorted(earlier["arms"]) == sorted(arms), "要对调的那份映射表里的臂（%s）和这一次的（%s）不一样，对调不了：%s" % (
            "、".join(earlier["arms"]), "、".join(arms), mirror_path))
        # The arms in the order of the earlier mapping, whatever order they were named in here: summarize reads the
        # two mappings together only when they list the arms alike.
        arms = record["arms"] = list(earlier["arms"])
        record["order"] = MIRROR_ORDER
        # Named by what it is, not by where it lay: the path is a place on one machine.
        record["mirrors"] = {"sha256": sha(mirror_path.read_bytes()), "run": earlier.get("run")}
    notes, asides, ready = [], [], []
    if earlier is not None and earlier.get("run") == args.run:
        asides.append("--run 和要对调的那份映射表的运行标签一样（都是 %s），汇总里分不清哪一句说的是哪一套；"
                      "同一批产出再做一套的，给这一套另起一个标签（例如 --run %sm）" % (args.run, args.run))
    for arm in arms:
        for path in sorted((outputs / arm).iterdir()):
            role = output_role(path.name) if path.is_file() else None
            if role is None or role[0] not in known:
                record["stray"].append({"arm": arm, "file": path.name})
                notes.append("%s／%s：不是“题号.md”“题号.txt”，也不是“题号.notes.md”，没有用它；题号写错了的改过来再做" % (arm, path.name))
    remember = lambda task: record["info"].setdefault(task["id"], {
        "type": task["type"], "split": task["split"], "dimensions": list(task["dimensions"])})
    for task in data["tasks"]:
        tid, found, companions = task["id"], {}, {}
        for arm in arms:
            for kind, into in (("", found), (".notes", companions)):
                files = [outputs / arm / (tid + kind + ext) for ext in OUTPUT_EXT if (outputs / arm / (tid + kind + ext)).is_file()]
                need(len(files) < 2, "%s 这一臂的 %s%s 既有 .md 又有 .txt，只留一份" % (arm, tid, kind))
                if files:
                    into[arm] = files[0]
        if not found:
            if planned is not None and tid in planned:
                record["missing"].append({"task": tid, "arms": list(arms)})
                remember(task)
                notes.append("%s：运行计划里有这道题，可是哪一臂都没有产出，这道题没有做评审包" % tid)
            continue
        if planned is not None and tid not in planned:
            notes.append("%s：有产出，可是不在运行计划里（照样做了评审包）" % tid)
        if len(found) < len(arms):
            lacking = [arm for arm in arms if arm not in found]
            record["missing"].append({"task": tid, "arms": lacking})
            remember(task)
            notes.append("%s：缺 %s 的产出，这道题没有做评审包" % (tid, "、".join(lacking)))
            continue
        raws, texts, failed = {arm: found[arm].read_bytes() for arm in arms}, {}, False
        for arm in arms:
            try:
                texts[arm] = raws[arm].decode("utf-8-sig")
            except UnicodeDecodeError:
                texts[arm] = None
            if not (texts[arm] or "").strip():
                reason = "empty" if texts[arm] is not None else "not UTF-8"
                record["failed"].append({"task": tid, "arm": arm, "reason": reason})
                notes.append("%s：%s 的产出%s，记成这一臂在这道题上的失败，不做评审包" % (tid, arm, "是空的" if reason == "empty" else "不是 UTF-8"))
                failed = True
        if failed:
            remember(task)
            continue
        ready.append((task, found, companions, raws, texts))
    orders = letter_orders(args.seed, arms, [(task["id"], task["split"], task["type"]) for task, _, _, _, _ in ready])
    if earlier is not None:
        orders, lacking = mirrored_orders(earlier, orders)
        if lacking:
            record["order"] += MIRROR_ORDER_REST
            record["mirrors"]["not_mirrored"] = lacking
            notes.append("要对调的那份映射表里没有这几道题（那一次它们没有做成评审包）：%s。这几道没法对调，字母照 --seed 排，"
                         "只有一种字母顺序；汇总会把它们列成没有对调的题" % "、".join(lacking))
        extra = sorted(set(earlier["tasks"]) - set(orders))
        if extra:
            asides.append("要对调的那份映射表里有、这一次没有做评审包的题：%s。这几道只有一种字母顺序" % "、".join(extra))
    scripts, packets = script_names(), []
    for task, found, companions, raws, texts in ready:
        tid = task["id"]
        _, _, _, task_raw = read_task(suite, task)
        entry = {"type": task["type"], "split": task["split"], "dimensions": list(task["dimensions"]),
                 "ask_damaged": asks_damaged(task), "length_is_hard": task["type"] == "draft",
                 "letters": {}, "packets": {}, "raw": {}, "leaks": {}, "stripped": {}, "mechanical": {}, "identical": [],
                 "notes_files": {arm: {"file": path.name, "sha256": sha(path.read_bytes())} for arm, path in companions.items()}}
        for arm, path in companions.items():
            asides.append("%s／%s：另有一份说明 %s，没有放进评审包，也不数它的字" % (tid, arm, path.name))
        files = {"task.md": task_raw, "constraints.md": judge_sheet(task, dims)}
        low, high = task["length_hanzi"]["output"]
        for letter, arm in zip(LETTERS, orders[tid]):
            raw, text = raws[arm], texts[arm]
            leaks = identity_leaks(text, arms, scripts)
            if leaks:
                entry["leaks"][arm] = [{"line": text.count("\n", 0, start) + 1, "text": text[start:end], "why": why, "strippable": strippable}
                                       for start, end, why, strippable in leaks]
                for item in entry["leaks"][arm]:
                    notes.append("%s／%s 第 %d 行：产出里有%s“%s”" % (tid, arm, item["line"], item["why"], item["text"]))
                sure = [(start, end) for start, end, _, strippable in leaks if strippable]
                if args.strip_reported and sure:
                    for start, end in reversed(sure):
                        text = text[:start] + text[end:]
                    raw = text.encode("utf-8")
                    entry["stripped"][arm] = len(sure)
            n = hanzi(text)
            entry["mechanical"][arm] = {"hanzi": n, "in_range": low <= n <= high, "lines_missing": [
                c["id"] for c in task["hard_constraints"] if isinstance(c.get("literal"), str) and c["literal"] not in text]}
            entry["letters"][letter] = arm
            entry["packets"][letter] = sha(raw)
            entry["raw"][arm] = dict(layout(raws[arm]), file=found[arm].name, sha256=sha(raws[arm]))
            files[letter + ".md"] = raw
        entry["packets"].update({name: sha(files[name]) for name in ("task.md", "constraints.md")})
        for index, first in enumerate(arms):
            for second in arms[index + 1:]:
                if raws[first] == raws[second]:
                    entry["identical"].append([first, second])
                    notes.append("%s：%s 和 %s 的产出逐字节相同" % (tid, first, second))
                elif layout_of(entry, first) != layout_of(entry, second):
                    notes.append("%s：%s 和 %s 的换行、BOM 或末尾换行不一样，评审可能凭这个认出是哪一臂（已记进映射表）" % (tid, first, second))
        record["tasks"][tid] = entry
        packets.append((tid, files))
    need(packets or notes, "在 %s 下没有找到任何一道题的产出（要 臂名/题号.md 或 .txt）" % outputs)
    for tid, files in packets:
        for name, raw in files.items():
            write(out / tid / name, raw)
    write(mapping_path, dump(record))
    for note in notes:
        print("留意：" + note)
    for aside in asides:
        print("记下：" + aside)
    stripped = sum(len(entry["stripped"]) for entry in record["tasks"].values())
    reported = [item for entry in record["tasks"].values() for items in entry["leaks"].values() for item in items]
    tail = []
    if stripped:
        tail.append("有 %d 份评审副本去掉了上面报的名字、版本号和路径，原始产出没有动。" % stripped)
    elif any(item["strippable"] for item in reported):
        tail.append("上面报的身份线索没有动产出；要不要去掉由协调者定（--strip-reported 只去名字、版本号和路径这几处）。")
    if any(not item["strippable"] for item in reported):
        tail.append("“%s”那一类只报不去：那一处是说明，就把说明从每一臂的评审用稿里挪出去（另存成 题号.notes.md）再重做；是正文，就留着。" % WEAK[:9])
    if earlier is not None:
        tail.append("字母顺序是照 --mirror 给的那份映射表对调的（运行 %s），%s" % (earlier.get("run"), (
            "--seed 只用来排那份映射表里没有的题（%s）。" % "、".join(record["mirrors"]["not_mirrored"])
            if "not_mirrored" in record["mirrors"] else "--seed 只记下来，没有用来定顺序。")))
    print("做了 %d 道题的评审包，在 %s；映射表在 %s，评审完以前不给评审看。%s" % (len(packets), out, mapping_path, "".join(tail)))
    return 1 if notes else 0


def layout_of(entry, arm):
    return {key: value for key, value in entry["raw"][arm].items() if key not in ("file", "sha256")}


# ---------------------------------------------------------------- verdicts

def cmd_template(args):
    suite, packets, out = Path(args.suite), Path(args.packets), Path(args.out)
    need(packets.is_dir(), "评审包目录不在：%s" % packets)
    tasks = {t["id"]: t for t in load_suite(suite)["tasks"]}
    empty_dir(out, "输出目录")
    done = 0
    for folder in sorted(p for p in packets.iterdir() if p.is_dir()):
        letters = [letter for letter in LETTERS if (folder / (letter + ".md")).is_file()]
        need(folder.name in tasks and len(letters) >= 2, "%s 不像一道题的评审包" % folder)
        task = tasks[folder.name]
        verdict = {"task": folder.name, "judge": {"id": "", "mode": ""},
                   "packets": {letter: sha((folder / (letter + ".md")).read_bytes()) for letter in letters},
                   "dimensions": {d: {"result": "", "evidence": ""} for d in task["dimensions"]},
                   "hard_failures": {letter: [] for letter in letters},
                   "notes": {letter: {"残留": [], "新模板": [], "改坏或不合要求": []} for letter in letters}}
        if asks_damaged(task):
            verdict["damaged"] = {letter: None for letter in letters}
        write(out / (folder.name + ".json"), dump(verdict))
        done += 1
    need(done, "评审包目录里没有题：%s" % packets)
    print("写了 %d 份空白裁决，在 %s。每位评审一份副本；填法见 docs/evals/rubric.md。" % (done, out))
    return 0


def ranks(result, letters):
    """Letter -> rank (0 is best) from a result: one letter (two outputs only), 'tie', or a best-first list whose
    items are letters or lists of tied letters."""
    if result == "tie":
        return {letter: 0 for letter in letters}
    if isinstance(result, str):
        need(result in letters and len(letters) == 2, "result 认不出")
        return {letter: int(letter != result) for letter in letters}
    need(isinstance(result, list) and result, "result 认不出")
    order = {}
    for rank, item in enumerate(result):
        for letter in item if isinstance(item, list) else [item]:
            need(isinstance(letter, str) and letter in letters and letter not in order, "result 里的字母不对")
            order[letter] = rank
    need(set(order) == set(letters), "result 要把每一份产出都排进去")
    return order


def read_verdict(verdict, entry, fallback_judge):
    """Check one verdict against its packet; return (judge id, mode, {dimension: ranks or word}, failures, damaged)."""
    letters = entry["letters"]
    judge = verdict.get("judge")
    need(isinstance(judge, dict) and word(judge.get("mode"), MODES), "judge.mode 要是 self_check、independent_agent 或 human")
    judge_id = judge.get("id") or fallback_judge
    need(isinstance(judge_id, str) and judge_id.strip(), "judge.id 没有写")
    need(isinstance(verdict.get("dimensions"), dict), "dimensions 要是对象")
    results = {}
    for dim, item in verdict["dimensions"].items():
        need(dim in entry["dimensions"], "这道题不评维度 %s" % dim)
        need(isinstance(item, dict), "%s 要是对象" % dim)
        result = item.get("result")
        if isinstance(result, str) and result in ("insufficient", "untested"):
            results[dim] = result
            continue
        results[dim] = ranks(result, letters)
        need(isinstance(item.get("evidence"), str) and item["evidence"].strip(), "%s 有结论但没有引证" % dim)
    failures = verdict.get("hard_failures") or {}
    need(isinstance(failures, dict) and set(failures) <= set(letters)
         and all(isinstance(v, list) and all(isinstance(x, str) for x in v) for v in failures.values()), "hard_failures 写坏了")
    damaged = verdict.get("damaged") or {}
    need(isinstance(damaged, dict) and set(damaged) <= set(letters)
         and all(v is None or isinstance(v, bool) for v in damaged.values()), "damaged 写坏了")
    return judge_id, judge["mode"], results, failures, damaged


def merge(values, hard):
    """One outcome from every answer there is for a task and a dimension: every judge of every run, in one pool.
    On a hard dimension any regression stands. Elsewhere answers that point both ways are insufficient evidence,
    wherever they come from (two judges of one run, or two runs). Improved needs every answer decided, none of them
    regressed and at least one improved; one judge who could not tell keeps it at insufficient evidence."""
    if "regressed" in values and (hard or "improved" not in values):
        return "regressed"
    if "regressed" in values:
        return "insufficient"
    if not values or "untested" in values:
        return "untested"
    if "insufficient" in values:
        return "insufficient"
    return "improved" if "improved" in values else "same"


def agreement(outcome, said):
    """How an improved or regressed outcome came about, from what the judges themselves answered for the task and
    dimension (every judge of every run): 'unanimous' when each answer that took a side or called a tie says it,
    'partial' when only some do (the others tied, or on a hard dimension went the other way), 'by_rule' when no
    judge says it and the outcome is there because the tool counted a hard failure. None for any other outcome.
    An answer of insufficient or untested is not an answer here."""
    if outcome not in ("improved", "regressed"):
        return None
    answered = [value for value in said if value in ("improved", "same", "regressed")]
    hits = answered.count(outcome)
    return "by_rule" if not hits else "unanimous" if hits == len(answered) else "partial"


def versus(result, letters, base, arm):
    if isinstance(result, str):
        return result
    by_arm = {letters[letter]: rank for letter, rank in result.items()}
    return "same" if by_arm[arm] == by_arm[base] else "improved" if by_arm[arm] < by_arm[base] else "regressed"


def net(values):
    """Which way a handful of answers lean by plain count: more improved than regressed, more regressed, or level.
    Only the position section uses this. The tables are made by merge, which is stricter and is not touched."""
    up, down = values.count("improved"), values.count("regressed")
    return "improved" if up > down else "regressed" if down > up else "same"


def paired(ahead):
    """The two halves of a task and dimension (each a list of (judge, answer)), cut down to the judges who gave an
    answer in both. A liking for a letter belongs to a judge: it cancels only where that same judge read both
    orders, so an answer from a judge who read one order only is left out of the reading across orders."""
    both = set.intersection(*({judge for judge, _ in half} for half in ahead.values()))
    return {arm: [value for judge, value in half if judge in both] for arm, half in ahead.items()}


def across_orders(ahead):
    """One task and dimension of one pair, read with each of the two arms ahead of the other in the letters.
    ahead is {arm ahead: [(judge, answer)]}. Only judges who answered in both orders are read (see paired).
    'holds': their answers lean the same way in both orders. 'flips': they lean one way in one order and the other
    way in the other, which is what a liking for a letter looks like. 'one_sided': they lean in one order and are
    level in the other. 'level': level in both. 'single_order': one of the two orders was never answered.
    'unpaired': both orders were answered, but no judge answered both."""
    if not all(ahead.values()):
        return "single_order"
    first, second = (net(values) if values else None for values in paired(ahead).values())
    if first is None:
        return "unpaired"
    if first == second:
        return "level" if first == "same" else "holds"
    return "one_sided" if "same" in (first, second) else "flips"


ORDER_WORDS = {"holds": "两种顺序同向", "flips": "随顺序翻转", "one_sided": "只在一种顺序下分出高下", "level": "两种顺序都持平",
               "unpaired": "两种顺序不是同一位评审", "single_order": "只有一种顺序"}
ONE_ORDER = ("unpaired", "single_order")   # no judge's answers are there for both orders


def same_outputs(runs, arms):
    """One number per mapping, the same for mappings made over the very same outputs: they pack at least one task in
    common and every task they both pack has the same bytes for every arm. Such mappings are one run read more than
    once (a mirrored packing of it, say, even one that packs a task fewer), not several runs. A mapping that does not
    record what it packed is a group of its own."""
    packed = [{tid: [entry.get("raw", {}).get(arm, {}).get("sha256") for arm in arms] for tid, entry in run["tasks"].items()}
              for run in runs]
    group = list(range(len(runs)))
    for later in range(len(runs)):
        for sooner in range(later):
            shared = set(packed[later]) & set(packed[sooner])
            if shared and all(packed[later][tid] == packed[sooner][tid] and all(isinstance(v, str) for v in packed[later][tid])
                              for tid in shared):
                group = [group[sooner] if mark == group[later] else mark for mark in group]
    return group


def check_mapping(run, path):
    """A mapping file that is not what blind writes is an input error, said in one line, not a traceback."""
    bad = lambda detail: "映射表不是 blind 写出来的那一种（%s）：%s" % (detail, path)
    need(isinstance(run, dict) and run.get("schema") == "eval-blind/1", bad("schema"))
    arms = run.get("arms")
    need(isinstance(arms, list) and 2 <= len(arms) <= 3 and all(identifier(a) for a in arms) and len(set(arms)) == len(arms), bad("arms"))
    dims = run.get("dimensions")
    need(isinstance(dims, dict) and dims and all(isinstance(v, dict) and isinstance(v.get("name"), str) and isinstance(v.get("hard"), bool)
                                               for v in dims.values()), bad("dimensions"))
    need(isinstance(run.get("tasks"), dict), bad("tasks"))
    meta = lambda e: (isinstance(e, dict) and word(e.get("type"), TYPES) and word(e.get("split"), SPLITS)
                      and isinstance(e.get("dimensions"), list) and all(word(d, dims) for d in e["dimensions"]))
    for tid, e in run["tasks"].items():
        ok = (meta(e) and isinstance(e.get("letters"), dict) and set(e["letters"]) <= set(LETTERS)
              and sorted(v for v in e["letters"].values() if isinstance(v, str)) == sorted(arms)
              and isinstance(e.get("packets"), dict) and all(isinstance(e["packets"].get(letter), str) for letter in e["letters"])
              and isinstance(e.get("mechanical"), dict) and all(
                  isinstance(e["mechanical"].get(arm), dict) and type(e["mechanical"][arm].get("hanzi")) is int
                  and isinstance(e["mechanical"][arm].get("in_range"), bool)
                  and isinstance(e["mechanical"][arm].get("lines_missing"), list)
                  and all(isinstance(x, str) for x in e["mechanical"][arm]["lines_missing"]) for arm in arms)
              and isinstance(e.get("identical", []), list)
              and all(isinstance(p, list) and len(p) == 2 and all(word(a, arms) for a in p) for p in e.get("identical", []))
              and all(isinstance(e.get(key, {}), dict) for key in ("leaks", "stripped", "raw"))
              and all(isinstance(items, list) and all(isinstance(i, dict) and isinstance(i.get("text"), str) for i in items)
                      for items in e.get("leaks", {}).values())
              and all(isinstance(v, dict) for v in e.get("raw", {}).values()))
        need(ok, bad("tasks.%s" % tid))
    need(isinstance(run.get("failed"), list) and all(
        isinstance(i, dict) and isinstance(i.get("task"), str) and word(i.get("arm"), arms) and isinstance(i.get("reason"), str)
        for i in run["failed"]), bad("failed"))
    need(isinstance(run.get("missing"), list) and all(
        isinstance(i, dict) and isinstance(i.get("task"), str) and isinstance(i.get("arms"), list) and all(word(a, arms) for a in i["arms"])
        for i in run["missing"]), bad("missing"))
    need(isinstance(run.get("info", {}), dict) and all(meta(e) for e in run.get("info", {}).values()), bad("info"))
    mirrors = run.get("mirrors", {"sha256": ""})
    need(isinstance(mirrors, dict) and isinstance(mirrors.get("sha256"), str) and isinstance(mirrors.get("run"), (str, type(None)))
         and isinstance(mirrors.get("not_mirrored", []), list) and all(isinstance(t, str) for t in mirrors.get("not_mirrored", [])),
         bad("mirrors"))


def cmd_summarize(args):
    runs, mapping_hashes = [], []
    for path in args.mapping:
        run = load_json(path, "映射表")
        check_mapping(run, path)
        runs.append(run)
        mapping_hashes.append(sha(Path(path).read_bytes()))
    arms, dims = runs[0]["arms"], runs[0]["dimensions"]
    need(all(r["arms"] == arms and r["dimensions"] == dims for r in runs), "几份映射表的臂或维度不一样，不能合在一起算")
    base = args.baseline or arms[0]
    need(base in arms, "--baseline 要是这几臂之一：%s" % "、".join(arms))
    ordered = [base] + [arm for arm in arms if arm != base]
    pairs = [(first, second) for index, first in enumerate(ordered) for second in ordered[index + 1:]]
    accepted, problems, judges = {}, [], {}  # accepted[(run index, task)] = {judge: (results, failures, damaged)}
    for root in map(Path, args.verdicts):
        need(root.is_dir(), "裁决目录不在：%s" % root)
        for path in sorted(root.rglob("*.json")):
            rel, verdict = path.relative_to(root), None
            try:
                verdict = load_json(path, "裁决")
                need(isinstance(verdict, dict) and isinstance(verdict.get("packets"), dict), "不是一份裁决")
                tid = verdict.get("task")
                need(isinstance(tid, str), "task 要写题号")
                candidates = [(index, run["tasks"][tid]) for index, run in enumerate(runs) if tid in run["tasks"]]
                need(candidates, "映射表里没有这道题：%s" % tid)
                fits = [(index, entry) for index, entry in candidates
                        if verdict["packets"] == {letter: entry["packets"][letter] for letter in entry["letters"]}]
                if not fits:
                    problems.append({"file": rel.as_posix(), "task": tid, "why": "拒收：裁决里的评审包哈希和映射表对不上，评的不是这一份材料"})
                    continue
                parsed = read_verdict(verdict, fits[0][1], rel.parts[0] if len(rel.parts) > 1 else None)
                slot = next((index for index, _ in fits if parsed[0] not in accepted.get((index, tid), {})), None)
                need(slot is not None, "同一位评审对同一份评审包交了两份裁决")
                accepted.setdefault((slot, tid), {})[parsed[0]] = parsed[2:]
                judges.setdefault(parsed[0], set()).add(parsed[1])
            except (InputError, TypeError, KeyError, AttributeError, IndexError) as error:
                task = verdict.get("task") if isinstance(verdict, dict) else None
                why = str(error) if isinstance(error, InputError) else "读不下去（%s：%s）" % (type(error).__name__, error)
                problems.append({"file": rel.as_posix(), "task": task if isinstance(task, str) else None, "why": "写坏了：%s" % why})
    task_info, votes, forced, by_judge, hard_failures, mechanical, no_verdict = {}, {}, {}, {}, [], {}, []
    damage = {"keep": {}, "asked": {}}
    failing_tasks = {arm: {} for arm in arms}       # arm -> task -> [why this output fails a hard constraint]
    unjudged = {}                                   # task -> {"failed": {arm: reason}, "missing": [arm], "run": label}
    judge_notes, positions, cues, layouts, identicals, not_blind = [], {}, [], [], [], set()
    slot_of = lambda pair, tid, dim_ids: votes.setdefault(pair, {}).setdefault(tid, {d: [] for d in dim_ids})
    seat_first = {}   # judge -> arm at A -> letter -> how often that letter was put first
    read_as = {}      # task -> judge -> [the arms in letter order, once for each packing that judge answered]
    packed_as = {}    # task -> [(which batch of outputs, the arms in letter order), one for each mapping that packs it]
    by_order = {}     # pair -> task -> dimension -> {arm ahead in the letters: [(judge, answer)]}
    batch = same_outputs(runs, arms)
    voiced = {}  # pair -> task -> dimension -> what the judges themselves answered, without what the tool adds
    for index, run in enumerate(runs):
        label = run.get("run")
        for tid, entry in run["tasks"].items():
            task_info[tid] = entry
            letters = entry["letters"]
            got = accepted.get((index, tid), {})
            if not got:
                no_verdict.append({"task": tid, "run": label})
            seat = {arm: letter for letter, arm in letters.items()}
            head = letters[min(letters)]
            in_order = tuple(letters[letter] for letter in sorted(letters))
            packed_as.setdefault(tid, []).append((batch[index], in_order))
            for judge in got:
                read_as.setdefault(tid, {}).setdefault(judge, []).append(in_order)
            read_as.setdefault(tid, {})
            length_hard = entry.get("length_is_hard", entry["type"] == "draft")
            failing = {arm: {} for arm in arms}   # arm -> {which failure: how to say it}
            for arm, check in entry["mechanical"].items():
                stats = mechanical.setdefault(arm, {"outputs": 0, "out_of_range": [], "lines_missing": []})
                stats["outputs"] += 1
                if not check["in_range"]:
                    stats["out_of_range"].append("%s（%d 个汉字%s）" % (tid, check["hanzi"], "" if length_hard else "，只作参考"))
                    if length_hard and arm in failing:
                        failing[arm]["length"] = "运行 %s：字数出界（%d 个汉字）" % (label, check["hanzi"])
                stats["lines_missing"] += ["%s %s" % (tid, cid) for cid in check["lines_missing"]]
                for cid in check["lines_missing"] if arm in failing else []:
                    failing[arm]["line " + cid] = "运行 %s：原句没留住（%s）" % (label, cid)
            for judge, (results, failures, damaged) in sorted(got.items()):
                listed = {letter: bool(failures.get(letter)) for letter in letters}
                for letter, items in failures.items():
                    hard_failures += [{"arm": letters[letter], "task": tid, "split": entry["split"], "run": label,
                                       "judge": judge, "text": text} for text in items]
                    if items:
                        failing[letters[letter]]["judge " + judge] = "运行 %s：评审 %s 报了 %d 条" % (label, judge, len(items))
                kind = "keep" if entry["type"] == "keep" else "asked" if entry.get("ask_damaged") else None
                for letter, value in damaged.items():
                    if kind and value is not None:
                        damage[kind].setdefault(letters[letter], {}).setdefault((index, tid), []).append(value)
                answer = results.get(HARD_DIMENSION)
                if isinstance(answer, dict):
                    odd = sorted(letter for letter in letters if listed[letter]
                                 and any(not listed[other] and answer[letter] <= answer[other] for other in letters))
                    if odd:
                        judge_notes.append({"judge": judge, "task": tid, "run": label, "why": "给 %s 列了硬约束失败，另一份没有列，“%s”一维却没有判它差" % (
                            "、".join(letters[letter] for letter in odd), dims[HARD_DIMENSION]["name"] if HARD_DIMENSION in dims else HARD_DIMENSION)})
                for answer in results.values():
                    if isinstance(answer, dict) and len(set(answer.values())) > 1:
                        chosen = positions.setdefault(judge, dict.fromkeys(LETTERS[:len(letters)], 0))
                        split_by = seat_first.setdefault(judge, {arm: dict.fromkeys(LETTERS[:len(letters)], 0) for arm in arms})
                        for letter, rank in answer.items():
                            chosen[letter] += rank == 0
                            split_by[head][letter] += rank == 0
            same_bytes = {frozenset(pair) for pair in entry.get("identical", [])}
            identicals += [{"task": tid, "run": label, "arms": pair} for pair in entry.get("identical", [])]
            for first, second in pairs:
                slot = slot_of((first, second), tid, entry["dimensions"])
                identical = frozenset((first, second)) in same_bytes
                for dim in entry["dimensions"]:
                    answers = {judge: versus(results.get(dim, "untested"), letters, first, second) for judge, (results, _, _) in got.items()}
                    for judge, answer in answers.items():
                        by_judge.setdefault((first, second), {}).setdefault(judge, {}).setdefault(dim, dict.fromkeys(OUTCOMES, 0))[answer] += 1
                        if identical and answer in ("improved", "regressed"):
                            judge_notes.append({"judge": judge, "task": tid, "run": label, "why": "%s 和 %s 的产出逐字节相同，“%s”一维却分了高下；这一对照旧记持平" % (
                                first, second, dims[dim]["name"])})
                    # No verdict for this run leaves the task untested, whatever another run says.
                    said = ["same"] * len(answers) if identical else list(answers.values())
                    slot[dim] += said or ["untested"]
                    voiced.setdefault((first, second), {}).setdefault(tid, {}).setdefault(dim, []).extend(said)
                    halves = by_order.setdefault((first, second), {}).setdefault(tid, {}).setdefault(dim, {first: [], second: []})
                    halves[min((first, second), key=seat.get)] += [(judge, value) for judge, value in zip(answers, said)
                                                                   if value in ("improved", "same", "regressed")]
                # A failure the baseline does not share: a kept line only this arm lost, a length only this arm
                # broke, a judge who filed something for this arm and nothing for the baseline.
                alone = [why for key, why in failing[second].items() if key not in failing[first]]
                if not identical and alone and HARD_DIMENSION in slot:
                    slot[HARD_DIMENSION].append("regressed")
                    forced.setdefault((first, second), {}).setdefault(tid, []).extend(alone)
            for arm, reasons in failing.items():
                if reasons:
                    failing_tasks[arm].setdefault(tid, []).extend(reasons.values())
            plain = {arm: layout_of(entry, arm) for arm in arms if arm in entry.get("raw", {})}
            if len({json.dumps(value, sort_keys=True) for value in plain.values()}) > 1:
                layouts.append({"task": tid, "run": label})
            left = {}
            for arm in arms:
                items = entry.get("leaks", {}).get(arm, [])
                strong = [i["text"] for i in items if i.get("strippable", True) and arm not in entry.get("stripped", {})]
                weak = [i["text"] for i in items if not i.get("strippable", True)]
                if strong or weak:
                    left[arm] = {"strong": strong, "weak": weak}
                    cues.append({"task": tid, "run": label, "arm": arm, "left_in_packet": strong, "reported_only": weak})
            if any(item["strong"] for item in left.values()) or (left and len(left) < len(arms) and any(item["weak"] for item in left.values())):
                not_blind.add(tid)
        gone = {}
        for item in run["failed"]:
            gone.setdefault(item["task"], {"failed": {}, "missing": []})["failed"][item["arm"]] = item["reason"]
        for item in run["missing"]:
            gone.setdefault(item["task"], {"failed": {}, "missing": []})["missing"] += item["arms"]
        for tid, what in gone.items():
            meta = run.get("info", {}).get(tid)
            record = unjudged.setdefault(tid, {"failed": {}, "missing": [], "runs": [], "split": meta["split"] if meta else None})
            record["failed"].update(what["failed"])
            record["missing"] += [arm for arm in what["missing"] if arm not in record["missing"]]
            record["runs"].append(label)
            for arm, reason in what["failed"].items():
                failing_tasks[arm].setdefault(tid, []).append("运行 %s：产出交不了评审（%s）" % (label, reason))
            if meta is None:
                continue
            task_info.setdefault(tid, meta)
            for first, second in pairs:
                slot = slot_of((first, second), tid, meta["dimensions"])
                # Only this direction is forced: the other arm's output was never read, so nothing says it is sound.
                if second in what["failed"] and first not in what["failed"] and first not in what["missing"] and HARD_DIMENSION in slot:
                    slot[HARD_DIMENSION].append("regressed")
                    forced.setdefault((first, second), {}).setdefault(tid, []).append("运行 %s：产出交不了评审（%s）" % (label, what["failed"][second]))
    tables = []
    for first, second in pairs:
        table = {"baseline": first, "arm": second, "splits": {}, "agreement": {}, "tasks": {},
                 "forced_regressions": forced.get((first, second), {}),
                 "not_judged": {tid: {"failed": sorted(a for a in what["failed"] if a in (first, second)),
                                      "missing": sorted(a for a in what["missing"] if a in (first, second))}
                                for tid, what in sorted(unjudged.items())}}
        for tid, by_dim in sorted(votes.get((first, second), {}).items()):
            entry = task_info[tid]
            table["tasks"][tid] = {dim: merge(values, dims[dim]["hard"]) for dim, values in by_dim.items()}
            for dim, outcome in table["tasks"][tid].items():
                cells = table["splits"].setdefault(entry["split"], {}).setdefault(dim, {})
                for column in ("all", entry["type"]):
                    cells.setdefault(column, dict.fromkeys(OUTCOMES, 0))[outcome] += 1
                agreed = table["agreement"].setdefault(entry["split"], {}).setdefault(dim, {
                    side: {"tasks": 0, "unanimous": 0, "partial": 0, "by_rule": 0, "partial_tasks": [], "by_rule_tasks": []}
                    for side in ("improved", "regressed")})
                how = agreement(outcome, voiced.get((first, second), {}).get(tid, {}).get(dim, []))
                if how:
                    agreed[outcome]["tasks"] += 1
                    agreed[outcome][how] += 1
                    if how != "unanimous":
                        agreed[outcome][how + "_tasks"].append(tid)
        tables.append(table)
    count = lambda votes_by_output: {"outputs": len(votes_by_output), "any_judge": sum(any(v) for v in votes_by_output.values()),
                                     "every_judge": sum(all(v) for v in votes_by_output.values())}
    failed = [dict(item, run=run.get("run")) for run in runs for item in run["failed"]]
    missing = [dict(item, run=run.get("run")) for run in runs for item in run["missing"]]
    stray = [dict(item, run=run.get("run")) for run in runs for item in run.get("stray", []) if isinstance(item, dict)]
    per_split = lambda chosen: {arm: {split: sorted(tid for tid, what in unjudged.items() if what["split"] == split and chosen(what, arm))
                                      for split in SPLITS} for arm in arms}
    packed = {tid: entry for run in runs for tid, entry in run["tasks"].items()}
    # Two mappings over the very same outputs are one run read twice (the second time with the letters moved), not
    # two runs. A mapping that does not record what it packed counts as a run of its own.
    batches = set(batch)
    modes_fine = bool(judges) and all(m <= {"independent_agent", "human"} for m in judges.values())
    summary = {
        "limits": {"tasks": len(packed), "by_split": {s: sum(1 for e in packed.values() if e["split"] == s) for s in SPLITS},
                   "runs_per_arm": len(batches), "judges": {j: sorted(m) for j, m in sorted(judges.items())}, "notes": args.note,
                   "blind": modes_fine and not not_blind, "not_blind_tasks": sorted(not_blind), "identity_cues": cues,
                   "layout_differences": layouts, "identical_outputs": identicals,
                   "failed_by_split": per_split(lambda what, arm: arm in what["failed"]),
                   "missing_by_split": per_split(lambda what, arm: arm in what["missing"])},
        "arms": ordered, "comparisons": tables, "hard_failures": hard_failures,
        "hard_failure_tasks": {arm: {tid: reasons for tid, reasons in sorted(failing_tasks[arm].items())} for arm in ordered},
        "keep_damage": {arm: count(v) for arm, v in sorted(damage["keep"].items())},
        "asked_damage": {arm: count(v) for arm, v in sorted(damage["asked"].items())},
        "mechanical": mechanical, "failed_outputs": failed, "missing_arms": missing, "stray_files": stray,
        "no_verdict": no_verdict, "verdict_problems": problems, "judge_notes": judge_notes,
        "by_judge": [{"baseline": a, "arm": b, "judges": by_judge.get((a, b), {})} for a, b in pairs],
        "preferred_letters": {judge: seats for judge, seats in sorted(positions.items())},
        "splits_of_tasks": {tid: entry["split"] for tid, entry in sorted(task_info.items())}}
    if len(batches) < len(runs):
        summary["limits"]["packings"] = len(runs)
    if args.position or any("mirrors" in run for run in runs):
        summary["position"] = position_report(runs, mapping_hashes, ordered, pairs, tables, task_info, positions, seat_first,
                                              read_as, packed_as, by_order, voiced)
    code = 1 if problems or no_verdict or failed or missing else 0
    if args.format == "json":
        print(json.dumps(summary, ensure_ascii=False, indent=2))
        return code
    print(render(summary, dims))
    return code


def position_report(runs, mapping_hashes, ordered, pairs, tables, task_info, positions, seat_first, read_as, packed_as,
                    by_order, voiced):
    """What the letters did: which letter each judge put first and with which arm at A, whether every judge read
    every task with each arm at A, and each arm ahead of each other arm, equally often, and which leanings are there
    in both orders of a pair. Counts only; nothing here changes a cell of the tables."""
    tasks = {}
    for tid, by_judge in sorted(read_as.items()):
        seats = {judge: {arm: sum(order[0] == arm for order in orders) for arm in ordered} for judge, orders in sorted(by_judge.items())}
        uneven = []
        for first, second in pairs:
            for judge, orders in sorted(by_judge.items()):
                ahead = sum(order.index(first) < order.index(second) for order in orders)
                if 2 * ahead != len(orders):
                    uneven.append({"baseline": first, "arm": second, "judge": judge, "ahead": {first: ahead, second: len(orders) - ahead}})
        lopsided = sorted(judge for judge, counts in seats.items() if len(set(counts.values())) > 1)
        # Counted judge by judge: two judges who each read one order do not make a task read in both.
        tasks[tid] = {"at_A": {arm: sum(counts[arm] for counts in seats.values()) for arm in ordered}, "by_judge": seats,
                      "uneven_seats": lopsided, "uneven_pairs": uneven, "balanced": bool(seats) and not lopsided and not uneven}
    unbalanced = [tid for tid, item in tasks.items() if not item["balanced"]]
    mirrors = [{"run": run.get("run"), "mirrors_run": run["mirrors"].get("run"), "sha256": run["mirrors"]["sha256"],
                "supplied": run["mirrors"]["sha256"] in mapping_hashes, "not_mirrored": run["mirrors"].get("not_mirrored", [])}
               for run in runs if "mirrors" in run]
    # Where the two orders of a task were read on the same outputs, a change with the order is the order. Where each
    # order was read on another run's outputs, order and run cannot be told apart.
    texts = {"same_outputs": [], "other_outputs": []}
    for tid, packings in sorted(packed_as.items()):
        by_batch = {}
        for mark, order in packings:
            by_batch.setdefault(mark, set()).add(order)
        if any(len(orders) > 1 for orders in by_batch.values()):
            texts["same_outputs"].append(tid)
        elif len({order for _, order in packings}) > 1:
            texts["other_outputs"].append(tid)
    orders, thin = [], []
    for table in tables:
        pair = (table["baseline"], table["arm"])
        block = {"baseline": pair[0], "arm": pair[1], "splits": {}, "tasks": {}, "merged": {}}
        for tid, by_dim in sorted(by_order.get(pair, {}).items()):
            split = task_info[tid]["split"]
            for dim, ahead in by_dim.items():
                how = across_orders(ahead)
                both = paired(ahead)
                everything = [value for half in ahead.values() for _, value in half]
                block["tasks"].setdefault(tid, {})[dim] = {
                    "ahead": {arm: {o: [value for _, value in half].count(o) for o in ("improved", "same", "regressed")}
                              for arm, half in ahead.items()},
                    "judges_in_both_orders": sorted(set.intersection(*({judge for judge, _ in half} for half in ahead.values()))),
                    "pooled": net(everything) if everything else None, "across_orders": how}
                row = block["splits"].setdefault(split, {}).setdefault(dim, dict(
                    {key: 0 for key in ORDER_WORDS}, **{key + "_tasks": [] for key in ORDER_WORDS if key not in ("holds", "level")}))
                row[how] += 1
                if how + "_tasks" in row:
                    row[how + "_tasks"].append(tid)
                if how in ONE_ORDER and tasks.get(tid, {}).get("balanced"):
                    thin.append({"baseline": pair[0], "arm": pair[1], "task": tid, "dimension": dim, "across_orders": how})
                # A cell the tables count as improved or regressed stands only if both orders lean that way. One that
                # is there by the hard-constraint rule alone was not decided by a judge's preference and is left out.
                outcome = table["tasks"].get(tid, {}).get(dim)
                if agreement(outcome, voiced.get(pair, {}).get(tid, {}).get(dim, [])) in ("unanimous", "partial"):
                    merged = block["merged"].setdefault(split, {"counted": 0, "holds": 0, "not_holding": []})
                    merged["counted"] += 1
                    leans = net(both[pair[0]]) if how == "holds" else None
                    if leans == outcome:
                        merged["holds"] += 1
                    else:
                        item = {"task": tid, "dimension": dim, "outcome": outcome, "across_orders": how}
                        # Both orders lean one way and the table records the other: a regression kept by the rule
                        # for hard dimensions. Said apart, or it reads as if both orders backed the table.
                        merged["not_holding"].append(dict(item, leans=leans) if leans else item)
        orders.append(block)
    return {"judges": {judge: {"first": positions[judge], "by_arm_at_A": seat_first[judge]} for judge in sorted(positions)},
            "counterbalance": {"balanced": bool(tasks) and not unbalanced, "unbalanced_tasks": unbalanced,
                               "one_order_cells": thin, "tasks": tasks},
            "orders_read_on": texts, "mirrors": mirrors, "order_robust": orders}


def counterbalance_line(s, dims):
    """The line of the limits that says whether the letters were swapped: only what was counted."""
    balance = s["position"]["counterbalance"]
    ids = lambda items: "、".join(items) or "没有"
    if not balance["balanced"]:
        bad = balance["unbalanced_tasks"]
        pairs_only = [tid for tid in bad if balance["tasks"][tid]["by_judge"] and not balance["tasks"][tid]["uneven_seats"]]
        return ("- 字母顺序没有对调全：%d 道题里有 %d 道，不是每位评审读到的各臂当 A 的回答都一样多（%s）。%s这几道题上评审对位置的偏向没有抵掉，"
                "下面各表里它们的改善、退步可能只是位置；见末尾“位置”一节。" % (
                    len(balance["tasks"]), len(bad), ids(bad),
                    "其中 %d 道各臂当 A 的回答一样多，可是两两之间谁排在前面不是一比一（%s）。" % (len(pairs_only), ids(pairs_only))
                    if pairs_only else ""))
    thin = balance["one_order_cells"]
    if thin:
        where = sorted({item["task"] for item in thin})
        return ("- 字母顺序对调了，裁决也收齐了，可是有 %d 处（一道题一个维度算一处）没有哪位评审两种顺序都答得出高下或持平"
                "（另一种顺序答的是判不出或没测），出在 %s。这几处和没有对调一样，下面各表里它们的改善、退步可能只是位置；"
                "见末尾“位置”一节。" % (len(thin), ids(where)))
    return "- 字母顺序对调过：每道题上，每位评审读到的各臂当 A 的回答一样多。哪些方向换了顺序还在，看末尾“位置”一节。"


def position_lines(s, dims):
    """The position section of the printed summary."""
    pos, where = s["position"], s["splits_of_tasks"]
    name = lambda dim: dims[dim]["name"] + ("（硬）" if dims[dim]["hard"] else "")
    seats_of = lambda counts: "，".join("%s 当 A %d 次" % (arm, n) for arm, n in counts.items())
    out = ["", "## 位置：评审偏不偏字母，顺序对调了没有", "",
           "这一节只数数，不改上面任何一张表。评审要是偏着一个字母，哪一臂正好排在那个字母上，哪一臂就白得几次“更好”；"
           "同一位评审把同一道题两种顺序各评一遍，白得的那几次才会两边一样多。", "",
           "### 各位评审把哪个字母排在最前", "",
           "只数分出高下的回答。后面按当时坐在 A 的是哪一臂分开：哪一臂坐 A 都偏着 A，偏的是位置；只在某一臂坐 A 时才多选 A，"
           "可能是稿子的差别，也可能两样都有，分不开。一份裁决里几个维度的回答不是各自独立的，次数只能看个大概。", ""]
    for judge, item in pos["judges"].items():
        say = lambda seats: "，".join("%s %d 次" % (letter, n) for letter, n in seats.items())
        out.append("- %s：%s。%s" % (judge, say(item["first"]), "；".join(
            "%s 坐 A 时：%s" % (arm, say(item["by_arm_at_A"][arm])) for arm in s["arms"])))
    if not pos["judges"]:
        out.append("- 没有分出高下的回答")
    balance = pos["counterbalance"]
    out += ["", "### 每道题上各臂当 A 的回答数", "",
            "一份映射表里一位评审的一份合格裁决算一次回答。按评审分开数：同一位评审读到的各臂当 A 的回答一样多才算对调过。"
            "两位评审各读一种顺序不算，各人的偏向是各人的，抵不掉。%s" % (
                "三臂时还要看两两之间谁排在前面是不是一样多。" if len(s["arms"]) > 2 else ""), ""]
    if balance["balanced"]:
        out.append("- %d 道题都对调过：每道题上，每位评审读到的各臂当 A 的回答一样多。" % len(balance["tasks"]))
    else:
        out.append("- %d 道题里有 %d 道没有对调过：" % (len(balance["tasks"]), len(balance["unbalanced_tasks"])))
        for tid in balance["unbalanced_tasks"]:
            item = balance["tasks"][tid]
            parts = ["合起来 %s" % seats_of(item["at_A"])]
            parts += ["%s 读到的是 %s" % (judge, seats_of(item["by_judge"][judge])) for judge in item["uneven_seats"]]
            parts += ["%s 读到 %s 排在 %s 前面 %d 次、%s 排在 %s 前面 %d 次" % (
                u["judge"], u["baseline"], u["arm"], u["ahead"][u["baseline"]], u["arm"], u["baseline"], u["ahead"][u["arm"]])
                for u in item["uneven_pairs"] if len(s["arms"]) > 2 and u["judge"] not in item["uneven_seats"]]
            if not item["by_judge"]:
                parts.append("没有收到合格裁决")
            out.append("  - %s：%s" % (tid, "；".join(parts)))
        out.append("- 这几道题上，评审对位置的偏向没有抵掉；它们在上面各表里的改善、退步，有多少是位置给的，分不出来。")
    if balance["one_order_cells"]:
        out.append("- 对调过的题里，有 %d 处（一道题一个维度算一处）没有哪位评审两种顺序都答得出高下或持平，这几处和没有对调一样：%s。" % (
            len(balance["one_order_cells"]), "；".join("%s %s" % (i["task"], dims[i["dimension"]]["name"]) + (
                "（%s 相对 %s）" % (i["arm"], i["baseline"]) if len(s["arms"]) > 2 else "") for i in balance["one_order_cells"])))
    for item in pos["mirrors"]:
        out.append("- 运行 %s 的映射表是照运行 %s 的那一份对调的（那一份的 sha256 是 `%s`）%s%s%s" % (
            item["run"], "（没有写标签）" if item["mirrors_run"] is None else item["mirrors_run"], item["sha256"],
            "，那一份也在这次汇总里。" if item["supplied"] else "。那一份没有给进这次汇总，另一种顺序的回答不在这里。",
            "两份的运行标签一样，这份汇总里写“运行 %s”的地方分不清是哪一套。" % item["run"] if item["run"] == item["mirrors_run"] else "",
            "那一份里没有、这一份没法对调的题：%s。" % "、".join(item["not_mirrored"]) if item["not_mirrored"] else ""))
    texts = pos["orders_read_on"]
    if texts["other_outputs"]:
        out.append("- 这几道题两种顺序读的不是同一批产出，是两次运行各自的产出，顺序和运行绑在一起：%s。"
                   "这几道题上方向随顺序变了，可能是位置，也可能是两次运行的稿子不一样，分不开。" % "、".join(texts["other_outputs"]))
    for block in pos["order_robust"]:
        first, second = block["baseline"], block["arm"]
        out += ["", "### %s 相对 %s：换了顺序还是不是这个方向" % (second, first), "",
                "一道题一个维度上，把回答分成两半：%s 排在 %s 前面时的，和 %s 排在 %s 前面时的。只算两种顺序都答了的评审；每一半按多数看偏向哪一边"
                "（判改善的比判退步的多，判退步的多，或者一样多；答不出的不算）。这是另一种数法，不是上面各表合并的规矩。" % (first, second, second, first),
                "“两种顺序同向”只说明这个方向没有被换顺序推翻，不等于成立；每一半只有一两个回答时尤其如此。"
                "“随顺序翻转”的是谁排在前面谁占上风：%s"
                "“两种顺序不是同一位评审”的和“只有一种顺序”的没法这样看。" % (
                    "两种顺序读的是同一批产出，那是位置，不是稿子。" if not texts["other_outputs"] else
                    "两种顺序读的是同一批产出的题上，那是位置；读的是两次运行各自产出的题上（题号见上），也可能是两次的稿子不一样。")]
        for split, label in SPLITS.items():
            rows = block["splits"].get(split)
            if not rows:
                continue
            out += ["", "%s（每格是题数）：" % label, "", "| 维度 | %s |" % " | ".join(ORDER_WORDS.values()),
                    "| --- |%s" % (" --- |" * len(ORDER_WORDS))]
            out += ["| %s | %s |" % (name(dim), " | ".join(str(rows[dim][key]) for key in ORDER_WORDS)) for dim in dims if dim in rows]
            listed = ["%s%s %s" % (dims[dim]["name"], ORDER_WORDS[key], "、".join(rows[dim][key + "_tasks"]))
                      for dim in dims if dim in rows for key in ("flips", "one_sided", "unpaired", "single_order") if rows[dim][key + "_tasks"]]
            out += ["", "题号：%s。" % "；".join(listed)] if listed else []
            merged = block["merged"].get(split)
            if merged:
                out += ["", "上面%s的表里，评审判出来的改善、退步一共 %d 处（一道题一个维度算一处，只照硬约束规矩记的退步不算），"
                            "其中两种顺序都偏向这个方向的 %d 处。" % (label, merged["counted"], merged["holds"])]
                if merged["not_holding"]:
                    out.append("不是的 %d 处，这些不能当成经得起换顺序的结论：%s。" % (len(merged["not_holding"]), "；".join(
                        "%s %s（表里记%s，%s）" % (i["task"], dims[i["dimension"]]["name"], WORDS[i["outcome"]],
                                                "两种顺序都偏向%s，和表里记的相反，表里是照硬维度的规矩记的" % WORDS[i["leans"]]
                                                if "leans" in i else ORDER_WORDS[i["across_orders"]])
                        for i in merged["not_holding"])))
    return out


def agreement_lines(agreed, rows, dims):
    """The second table of a split: of the tasks counted as improved or regressed, how many every answer backs."""
    out = ["| 维度 | 改善 | 作答的都判改善 | 只有一部分判改善 | 退步 | 作答的都判退步 | 只有一部分判退步 | 没有评审判退步、照硬约束规矩记的 |",
           "| --- | --- | --- | --- | --- | --- | --- | --- |"]
    some = []
    for dim in dims:
        if dim not in rows or dim not in agreed:
            continue
        up, down = agreed[dim]["improved"], agreed[dim]["regressed"]
        out.append("| %s%s | %d | %d | %d | %d | %d | %d | %d |" % (
            dims[dim]["name"], "（硬）" if dims[dim]["hard"] else "", up["tasks"], up["unanimous"], up["partial"],
            down["tasks"], down["unanimous"], down["partial"], down["by_rule"]))
        some += ["%s%s %s" % (dims[dim]["name"], label, "、".join(side[key]))
                 for side, key, label in ((up, "partial_tasks", "改善"), (down, "partial_tasks", "退步"), (down, "by_rule_tasks", "退步（照规矩记的）"))
                 if side[key]]
    out += ["", "这张表把上表里记成改善、退步的题按评审一致不一致再分一次：“作答的都判”是答了 A、B 或 tie 的每位评审、每次运行都判了这个方向"
                "（只有一位评审作答的题也算在这里），“只有一部分判”是有人判了这个方向、别的人判平（硬维度上也可能判了反方向），"
                "只有一部分判的改善、退步只能当一部分评审的看法，不能读成评审一致。"]
    if some:
        out.append("不是作答的都判的题：%s。" % "；".join(some))
    out.append("")
    return out


def render(s, dims):
    cell = lambda c: "／".join(str(c[o]) for o in OUTCOMES)
    limits, where = s["limits"], s["splits_of_tasks"]
    ids = lambda items: "、".join(items) or "没有"
    out = ["# 评测汇总", "", "## 先看限度", "",
           "- 有评审包的题 %d 道（开发题 %d，最终留出题 %d）；每臂每题 %d 次运行%s。" % (
               limits["tasks"], limits["by_split"]["dev"], limits["by_split"]["holdout"], limits["runs_per_arm"],
               "，只是单次观察，说明不了稳定" if limits["runs_per_arm"] == 1 else "，几次也说不上稳定，只是少碰巧一点"),
           "- 评审 %d 位：%s。%s" % (len(limits["judges"]), "；".join("%s＝%s" % (j, "、".join(MODES[m] for m in modes))
                                                           for j, modes in limits["judges"].items()) or "没有收到合格的裁决",
                                "" if limits["blind"] else "有自查的、没有裁决，或者评审包里留着认得出是哪一臂的东西，这一轮不能叫盲评。")]
    if "packings" in limits:
        out.append("- %d 份映射表装的是 %d 批产出：同一批产出换了字母顺序又评了一遍的，是多评了一遍，不是多跑了一次。" % (
            limits["packings"], limits["runs_per_arm"]))
    if "position" in s:
        out.append(counterbalance_line(s, dims))
        out += ["- 运行 %s 的映射表写着它是照另一份映射表对调的，那一份没有给进这次汇总：另一种顺序的回答不在这里。" % item["run"]
                for item in s["position"]["mirrors"] if not item["supplied"]]
    for arm in s["arms"]:
        lost, absent = limits["failed_by_split"][arm], limits["missing_by_split"][arm]
        if any(lost.values()) or any(absent.values()):
            out.append("- %s 没进评审的题不在下面各表的“有评审包”里：产出交不了评审 %d 道（开发题 %s；最终留出题 %s），没有产出 %d 道（开发题 %s；最终留出题 %s）。" % (
                arm, len(lost["dev"]) + len(lost["holdout"]), ids(lost["dev"]), ids(lost["holdout"]),
                len(absent["dev"]) + len(absent["holdout"]), ids(absent["dev"]), ids(absent["holdout"])))
    for cue in limits["identity_cues"]:
        if cue["left_in_packet"]:
            out.append("- 评审包里留着身份线索：%s／%s，运行 %s：%s。" % (cue["task"], cue["arm"], cue["run"], "、".join("“%s”" % t for t in cue["left_in_packet"])))
        if cue["reported_only"]:
            out.append("- 评审包里有交付说明常用的词，要人看是不是说明：%s／%s，运行 %s：%s。" % (
                cue["task"], cue["arm"], cue["run"], "、".join("“%s”" % t for t in sorted(set(cue["reported_only"])))))
    if limits["not_blind_tasks"]:
        out.append("- 因为上面这些线索，这几道题的评审不能算盲评：%s。" % ids(limits["not_blind_tasks"]))
    if limits["layout_differences"]:
        out.append("- 几臂的换行、BOM 或末尾换行不一样，评审可能凭这个认出是哪一臂：%s。" % ids(sorted({i["task"] for i in limits["layout_differences"]})))
    for item in limits["identical_outputs"]:
        out.append("- %s（运行 %s）：%s 和 %s 的产出逐字节相同，这一对在每个维度上都记持平，评审分出的高下不算。" % (
            item["task"], item["run"], item["arms"][0], item["arms"][1]))
    out += ["- 题目是工坊新编的合成短文，keep 类是替身，不是作者认可过的稿子；单场短文说明不了长篇。开发题不计入采用门槛。",
            "- 这里只有逐维度的计数，没有总分，也不写谁赢；作者评价没有取得以前记“待评”。"]
    out += ["- 协调者说明：%s" % note for note in limits["notes"]]
    for table in s["comparisons"]:
        pair = (table["baseline"], table["arm"])
        out += ["", "## %s 相对 %s" % (table["arm"], table["baseline"]), "",
                "每格是题数：改善／持平／退步／证据不足／未测。一道题一个维度上，几位评审、几次运行的回答放在一起算：方向相反记证据不足，"
                "有人判不出也记证据不足；硬维度上有一次退步就记退步。%s 有一处对照那一臂没有的硬约束失败（评审只给它列了的、机械核对只在它身上核出来的、只有它的产出交不了评审）的题，"
                "“%s”一维直接记退步，不管评审在这一维怎么答。" % (
                    table["arm"], dims[HARD_DIMENSION]["name"] if HARD_DIMENSION in dims else HARD_DIMENSION)]
        for split, label in SPLITS.items():
            rows = table["splits"].get(split)
            mine = lambda tid: where.get(tid) == split
            if rows:
                out += ["", "### %s" % label, "", "| 维度 | 合计 | %s |" % " | ".join(TYPES), "| --- | --- |%s" % (" --- |" * len(TYPES))]
                for dim in dims:
                    if dim in rows:
                        out.append("| %s%s | %s | %s |" % (dims[dim]["name"], "（硬）" if dims[dim]["hard"] else "", cell(rows[dim]["all"]),
                                                        " | ".join(cell(rows[dim][t]) if t in rows[dim] else "不适用" for t in TYPES)))
                out.append("")
                out += agreement_lines(table["agreement"].get(split, {}), rows, dims)
            gone = {tid: what for tid, what in table["not_judged"].items() if (what["failed"] or what["missing"]) and mine(tid)}
            if not rows and not gone:
                continue
            if not rows:
                out += ["", "### %s" % label, ""]
            out.append("%s里有硬约束失败的题：%s" % (label, "；".join("%s %d 道（%s）" % (
                arm, len([t for t in s["hard_failure_tasks"][arm] if mine(t)]), ids([t for t in s["hard_failure_tasks"][arm] if mine(t)]))
                for arm in pair)))
            if gone:
                out.append("%s里没进评审的题（上表各维度记未测，只有“产出交不了评审”按上面的规矩记退步）：%s" % (label, "；".join(
                    "%s（%s）" % (tid, "，".join(part for part in (
                        "%s 的产出交不了评审" % "、".join(what["failed"]) if what["failed"] else "",
                        "缺 %s 的产出" % "、".join(what["missing"]) if what["missing"] else "") if part)) for tid, what in gone.items())))
        regress = ["%s（%s）" % (tid, "、".join(dims[d]["name"] for d, o in by_dim.items() if o == "regressed"))
                   for tid, by_dim in table["tasks"].items() if "regressed" in by_dim.values()]
        out += ["", "有退步的题：%s" % ("；".join(regress) if regress else "没有")]
        if table["forced_regressions"]:
            out.append("其中因为 %s 有对照那一臂没有的硬约束失败而直接记退步的：%s" % (table["arm"], "；".join(
                "%s（%s）" % (tid, "；".join(reasons)) for tid, reasons in sorted(table["forced_regressions"].items()))))
        failing = {arm: sorted({f["task"] for f in s["hard_failures"] if f["arm"] == arm}) for arm in pair}
        out += ["评审报了硬约束失败的题（逐条见下）：%s" % "；".join("%s：%s" % (arm, "、".join(ids) or "没有") for arm, ids in failing.items())]
    out += ["", "## 硬约束失败（逐条列，不折算、不平均）", ""]
    for arm in s["arms"]:
        items = [f for f in s["hard_failures"] if f["arm"] == arm]
        out.append("- %s：%d 条，出在 %d 道题上" % (arm, len(items), len({f["task"] for f in items})))
        out += ["  - %s〔%s，运行 %s，评审 %s〕%s" % (f["task"], SPLITS[f["split"]], f["run"], f["judge"], f["text"]) for f in items]
    for title, key, none in (("keep 题有没有改坏", "keep_damage", "- 没有 keep 题的作答，未测"),
                             ("另外问了“有没有改坏”的改稿题", "asked_damage", "- 没有这一类题的作答，未测")):
        out += ["", "## %s" % title, ""]
        out += ["- %s：%d 份产出有评审作答，%d 份至少一位评审判改坏，%d 份每位评审都判改坏" % (arm, k["outputs"], k["any_judge"], k["every_judge"])
                for arm, k in s[key].items()] or [none]
    out += ["", "## 机械核对（只核字数范围和要求原样保留的句子）", "",
            "字数只在写作要求里写明了字数的题（draft）上算硬约束；别的题出界只作参考，下面照样列出来。"]
    out += ["- %s：%d 份产出；字数出界 %d 份%s；原句没留住 %d 处%s" % (
        arm, m["outputs"], len(m["out_of_range"]), "（%s）" % "、".join(m["out_of_range"]) if m["out_of_range"] else "",
        len(m["lines_missing"]), "（%s）" % "、".join(m["lines_missing"]) if m["lines_missing"] else "") for arm, m in sorted(s["mechanical"].items())]
    out += ["", "## 没进评审的、没评上的", ""]
    out += ["- 产出交不了评审（记成该臂在这道题上的失败）：%s／%s，运行 %s，%s" % (f["task"], f["arm"], f["run"], f["reason"]) for f in s["failed_outputs"]]
    out += ["- 缺臂，没有做评审包：%s 缺 %s，运行 %s" % (m["task"], "、".join(m["arms"]), m["run"]) for m in s["missing_arms"]]
    out += ["- 产出目录里没用上的文件：%s／%s，运行 %s" % (f.get("arm"), f.get("file"), f["run"]) for f in s["stray_files"]]
    out += ["- 没有收到合格裁决：%s，运行 %s" % (n["task"], n["run"]) for n in s["no_verdict"]]
    out += ["- 裁决 %s（%s）%s" % (p["file"], p["task"], p["why"]) for p in s["verdict_problems"]]
    if out[-1] == "":
        out.append("- 没有")
    out += ["", "## 各位评审各自的方向", ""]
    for block in s["by_judge"]:
        out += ["%s 相对 %s（每格是份数：改善／持平／退步／证据不足／未测）：" % (block["arm"], block["baseline"]), ""]
        out += ["- %s：%s" % (judge, "；".join("%s %s" % (dims[d]["name"], cell(c)) for d, c in by_dim.items()))
                for judge, by_dim in sorted(block["judges"].items())] or ["- 没有"]
        out.append("")
    out += ["分出高下的回答里，各位评审把哪个字母排在最前（偏着一个字母的，那位评审的回答要打折扣看）：", ""]
    out += ["- %s：%s" % (judge, "，".join("%s %d 次" % (letter, n) for letter, n in seats.items()))
            for judge, seats in s["preferred_letters"].items()] or ["- 没有分出高下的回答"]
    if s["judge_notes"]:
        out += ["", "评审的回答里对不上的地方：", ""]
        out += ["- %s，%s，运行 %s：%s" % (n["judge"], n["task"], n["run"], n["why"]) for n in s["judge_notes"]]
    if "position" in s:
        out += position_lines(s, dims)
    return "\n".join(out).rstrip("\n")


def main(argv=None):
    for stream in (sys.stdout, sys.stderr):
        if hasattr(stream, "reconfigure"):
            stream.reconfigure(encoding="utf-8", errors="replace", newline="\n")
    parser = argparse.ArgumentParser(description="评测题集的记账工具：不调用模型，不写正文，不做评审。")
    sub = parser.add_subparsers(dest="command", required=True)

    def command(name, handler, text):
        p = sub.add_parser(name, help=text, description=text)
        p.set_defaults(handler=handler)
        p.add_argument("--suite", default=str(DEFAULT_SUITE), help="题集文件夹（默认 docs/evals/suite-v1）")
        return p

    p = command("validate", cmd_validate, "核对题集：清单、哈希、字数、划分，题目文字有没有出现在规则文本里")
    p.add_argument("--list", action="store_true", help="先打印题目一览表")
    p.add_argument("--format", choices=("text", "json"), default="text")
    p.add_argument("--rules", action="append", help="要查的规则文本（文件或文件夹，可以给几次；默认是仓库的 skills/、optional/ 和两份便携单文件）。不在的路径是输入错误")
    p = command("prompts", cmd_prompts, "写出执行者收到的请求（每题一份，各臂相同），和发给各臂、评审的话的模板")
    p.add_argument("--out", required=True)
    p.add_argument("--split", choices=("dev", "holdout", "all"), required=True,
                   help="写哪一半的题。先 dev；holdout 等候选版定下来再写、再跑。all 两半一起写，只在不改规则的对比里用")
    p.add_argument("--ids", nargs="+")
    p.add_argument("--arms", nargs="+", default=["bare", "skill"], help="臂名，自己起（默认 bare skill）")
    p = command("blind", cmd_blind, "把两到三臂的产出做成匿名评审包，映射表另存")
    p.add_argument("--outputs", required=True, help="产出目录：臂名/题号.md 或 .txt；不进评审的说明放 臂名/题号.notes.md")
    p.add_argument("--out", required=True, help="评审包目录（要是空的）")
    p.add_argument("--mapping", required=True, help="映射表，放在评审包目录外面")
    p.add_argument("--seed", required=True, help="定字母顺序用的一段字，记进映射表（有 --mirror 时只记下来，顺序照那份映射表对调）")
    p.add_argument("--mirror", metavar="映射表", help="早先一次 blind 写的映射表：每道题的字母顺序照它挪一位（两臂就是对调），"
                                                   "好让每道题两种顺序各评一遍。臂、题集清单要和那一份相同；那一份里没有的题照 --seed 排，记成没有对调")
    p.add_argument("--arms", nargs="+", help="只用这几臂（默认产出目录下的每个文件夹）")
    p.add_argument("--run", default="1", help="这是第几次运行（默认 1）")
    p.add_argument("--plan", help="prompts 写的 run-plan.json：计划里有、哪一臂都没有产出的题也会列出来")
    p.add_argument("--strip-reported", action="store_true", help="评审副本里去掉报出来的名字、版本号和路径，原始产出不动；“工坊”“技能”这类平常的词只报不去")
    p = command("verdict-template", cmd_template, "按评审包写空白裁决，哈希已填好")
    p.add_argument("--packets", required=True)
    p.add_argument("--out", required=True)
    p = command("summarize", cmd_summarize, "核对裁决和映射表，揭晓后逐维度计数；不出总分")
    p.add_argument("--verdicts", required=True, action="append", help="裁决目录（评审名/题号.json），可以给几次")
    p.add_argument("--mapping", required=True, action="append", help="映射表，每次运行一份，可以给几次")
    p.add_argument("--baseline", help="拿哪一臂当对照（默认映射表里的第一臂）")
    p.add_argument("--note", action="append", default=[], help="写进“先看限度”的说明，例如评审和执行是同一类模型")
    p.add_argument("--position", action="store_true",
                   help="加上“位置”一节：各位评审偏哪个字母、每道题对调了没有、哪些方向换了顺序还在。给的映射表里有用 --mirror 做的，不写这一项也加")
    p.add_argument("--format", choices=("md", "json"), default="md")
    args = parser.parse_args(argv)
    try:
        return args.handler(args)
    except InputError as error:
        print("错误：%s" % error, file=sys.stderr)
        return 2
    except (TypeError, KeyError, AttributeError, IndexError, ValueError, OSError) as error:
        # Exit status 1 means "there are findings". Input this tool cannot read is not a finding.
        print("错误：输入读不下去，不是这个工具写出来的样子（%s：%s）" % (type(error).__name__, error), file=sys.stderr)
        return 2


if __name__ == "__main__":
    sys.exit(main())
