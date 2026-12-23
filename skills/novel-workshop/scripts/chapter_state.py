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
has decided (author_confirmed facts of the thing itself, each marked whether the accepted text has it), what the reader
has been told (known_by.读者, in reading order) and what each person knows (known_by.<person>), with their beliefs
(belief.<person>.) listed apart. The accepted text "has" a value when the last accepted chapter that writes about it
ends on that value, or a later one comes to it; a value it has since replaced does not count. What a person knows goes
by story time, so there every accepted chapter counts. Every line that prints a fact only the author has given carries
the mark 【作者确认，正文还没写到】.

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
    accepted chapter is a controlled change: fact_guard.py impact first, then the author), or it is registered without
    its file or hash, or with claims that say something else than the ledger;
  - the entry of an earlier draft has a story time and the claims say nothing about it (story_time, null for none);
  - depends_on names something that is neither in the ledger nor in the claims;
  - the ledger written would have a problem fact_guard.py status did not report before.
Exit codes: 0 done (or nothing to do), 1 refused, 2 invalid input.
"""
import argparse
import collections
import contextlib
from decimal import Decimal, InvalidOperation
import hashlib
import importlib.util
import json
import os
from pathlib import Path
import stat
import sys
import tempfile

if __name__ == "__main__":
    sys.dont_write_bytecode = True

HERE = Path(__file__).resolve().parent
GENERATED = "<!-- chapter_state.py views 生成；改事实账，不要改这份文件 -->"
THREAD_KINDS = ("thread", "伏笔")
CLOSED_THREAD = ("回收", "已回收", "废弃", "已废弃", "作者废弃", "被取代", "已被取代", "被新版取代", "resolved", "abandoned", "replaced")
COPIED_CLAIM_FIELDS = ("value", "basis", "change", "time", "persist", "depends_on", "note")
CLAIM_FIELDS = COPIED_CLAIM_FIELDS + ("id", "entity", "attribute", "quote")
CHAPTER_TIME = "本条没写 time，按本章 story_time 算"


def _load(name):
    spec = importlib.util.spec_from_file_location("chapter_state_" + name, HERE / (name + ".py"))
    module = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(module)
    return module


fact_guard = _load("fact_guard")
_plat = _load("_platform_io")
_state = _load("project_state")


class Refused(Exception):
    """commit would not write: the reason, and what to look at."""

    def __init__(self, code, message, **details):
        super().__init__(message)
        self.code = code
        self.details = details


def sha256(data):
    return hashlib.sha256(data).hexdigest()


@contextlib.contextmanager
def _reading(path):
    """Put the file in front of a reading error: the messages of json and of the decoder do not say which file it was."""
    try:
        yield
    except ValueError as exc:  # JSONDecodeError, UnicodeDecodeError and FactError are ValueErrors
        text = str(exc) + ("；去掉文件开头的 BOM 再存一次" if "BOM" in str(exc) else "")
        raise ValueError(text if str(path) in text else "%s: %s" % (path, text)) from exc


def raw_json(path):
    """The file as JSON, with the checks fact_guard.py makes (duplicate keys, NaN) and nothing filled in."""
    return json.loads(Path(path).read_bytes().decode("utf-8-sig"), object_pairs_hook=fact_guard.unique_keys,
                      parse_constant=_no_constant, parse_float=_same_float)


def _no_constant(value):
    raise ValueError("non-finite JSON value: " + value)


def _same_float(text):
    """The whole ledger is written again, so a number has to come back with the value it had (9.90 may become 9.9)."""
    value = float(text)
    try:
        same = Decimal(text) == Decimal(repr(value))
    except InvalidOperation:
        same = False
    if not same:
        raise ValueError("the number %s would lose digits when the file is written again; put it in quotes" % text)
    return value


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


def _in_force(facts):
    """_latest, with persist put back on what a person knows when an earlier fact had it: fact_guard.py check goes on
    asking about it although the last fact is not marked (continuity.md, 持续状态)."""
    lasting = {(f["entity"], f["attribute"]) for f in facts if f.get("persist") and fact_guard.is_knowledge(f["attribute"])}
    return {key: dict(f, persist=True) if key in lasting else f for key, f in _latest(facts).items()}


def _told(facts):
    """The accepted facts given, by (entity, attribute), in the order of the chapters: what the text says."""
    told = {}
    for fact in sorted(facts, key=lambda f: (f["chapter"], f["_order"])):
        if fact["layer"] == "accepted":
            told.setdefault((fact["entity"], fact["attribute"]), []).append(fact)
    return told


def _same_moment(ledger, left, right):
    """Both facts give a time of their own, and it is the same one. A clock time alone in a chapter that says its day is
    no moment: nobody knows which day is meant (fact_guard.with_day)."""
    a, b = (fact_guard.fact_span(ledger, f) if f.get("time") is not None else None for f in (left, right))
    return a is not None and b is not None and a["day"] is not None and (a["day"], a["start"]) == (b["day"], b["start"])


def _in_text(fact, told, event_in=None):
    """Whether the accepted text has the value of a fact the author has confirmed: the text stood at it when the author
    said it (the last accepted fact before this one), or has come to it since. What a person knows goes by story time,
    not by the order of the chapters (a later one may be a flashback), so there any accepted fact counts. With event_in
    (the ledger) the fact is one of the events listed there: it is in the text only when the text gives the value in that
    chapter or later, or at the same story time; standing at it from before is not the event."""
    written = told.get((fact["entity"], fact["attribute"]), [])
    if fact_guard.is_knowledge(fact["attribute"]):
        pass
    elif event_in:
        written = [f for f in written if f["chapter"] >= fact["chapter"] or _same_moment(event_in, f, fact)]
    else:
        before = [f for f in written if (f["chapter"], f["_order"]) < (fact["chapter"], fact["_order"])]
        written = before[-1:] + written[len(before):]
    return any(fact_guard.same(f["value"], fact["value"]) for f in written)


def _row(fact, chapters=None, told=None, event_in=None):
    """One line of a list. With chapters, knowledge without a time of its own carries the story time of its chapter
    (chapter_story_time). With told, an author_confirmed fact says whether the accepted text has it too (in_text)."""
    row = {"attribute": fact["attribute"], "value": fact["value"], "chapter": fact["chapter"], "layer": fact["layer"],
           "fact": fact["id"], "source": fact["source"]}
    for key in ("time", "persist"):
        if key in fact:
            row[key] = fact[key]
    if chapters and fact.get("time") is None and fact_guard.is_knowledge(fact["attribute"]):
        story_time = chapters.get(str(fact["chapter"]), {}).get("story_time")
        if story_time is not None:
            row["chapter_story_time"] = story_time
    if told is not None and fact["layer"] == "author_confirmed":
        row["in_text"] = _in_text(fact, told, event_in)
    return row


def _own_rows(latest, chapters, told, entity):
    return [_row(f, chapters, told) for (e, _), f in sorted(latest.items(), key=lambda kv: kv[0][1]) if e == entity]


def _is_thread(entity):
    return str(entity.get("kind", "")).strip() in THREAD_KINDS


def _thread_closed(value):
    return isinstance(value, str) and value.strip().lower() in CLOSED_THREAD


def _mentioned(entity, text):
    return any(alias in text for alias in [entity["name"]] + entity["aliases"])


def _plain(attribute):
    """An attribute of the thing itself: not who knows it, not a record of it, not someone's belief or claim."""
    return not attribute.startswith(fact_guard.KNOWN) and not attribute.startswith(fact_guard.REPORTED)


