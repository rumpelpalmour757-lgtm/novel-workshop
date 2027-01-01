#!/usr/bin/env python3
"""Unified CLI wrapper for common novel-workshop read-only prechecks, chapter scans, and gate status.

Preserves all individual scripts as backward-compatible backends; never modifies manuscripts or ledgers.
"""
import argparse
import json
from pathlib import Path
import subprocess
import sys

if __name__ == "__main__":
    sys.dont_write_bytecode = True

SCRIPTS_DIR = Path(__file__).resolve().parent

# r5.66: hits that rest on a count or a length alone: how often a word or an ending stands in the chapter, how long a
# sentence, a paragraph or the chapter is. The author's rule is that such numbers never judge by themselves, so
# scan-chapter --strict lists them and leaves them out of its answer. The same goes for a word of the book's own prose
# rules (terms) with min_occurrences above 1: prose_lint.py gives that number with the hit, as threshold.
COUNT_ONLY = {
    "prose_lint.py": ("frequent-words", "negation-ending", "parallel-run", "soft-adverbs", "short-beats", "xian-density"),
    "punctuation_lint.py": ("P10", "P11", "P12", "P13"),
    "chapter_stats.py": ("length", "short-paragraphs"),
}


def _hit_kind(tool, finding, result):
    """How --strict counts one hit: "switched_off", "count_only" or "open"."""
    if finding["rule"] in result.get("off_but_run", ()):
        return "switched_off"
    if finding["rule"] in COUNT_ONLY[tool] or finding.get("threshold", 1) > 1:
        return "count_only"
    return "open"


def _utf8_stdio():
    for stream in (sys.stdout, sys.stderr):
        if hasattr(stream, "reconfigure"):
            stream.reconfigure(encoding="utf-8", errors="replace")


def _run_tool(script_name, args):
    script_path = SCRIPTS_DIR / script_name
    if not script_path.is_file():
        return {"tool": script_name, "returncode": 2, "ok": False, "error": f"Missing script: {script_path}"}
    proc = subprocess.run(
        [sys.executable, "-I", "-B", str(script_path), *map(str, args)],
        capture_output=True,
        text=True,
        encoding="utf-8",
        errors="replace",
    )
    parsed = None
    raw_out = proc.stdout.strip()
    if raw_out:
        try:
            parsed = json.loads(raw_out)
        except ValueError:
            parsed = raw_out
    entry = {
        "tool": script_name,
        "returncode": proc.returncode,
        "ok": proc.returncode == 0,
        "output": parsed,
    }
    if proc.stderr.strip():
        try:
            entry["stderr"] = json.loads(proc.stderr.strip())
        except ValueError:
            entry["stderr"] = proc.stderr.strip()
    return entry


def cmd_precheck(args):
    steps = []
    if args.learning_store is not None:
        if not args.learning_store.is_file():
            raise FileNotFoundError(f"Learning store not found: {args.learning_store}")
        steps.append(_run_tool("learning_loop.py", ["status", args.learning_store]))
        if args.project_id:
            dm_args = ["index", args.learning_store, "--project-id", args.project_id, "--task", args.task]
            for tag in args.tag:
                dm_args.extend(["--tag", tag])
            for group in args.exclude_group:
                dm_args.extend(["--exclude-group", group])
            steps.append(_run_tool("demonstration_memory.py", dm_args))
        if args.chapter_id:
            steps.append(_run_tool("chapter_gate.py", ["status", args.learning_store, "--chapter-id", args.chapter_id]))
    if args.rules_register is not None:
        if not args.rules_register.is_file():
            raise FileNotFoundError(f"Rules register not found: {args.rules_register}")
        rr_args = ["check", args.rules_register]
        if args.texts_root is not None:
            rr_args.extend(["--texts-root", args.texts_root])
        steps.append(_run_tool("rule_register.py", rr_args))
    if args.fact_ledger is not None:
        if not args.fact_ledger.is_file():
            raise FileNotFoundError(f"Fact ledger not found: {args.fact_ledger}")
        fg_args = ["status", args.fact_ledger]
        if args.chapters_dir is not None:
            fg_args.extend(["--chapters-dir", args.chapters_dir])
        steps.append(_run_tool("fact_guard.py", fg_args))
    if args.inspiration_lib is not None:
        if not args.inspiration_lib.is_file():
            raise FileNotFoundError(f"Inspiration library not found: {args.inspiration_lib}")
        steps.append(_run_tool("inspiration_library.py", ["check", args.inspiration_lib]))
        if args.chapter_num is not None:
            steps.append(_run_tool("inspiration_library.py", ["card", args.inspiration_lib, "--chapter", str(args.chapter_num)]))
    if not steps:
        raise ValueError("Provide at least one source (--learning-store, --rules-register, --fact-ledger, or --inspiration-lib)")
    failed = [s["tool"] for s in steps if not s["ok"]]
    report = {
        "command": "precheck",
        "ok": not failed,
        "failed_tools": failed,
        "steps": steps,
        "limits": "Read-only aggregation of declared project checks; never edits files or verifies literary quality.",
    }
    return report, (1 if failed else 0)


