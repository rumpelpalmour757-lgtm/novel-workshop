#!/usr/bin/env python3
"""Chapter state card, write-back after acceptance, and views of the fact ledger (r5.66).

Commands:
  card   LEDGER --chapter N [--plan FILE] [--names 名,名] [--format json|text]
         Before writing chapter N: what the accepted chapters before N say about the people, places and objects this
         chapter uses (the latest accepted value of each attribute), the states marked persist that are still on, the
         open foreshadowing threads, and the plans written for chapter N. Read-only.
  commit LEDGER CLAIMS --chapters-dir DIR --expect-ledger-sha256 HEX --author-said 原话 [--decided ID ...] [--dry-run]
         After the author accepts the chapter: the chapter's checked claims become accepted facts in the ledger and the
         chapter is registered as accepted with the SHA-256 of its file. The only command that writes, and only the
         ledger file named.
  views  LEDGER [--format text|json] [--out FILE]
         The current state of each person and object, who knows what, the foreshadowing threads and the timeline, all
         worked out again from the ledger. With --out it writes that one view file and nothing else.

card and views also keep apart the three layers of a secret (references/continuity.md, "秘密分三层"): what the author
has decided (author_confirmed facts of the thing itself, each marked whether an accepted chapter already has the same
value), what the reader has been told (known_by.读者, in reading order) and what each person knows (known_by.<person>),
with their beliefs (belief.<person>.) listed apart.

The ledger is the fact ledger of fact_guard.py (assets/fact-ledger-template.json). card and views also read a
project_state.py snapshot that keeps it at data.facts; commit writes only a ledger file of its own (a snapshot is saved
with project_state.py commit, which checks the version). Foreshadowing threads are entities of kind "thread" (or
"伏笔") with an attribute "status"; a thread whose latest status is 回收, 废弃 or 被取代 (resolved, abandoned, replaced) is
closed. Nothing here reads prose for meaning: the card and the views are an index into the ledger, and the ledger is an
index into the accepted chapters (references/continuity.md, "章级状态卡与采纳后回写").

commit refuses, writing nothing, when:
  - the ledger file changed since it was read (its SHA-256 is not --expect-ledger-sha256);
  - fact_guard.py check on the claims reports conflicts, an unbound or stale candidate, or ledger problems;
  - a review item of that check (a claim without a baseline, a proposed change, knowledge waiting on story time, a
    persistent state the chapter has to answer) is not named with --decided;
  - the candidate file is not inside --chapters-dir, or the chapter is already accepted with other bytes (changing an
    accepted chapter is a controlled change: fact_guard.py impact first, then the author);
  - the ledger written would have a problem fact_guard.py status did not report before.
Exit codes: 0 done (or nothing to do), 1 refused, 2 invalid input.
"""
import argparse
import hashlib
import importlib.util
import json
from pathlib import Path
import sys

if __name__ == "__main__":
    sys.dont_write_bytecode = True

HERE = Path(__file__).resolve().parent
GENERATED = "<!-- chapter_state.py views 生成；改事实账，不要改这份文件 -->"
THREAD_KINDS = ("thread", "伏笔")
CLOSED_THREAD = ("回收", "已回收", "废弃", "已废弃", "被取代", "resolved", "abandoned", "replaced")
COPIED_CLAIM_FIELDS = ("value", "basis", "change", "time", "persist", "depends_on")


def _load(name):
    spec = importlib.util.spec_from_file_location("chapter_state_" + name, HERE / (name + ".py"))
    module = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(module)
    return module


fact_guard = _load("fact_guard")
_plat = _load("_platform_io")


class Refused(Exception):
    """commit would not write: the reason, and what to look at."""

    def __init__(self, code, message, **details):
        super().__init__(message)
        self.code = code
        self.details = details


def sha256(data):
    return hashlib.sha256(data).hexdigest()


def raw_json(path):
    """The file as JSON, with the checks fact_guard.py makes (duplicate keys, NaN) and nothing filled in."""
    return json.loads(Path(path).read_bytes().decode("utf-8-sig"), object_pairs_hook=fact_guard.unique_keys,
                      parse_constant=_no_constant)


def _no_constant(value):
    raise ValueError("non-finite JSON value: " + value)