def _secrets(entities, rows_of):
    """The three layers of continuity.md ("秘密"), from the rows of each entity given: what the author has decided
    (author_confirmed facts of the thing itself, each marked whether the accepted text has it), what the reader has
    been told (known_by.读者, in reading order), what each person in the story knows (known_by.<person>) and what they
    only believe (belief.<person>.). Only entities with at least one of these."""
    out = []
    for key, rows in rows_of.items():
        entity = entities[key]
        truth = [r for r in rows if _plain(r["attribute"]) and r["layer"] == "author_confirmed" and
                 not (_is_thread(entity) and r["attribute"] == "status")]  # how far a thread is stands under 伏笔
        reader = [r for r in rows if r["attribute"] in fact_guard.READER]
        people = [dict(r, person=r["attribute"][len(fact_guard.KNOWN):]) for r in rows
                  if r["attribute"].startswith(fact_guard.KNOWN) and r["attribute"] not in fact_guard.READER]
        beliefs = [r for r in rows if r["attribute"].startswith("belief.")]
        if truth or reader or people or beliefs:
            out.append({"entity": key, "name": entity["name"], "author_truth": truth,
                        "not_yet_in_text": [r["attribute"] for r in truth if not r["in_text"]],
                        "reader_knows": reader, "characters_know": people, "beliefs": beliefs})
    return out


def _secrets_text(secrets):
    out = ["## 秘密分三层（作者真相／读者已知／人物已知）"]
    if not secrets:
        return out + ["- 这里列到的实体，账上最新的记录里没有作者确认的答案，也没有知情和猜测"]
    for item in secrets:
        out.append("### %s（%s）" % (item["name"], item["entity"]))
        for row in item["author_truth"]:
            where = "正文已写到" if row["in_text"] else "正文还没揭示：只限制创作，不直接写进人物对白"
            out.append("- 作者真相 %s：%s（%s；%s）" % (row["attribute"], _text_value(row["value"]), where, row["source"]))
        for row in item["reader_knows"]:
            out.append("- %s读者已知：%s（第 %d 章，按阅读先后）" % (_marks(row), _text_value(row["value"]), row["chapter"]))
        if not item["reader_knows"]:
            out.append("- 读者已知：账上没记")
        for row in item["characters_know"]:
            out.append("- %s%s 知道：%s（第 %d 章%s）" % (_marks(row), row["person"], _text_value(row["value"]),
                                                    row["chapter"], _when(row)))
        for row in item["beliefs"]:
            out.append("- %s猜测/误信 %s：%s（第 %d 章；只是看法，不算知道）" % (
                _marks(row), row["attribute"][len("belief."):], _text_value(row["value"]), row["chapter"]))
    return out