def cmd_scan_chapter(args):
    if not args.manuscript.is_file():
        raise FileNotFoundError(f"Manuscript not found: {args.manuscript}")
    hints = list(args.hint)
    if args.deai and "deai" not in hints:
        hints.append("deai")
    steps = []

    prose_args = [args.manuscript, "--format", "json", "--paragraph-mode", args.paragraph_mode]
    if args.prose_rules is not None:
        prose_args.extend(["--rules", args.prose_rules])
    for h in hints:
        prose_args.extend(["--hint", h])
    steps.append(_run_tool("prose_lint.py", prose_args))

    punct_args = [args.manuscript, "--format", "json"]
    if args.punct_rules is not None:
        punct_args.extend(["--rules", args.punct_rules])
    if args.dialogue_soft_wrap:
        punct_args.append("--dialogue-soft-wrap")
    compare_args = []
    if args.original is not None:
        if not args.original.is_file():
            raise FileNotFoundError(f"Original manuscript not found: {args.original}")
        compare_args = ["--baseline", args.original]
    steps.append(_run_tool("punctuation_lint.py", punct_args + compare_args))

    dlg_args = [args.manuscript, "--format", "json", "--paragraph-mode", args.paragraph_mode]
    if args.names:
        dlg_args.extend(["--names", args.names])
    if args.voices is not None:
        dlg_args.extend(["--voices", args.voices])
    steps.append(_run_tool("dialogue_lines.py", dlg_args))

    if args.original is not None:
        dc_args = ["changes", args.original, args.manuscript, "--format", "json"]
        if args.keep is not None:
            dc_args.extend(["--keep", args.keep])
        steps.append(_run_tool("detail_check.py", dc_args))

    if args.fact_ledger is not None:
        if not args.fact_ledger.is_file():
            raise FileNotFoundError(f"Fact ledger not found: {args.fact_ledger}")
        fg_scan_args = ["scan", args.fact_ledger, args.manuscript]
        steps.append(_run_tool("fact_guard.py", fg_scan_args))
        if args.fact_claims is not None:
            if not args.fact_claims.is_file():
                raise FileNotFoundError(f"Fact claims not found: {args.fact_claims}")
            fg_chk_args = ["check", args.fact_ledger, args.fact_claims]
            if args.chapters_dir is not None:
                fg_chk_args.extend(["--chapters-dir", args.chapters_dir])
            steps.append(_run_tool("fact_guard.py", fg_chk_args))

    if args.handoff:
        steps.append(_run_tool("check_chapter_handoff.py", [args.manuscript]))

    # r5.66: length, short-paragraph share and repetition (chapter_stats.py). Run on every scan; it lists length and
    # short paragraphs only when the book's rules file sets the numbers.
    stats_args = [args.manuscript, "--format", "json", "--paragraph-mode", args.paragraph_mode]
    stats_rules = getattr(args, "stats_rules", None)
    if stats_rules is not None:
        stats_args.extend(["--rules", stats_rules])
    steps.append(_run_tool("chapter_stats.py", stats_args))

    by_tool = {s["tool"]: s for s in steps}
    dlg_out = by_tool["dialogue_lines.py"].get("output") or {}
    handoff_step = by_tool.get("check_chapter_handoff.py")

    def listed(step, *keys):
        """How many entries a scanner listed under keys; None when it gave no such list (it stopped, or read nothing)."""
        out = step.get("output")
        lists = [out[k] for k in keys if isinstance(out.get(k), list)] if isinstance(out, dict) else []
        return sum(map(len, lists)) if lists else None

    prose_count = listed(by_tool["prose_lint.py"], "findings")
    # With --original the punctuation scan is a comparison: it lists what the revision brought in, not "findings".
    punct_count = listed(by_tool["punctuation_lint.py"], "findings", "introduced", "tone_changes")
    # dialogue_lines.py --format json reports the count as "dialogue_lines" (an int). r5.61 read "line_count"/"lines",
    # which that script never writes, so the summary always said 0 (fixed r5.62). Anything else reads as unknown.
    dlg_count = dlg_out.get("dialogue_lines") if isinstance(dlg_out, dict) else None
    if not isinstance(dlg_count, int) or isinstance(dlg_count, bool):
        dlg_count = None
    hard_blocked = False
    for s in steps:
        if s["tool"] == "check_chapter_handoff.py" and s["returncode"] == 2:
            hard_blocked = True
        elif s["tool"] == "fact_guard.py" and s["returncode"] != 0:
            hard_blocked = True
        elif s["tool"] not in {"check_chapter_handoff.py"} and s["returncode"] >= 2:
            hard_blocked = True

    stats_count = listed(by_tool["chapter_stats.py"], "findings")
    summary = {
        "manuscript": str(args.manuscript),
        "prose_findings": prose_count,
        "punctuation_findings": punct_count,
        "stats_findings": stats_count,
        "dialogue_lines": dlg_count,
        "handoff_status": (handoff_step.get("output") or {}).get("status") if isinstance(handoff_step, dict) and isinstance(handoff_step.get("output"), dict) else None,
        "hard_blocked": hard_blocked,
    }
    report = {
        "command": "scan-chapter",
        "summary": summary,
        "steps": steps,
        "limits": "All scanner hits are read-only pointers to re-read in context; never treat counts as literary verdicts.",
    }
    code = 1 if hard_blocked else 0
    if getattr(args, "strict", False):
        # r5.66: "0 open hits passes". A hit the author keeps goes into that tool's rules file under ignore, with the
        # reason; it then no longer counts here. A scanner whose list could not be read is not a pass.
        # The comparison with --original leaves out what the original already had, so the chapter is read once more alone.
        punct_step = by_tool["punctuation_lint.py"]
        if compare_args:
            punct_step = _run_tool("punctuation_lint.py", punct_args)
            steps.append(punct_step)
        labels = {"prose_lint.py": "prose_findings", "punctuation_lint.py": "punctuation_findings",
                  "chapter_stats.py": "stats_findings"}
        unread, open_hits, count_only, switched_off = [], 0, 0, 0
        for step in steps:  # every scan that ran has to have ended with a result; 2 is one from the handoff check only
            ended = step["returncode"] in (0, 1) or step["returncode"] == 2 and step["tool"] == "check_chapter_handoff.py"
            label = labels.get(step["tool"], step["tool"])
            if not (ended and isinstance(step.get("output"), dict)) or \
                    step["tool"] in labels and listed(step, "findings", "introduced") is None:
                unread += [label] if label not in unread else []
        for step in (by_tool["prose_lint.py"], punct_step, by_tool["chapter_stats.py"]):
            result = step["output"] if listed(step, "findings") is not None else {"findings": []}
            for finding in result["findings"]:
                kind = _hit_kind(step["tool"], finding, result)
                if kind == "switched_off":
                    switched_off += 1  # the author has switched the rule off for this book; --hint ran it once more
                elif kind == "count_only":
                    count_only += 1
                else:
                    open_hits += 1
        passed = not hard_blocked and not unread and open_hits == 0
        summary["strict"] = {"open_hits": open_hits, "count_only_hits": count_only,
                             "switched_off_hits": switched_off, "unread": unread, "passed": passed,
                             "rule": "每处命中改掉，或者写进对应规则文件的 ignore（带理由）；0 处未处理才算过。"
                                     "只按次数或长短报的提示照样列出，不算在内；作者给这本书关掉、用 --hint 又跑了一遍的规则也不算"}
        if not passed:
            code = 1
    return report, code