def _baseline(ledger, before=None):
    """Facts the card and the views stand on: accepted or author-confirmed, an accepted fact from a chapter registered
    as accepted, and (for the card) from a chapter before `before`. Ledger order is kept."""
    chapters = ledger["chapters"]
    out = []
    for fact in ledger["facts"]:
        if fact["layer"] not in fact_guard.BASELINE_LAYERS:
            continue
        if before is not None and fact["chapter"] >= before:
            continue
        if fact["layer"] == "accepted":
            entry = chapters.get(str(fact["chapter"]))
            if not entry or entry["status"] not in fact_guard.BASELINE_LAYERS:
                continue
        out.append(fact)
    return out


def _latest(facts):
    """The latest fact for each (entity, attribute), by chapter and then by place in the ledger."""
    latest = {}
    for fact in sorted(facts, key=lambda f: (f["chapter"], f["_order"])):
        latest[(fact["entity"], fact["attribute"])] = fact
    return latest


def _row(fact):
    row = {"attribute": fact["attribute"], "value": fact["value"], "chapter": fact["chapter"],
           "fact": fact["id"], "source": fact["source"]}
    for key in ("time", "persist"):
        if key in fact:
            row[key] = fact[key]
    return row


def _is_thread(entity):
    return str(entity.get("kind", "")).strip() in THREAD_KINDS


def _thread_closed(value):
    return isinstance(value, str) and value.strip() in CLOSED_THREAD


def _mentioned(entity, text):
    return any(alias in text for alias in entity["aliases"])


def _plain(attribute):
    """An attribute of the thing itself: not who knows it, not a record of it, not someone's belief or claim."""
    return not attribute.startswith(fact_guard.KNOWN) and not attribute.startswith(fact_guard.REPORTED)


def _secrets(facts, latest, entities, keys):
    """The three layers of continuity.md ("秘密"), from the facts given: what the author has decided (author_confirmed
    facts of the thing itself, each marked whether an accepted chapter has already put the same value in the text),
    what the reader has been told (known_by.读者, in reading order), what each person in the story knows
    (known_by.<person>) and what they only believe (belief.<person>.). Only entities with at least one of these."""
    shown = {(f["entity"], f["attribute"], json.dumps(f["value"], ensure_ascii=False, sort_keys=True))
             for f in facts if f["layer"] == "accepted"}
    out = []
    for key in keys:
        entity = entities[key]
        rows = [(a, f) for (e, a), f in sorted(latest.items(), key=lambda kv: kv[0][1]) if e == key]
        truth = []
        for attribute, fact in rows:
            if _plain(attribute) and fact["layer"] == "author_confirmed":
                value = json.dumps(fact["value"], ensure_ascii=False, sort_keys=True)
                truth.append(dict(_row(fact), in_text=(key, attribute, value) in shown))
        reader = [_row(f) for a, f in rows if a in fact_guard.READER]
        people = [dict(_row(f), person=a[len(fact_guard.KNOWN):]) for a, f in rows
                  if a.startswith(fact_guard.KNOWN) and a not in fact_guard.READER]
        beliefs = [_row(f) for a, f in rows if a.startswith("belief.")]
        if truth or reader or people or beliefs:
            out.append({"entity": key, "name": entity["name"], "author_truth": truth,
                        "not_yet_in_text": [r["attribute"] for r in truth if not r["in_text"]],
                        "reader_knows": reader, "characters_know": people, "beliefs": beliefs})
    return out


def _secrets_text(secrets):
    out = ["## 秘密分三层（作者真相／读者已知／人物已知）"]
    if not secrets:
        return out + ["- 账上没有作者确认的答案，也没有知情和猜测的记录"]
    for item in secrets:
        out.append("### %s（%s）" % (item["name"], item["entity"]))
        for row in item["author_truth"]:
            where = "正文已写到" if row["in_text"] else "正文还没揭示：只限制创作，不直接写进人物对白"
            out.append("- 作者真相 %s：%s（%s；%s）" % (row["attribute"], _text_value(row["value"]), where, row["source"]))
        for row in item["reader_knows"]:
            out.append("- 读者已知：%s（第 %d 章，按阅读先后）" % (_text_value(row["value"]), row["chapter"]))
        if not item["reader_knows"]:
            out.append("- 读者已知：账上没记")
        for row in item["characters_know"]:
            when = "，故事时间 %s" % row["time"] if "time" in row else ""
            out.append("- %s 知道：%s（第 %d 章%s）" % (row["person"], _text_value(row["value"]), row["chapter"], when))
        for row in item["beliefs"]:
            out.append("- 猜测/误信 %s：%s（第 %d 章；只是看法，不算知道）" % (row["attribute"][len("belief."):],
                                                              _text_value(row["value"]), row["chapter"]))
    return out