def card(ledger, chapter, plan_text=None, names=()):
    facts = _baseline(ledger, before=chapter)
    latest = _in_force(facts)
    chapters, told = ledger["chapters"], _told(facts)
    selective = plan_text is not None or bool(names)
    probe = (plan_text or "") + "\n" + "\n".join(names)
    people, threads, left_out, closed_by_author, not_planted = [], [], [], [], []
    for key, entity in ledger["entities"].items():
        rows = _own_rows(latest, chapters, told, key)
        if _is_thread(entity):
            status = next((r for r in rows if r["attribute"] == "status"), None)
            if not rows:  # only a draft, a plan or a later chapter has it
                not_planted.append({"entity": key, "name": entity["name"]})
            elif status is None or not _thread_closed(status["value"]):
                threads.append({"entity": key, "name": entity["name"],
                                "planted_in_chapter": min(f["chapter"] for f in facts if f["entity"] == key),
                                "status": status, "named_in_plan": _mentioned(entity, probe) if selective else None,
                                "state": rows})
            elif status.get("in_text") is False:
                closed_by_author.append({"entity": key, "name": entity["name"], "status": status})
            continue
        if selective and not _mentioned(entity, probe):
            left_out.append({"entity": key, "name": entity["name"]})
            continue
        if rows:
            people.append({"entity": key, "name": entity["name"], "kind": entity.get("kind"), "state": rows})
        else:
            people.append({"entity": key, "name": entity["name"], "kind": entity.get("kind"), "state": [],
                           "note": "这一章以前还没有已采纳的事实"})
    persistent = []
    for item in people + threads:
        for row in item["state"]:
            if row.get("persist"):
                persistent.append(dict(row, entity=item["entity"], name=item["name"]))
    plans = [dict(_row(f), entity=f["entity"], name=ledger["entities"][f["entity"]]["name"]) for f in ledger["facts"]
             if f["layer"] == "plan" and f["chapter"] == chapter]
    secrets = _secrets(ledger["entities"], {item["entity"]: item["state"] for item in people + threads})
    return {"tool": "chapter_state", "command": "card", "chapter": chapter,
            "basis": ("第 %d 章以前、已采纳或作者确认的事实（accepted 事实的来源章须登记为已采纳），每个实体每个属性取最后一条："
                      "按章节先后，同章按账本顺序" % chapter),
            "entities": people, "persistent_states": persistent, "open_threads": threads,
            "threads_only_the_author_closed": closed_by_author, "threads_not_planted": not_planted,
            "secrets": secrets, "plans_for_this_chapter": plans,
            "left_out": left_out,
            "names_not_in_ledger": [n for n in names if not any(_mentioned(e, n) for e in ledger["entities"].values())],
            "limits": ("这是事实账的索引，不是正文证据：落笔前要用的状态回原文核对出处。卡片不校验账本，先跑 fact_guard.py "
                       "status；谁知道什么按故事时间核要用 fact_guard.py check，卡片只列账上最后记下的值和它的 time。"
                       "按章纲或名单挑实体只认名字和别名，章纲里没写到名字的人不会进卡。规划（plan）不是事实。")}


def _one_line(text):
    """A line break in a value, a name or a quoted source would look like a heading or an entry of its own."""
    return "／".join(text.splitlines())


def _text_value(value):
    return _one_line(value) if isinstance(value, str) else json.dumps(value, ensure_ascii=False)


def _time_text(value):
    return "%s—%s" % (value["from"], value["to"]) if isinstance(value, dict) else str(value)


def _when(row):
    if row.get("time") is not None:
        return "，故事时间 " + _time_text(row["time"])
    if "chapter_story_time" in row:
        return "，按本章故事时间 " + _time_text(row["chapter_story_time"])
    return ""


def _unwritten(row):
    return "【作者确认，正文还没写到】" if row.get("in_text") is False else ""


def _marks(row):
    """What a reader of the list must not miss: the state lasts, or only the author has said it so far."""
    return ("【持续】" if row.get("persist") else "") + _unwritten(row)


def card_text(report):
    out = ["# 第 %d 章状态卡" % report["chapter"], "", report["basis"] + "。", ""]
    if report.get("ledger_sha256"):
        out[3:3] = ["账本哈希（回写时填进 --expect-ledger-sha256）：" + report["ledger_sha256"]]
    for item in report["entities"]:
        out.append("## %s（%s）" % (item["name"], item["entity"]))
        if not item["state"]:
            out.append("- " + item.get("note", "无"))
        for row in item["state"]:
            out.append("- %s%s：%s（第 %d 章%s；%s）" % (_marks(row), row["attribute"], _text_value(row["value"]),
                                                    row["chapter"], _when(row), row["source"]))
        out.append("")
    out.append("## 未回收的伏笔")
    if not report["open_threads"]:
        out.append("- 无")
    for thread in report["open_threads"]:
        status = thread["status"]
        state = _marks(status) + _text_value(status["value"]) if status else "这一章以前没记状态"
        flag = "" if thread["named_in_plan"] in (None, True) else "（章纲没提到）"
        out.append("- %s：%s，首次入账 第 %d 章%s" % (thread["name"], state, thread["planted_in_chapter"], flag))
        out += ["  - %s%s：%s（第 %d 章；%s）" % (_marks(r), r["attribute"], _text_value(r["value"]), r["chapter"],
                                             r["source"])
                for r in thread["state"] if r["attribute"] != "status" and _plain(r["attribute"])]
    for thread in report["threads_only_the_author_closed"]:
        row = thread["status"]
        out.append("- 没列进来：%s，作者确认已“%s”，正文还没写到（第 %d 章；%s）" % (
            thread["name"], _text_value(row["value"]), row["chapter"], row["source"]))
    if report["threads_not_planted"]:
        out.append("- 只登记了名字、前面的章还没埋的：" + "、".join(t["name"] for t in report["threads_not_planted"]))
    out += [""] + _secrets_text(report["secrets"])
    if report["plans_for_this_chapter"]:
        out += ["", "## 本章规划（不是事实）"]
        out += ["- %s（%s）%s：%s" % (p["name"], p["entity"], p["attribute"], _text_value(p["value"]))
                for p in report["plans_for_this_chapter"]]
    if report["names_not_in_ledger"]:
        out += ["", "账本里没有这个名字：" + "、".join(report["names_not_in_ledger"])]
    if report["left_out"]:
        out += ["", "章纲和名单没提到、没放进卡的：" + "、".join("%s（%s）" % (e["name"], e["entity"])
                                                          for e in report["left_out"])]
    out += ["", report["limits"]]
    return "\n".join(map(_one_line, out)) + "\n"