def cmd_gate_status(args):
    if not args.state.is_file():
        raise FileNotFoundError(f"Workflow state not found: {args.state}")
    wg_args = ["status", args.state]
    if args.summary:
        wg_args.append("--summary")
    if args.deliverable is not None:
        wg_args.extend(["--deliverable", args.deliverable])
    step = _run_tool("workflow_guard.py", wg_args)
    return step, step["returncode"]


# Text output of scan-chapter. The counts alone send the author to the JSON to find out where the hits are, so the text
# lists each place; a long list is cut off so that one noisy rule does not bury the other tools.
LIST_CAP = 50
QUOTE_CAP = 40
SCAN_LIMITS_TEXT = "以上都只是回到上下文重读的位置，不是结论；次数多少不说明文笔好坏。本命令只读，不改稿件。"
STEP_TITLES = {
    "prose_lint.py": "语感提示",
    "punctuation_lint.py": "标点",
    "dialogue_lines.py": "对白",
    "chapter_stats.py": "字数和重复",
    "detail_check.py": "改动对照",
    "fact_guard.py": "事实核对",
    "check_chapter_handoff.py": "交接检查",
}
STRICT_NOTES = {"count_only": "只按次数或长短报，--strict 不计", "switched_off": "本书已关掉的规则，--strict 不计"}