def card(ledger, chapter, plan_text=None, names=()):
    facts = _baseline(ledger, before=chapter)
    latest = _latest(facts)
    selective = plan_text is not None or bool(names)
    probe = (plan_text or "") + "\n" + "\n".join(names)
    people, threads, left_out = [], [], []
    for key, entity in ledger["entities"].items():
        rows = [_row(f) for (e, _), f in sorted(latest.items(), key=lambda kv: kv[0][1]) if e == key]
        if _is_thread(entity):
            status = next((r for r in rows if r["attribute"] == "status"), None)
            if status is None or not _thread_closed(status["value"]):
                planted = min((f["chapter"] for f in facts if f["entity"] == key), default=None)
                threads.append({"entity": key, "name": entity["name"], "planted_in_chapter": planted,
                                "status": status, "named_in_plan": _mentioned(entity, probe) if selective else None,
                                "state": rows})
            continue
        if selective and not _mentioned(entity, probe):
            left_out.append(key)
            continue
        if rows:
            people.append({"entity": key, "name": entity["name"], "kind": entity.get("kind"), "state": rows})
        else:
            people.append({"entity": key, "name": entity["name"], "kind": entity.get("kind"), "state": [],
                           "note": "账上还没有已采纳的事实"})
    persistent = []
    for item in people:
        for row in item["state"]:
            if row.get("persist") and not fact_guard.is_unknown(row["value"]) and row["value"] is not False:
                persistent.append(dict(row, entity=item["entity"], name=item["name"]))
    plans = [_row(f) | {"entity": f["entity"]} for f in ledger["facts"]
             if f["layer"] == "plan" and f["chapter"] == chapter]
    secrets = _secrets(facts, latest, ledger["entities"], [item["entity"] for item in people])
    return {"tool": "chapter_state", "command": "card", "chapter": chapter,
            "basis": ("第 %d 章以前、已采纳或作者确认的事实（accepted 事实的来源章须登记为已采纳），每个实体每个属性取最后一条："
                      "按章节先后，同章按账本顺序" % chapter),
            "entities": people, "persistent_states": persistent, "open_threads": threads,
            "secrets": secrets, "plans_for_this_chapter": plans,
            "left_out": left_out if selective else [],
            "limits": ("这是事实账的索引，不是正文证据：落笔前要用的状态回原文核对出处。卡片不校验账本，先跑 fact_guard.py "
                       "status；谁知道什么按故事时间核要用 fact_guard.py check，卡片只列账上最后记下的值和它的 time。"
                       "按章纲或名单挑实体只认名字和别名，章纲里没写到名字的人不会进卡。规划（plan）不是事实。")}


def _text_value(value):
    return value if isinstance(value, str) else json.dumps(value, ensure_ascii=False)