def _lines_of(text, quote):
    """The line of every place where the quoted words stand, each line once."""
    lines, at = [], text.find(quote)
    while at >= 0:
        line = text.count("\n", 0, at) + 1
        if line not in lines[-1:]:
            lines.append(line)
        at = text.find(quote, at + max(len(quote), 1))
    return lines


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
    """Under a lock file beside the ledger (.<name>.lock, as project_state.py does), so that two commits at the same
    moment never both pass the hash check: the second one finds the ledger changed and writes nothing."""
    if not Path(ledger_path).is_file():
        raise ValueError("ledger not found: %s" % ledger_path)
    ledger = Path(ledger_path).resolve()
    lock = ledger.with_name("." + ledger.name + ".lock")
    try:
        with _state._locked(ledger):
            return _commit(ledger_path, claims_path, chapters_dir, expected_sha, author_said, decided, dry_run)
    except _state.StateError as exc:
        raise ValueError("%s: %s" % (exc.code, exc)) from exc
    except PermissionError as exc:
        if str(exc.filename) != str(lock):
            raise
        if not os.path.lexists(lock):
            raise ValueError("账本所在的文件夹里不能新建文件，锁文件 %s 建不出来（账本没有动）：%s" % (lock.name, exc)) from exc
        raise ValueError("%s 打不开，多半是另一个用户回写时留下的；确认没有别的回写在跑，把它删掉再提交（账本没有动）：%s"
                         % (lock.name, exc)) from exc
    finally:
        if os.name == "posix":  # best effort: a lock left to root would shut out everybody else who may write the ledger
            with contextlib.suppress(OSError):
                like = ledger.stat()
                shared = (0o060 if like.st_mode & 0o020 else 0) | (0o006 if like.st_mode & 0o002 else 0)
                _hand_over(lock, like.st_uid, like.st_gid, 0o600 | shared)


def _hand_over(path, uid, gid, mode):
    """Give a file back to whom it belongs: the group, then the mode, then the owner, the order in which every step is
    still allowed (the mode of somebody else's file is not ours to set); None leaves owner or group as it is. Through a
    descriptor and never through a link, because the folder may be somebody else's too. Returns [(what, error)] for
    what could not be done."""
    failed = []
    descriptor = os.open(path, os.O_RDONLY | getattr(os, "O_NOFOLLOW", 0) | getattr(os, "O_NONBLOCK", 0))
    try:
        now = os.fstat(descriptor)
        if not stat.S_ISREG(now.st_mode) or now.st_nlink != 1:
            raise OSError("not a regular file with one name: %s" % path)
        for what, done, step in (("组", gid in (None, now.st_gid), lambda: os.fchown(descriptor, -1, gid)),
                                 ("权限", stat.S_IMODE(now.st_mode) == mode, lambda: os.fchmod(descriptor, mode)),
                                 ("所有者", uid in (None, now.st_uid), lambda: os.fchown(descriptor, uid, -1))):
            if not done:
                try:
                    step()
                except OSError as exc:
                    failed.append((what, exc))
    finally:
        os.close(descriptor)
    return failed


def _with_chapter_time(note):
    return "%s；%s" % (note, CHAPTER_TIME) if note else CHAPTER_TIME


def _gaps(claim, fact, came_from):
    """The fields a claim states that the fact in the ledger does not have the same way. What the fact has beyond the
    claim (persist carried over from an earlier chapter, this script's own note) is no gap, nor is a link to a claim
    that _resolve_links has turned into the fact written from it (came_from: fact id, claim id)."""
    gaps = []
    for key in COPIED_CLAIM_FIELDS:
        mine, its = claim.get(key), fact.get(key)
        if key == "value" or key not in claim or not mine and not its or fact_guard.same(mine, its):
            continue
        if key == "depends_on" and isinstance(mine, list) and isinstance(its, list) and len(mine) == len(its) and \
                all(link in (at, came_from.get(str(at), at)) for link, at in zip(mine, its)):
            continue
        if key == "note" and its == _with_chapter_time(mine):
            continue
        gaps.append(key)
    return gaps


def _registered_already(chapter, entry, facts, claims, relative, digest):
    """The chapter stands in the ledger as accepted, so nothing is written: returns when this is the same text with the
    same claims, and refuses with what differs otherwise."""
    absent = [key for key in ("file", "sha256") if not fact_guard.text_of(entry.get(key))]
    if absent:
        raise Refused("registered_without_file_or_hash", "第 %s 章已经登记为采纳，但没有写 %s；先核对现在这份就是作者采纳的那一版，"
                      "再照下面的 file、sha256 补进账本里这一章" % (chapter, "、".join(absent)),
                      registered=entry, file=relative, sha256=digest)
    if entry["sha256"].strip().lower() != digest:
        raise Refused("already_accepted", "第 %s 章已经登记为采纳的另一版；改已采纳的章是受控变更：先 fact_guard.py impact "
                      "列出要回读的后章，作者定了再改账" % chapter, registered=entry, candidate_sha256=digest)
    if entry["file"] != relative:
        raise Refused("registered_under_another_name", "第 %s 章的这一版已经登记过，登记的文件名是 %s；正文没变，只是文件改了名："
                      "把账本里这一章的 file 改成现在的文件名" % (chapter, entry["file"]), registered=entry, file=relative)
    mine = [f for f in facts if f.get("chapter") == chapter and f.get("layer") in fact_guard.BASELINE_LAYERS]
    came_from = {f["id"]: f["from_claim"] for f in facts if f.get("from_claim")}
    missing, differ = [], []
    for cid, claim in zip(fact_guard.claim_ids(claims["claims"]), claims["claims"]):
        if not isinstance(claim, dict):
            raise ValueError("claim %s must be an object" % cid)
        same = [f for f in mine if (f["entity"], f["attribute"]) == (claim.get("entity"), claim.get("attribute"))
                and fact_guard.same(f["value"], claim.get("value"))]
        if not same:
            missing.append(cid)
            continue
        fact = min(same, key=lambda f: (len(_gaps(claim, f, came_from)), f.get("from_claim") != cid))
        if _gaps(claim, fact, came_from):
            differ.append({"claim": cid, "fact": fact["id"], "fields": _gaps(claim, fact, came_from)})
    if claims.get("story_time") is not None and not fact_guard.same(claims["story_time"], entry.get("story_time")):
        differ.append({"story_time": claims["story_time"], "registered": entry.get("story_time")})
    if missing:
        raise Refused("claims_not_in_ledger", "这一章这一版已经登记为采纳，但下面这些主张账本里没有，这次也没有写进去；"
                      "核过以后照账本的格式手工补记", claims=missing, differences=differ)
    if differ:
        raise Refused("claims_differ_from_ledger", "这一章这一版已经登记为采纳，这次没有写；主张里下面几处和账本记的不一样，"
                      "要改的核过以后在账本里手工改", differences=differ)