def _quote(value):
    text = " ".join(str(value).replace("\n", "⏎").split()) if value is not None else ""
    return text if len(text) <= QUOTE_CAP else text[:QUOTE_CAP] + "…"


def _row(line=None, quote=None, tag=None, explain=None, note=None, last_line=None):
    return {"line": line, "last_line": last_line, "quote": quote, "tag": tag, "explain": explain, "note": note}


def _dicts(out, key):
    value = out.get(key)
    return [x for x in value if isinstance(x, dict)] if isinstance(value, list) else []


def _step_rows(step, strict):
    """The places one scanner listed, as rows for the text output. Reads only what the scanner's JSON already holds."""
    out = step.get("output")
    if not isinstance(out, dict):
        return []
    tool, rows = step["tool"], []
    if tool == "prose_lint.py":
        for f in _dicts(out, "findings"):
            note = STRICT_NOTES.get(_hit_kind(tool, f, out)) if strict and "rule" in f else None
            rows.append(_row(f.get("line"), f.get("quote"), f.get("rule"), f.get("message"), note))
    elif tool == "punctuation_lint.py":
        for f in _dicts(out, "findings") + _dicts(out, "introduced"):
            note = STRICT_NOTES.get(_hit_kind(tool, f, out)) if strict and "rule" in f else None
            tag = " ".join(str(x) for x in (f.get("rule"), f.get("name")) if x)
            rows.append(_row(f.get("line"), f.get("match"), tag, f.get("message"), note))
        for t in _dicts(out, "tone_changes"):
            rows.append(_row(t.get("line"), t.get("revised"), "语气",
                             "这句对白的句末标点变了，或者对不上原稿是哪一句：对照原稿确认语气有没有改。",
                             "%s → %s" % (t.get("before"), t.get("after"))))
    elif tool == "chapter_stats.py":
        for f in _dicts(out, "findings"):
            # These messages carry the numbers of the one place (how many times, which line), so they stay with it.
            notes = [f.get("message"), STRICT_NOTES.get(_hit_kind(tool, f, out)) if strict and "rule" in f else None]
            rows.append(_row(f.get("line"), f.get("text"), f.get("rule"), None, "；".join(x for x in notes if x) or None))
    elif tool == "dialogue_lines.py":
        for entry in _dicts(out, "flagged"):
            for flag in entry.get("flags") or []:
                if isinstance(flag, dict):
                    rows.append(_row(entry.get("line"), entry.get("text"), flag.get("kind"), None, flag.get("note")))
        review = out.get("attribution_review") if isinstance(out.get("attribution_review"), dict) else {}
        source, _, _, unsorted = _dialogue_names(out)
        # Without a usable name list a line left open says nothing about the text, so these places are not listed;
        # with names the scanner found itself, a line may be open only because its speaker was missed.
        left_open = "没分到人（人名是自动认的，见上）" if source == "auto" else "没写明说话人"
        for run in [] if unsorted else _dicts(review, "runs"):
            rows.append(_row(run.get("first_line"), None, "谁在说", "只列读者可能分不清谁在说的位置，不判断归属对不对。",
                             "连着 %s 句%s" % (run.get("count"), left_open), last_line=run.get("last_line")))
        for item in [] if unsorted else _dicts(review, "after_narration"):
            rows.append(_row(item.get("line"), None, "谁在说", "只列读者可能分不清谁在说的位置，不判断归属对不对。",
                             "隔了 %s 字叙述后的一句，%s" % (item.get("narration_han"), left_open)))
        rows.sort(key=lambda r: r["line"] if isinstance(r["line"], int) else 0)
    elif tool == "check_chapter_handoff.py":
        for f in _dicts(out, "findings"):
            tag = " ".join(str(x) for x in (f.get("level"), f.get("rule")) if x)
            rows.append(_row(f.get("line"), f.get("excerpt"), tag, f.get("message")))
    elif tool == "fact_guard.py":
        for h in _dicts(out, "hits"):
            rows.append(_row(h.get("line"), h.get("context"), h.get("entity"), out.get("note")))
        for item in _dicts(out, "review_items"):
            rows.append(_row(None, item.get("id"), item.get("status"), None, item.get("reason")))
    return rows


