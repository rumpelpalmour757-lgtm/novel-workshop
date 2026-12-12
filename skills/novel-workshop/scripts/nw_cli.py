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
    if args.original is not None:
        if not args.original.is_file():
            raise FileNotFoundError(f"Original manuscript not found: {args.original}")
        punct_args.extend(["--baseline", args.original])
    if args.dialogue_soft_wrap:
        punct_args.append("--dialogue-soft-wrap")
    steps.append(_run_tool("punctuation_lint.py", punct_args))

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
    prose_out = by_tool["prose_lint.py"].get("output") or {}
    punct_out = by_tool["punctuation_lint.py"].get("output") or {}
    dlg_out = by_tool["dialogue_lines.py"].get("output") or {}
    handoff_step = by_tool.get("check_chapter_handoff.py")
    stats_out = by_tool["chapter_stats.py"].get("output") or {}

    prose_count = len(prose_out.get("findings", [])) if isinstance(prose_out, dict) else None
    punct_count = len(punct_out.get("findings", [])) if isinstance(punct_out, dict) else None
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

    stats_count = len(stats_out.get("findings", [])) if isinstance(stats_out, dict) else None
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
        # reason; it then no longer counts here. A count that could not be read is not a pass.
        counts = {"prose_findings": prose_count, "punctuation_findings": punct_count, "stats_findings": stats_count}
        unread = sorted(k for k, v in counts.items() if v is None)
        open_hits = sum(v for v in counts.values() if v is not None)
        passed = not hard_blocked and not unread and open_hits == 0
        summary["strict"] = {"open_hits": open_hits, "unread": unread, "passed": passed,
                             "rule": "每处命中改掉，或者写进对应规则文件的 ignore（带理由）；0 处未处理才算过"}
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


def _format_text(report):
    cmd = report.get("command")
    if cmd == "precheck":
        lines = [f"[nw_cli precheck] ok={report['ok']} checks={len(report['steps'])}"]
        for s in report["steps"]:
            lines.append(f"- {s['tool']}: exit={s['returncode']}")
        lines.append(report["limits"])
        return "\n".join(lines)
    if cmd == "scan-chapter":
        sm = report["summary"]
        lines = [
            f"[nw_cli scan-chapter] {sm['manuscript']}",
            f"- prose_findings: {sm['prose_findings']}",
            f"- punctuation_findings: {sm['punctuation_findings']}",
            f"- stats_findings: {sm.get('stats_findings')}",
            f"- dialogue_lines: {sm['dialogue_lines']}",
        ]
        if sm.get("handoff_status") is not None:
            lines.append(f"- handoff_status: {sm['handoff_status']}")
        lines.append(f"- hard_blocked: {sm['hard_blocked']}")
        if sm.get("strict") is not None:
            st = sm["strict"]
            lines.append(f"- strict: passed={st['passed']} open_hits={st['open_hits']}"
                         + (f" unread={','.join(st['unread'])}" if st["unread"] else ""))
        lines.append(report["limits"])
        return "\n".join(lines)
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
                      help="exit 1 unless every prose, punctuation and stats hit is fixed or kept with a reason")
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