def _resolve_links(claims, ids, added, facts):
    """depends_on as ids of facts, which is what fact_guard.py impact follows. A link may name a fact that is in the
    ledger, a claim of this file, or the claim a fact in the ledger came from (of several such facts, the one in force:
    a chapter taken back and accepted again leaves the abandoned ones in the ledger)."""
    known, renamed, came_from = {f["id"] for f in facts}, {f["from_claim"]: f["id"] for f in added}, {}
    for fact in facts:
        if fact.get("from_claim"):
            came_from.setdefault(fact["from_claim"], []).append(fact)
    lost = []
    for cid, claim, fact in zip(ids, claims, added):
        links = []
        for link in claim.get("depends_on", []):
            origin = came_from.get(link, [])
            origin = [f["id"] for f in origin if f.get("layer") in fact_guard.BASELINE_LAYERS] or [f["id"] for f in origin]
            target = link if link in known else renamed.get(link) or (origin[0] if len(origin) == 1 else None)
            if target is None:
                lost.append({"claim": cid, "id": link, **({"facts": origin} if origin else {})})
            links.append(target)
        if links:
            fact["depends_on"] = links
    if lost:
        raise Refused("unknown_links", "depends_on 里写的这几个编号，账本里和这份主张里都没有（或者对得上不止一条，列在 facts 里），"
                      "以后查牵连时会漏掉；改成账本里那条事实的 id，或者这份主张里的 id", links=lost)


def _covered_answers(ledger, chapter, added):
    """The answers of the author that the card will no longer list once this chapter is written back, because the
    chapter leaves the same attribute at another value. What it shows may be meant to mislead or be a real change, which
    nothing here can tell; text_had_it says whether the text had the author's value: before, or on the way in this
    chapter."""
    known = _baseline(ledger, before=chapter + 1)  # with what the author has decided for this chapter itself
    told, out = _told(known), []
    for (entity, attribute), answer in _latest(known).items():
        mine = [f for f in added if (f["entity"], f["attribute"]) == (entity, attribute)]
        if mine and answer["layer"] == "author_confirmed" and not fact_guard.is_knowledge(attribute) and \
                not fact_guard.same(mine[-1]["value"], answer["value"]):
            on_the_way = any(fact_guard.same(f["value"], answer["value"]) for f in mine)
            out.append({"fact": answer["id"], "author_said": answer["value"], "text_says": mine[-1]["value"],
                        "claim": mine[-1]["from_claim"], "text_had_it": on_the_way or _in_text(answer, told)})
    return out


def _give_back(path, uid, gid, mode):
    """The file just written gets this owner, group and mode (POSIX). It is in place by now, so what cannot be done is a
    warning and no error."""
    try:
        failed = _hand_over(path, uid, gid, mode)
    except OSError as exc:
        failed = [("所有者和权限", exc)]
    if not failed:
        return []
    return ["%s 已经写好，只是%s没能设好，可能和原来的不一样：%s" % (path.name, "、".join(what for what, _ in failed), failed[0][1])]


def _replace(path, payload):
    """Write the file whole, as _platform_io does (a temporary file beside it, then a rename), without leaving it with
    the owner and the mode of the temporary file. Returns warnings."""
    path = path.resolve()
    old = path.stat() if path.exists() else None
    warnings = list(_plat.atomic_write_bytes(path, payload) or [])
    if os.name != "posix":
        return warnings
    if old is not None:
        return warnings + _give_back(path, old.st_uid, old.st_gid, old.st_mode & 0o777)
    mask = os.umask(0)
    os.umask(mask)
    return warnings + _give_back(path, None, None, 0o666 & ~mask)