def _dialogue_names(out):
    """What dialogue_lines.py tells under name_list (a key that is only there when there is something to tell):
    (source, names it found itself, given names that are not in the text, whether nothing could be sorted by)."""
    name_list = out.get("name_list") if isinstance(out.get("name_list"), dict) else {}
    source = name_list.get("source")
    found = [str(x) for x in name_list.get("auto_detected") or [] if x] if source == "auto" else []
    missing = [str(x) for x in name_list.get("not_found") or [] if x]
    return source, found, missing, source == "none" or bool(missing) and not out.get("speakers")


def _step_notes(step):
    """Lines that stand under a scanner's heading before its places: what the places below do not say."""
    out = step.get("output")
    if step["tool"] != "dialogue_lines.py" or not isinstance(out, dict) or not out.get("dialogue_lines"):
        return []
    source, found, missing, unsorted = _dialogue_names(out)
    hint = "给出人名再扫一遍：加 --names 甲,乙（本书有口吻表就加 --voices）。"
    notes = []
    if source == "auto":
        notes.append("  没给 --names：人名是从“某某说／问”这类说话标签里自动认的：%s。可能漏人，也可能认错；没认出来的人说的话"
                     "会列成“没分到人”，不表示原文没写是谁说的。%s" % ("、".join(found), hint))
    elif source == "none":
        notes.append("  没给 --names，也没能从说话标签里认出人名：这次没有按人分栏，“谁在说”的位置不列，"
                     "不表示原文每句都写明了，也不表示没写。%s" % hint)
    for name in missing:
        notes.append("  --names 里的“%s”在正文里一次也没出现：看看是不是写法不一样（全名、小名、称呼），或者这一章没有这个人。" % name)
    if missing and unsorted and source != "none":
        notes.append("  给的人名都不在正文里：这次没有按人分栏，“谁在说”的位置不列。")
    return notes


def _step_title(step):
    out = step.get("output") if isinstance(step.get("output"), dict) else {}
    title = STEP_TITLES.get(step["tool"], step["tool"])
    if step["tool"] == "punctuation_lint.py" and out.get("mode") == "compare":
        title += "（对照原稿，只列改稿带进来的）"
    elif step["tool"] == "fact_guard.py" and out.get("command"):
        title += "（%s）" % out["command"]
    return "%s %s" % (title, step["tool"])


def _step_problem(step):
    """Why a step counts as not done, in the step's own words; None when it ended with a result to read."""
    out = step.get("output")
    code = step["returncode"]
    raw = step.get("error")
    if raw is None and isinstance(out, dict) and (code >= 2 or "findings" not in out):
        raw = out.get("error") or out.get("message")
    if raw is None and not isinstance(out, dict):
        err = step.get("stderr")
        if isinstance(err, dict):
            err = err.get("error") or err.get("message") or json.dumps(err, ensure_ascii=False)
        raw = err or (out if isinstance(out, str) and out else None)
    stopped = code >= 2 and step["tool"] != "check_chapter_handoff.py"
    if not (stopped or step.get("error") or not isinstance(out, dict)):
        return None
    return " ".join(str(raw).split())[:300] if raw else "脚本没有给出原因（退出码 %d）" % code


def _explain_problem(raw):
    low = raw.lower()
    if "utf-8" in low and ("decode" in low or "not utf-8" in low):
        return ("稿件不是 UTF-8 编码（常见是 Windows 记事本存成的 GBK/ANSI），读不出来。",
                "用编辑器把稿件另存为 UTF-8，再扫一遍。")
    if raw.startswith("Missing script"):
        return ("技能包里缺这个脚本文件。", "重新解压或安装完整的技能包。")
    return ("脚本中途停下了。", "按下面的原始报错改好再扫；看不明白时单独运行这个脚本，或用 --format json 看完整输出。")