def card_text(report):
    out = ["# 第 %d 章状态卡" % report["chapter"], "", report["basis"] + "。", ""]
    for item in report["entities"]:
        out.append("## %s（%s）" % (item["name"], item["entity"]))
        if not item["state"]:
            out.append("- " + item.get("note", "无"))
        for row in item["state"]:
            mark = "【持续】" if row.get("persist") else ""
            when = "，故事时间 %s" % row["time"] if "time" in row else ""
            out.append("- %s%s：%s（第 %d 章%s；%s）" % (mark, row["attribute"], _text_value(row["value"]),
                                                    row["chapter"], when, row["source"]))
        out.append("")
    out.append("## 未回收的伏笔")
    if not report["open_threads"]:
        out.append("- 无")
    for thread in report["open_threads"]:
        status = thread["status"]
        state = _text_value(status["value"]) if status else "账上没记状态"
        planted = "第 %d 章" % thread["planted_in_chapter"] if thread["planted_in_chapter"] is not None else "未记"
        flag = "" if thread["named_in_plan"] in (None, True) else "（章纲没提到）"
        out.append("- %s：%s，首次入账 %s%s" % (thread["name"], state, planted, flag))
    out += [""] + _secrets_text(report["secrets"])
    if report["plans_for_this_chapter"]:
        out += ["", "## 本章规划（不是事实）"]
        out += ["- %s %s：%s" % (p["entity"], p["attribute"], _text_value(p["value"]))
                for p in report["plans_for_this_chapter"]]
    if report["left_out"]:
        out += ["", "章纲和名单没提到、没放进卡的：" + "、".join(report["left_out"])]
    out += ["", report["limits"]]
    return "\n".join(out) + "\n"


def _line_of(text, quote):
    at = text.find(quote)
    return None if at < 0 else text.count("\n", 0, at) + 1


def _fact_id(claim_id, chapter, taken):
    if claim_id.startswith("F-"):
        base = claim_id
    elif claim_id.startswith("C-"):
        base = "F-" + claim_id[2:]
    else:
        base = "F-%02d-%s" % (chapter, claim_id)
    value, number = base, 2
    while value in taken:
        value = "%s-%d" % (base, number)
        number += 1
    taken.add(value)
    return value


def _status_problems(path, chapters_dir):
    try:
        result = fact_guard.status(fact_guard.load_ledger(path), chapters_dir)
    except fact_guard.FactError as exc:
        return None, str(exc)
    problems = {json.dumps(p, ensure_ascii=False, sort_keys=True)
                for p in list(result["problems"]) + list(result["chapter_files"])}
    return problems, None