def _commit(ledger_path, claims_path, chapters_dir, expected_sha, author_said, decided=(), dry_run=False):
    ledger_path, claims_path, chapters_dir = Path(ledger_path), Path(claims_path), Path(chapters_dir).resolve()
    if not (isinstance(author_said, str) and author_said.strip()):
        raise ValueError("--author-said needs the author's own words accepting this chapter")
    before = ledger_path.read_bytes()
    actual = sha256(before)
    if actual != expected_sha.strip().lower():
        raise Refused("stale_ledger", "事实账在你读过以后变了；重新读（card 或 views 的 ledger_sha256），核对后再提交",
                      expected=expected_sha, actual=actual)
    if not dry_run and not (os.access(ledger_path, os.W_OK) and ledger_path.stat().st_mode & 0o222):  # root may do all
        raise Refused("ledger_read_only", "账本文件是只读的，没有写；要写就先去掉只读", ledger=str(ledger_path))
    with _reading(ledger_path):
        raw = raw_json(ledger_path)
        if not isinstance(raw, dict) or raw.get("schema") != fact_guard.LEDGER_SCHEMA:
            raise ValueError("commit writes a fact ledger file of its own (schema %s); a project_state.py snapshot is "
                             "saved with project_state.py commit" % fact_guard.LEDGER_SCHEMA)
        ledger = fact_guard.load_ledger(ledger_path)
    with _reading(claims_path):
        claims = raw_json(claims_path)
        if not isinstance(claims, dict) or type(claims.get("chapter")) is not int \
                or not isinstance(claims.get("claims"), list) or not fact_guard.text_of(claims.get("candidate")):
            raise ValueError("claims need a whole-number chapter, candidate (the chapter file) and a claims list "
                             "(schema fact-claims/1)")
    chapter = claims["chapter"]
    candidate = (claims_path.resolve().parent / claims["candidate"]).resolve()
    try:
        relative = candidate.relative_to(chapters_dir).as_posix()
    except ValueError:
        raise Refused("outside_chapters_dir", "候选稿不在 --chapters-dir 里，采纳登记要能按目录核对文件和哈希",
                      candidate=str(candidate), chapters_dir=str(chapters_dir)) from None
    data = candidate.read_bytes()
    with _reading(candidate):
        text = data.decode("utf-8-sig")
    digest = sha256(data)
    chapters = raw.setdefault("chapters", {})
    odd = [k for k in chapters if k != str(chapter) and int(k) == chapter]
    if odd:
        raise ValueError("the ledger writes chapter %d as %s; write the key as \"%d\" first" % (chapter, ", ".join(odd), chapter))
    entry = chapters.get(str(chapter))
    facts = raw.setdefault("facts", [])
    if entry and entry.get("status") in fact_guard.BASELINE_LAYERS:
        _registered_already(chapter, entry, facts, claims, relative, digest)
        return {"tool": "chapter_state", "command": "commit", "status": "unchanged", "chapter": chapter,
                "ledger_sha256": actual, "note": "这一章这一版已经登记为采纳，没有再写"}
    left_behind = [f["id"] for f in facts if f.get("chapter") == chapter and f.get("layer") == "accepted"]
    if left_behind:
        raise Refused("facts_of_an_earlier_version", "账本里还有第 %s 章以前那一版记下的已采纳事实，这一版采纳以后它们会重新算数。先和作者定，"
                      "再把下面这几条的 layer 都改成 candidate 或 abandoned；仍成立的写进这一版的主张，回写时重新记一条" % chapter,
                      facts=left_behind)
    # The story time in an entry is this text's own when the entry has its hash, or no hash and is no abandoned draft
    # (the same reading as fact_guard.py check).
    its_own = not entry or entry.get("sha256") == digest or \
        (not fact_guard.text_of(entry.get("sha256")) and entry.get("status") != "abandoned")
    if not its_own and entry.get("story_time") is not None and "story_time" not in claims:
        raise Refused("story_time_of_another_version", "账本里第 %s 章登记的故事时间 %s 是另一版稿子的，不直接拿来用，也不悄悄去掉："
                      "这一版的故事时间写进主张文件的 story_time，没有就写 null，再提交" % (chapter, _time_text(entry["story_time"])),
                      registered=entry)
    with _reading(claims_path):
        check = fact_guard.check(ledger, claims_path, chapters_dir=chapters_dir)
    if check["status"] in ("CONFLICTS", "STALE", "LEDGER_PROBLEMS"):
        raise Refused("check_failed", "fact_guard.py check 的结果是 %s，先改稿或修账本再提交" % check["status"],
                      check_status=check["status"], counts=check["counts"], chapter_files=check["chapter_files"],
                      ledger_problems=check["ledger_problems"], candidate=check["candidate"],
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
    ids = fact_guard.claim_ids(claims["claims"])
    for cid, claim in zip(ids, claims["claims"]):
        links = claim.get("depends_on", [])
        if not isinstance(links, list) or not all(isinstance(link, str) for link in links):
            raise ValueError("claim %s: depends_on must be a list of fact ids" % cid)
    taken = {f.get("id") for f in facts}
    # What lasts when a claim is written: the state the earlier chapters end on, what the author has decided for this
    # chapter, and what the claims before it in this chapter have begun.
    lasting = {key: [fact] for key, fact in _latest(_baseline(ledger, before=chapter)).items() if fact.get("persist")}
    for fact in _baseline(ledger, before=chapter + 1):
        if fact["chapter"] == chapter and fact.get("persist"):
            lasting.setdefault((fact["entity"], fact["attribute"]), []).append(fact)
    story_time = claims.get("story_time")
    if story_time is None and its_own:
        story_time = (entry or {}).get("story_time")
    ended, added, ignored, repeated = [], [], [], []
    for cid, claim in zip(ids, claims["claims"]):
        lines = _lines_of(text, claim["quote"])
        source = "%s 第%s行：%s" % (relative, "、".join(map(str, lines)) or "?", _one_line(claim["quote"])[:24])
        if len(lines) > 1:
            repeated.append({"claim": cid, "lines": lines})
        if set(claim) - set(CLAIM_FIELDS):
            ignored.append({"claim": cid, "fields": sorted(set(claim) - set(CLAIM_FIELDS))})
        fact = {"id": _fact_id(cid, chapter, taken), "entity": claim["entity"], "attribute": claim["attribute"]}
        fact.update({k: claim[k] for k in COPIED_CLAIM_FIELDS if k in claim})
        fact.update({"chapter": chapter, "layer": "accepted", "source": source, "from_claim": cid})
        if fact.get("time") is None and story_time is not None and fact_guard.is_knowledge(fact["attribute"]) and \
                (fact.get("note") is None or isinstance(fact["note"], str)):
            fact["note"] = _with_chapter_time(fact.get("note"))
        before_it = lasting.setdefault((fact["entity"], fact["attribute"]), [])
        if before_it and "persist" not in fact:
            if any(fact_guard.same(prior["value"], fact["value"]) for prior in before_it):
                fact["persist"] = True
            elif not fact_guard.is_knowledge(fact["attribute"]):  # persist on knowledge stays in force once written
                ended.append({"fact": before_it[-1]["id"], "was": before_it[-1]["value"], "now": fact["value"], "claim": cid})
        if fact.get("persist"):
            before_it.append(fact)
        added.append(fact)
    _resolve_links(claims["claims"], ids, added, facts)
    new_entry = dict(entry or {})
    new_entry.update({"status": "accepted", "file": relative, "sha256": digest, "accepted_by_author": author_said.strip()})
    if story_time is not None:
        new_entry["story_time"] = story_time
    elif not its_own:
        new_entry.pop("story_time", None)
    warnings = ["这份正文已经登记为第 %s 章（同一个文件名，或者内容一模一样）；第 %d 章的章号没写错，就不用管" % (key, chapter)
                for key, other in chapters.items() if key != str(chapter) and
                other.get("status") in fact_guard.BASELINE_LAYERS and
                (other.get("file") == relative or other.get("sha256") == digest)]
    chapters[str(chapter)] = new_entry
    facts.extend(added)
    payload = (json.dumps(raw, ensure_ascii=False, indent=2, allow_nan=False) + "\n").encode("utf-8")
    old_problems, old_error = _status_problems(ledger_path, chapters_dir)
    handle, trial = tempfile.mkstemp(prefix="." + ledger_path.name + ".", suffix=".trial", dir=ledger_path.resolve().parent)
    trial = Path(trial)
    try:
        with os.fdopen(handle, "wb") as out:
            out.write(payload)
        new_problems, new_error = _status_problems(trial, chapters_dir)
    finally:
        if trial.exists():
            trial.unlink()
    if new_error or (old_problems is not None and new_problems - old_problems):
        raise Refused("would_add_ledger_problems", "写进去以后 fact_guard.py status 会多出账本问题，没有写",
                      error=new_error, new_problems=sorted(new_problems - (old_problems or set())) if new_problems else [])
    report = {"tool": "chapter_state", "command": "commit", "status": "dry_run" if dry_run else "saved",
              "chapter": chapter, "chapter_entry": new_entry, "chapter_entry_before": entry, "added_facts": added,
              "persist_ended": ended, "author_answers_covered": _covered_answers(ledger, chapter, added), "ignored_fields": ignored,
              "quotes_found_more_than_once": repeated,
              "decided": list(decided), "check_status": check["status"], "ledger_sha256_before": actual,
              "warnings": warnings}
    if dry_run:
        return report
    if sha256(ledger_path.read_bytes()) != actual:
        raise Refused("stale_ledger", "提交过程中事实账被别人改了；没有写，重新读再提交")
    report["warnings"] = warnings + _replace(ledger_path, payload)
    report["ledger_sha256"] = sha256(payload)
    report["next"] = "跑 views 重新生成现状、知情、伏笔和时间线；后面的章要回读的用 fact_guard.py impact"
    return report


def _span_key(ledger, fact, dated):
    span = fact_guard.fact_span(ledger, fact)
    if span is None or span["day"] is None or (dated and not span["day"]):
        return (1, fact["chapter"], 0, 0, fact["_order"])
    return (0, span["start"][0], span["start"][1], fact["chapter"], fact["_order"])


def views(ledger):
    facts = _baseline(ledger)
    latest = _in_force(facts)
    entities, told = ledger["entities"], _told(facts)
    rows_of = {key: _own_rows(latest, ledger["chapters"], told, key) for key in entities}
    names = collections.Counter(entity["name"] for entity in entities.values())
    state, threads, knowledge = [], [], []
    for key, entity in entities.items():
        rows = rows_of[key]
        if _is_thread(entity):
            history = [_row(f, told=told, event_in=ledger if f.get("change") or f.get("time") else None)  # as in timed
                       for f in sorted(facts, key=lambda f: (f["chapter"], f["_order"]))
                       if f["entity"] == key and f["attribute"] == "status"]
            current = history[-1]["value"] if history else None
            threads.append({"entity": key, "name": entity["name"], "status": current, "planted": bool(rows),
                            "closed": _thread_closed(current), "history": history})
        own = [r for r in rows if not r["attribute"].startswith(fact_guard.KNOWN) and
               not (_is_thread(entity) and r["attribute"] == "status")]
        if own:
            state.append({"entity": key, "name": entity["name"], "kind": entity.get("kind"), "state": own})
        for row in rows:
            if row["attribute"].startswith(fact_guard.KNOWN):
                knowledge.append(dict(row, entity=key, name=entity["name"], name_shared=names[entity["name"]] > 1,
                                      person=row["attribute"][len(fact_guard.KNOWN):]))
    timeline = []
    for number, info in sorted(ledger["chapters"].items(), key=lambda kv: int(kv[0])):
        timeline.append({"chapter": int(number), "status": info["status"], "file": info.get("file"),
                         "story_time": info.get("story_time"), "note": info.get("note")})
    dated = any((fact_guard.fact_span(ledger, f) or {}).get("day") for f in facts if f.get("change") or f.get("time"))
    timed = [dict(_row(f, told=told, event_in=ledger), entity=f["entity"], name=entities[f["entity"]]["name"],
                  time=f.get("time") or ledger["chapters"].get(str(f["chapter"]), {}).get("story_time"))
             for f in sorted(facts, key=lambda f: _span_key(ledger, f, dated)) if f.get("change") or f.get("time")]
    secrets = _secrets(entities, rows_of)
    return {"tool": "chapter_state", "command": "views", "state": state, "knowledge": knowledge,
            "secrets": secrets, "threads": threads, "chapters": timeline, "events": timed,
            "limits": ("都从事实账算出来：现状取每个属性最后一条已采纳或作者确认的事实（按章节先后），知情只列账上最后记下的值，按故事时间"
                       "核要用 fact_guard.py check。事件只列标了变化（change）或写了时间的事实，写了第几天的按故事时间排在前，"
                       "其余按章节先后。账上没记的，这里也没有。")}


def views_text(report):
    out = [GENERATED, "", "# 事实账视图", ""]
    out.append("## 人物、地点和物件现状")
    for item in report["state"]:
        out.append("### %s（%s）" % (item["name"], item["entity"]))
        for row in item["state"]:
            out.append("- %s%s：%s（第 %d 章；%s）" % (_marks(row), row["attribute"], _text_value(row["value"]),
                                                 row["chapter"], row["source"]))
    out += ["", "## 谁知道什么"]
    if not report["knowledge"]:
        out.append("- 账上没有知情记录")
    for row in report["knowledge"]:
        out.append("- %s%s 对“%s”%s：%s（第 %d 章%s）" % (
            _marks(row), row["person"], row["name"], "（%s）" % row["entity"] if row["name_shared"] else "",
            _text_value(row["value"]), row["chapter"], _when(row)))
    out += [""] + _secrets_text(report["secrets"])
    out += ["", "## 伏笔"]
    if not report["threads"]:
        out.append("- 账上没有伏笔（kind 写 thread 或 伏笔 的实体）")
    for thread in report["threads"]:
        steps = "；".join("第 %d 章 %s%s" % (h["chapter"], _unwritten(h), _text_value(h["value"])) for h in thread["history"])
        state = "已收" if thread["closed"] else "未收" if thread["planted"] else "还没埋"
        out.append("- %s【%s】：%s" % (thread["name"], state, steps or "没记状态"))
    out += ["", "## 时间线", "", "| 章 | 状态 | 故事时间 | 文件 |", "|---|---|---|---|"]
    for chapter in report["chapters"]:
        st = _time_text(chapter["story_time"] or "")
        out.append("| %d | %s | %s | %s |" % (chapter["chapter"], chapter["status"], st, str(chapter["file"] or "").replace("|", "\\|")))
    if report["events"]:
        out += ["", "事件（按故事时间，没写时间的按章节）："]
        for event in report["events"]:
            out.append("- %s 第 %d 章 %s%s（%s）%s：%s" % (_time_text(event["time"] or "时间未记"), event["chapter"],
                                                      _unwritten(event), event["name"], event["entity"],
                                                      event["attribute"], _text_value(event["value"])))
    out += ["", report["limits"]]
    return "\n".join(map(_one_line, out)) + "\n"


def _load_with_hash(path):
    """The ledger and the hash of the very bytes it was read from; read again when it changed in between."""
    for _ in range(20):
        digest = sha256(Path(path).read_bytes())
        with _reading(path):
            ledger = fact_guard.load_ledger(path)
        if sha256(Path(path).read_bytes()) == digest:
            return ledger, digest
    raise ValueError("the ledger keeps changing while it is read; try again")


def write_view(path, text):
    path = Path(path)
    if path.exists():
        head = path.read_bytes().decode("utf-8-sig", "replace").split("\n", 1)[0].strip()
        if head != GENERATED:
            raise Refused("not_a_generated_view", "这个文件不是 views 生成的，不覆盖；换一个文件名", path=str(path))
    return _replace(path, text.encode("utf-8"))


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
    two.add_argument("--decided", action="extend", nargs="+", default=[])
    two.add_argument("--dry-run", action="store_true")
    three = commands.add_parser("views")
    three.add_argument("ledger", type=Path)
    three.add_argument("--format", choices=("json", "text"), default="text")
    three.add_argument("--out", type=Path)
    args = parser.parse_args(argv)
    if args.command == "views" and args.out and args.format == "json":
        parser.error("views --out writes the Markdown view; leave out --format json")
    try:
        if args.command == "card":
            if args.chapter < 0:
                raise ValueError("--chapter must be 0 or more")
            ledger, digest = _load_with_hash(args.ledger)
            plan = None
            if args.plan:
                with _reading(args.plan):
                    plan = args.plan.read_bytes().decode("utf-8-sig")
            names = [n.strip() for n in args.names.replace("，", ",").replace("、", ",").split(",") if n.strip()]
            report = card(ledger, args.chapter, plan, names)
            report["ledger_sha256"] = digest
            output = card_text(report) if args.format == "text" else json.dumps(report, ensure_ascii=False, indent=2)
        elif args.command == "commit":
            report = commit(args.ledger, args.claims, args.chapters_dir, args.expect_ledger_sha256,
                            args.author_said, args.decided, args.dry_run)
            output = json.dumps(report, ensure_ascii=False, indent=2)
        else:
            ledger, digest = _load_with_hash(args.ledger)
            report = views(ledger)
            report["ledger_sha256"] = digest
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
    except (fact_guard.FactError, OSError, UnicodeError, ValueError, KeyError, TypeError, RecursionError) as exc:
        print(json.dumps({"status": "INPUT_ERROR", "error": "%s: %s" % (type(exc).__name__, exc)}, ensure_ascii=False))
        return 2
    print(output.rstrip("\n"))
    return 0


if __name__ == "__main__":
    sys.exit(main())