def _scan_text_lines(report):
    sm = report["summary"]
    strict = sm.get("strict")

    def count(value):
        return "未读出（原因见下）" if value is None else value

    lines = [
        f"[nw_cli scan-chapter] {sm['manuscript']}",
        f"- prose_findings: {count(sm['prose_findings'])}",
        f"- punctuation_findings: {count(sm['punctuation_findings'])}",
        f"- stats_findings: {count(sm.get('stats_findings'))}",
        f"- dialogue_lines: {count(sm['dialogue_lines'])}",
    ]
    if sm.get("handoff_status") is not None:
        lines.append(f"- handoff_status: {sm['handoff_status']}")
    lines.append(f"- hard_blocked: {sm['hard_blocked']}")
    if strict is not None:
        lines.append(f"- strict: passed={strict['passed']} open_hits={strict['open_hits']} count_only_hits={strict['count_only_hits']}"
                     + (f" switched_off_hits={strict['switched_off_hits']}" if strict["switched_off_hits"] else "")
                     + (f" unread={','.join(strict['unread'])}" if strict["unread"] else ""))

    # Steps that did not end with a result come first: nothing below can be trusted as complete without them.
    grouped = {}
    for step in report["steps"]:
        raw = _step_problem(step)
        if raw is not None:
            # One line per reason: steps that stopped for different reasons each keep their own raw error.
            entry = grouped.setdefault(_explain_problem(raw), {"tools": [], "raws": {}})
            entry["tools"] += [step["tool"]] if step["tool"] not in entry["tools"] else []
            told = entry["raws"].setdefault(raw, [])
            told += [step["tool"]] if step["tool"] not in told else []
    if grouped:
        lines += ["", "没跑成的步骤（这些步骤没有结果，不等于没有问题）："]
        for (why, todo), entry in grouped.items():
            lines.append("- %s：%s" % ("、".join(entry["tools"]), why))
            lines.append("  怎么办：%s" % todo)
            for raw, tools in entry["raws"].items():
                lines.append("  原始报错%s：%s" % ("（%s）" % "、".join(tools) if len(entry["raws"]) > 1 else "", raw))
    for step in report["steps"]:
        out = step.get("output")
        if not isinstance(out, dict) or _step_problem(step) is not None:
            continue
        if step["tool"] == "check_chapter_handoff.py" and step["returncode"] == 2:
            lines += ["", "交接检查拦下了这一章（status=%s），位置见下面“交接检查”一节。" % out.get("status")]
        elif step["tool"] == "fact_guard.py" and step["returncode"] != 0:
            lines += ["", "事实核对没有通过（%s，status=%s），逐条见 --format json。" % (out.get("command"), out.get("status"))]

    listed_any = False
    for step in report["steps"]:
        out = step.get("output")
        if step["tool"] == "detail_check.py" and isinstance(out, dict) and _step_problem(step) is None:
            sizes = ["%s %d" % (label, len(out[key])) for key, label in
                     (("deleted", "删掉"), ("added", "新加"), ("changed", "改过"), ("moved", "挪动"))
                     if isinstance(out.get(key), list)]
            if sizes:
                lines += ["", "%s：%s 句；逐句清单见 --format json。" % (_step_title(step), "，".join(sizes))]
            continue
        rows = _step_rows(step, strict is not None)
        notes = _step_notes(step) if _step_problem(step) is None else []
        if not rows and not notes:
            continue
        listed_any = listed_any or bool(rows)
        lines += ["", "%s（%d 处）" % (_step_title(step), len(rows))] + notes
        explained = {}
        for row in rows[:LIST_CAP]:
            if isinstance(row["line"], int):
                where = "第 %d 行" % row["line"]
                if isinstance(row["last_line"], int) and row["last_line"] != row["line"]:
                    where = "第 %d–%d 行" % (row["line"], row["last_line"])
            else:
                where = "全章"
            text = "  " + where
            if row["quote"]:
                text += " 「%s」" % _quote(row["quote"])
            if row["tag"]:
                text += " [%s]" % row["tag"]
                if row["explain"]:
                    explained.setdefault(str(row["tag"]), str(row["explain"]))
            if row["note"]:
                text += " —— %s" % row["note"]
            lines.append(text)
        if len(rows) > LIST_CAP:
            lines.append("  只列前 %d 处，其余 %d 处见 --format json。" % (LIST_CAP, len(rows) - LIST_CAP))
        if explained:
            lines.append("  规则说明（每条只写一次）：")
            lines += ["  [%s] %s" % item for item in explained.items()]
    if not listed_any and not grouped:
        lines += ["", "没有要逐处列出的命中。"]
    lines += ["", SCAN_LIMITS_TEXT]
    return lines