def commit(ledger_path, claims_path, chapters_dir, expected_sha, author_said, decided=(), dry_run=False):
    ledger_path, claims_path, chapters_dir = Path(ledger_path), Path(claims_path), Path(chapters_dir).resolve()
    if not (isinstance(author_said, str) and author_said.strip()):
        raise ValueError("--author-said needs the author's own words accepting this chapter")
    before = ledger_path.read_bytes()
    actual = sha256(before)
    if actual != expected_sha.strip().lower():
        raise Refused("stale_ledger", "事实账在你读过以后变了；重新读（card 或 views 的 ledger_sha256），核对后再提交",
                      expected=expected_sha, actual=actual)
    raw = raw_json(ledger_path)
    if not isinstance(raw, dict) or raw.get("schema") != fact_guard.LEDGER_SCHEMA:
        raise ValueError("commit writes a fact ledger file of its own (schema %s); a project_state.py snapshot is saved "
                         "with project_state.py commit" % fact_guard.LEDGER_SCHEMA)
    claims = raw_json(claims_path)
    if not isinstance(claims, dict) or type(claims.get("chapter")) is not int or not isinstance(claims.get("claims"), list):
        raise ValueError("claims need a whole-number chapter and a claims list (schema fact-claims/1)")
    chapter = claims["chapter"]
    candidate = (claims_path.resolve().parent / str(claims["candidate"])).resolve()
    try:
        relative = candidate.relative_to(chapters_dir).as_posix()
    except ValueError:
        raise Refused("outside_chapters_dir", "候选稿不在 --chapters-dir 里，采纳登记要能按目录核对文件和哈希",
                      candidate=str(candidate), chapters_dir=str(chapters_dir)) from None
    data = candidate.read_bytes()
    text = data.decode("utf-8-sig")
    digest = sha256(data)
    chapters = raw.setdefault("chapters", {})
    entry = chapters.get(str(chapter))
    facts = raw.setdefault("facts", [])
    if entry and entry.get("status") in fact_guard.BASELINE_LAYERS:
        if entry.get("sha256") == digest and entry.get("file") == relative:
            return {"tool": "chapter_state", "command": "commit", "status": "unchanged", "chapter": chapter,
                    "ledger_sha256": actual, "note": "这一章这一版已经登记为采纳，没有再写"}
        raise Refused("already_accepted", "第 %s 章已经登记为采纳的另一版；改已采纳的章是受控变更：先 fact_guard.py impact "
                      "列出要回读的后章，作者定了再改账" % chapter, registered=entry, candidate_sha256=digest)
    check = fact_guard.check(fact_guard.load_ledger(ledger_path), claims_path, chapters_dir=chapters_dir)
    if check["status"] in ("CONFLICTS", "STALE", "LEDGER_PROBLEMS"):
        raise Refused("check_failed", "fact_guard.py check 的结果是 %s，先改稿或修账本再提交" % check["status"],
                      check_status=check["status"], counts=check["counts"],
                      blocking=[r for r in check["results"] if r["status"] not in
                                ("CONSISTENT", "NO_BASELINE", "CHANGE_PROPOSED", "KNOWLEDGE_PENDING")])
    open_items = [item["id"] for item in check["review_items"]]
    undecided = [i for i in open_items if i not in set(decided)]
    if undecided:
        raise Refused("undecided_review_items", "这些复核项还没有裁决；作者或编辑看过以后，用 --decided 逐个点名",
                      undecided=undecided, review_items=check["review_items"])
    unknown = sorted(set(decided) - set(open_items))
    if unknown:
        raise ValueError("--decided names items this check did not list: " + ", ".join(unknown))
    taken = {f.get("id") for f in facts}
    added = []
    ids = fact_guard.claim_ids(claims["claims"])
    for cid, claim in zip(ids, claims["claims"]):
        line = _line_of(text, claim["quote"])
        source = "%s 第%s行：%s" % (relative, line if line is not None else "?", claim["quote"][:24])
        fact = {"id": _fact_id(cid, chapter, taken), "entity": claim["entity"], "attribute": claim["attribute"]}
        fact.update({k: claim[k] for k in COPIED_CLAIM_FIELDS if k in claim})
        fact.update({"chapter": chapter, "layer": "accepted", "source": source, "from_claim": cid})
        if "time" not in fact and claims.get("story_time") is not None and \
                fact["attribute"].startswith(fact_guard.KNOWN):
            fact["note"] = "本条没写 time，按本章 story_time 算"
        added.append(fact)
    new_entry = dict(entry or {})
    new_entry.update({"status": "accepted", "file": relative, "sha256": digest, "accepted_by_author": author_said.strip()})
    if claims.get("story_time") is not None and "story_time" not in new_entry:
        new_entry["story_time"] = claims["story_time"]
    chapters[str(chapter)] = new_entry
    facts.extend(added)
    payload = (json.dumps(raw, ensure_ascii=False, indent=2) + "\n").encode("utf-8")
    old_problems, old_error = _status_problems(ledger_path, chapters_dir)
    trial = ledger_path.with_name("." + ledger_path.name + ".chapter_state-trial")
    try:
        trial.write_bytes(payload)
        new_problems, new_error = _status_problems(trial, chapters_dir)
    finally:
        if trial.exists():
            trial.unlink()
    if new_error or (old_problems is not None and new_problems - old_problems):
        raise Refused("would_add_ledger_problems", "写进去以后 fact_guard.py status 会多出账本问题，没有写",
                      error=new_error, new_problems=sorted(new_problems - (old_problems or set())) if new_problems else [])
    report = {"tool": "chapter_state", "command": "commit", "status": "dry_run" if dry_run else "saved",
              "chapter": chapter, "chapter_entry": new_entry, "added_facts": added, "decided": list(decided),
              "check_status": check["status"], "ledger_sha256_before": actual}
    if dry_run:
        return report
    if sha256(ledger_path.read_bytes()) != actual:
        raise Refused("stale_ledger", "提交过程中事实账被别人改了；没有写，重新读再提交")
    warnings = _plat.atomic_write_bytes(ledger_path.resolve(), payload)
    report["ledger_sha256"] = sha256(payload)
    report["warnings"] = list(warnings or [])
    report["next"] = "跑 views 重新生成现状、知情、伏笔和时间线；后面的章要回读的用 fact_guard.py impact"
    return report


def _span_key(ledger, fact):
    span = fact["_span"] or ledger["chapters"].get(str(fact["chapter"]), {}).get("_span")
    if span is None or span["day"] is None:
        return (1, fact["chapter"], 0, 0, fact["_order"])
    return (0, span["start"][0], span["start"][1], fact["chapter"], fact["_order"])