def _format_text(report):
    cmd = report.get("command")
    if cmd == "precheck":
        lines = [f"[nw_cli precheck] ok={report['ok']} checks={len(report['steps'])}"]
        for s in report["steps"]:
            lines.append(f"- {s['tool']}: exit={s['returncode']}")
        lines.append(report["limits"])
        return "\n".join(lines)
    if cmd == "scan-chapter":
        return "\n".join(_scan_text_lines(report))
    out = report.get("output")
    return out if isinstance(out, str) else json.dumps(out, ensure_ascii=False, indent=2)


def main(argv=None):
    _utf8_stdio()
    parser = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    sub = parser.add_subparsers(dest="command", required=True)

    pre = sub.add_parser("precheck", help="Run read-only pre-writing checks (learning/gate, rule register, facts, inspiration)")
    pre.add_argument("--learning-store", type=Path)
    pre.add_argument("--project-id")
    pre.add_argument("--task", default="chapter_revision")
    pre.add_argument("--tag", action="append", default=[])
    pre.add_argument("--exclude-group", action="append", default=[])
    pre.add_argument("--chapter-id")
    pre.add_argument("--rules-register", type=Path)
    pre.add_argument("--texts-root", type=Path)
    pre.add_argument("--fact-ledger", type=Path)
    pre.add_argument("--chapters-dir", type=Path)
    pre.add_argument("--inspiration-lib", type=Path)
    pre.add_argument("--chapter-num", type=int)
    pre.add_argument("--format", choices=("json", "text"), default="json")

    scan = sub.add_parser("scan-chapter", help="Run post-draft read-only scans (prose, punctuation, dialogue, length and repetition, optional detail/facts/handoff)")
    scan.add_argument("manuscript", type=Path)
    scan.add_argument("--original", type=Path)
    scan.add_argument("--keep", type=Path)
    scan.add_argument("--paragraph-mode", choices=("blank", "line"), default="blank")
    scan.add_argument("--prose-rules", type=Path)
    scan.add_argument("--hint", action="append", default=[])
    scan.add_argument("--deai", action="store_true")
    scan.add_argument("--punct-rules", type=Path)
    scan.add_argument("--dialogue-soft-wrap", action="store_true")
    scan.add_argument("--names", default="")
    scan.add_argument("--voices", type=Path)
    scan.add_argument("--fact-ledger", type=Path)
    scan.add_argument("--fact-claims", type=Path)
    scan.add_argument("--chapters-dir", type=Path)
    scan.add_argument("--handoff", action="store_true")
    scan.add_argument("--stats-rules", type=Path, help="chapter_stats.py rules: length, short-paragraph share, ignore list")
    scan.add_argument("--strict", action="store_true",
                      help="exit 1 while a prose, punctuation or stats hit is neither fixed nor kept with a reason, or a "
                           "scan gave no result; hits that rest on a count or a length alone are listed and not counted")
    scan.add_argument("--format", choices=("json", "text"), default="json")

    gs = sub.add_parser("gate-status", help="Inspect workflow_guard four-state gate status")
    gs.add_argument("state", type=Path)
    gs.add_argument("--summary", action="store_true")
    gs.add_argument("--deliverable", type=Path)
    gs.add_argument("--format", choices=("json", "text"), default="json")

    args = parser.parse_args(argv)
    try:
        if args.command == "precheck":
            report, code = cmd_precheck(args)
        elif args.command == "scan-chapter":
            report, code = cmd_scan_chapter(args)
        else:
            report, code = cmd_gate_status(args)
        if args.format == "text":
            print(_format_text(report))
        else:
            if args.command == "gate-status" and isinstance(report.get("output"), dict):
                print(json.dumps(report["output"], ensure_ascii=False, indent=2))
            else:
                print(json.dumps(report, ensure_ascii=False, indent=2))
        return code
    except (FileNotFoundError, ValueError, OSError) as exc:
        print(json.dumps({"status": "error", "message": str(exc)}, ensure_ascii=False), file=sys.stderr)
        return 2


if __name__ == "__main__":
    raise SystemExit(main())