def views(ledger):
    facts = _baseline(ledger)
    latest = _latest(facts)
    entities = ledger["entities"]
    state, threads, knowledge = [], [], []
    for key, entity in entities.items():
        rows = [_row(f) for (e, _), f in sorted(latest.items(), key=lambda kv: kv[0][1]) if e == key]
        if _is_thread(entity):
            history = [{"chapter": f["chapter"], "value": f["value"], "source": f["source"]}
                       for f in sorted(facts, key=lambda f: (f["chapter"], f["_order"]))
                       if f["entity"] == key and f["attribute"] == "status"]
            current = history[-1]["value"] if history else None
            threads.append({"entity": key, "name": entity["name"], "status": current,
                            "closed": _thread_closed(current), "history": history})
            continue
        own = [r for r in rows if not r["attribute"].startswith(fact_guard.KNOWN)]
        if own:
            state.append({"entity": key, "name": entity["name"], "kind": entity.get("kind"), "state": own})
        for row in rows:
            if row["attribute"].startswith(fact_guard.KNOWN):
                knowledge.append(dict(row, entity=key, name=entity["name"],
                                      person=row["attribute"][len(fact_guard.KNOWN):]))
    timeline = []
    for number, info in sorted(ledger["chapters"].items(), key=lambda kv: int(kv[0])):
        timeline.append({"chapter": int(number), "status": info["status"], "file": info.get("file"),
                         "story_time": info.get("story_time"), "note": info.get("note")})
    timed = [{"fact": f["id"], "entity": f["entity"], "attribute": f["attribute"], "value": f["value"],
              "chapter": f["chapter"], "time": f.get("time") or ledger["chapters"].get(str(f["chapter"]), {}).get("story_time"),
              "source": f["source"]}
             for f in sorted(facts, key=lambda f: _span_key(ledger, f)) if f.get("change") or f.get("time")]
    secrets = _secrets(facts, latest, entities, [k for k, e in entities.items() if not _is_thread(e)])
    return {"tool": "chapter_state", "command": "views", "state": state, "knowledge": knowledge,
            "secrets": secrets, "threads": threads, "chapters": timeline, "events": timed,
            "limits": ("都从事实账算出来：现状取每个属性最后一条已采纳的事实（按章节先后），知情只列账上最后记下的值，按故事时间"
                       "核要用 fact_guard.py check。事件只列标了变化（change）或写了时间的事实，写了第几天的按故事时间排在前，"
                       "其余按章节先后。账上没记的，这里也没有。")}


def views_text(report):
    out = [GENERATED, "", "# 事实账视图", ""]
    out.append("## 人物、地点和物件现状")
    for item in report["state"]:
        out.append("### %s（%s）" % (item["name"], item["entity"]))
        for row in item["state"]:
            mark = "【持续】" if row.get("persist") else ""
            out.append("- %s%s：%s（第 %d 章；%s）" % (mark, row["attribute"], _text_value(row["value"]),
                                                 row["chapter"], row["source"]))
    out += ["", "## 谁知道什么"]
    if not report["knowledge"]:
        out.append("- 账上没有知情记录")
    for row in report["knowledge"]:
        when = "，故事时间 %s" % row["time"] if "time" in row else ""
        out.append("- %s 对“%s”：%s（第 %d 章%s）" % (row["person"], row["name"], _text_value(row["value"]),
                                                row["chapter"], when))
    out += [""] + _secrets_text(report["secrets"])
    out += ["", "## 伏笔"]
    if not report["threads"]:
        out.append("- 账上没有伏笔（kind 写 thread 或 伏笔 的实体）")
    for thread in report["threads"]:
        steps = "；".join("第 %d 章 %s" % (h["chapter"], _text_value(h["value"])) for h in thread["history"]) or "没记状态"
        out.append("- %s【%s】：%s" % (thread["name"], "已收" if thread["closed"] else "未收", steps))
    out += ["", "## 时间线", "", "| 章 | 状态 | 故事时间 | 文件 |", "|---|---|---|---|"]
    for chapter in report["chapters"]:
        st = chapter["story_time"]
        st = "%s—%s" % (st["from"], st["to"]) if isinstance(st, dict) else (st or "")
        out.append("| %d | %s | %s | %s |" % (chapter["chapter"], chapter["status"], st, chapter["file"] or ""))
    if report["events"]:
        out += ["", "事件（按故事时间，没写时间的按章节）："]
        for event in report["events"]:
            when = event["time"]
            when = "%s—%s" % (when["from"], when["to"]) if isinstance(when, dict) else (when or "时间未记")
            out.append("- %s 第 %d 章 %s %s：%s" % (when, event["chapter"], event["entity"], event["attribute"],
                                                _text_value(event["value"])))
    out += ["", report["limits"]]
    return "\n".join(out) + "\n"


def write_view(path, text):
    path = Path(path)
    if path.exists():
        head = path.read_bytes().decode("utf-8-sig", "replace").split("\n", 1)[0].strip()
        if head != GENERATED:
            raise Refused("not_a_generated_view", "这个文件不是 views 生成的，不覆盖；换一个文件名", path=str(path))
    return _plat.atomic_write_bytes(path.resolve(), text.encode("utf-8"))


def main(argv=None):
    _plat.utf8_stdio()
    parser = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    commands = parser.add_subparsers(dest="command", required=True)
    one = commands.add_parser("card")
    one.add_argument("ledger", type=Path)
    one.add_argument("--chapter", type=int, required=True)
    one.add_argument("--plan", type=Path)
    one.add_argument("--names", default="")
    one.add_argument("--format", choices=("json", "text"), default="json")
    two = commands.add_parser("commit")
    two.add_argument("ledger", type=Path)
    two.add_argument("claims", type=Path)
    two.add_argument("--chapters-dir", type=Path, required=True)
    two.add_argument("--expect-ledger-sha256", required=True)
    two.add_argument("--author-said", required=True)
    two.add_argument("--decided", action="append", default=[])
    two.add_argument("--dry-run", action="store_true")
    three = commands.add_parser("views")
    three.add_argument("ledger", type=Path)
    three.add_argument("--format", choices=("json", "text"), default="text")
    three.add_argument("--out", type=Path)
    args = parser.parse_args(argv)
    try:
        if args.command == "card":
            if args.chapter < 0:
                raise ValueError("--chapter must be 0 or more")
            ledger = fact_guard.load_ledger(args.ledger)
            plan = args.plan.read_bytes().decode("utf-8-sig") if args.plan else None
            names = [n.strip() for n in args.names.replace("，", ",").split(",") if n.strip()]
            report = card(ledger, args.chapter, plan, names)
            report["ledger_sha256"] = sha256(args.ledger.read_bytes())
            output = card_text(report) if args.format == "text" else json.dumps(report, ensure_ascii=False, indent=2)
        elif args.command == "commit":
            report = commit(args.ledger, args.claims, args.chapters_dir, args.expect_ledger_sha256,
                            args.author_said, args.decided, args.dry_run)
            output = json.dumps(report, ensure_ascii=False, indent=2)
        else:
            report = views(fact_guard.load_ledger(args.ledger))
            report["ledger_sha256"] = sha256(args.ledger.read_bytes())
            text = views_text(report)
            if args.out:
                warnings = write_view(args.out, text)
                output = json.dumps({"tool": "chapter_state", "command": "views", "status": "written",
                                     "out": str(args.out), "ledger_sha256": report["ledger_sha256"],
                                     "warnings": list(warnings or [])}, ensure_ascii=False, indent=2)
            else:
                output = text if args.format == "text" else json.dumps(report, ensure_ascii=False, indent=2)
    except Refused as exc:
        print(json.dumps({"status": "refused", "code": exc.code, "message": str(exc), **exc.details},
                         ensure_ascii=False, indent=2))
        return 1
    except (fact_guard.FactError, OSError, UnicodeError, ValueError, KeyError, TypeError) as exc:
        print(json.dumps({"status": "INPUT_ERROR", "error": "%s: %s" % (type(exc).__name__, exc)}, ensure_ascii=False))
        return 2
    print(output.rstrip("\n"))
    return 0


if __name__ == "__main__":
    sys.exit(main())
