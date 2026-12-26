#!/usr/bin/env python3
"""小说自动循环：一个 AI 照着任务卡一步一步跑完整本书。

用法（书目录随便放，下面写作 BOOK）：
  init BOOK --title 书名 --idea-file 构想.md --chapters 30 [--per-volume 10] [--words 2500] [--until N]
  next BOOK                看现在该做哪一步：读什么、写到哪、怎样算过
  done BOOK [--note 理由] [--use V1|V2|V3]
                           交这一步。过了就直接打印下一张任务卡，没过就说缺什么
  status BOOK              写到哪了，有什么要作者看
  facts BOOK [--names 甲,乙]  查事实账
  set BOOK [--until N] [--chapters N] [--words N] [--per-volume N]
  resolve BOOK --said 作者原话       卡住以后，作者给了说法，接着跑
  adopt BOOK --chapters 1-3 --said 作者原话   作者认可的章记成“作者定稿”
  export BOOK              把已有定稿合成一个文件
  pack BOOK                把整本书的目录打成 zip，换对话、换 AI 时带走

只用 Python 3.9+ 标准库，不联网，只写书目录里的文件。退出码：0 过了，1 没过或要停下，2 用法或文件有问题。
这个脚本只管次序、文件和能逐字核对的东西，不判断写得好不好。
"""
import argparse
import datetime
import hashlib
import json
import os
from pathlib import Path
import re
import sys
import tempfile
import zipfile

sys.dont_write_bytecode = True
HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE))
import check_chapter_handoff as handoff  # noqa: E402
import prose_lint  # noqa: E402

VERSION = "1.0.0"
STATE = "循环状态.json"
LEDGER = "事实账.json"
FLOOR = 0.7          # 正文不到目标字数的七成，不收
CEIL = {"V1": 1.4, "V2": 1.7, "V3": 1.5}   # 超过目标字数的几倍，要写理由；V2 留出补现场的余地
SHRINK = 0.8         # 改稿比上一版短两成以上，要写理由
MAX_ROUNDS = 2       # 定稿返工几轮还有硬伤，就停下来等作者
FULL_FACTS = 150     # 事实不超过这么多条，摘要全列；再多只列近期的和长期有效的
CHAPTER_STEPS = ("章纲", "V1", "V2", "V3", "V4", "定稿", "复核", "入账")
CHECKS = ("漏戏或偏航", "知情越界", "动作与物件", "时间与地点", "前后章事实", "谁在说话", "凭什么办得到")
RECHECKS = ("改到没有", "接缝", "带出新的错")
SAME = 0.9           # 改稿有九成以上的句子一字没动，要回头看是不是没真改
LEVELS = ("硬伤", "建议", "缺依据")
SOURCES = ("章纲", "事实摘要", "V1", "V2", "V3", "上一章", "大纲", "卷纲", "定稿")
REVIEWERS = ("独立代理", "同一个AI自查")
VERDICTS = ("已兑现", "有意延后", "有意留白", "需处理")
REFS = {"方向": "1-kaishu.md", "大纲": "1-kaishu.md", "卷纲": "1-kaishu.md", "初始事实": "1-kaishu.md",
        "章纲": "2-zhanggang.md", "V1": "3-v1.md", "V2": "4-v2.md", "V3": "5-v3.md", "V4": "6-v4.md",
        "复核": "6-v4.md", "定稿": "7-dinggao.md", "入账": "7-dinggao.md", "重核": "7-dinggao.md",
        "卷末": "8-juanmo.md", "完本": "8-juanmo.md"}
LAZY = re.compile(r"^[\s（(\[【*…]*(?:此处|这里|以下|中间|其余|后文|后面|前文|前面|余下)[^。！？“”]{0,12}"
                  r"(?:省略|从略|略去|不变|不再重复|同上|同前|同\s*V\d)[^。！？“”]{0,12}[\s）)\]】*。…]*$")
BRACKETED = re.compile(r"^\s*(?:[（(\[【*]|…)|…\s*$")
META = re.compile(r"^\s*(?:```|好的[，,。！!].{0,12}(?:以下|下面|这是)|(?:以下|下面)是.{0,16}(?:正文|初稿|修改稿|修改版|定稿|第.{1,4}章)"
                  r"|(?:本章|全章)?(?:字数|修改说明|改动说明)[：:]|作为(?:一个|一名)?\s*AI)")


START = """# 先读我

用户说接着写，就照下面做，中间不要停下来问。

1. 读 `{skill}/SKILL.md`。
2. 运行 `python3 {skill}/scripts/loop.py next "{book}"`（Windows 上是 `python`），照任务卡往下做。
{note}
跑不了 Python 的：照 `{skill}/references/no-python.md` 手工接着写。进度在 `{book}/循环状态.json`，成立的事实在 `{book}/事实账.json`，定稿在 `{book}/正文/`。
"""


class Refuse(Exception):
    """这一步没过；消息直接给执行的 AI 看。"""


class Bad(Exception):
    """用法或文件有问题。"""


# ---------- 文件 ----------

def read_text(path):
    try:
        return path.read_bytes().decode("utf-8-sig").replace("\r\n", "\n").replace("\r", "\n")
    except FileNotFoundError:
        raise Refuse("还没有这个文件：%s\n（复核单要等任务卡出来以后再写；提前写的、上一轮的，已经移进 过程/存底/。）" % path
                     if path.name.endswith("复核.json") else "还没有这个文件：%s" % path)
    except UnicodeDecodeError:
        raise Refuse("这个文件不是 UTF-8 编码，请重新存成 UTF-8：%s" % path)


def write_text(path, text):
    path.parent.mkdir(parents=True, exist_ok=True)
    handle, temp = tempfile.mkstemp(dir=str(path.parent), prefix=".tmp-")
    try:
        with os.fdopen(handle, "w", encoding="utf-8", newline="\n") as stream:
            stream.write(text)
        os.chmod(temp, 0o644)
        os.replace(temp, path)
    except BaseException:
        if os.path.exists(temp):
            os.unlink(temp)
        raise


def write_json(path, value):
    write_text(path, json.dumps(value, ensure_ascii=False, indent=2) + "\n")


def read_json(path):
    text = read_text(path).strip()
    fenced = re.fullmatch(r"```(?:json)?\s*\n(.*?)\n?```", text, re.S)
    try:
        value = json.loads(fenced.group(1) if fenced else text)
    except ValueError as error:
        raise Refuse("%s 不是合格的 JSON（%s）。常见原因：引文里的英文双引号没写成 \\\"，或者末尾多了逗号。"
                     % (path.name, error))
    if not isinstance(value, dict):
        raise Refuse("%s 最外层要是一个 JSON 对象 {…}。" % path.name)
    return value


def digest(path):
    return hashlib.sha256(read_text(path).encode("utf-8")).hexdigest()


def squash(text):
    return re.sub(r"\s+", "", text)


def length(text):
    return len(squash(text))


def sentences(text):
    return [s for s in (squash(x) for x in re.split(r"[。！？\n]", text)) if len(s) > 3]


def now():
    return datetime.datetime.now().astimezone().isoformat(timespec="seconds")


class Book:
    def __init__(self, root):
        self.root = Path(root).expanduser().resolve()
        path = self.root / STATE
        if not path.is_file():
            raise Bad("这里没有写作进度：%s。新书先运行 init；接着写的，把整个书目录放回来。" % self.root)
        try:
            self.state = json.loads(path.read_text(encoding="utf-8"))
        except ValueError:
            raise Bad("%s 坏了，读不出来。请从上一次 pack 的压缩包里取回这个文件。" % path)
        if self.state.get("format") != 1:
            raise Bad("进度文件的格式是 %s，这一版脚本只认 1。" % self.state.get("format"))

    def save(self):
        write_json(self.root / STATE, self.state)

    def log(self, step, **extra):
        self.state["log"].append(dict({"at": now(), "step": step}, **extra))

    def setting(self, name):
        return self.root / "设定" / name

    def part(self, n, name):
        names = {"章纲": "章纲.md", "事实摘要": "事实摘要.md", "V1": "V1初稿.md", "V2": "V2场景.md", "V3": "V3范本.md",
                 "V4": "V4核实单.json", "处理": "处理.json", "复核": "复核.json", "事实": "事实.json"}
        return self.root / "过程" / ("第%03d章_%s" % (n, names[name]))

    def final(self, n):
        return self.root / "正文" / ("第%03d章_定稿.md" % n)

    def volume(self, n):
        return (n - 1) // self.state["per_volume"] + 1

    def volume_end(self, n):
        return n == self.state["chapters"] or n % self.state["per_volume"] == 0

    def volume_range(self, v):
        first = (v - 1) * self.state["per_volume"] + 1
        return first, min(v * self.state["per_volume"], self.state["chapters"])

    def outline(self, v):
        return self.setting("卷纲_第%02d卷.md" % v)

    def closing(self, v):
        return self.root / "过程" / ("第%02d卷_卷末核对.json" % v)

    def source(self, n, name):
        return {"上一章": self.final(n - 1), "大纲": self.setting("大纲.md"), "卷纲": self.outline(self.volume(n)),
                "定稿": self.final(n)}.get(name) or self.part(n, name)

    def done_chapters(self):
        return sorted(int(n) for n in self.state["finals"])

    def rel(self, path):
        return path.relative_to(self.root).as_posix()

    def edited(self):
        """入过账以后又被改过的第一章；没有就是 None。"""
        for n in self.done_chapters():
            path = self.final(n)
            if not path.is_file():
                raise Refuse("第 %d 章的定稿不见了：%s。存底在 过程/存底/，拿回来再继续。" % (n, self.rel(path)))
            if digest(path) != self.state["finals"][str(n)]["sha256"]:
                return n
        return None


# ---------- 事实账 ----------

def need_text(item, key, where):
    value = item.get(key)
    if not isinstance(value, str) or not value.strip():
        raise Refuse("%s 缺“%s”，或者写成了空的。" % (where, key))
    return value.strip()


def need_list(value, key, name):
    items = value.get(key, [])
    if not isinstance(items, list) or any(not isinstance(item, dict) for item in items):
        raise Refuse("%s 里“%s”要是一个列表，每一项是 {…}。" % (name, key))
    return items


def fact_files(book, upto=None):
    if book.state["finals"] or book.state["step"] in CHAPTER_STEPS:
        yield 0, book.root / "过程" / "初始事实.json"
    for n in book.done_chapters():
        if upto is None or n <= upto:
            yield n, book.part(n, "事实")


def check_shapes(value, name):
    """一份事实文件的格子对不对；引文另查。"""
    for index, item in enumerate(need_list(value, "facts", name), 1):
        at = "%s facts 第 %d 条" % (name, index)
        for key in ("entity", "attribute", "value"):
            need_text(item, key, at)
        known = item.get("known_by", [])
        if not isinstance(known, list) or any(not isinstance(who, str) for who in known):
            raise Refuse("%s 的 known_by 要是名字的列表。" % at)
        if item.get("replaces") is not None and not isinstance(item["replaces"], str):
            raise Refuse("%s 的 replaces 要写被它换掉的那个旧值。" % at)
    for index, item in enumerate(need_list(value, "threads", name), 1):
        at = "%s threads 第 %d 条" % (name, index)
        need_text(item, "name", at)
        need_text(item, "what", at)
        if item.get("action") not in ("开", "推进", "收"):
            raise Refuse("%s 的 action 只能是：开、推进、收" % at)
    if value.get("stop") is not None:
        need_text(value, "stop", name)


def ledger(book, upto=None, replace=None):
    """从每章的事实文件重算。replace=(章, 内容) 用来试算还没收下的一份。返回 (现值, 历史, 伏笔, 停点)。"""
    sources = []
    for n, path in fact_files(book, upto):
        if not (replace and n == replace[0]):
            sources.append((n, read_json(path)))
            check_shapes(sources[-1][1], path.name)
    if replace:
        sources.append(replace)
    current, history, threads, stops = {}, [], {}, {}
    for n, value in sorted(sources, key=lambda pair: pair[0]):
        for item in need_list(value, "facts", "事实"):
            key = (item["entity"].strip(), item["attribute"].strip())
            row = {"entity": key[0], "attribute": key[1], "value": item["value"].strip(), "chapter": n,
                   "persist": n == 0 or bool(item.get("persist")), "known_by": item.get("known_by", []),
                   "replaces": (item.get("replaces") or "").strip()}
            old = current.get(key)
            if old and old["value"] != row["value"] and row["replaces"] != old["value"]:
                row["clash"] = old
            if old and old["value"] == row["value"]:
                row["known_by"] = list(dict.fromkeys(old["known_by"] + row["known_by"]))
                row["persist"] = row["persist"] or old["persist"]
            current[key] = row
            history.append(row)
        for item in need_list(value, "threads", "事实"):
            name = item["name"].strip()
            thread = threads.setdefault(name, {"name": name, "opened": n, "touched": n, "open": True, "what": ""})
            thread.update(touched=n, open=item["action"] != "收", what=item["what"].strip())
        if value.get("stop"):
            stops[n] = value["stop"].strip()
    return current, history, threads, stops


def write_ledger(book):
    current, history, threads, stops = ledger(book)
    write_json(book.root / LEDGER, {
        "说明": "由 loop.py 从 过程/ 下每章的事实文件算出来，不要手改；要改就改那一章的定稿，再运行 next。",
        "现值": list(current.values()), "历史": history, "伏笔": list(threads.values()),
        "每章停点": {str(n): text for n, text in stops.items()}})


def fact_line(row):
    known = "（知道的人：%s）" % "、".join(row["known_by"]) if row["known_by"] else ""
    origin = "开书设定" if row["chapter"] == 0 else "第%d章" % row["chapter"]
    return "- %s｜%s：%s%s〔%s〕" % (row["entity"], row["attribute"], row["value"], known, origin)


def summary(book, n):
    current, _, threads, stops = ledger(book, n - 1)
    rows = list(current.values())
    out = ["# 第%03d章 写前事实摘要" % n, "", "写到第 %d 章为止。只有定稿里写出来的才算发生过。" % (n - 1), ""]
    hidden = []
    if len(rows) > FULL_FACTS:
        hidden = [r for r in rows if not (r["persist"] or r["chapter"] >= n - 10)]
        rows = [r for r in rows if r["persist"] or r["chapter"] >= n - 10]
    out += ["## 现在成立的事", ""] + ([fact_line(r) for r in rows] or ["（还没有）"])
    if hidden:
        names = "、".join(sorted({r["entity"] for r in hidden}))
        out += ["", "另有 %d 条旧账没列出。这一章要用到下面这些人或物的，先运行 facts BOOK --names 名字：%s" % (len(hidden), names)]
    out += ["", "## 还没收的伏笔和承诺", ""]
    out += ["- %s：%s〔第%d章开，第%d章最近一次写到，已隔 %d 章〕" % (t["name"], t["what"], t["opened"], t["touched"], n - 1 - t["touched"])
            for t in threads.values() if t["open"]] or ["（没有）"]
    recent = [k for k in sorted(stops) if k][-3:]
    if recent:
        out += ["", "## 最近几章停在哪", ""] + ["- 第%d章：%s" % (k, stops[k]) for k in recent]
    if n > 1:
        tail = read_text(book.final(n - 1)).rstrip()[-600:]
        out += ["", "## 上一章最后一段原文", "", tail]
    return "\n".join(out) + "\n"


# ---------- 核对 ----------

def check_quote(quote, text, where):
    if squash(quote) not in squash(text):
        raise Refuse("%s 引的这句在原文里找不到，要逐字照抄：“%s”" % (where, quote[:60]))


def check_prose(book, n, path, note, previous=None, ceiling=None, short_ok=False):
    """正文通用核对。返回要人复看的软提示。"""
    text = read_text(path)
    findings = handoff.check(path)
    hard = [f for f in findings if f["level"] == "hard"]
    if hard:
        raise Refuse("%s 过不了：%s" % (path.name, "；".join(f["message"] for f in hard)))
    problems, unsure = [], []
    lines = text.split("\n")
    filled = [number for number, line in enumerate(lines, 1) if line.strip()]
    edges = set(filled[:2] + filled[-3:])        # 开场白和交代只会出现在头尾；中间的“说明：”可能是小说里的文书
    for number, line in enumerate(lines, 1):
        if LAZY.match(line) and not BRACKETED.search(line):
            unsure.append("第 %d 行：是正文，还是省略了一段？%s" % (number, line.strip()[:40]))
        elif LAZY.match(line):
            problems.append("第 %d 行像是省略了正文：%s。每一版都要交完整的一章。" % (number, line.strip()[:40]))
        elif number in edges and META.match(line):
            problems.append("第 %d 行不是正文：%s。文件里只留小说正文。" % (number, line.strip()[:40]))
    size, target = length(text), book.state["words"]
    if size < target * FLOOR and not short_ok:
        problems.append("只有 %d 字，目标 %d 字，至少要 %d 字。回去把写得最省的那一场展开，不要加废话。"
                        % (size, target, round(target * FLOOR)))
    if problems:
        raise Refuse("\n".join(problems))
    if previous is not None:
        before = read_text(previous)
        if squash(before) == squash(text) and not note:
            raise Refuse("和上一版一字不差。确实不用改的，用 --note 写明为什么；不然回去改。")
        if size < length(before) * SHRINK and not note:
            raise Refuse("比上一版短了 %d%%（%d 字变 %d 字）。先确认没有丢戏、丢线索；有意删的，用 --note 写明删了什么。"
                         % (round(100 - 100 * size / length(before)), length(before), size))
    soft = unsure + ["第 %s 行：%s %s" % (f.get("line", "?"), f["message"], f.get("excerpt", "")) for f in findings]
    if ceiling and size > target * ceiling:
        soft.append("有 %d 字，目标 %d 字，这一步过了 %d 字就算超长。删掉重复的交代和没用上的摆设；这一章真需要这么长的，"
                    "不用抠字数，在 --note 里说明为什么" % (size, target, round(target * ceiling)))
    if previous is not None:
        earlier = set(sentences(before))
        mine = sentences(text)
        share = sum(s in earlier for s in mine) / max(len(mine), 1)
        if share >= SAME:
            soft.append("%d%% 的句子和上一版一字不差。这一步是不是只过了一遍眼？照方法页再走一次；本来就写清楚了的，说明是哪几场" % round(share * 100))
    old = {}
    for k in book.done_chapters():
        if k != n:
            for line in read_text(book.final(k)).split("\n"):
                if length(line) >= 20:
                    old.setdefault(squash(line), k)
    for number, line in enumerate(lines, 1):
        if squash(line) in old:
            soft.append("第 %d 行和第 %d 章的一段一字不差：%s" % (number, old[squash(line)], line.strip()[:30]))
    return soft


def lint_hits(path):
    report = prose_lint.inspect_text(read_text(path), {}, "line", ("deai",))
    skip = {"placeholder", "repeated-paragraph"}   # 交接检查已经报过
    lines, out = read_text(path).split("\n"), []
    for f in report["findings"]:
        nearby = lines[f["line"] - 1][max(f["column"] - 3, 0):][:len(f["quote"]) + 2]
        if f["rule"] in skip or (f["rule"] == "inner-declaration" and re.search(r"[都谁]知道", nearby)):
            continue                               # “送夜宵的都知道，……”说的是一群人，不是内心宣告
        out.append("第 %d 行〔%s〕%s" % (f["line"], prose_lint.RULE_LABELS.get(f["rule"], f["rule"]),
                                        f["quote"].replace("\n", " ")[:36]))
    return out


def check_review(book, n, path, target, keys=CHECKS):
    """V4 核实单和复核单：每条引文都要在原文里找得到。"""
    value, name = read_json(path), path.name
    if value.get("reviewer") not in REVIEWERS:
        raise Refuse("%s 里 reviewer 照实写“%s”之一。" % (name, "”或“".join(REVIEWERS)))
    checks = value.get("checks")
    if not isinstance(checks, dict):
        raise Refuse("%s 缺 checks：%s，各写一句结论和依据。" % (name, "、".join(keys)))
    missing = [key for key in keys if not isinstance(checks.get(key), str) or len(checks[key].strip()) < 6]
    if missing:
        raise Refuse("%s 的 checks 里这几项没写，或者写得太短，看不出查了什么：%s" % (name, "、".join(missing)))
    text, issues = read_text(target), need_list(value, "issues", name)
    for index, issue in enumerate(issues, 1):
        where = "%s 第 %d 条" % (name, index)
        if issue.get("level") not in LEVELS:
            raise Refuse("%s 的 level 只能是：%s" % (where, "、".join(LEVELS)))
        check_quote(need_text(issue, "quote", where), text, where)
        need_text(issue, "problem", where)
        if issue["level"] == "硬伤":
            earlier = re.fullmatch(r"第(\d+)章", str(issue.get("source")))
            if issue.get("source") not in SOURCES and not earlier:
                raise Refuse("%s 的 source 只能是：%s，或者更早的“第N章”" % (where, "、".join(SOURCES)))
            origin = book.final(int(earlier.group(1))) if earlier else book.source(n, issue["source"])
            if not origin.is_file():
                raise Refuse("%s 引的“%s”不存在。" % (where, issue["source"]))
            check_quote(need_text(issue, "source_quote", where), read_text(origin), where + "（对照来源）")
    return issues


def check_facts(book, n, path, text):
    value, name = read_json(path), path.name
    check_shapes(value, name)
    facts, threads = value.get("facts", []), value.get("threads", [])
    if text is not None:
        for kind, items in (("facts", facts), ("threads", threads)):
            for index, item in enumerate(items, 1):
                at = "%s %s 第 %d 条" % (name, kind, index)
                check_quote(need_text(item, "quote", at), text, at)
    if text is not None:
        need_text(value, "stop", name)
    if not facts and not value.get("note"):
        raise Refuse("%s 一条事实都没有。真没有变化的，在 note 里写明为什么。" % name)
    known_threads = ledger(book, n - 1)[2] if n else {}
    opened = {t for t, item in known_threads.items()}
    for item in threads:
        title = item["name"].strip()
        if item["action"] != "开" and title not in opened:
            raise Refuse("伏笔“%s”以前没开过，不能写“%s”。名字要和账上一致；账上开着的有：%s"
                         % (title, item["action"], "、".join(t for t, v in known_threads.items() if v["open"]) or "没有"))
        opened.add(title)
    _, history, _, _ = ledger(book, n, (n, value))
    clashes = [row for row in history if row.get("clash") and row["chapter"] == n]
    if clashes:
        raise Refuse("和账上的对不上：\n" + "\n".join(
            "- %s｜%s：账上是“%s”（第%d章），这一章写成“%s”" % (r["entity"], r["attribute"], r["clash"]["value"], r["clash"]["chapter"], r["value"])
            for r in clashes) + "\n是剧情里真变了的，在那一条加 \"replaces\": \"账上的旧值\"（逐字）；是写错了的，先改定稿，再交。")
    return value


def carried(book, before=None):
    """历次核对里每一条最后的结论：{名字: 条目}，条目里带着出自哪一份。"""
    files = [(book.volume_range(int(path.name[1:3]))[1], path) for path in (book.root / "过程").glob("第*卷_卷末核对.json")]
    files += [(int(path.stem[-4:-1]) + 0.5, path) for path in (book.root / "过程" / "存底").glob("完本核对_到第*章.json")]
    files += [(float("inf"), book.root / "过程" / "完本核对.json")]
    out = {}
    for _, path in sorted(files, key=lambda pair: pair[0]):
        if path != before and path.is_file():
            value, mine = read_json(path), {}
            for item in need_list(value, "promises", path.name) + need_list(value, "threads", path.name):
                name = str(item.get("name", "")).strip()
                if mine.get(name, {}).get("status") != "需处理":     # 同一份里两处都写了的，留没解决的那条
                    mine[name] = dict(item, source=path.stem)
            out.update(mine)
    return out


def check_closing(book, path, last):
    value, name = read_json(path), path.name
    promises, threads = need_list(value, "promises", name), need_list(value, "threads", name)
    if not promises:
        raise Refuse("%s 的 promises 是空的：把卷纲（完本时是大纲）里承诺过的逐条列出来。" % name)
    for index, item in enumerate(promises + threads, 1):
        where = "%s 第 %d 条" % (name, index)
        need_text(item, "name", where)
        if item.get("status") not in VERDICTS:
            raise Refuse("%s 的 status 只能是：%s" % (where, "、".join(VERDICTS)))
        if item["status"] == "已兑现":
            chapter = item.get("chapter")
            if not isinstance(chapter, int) or str(chapter) not in book.state["finals"]:
                raise Refuse("%s 写了已兑现，chapter 要写是哪一章（数字）。" % where)
            check_quote(need_text(item, "quote", where), read_text(book.final(chapter)), where)
        else:
            need_text(item, "note", where)
    owed = {name for name, item in carried(book, path).items() if item["status"] in ("有意延后", "需处理")}
    left = owed - {item["name"].strip() for item in promises + threads}
    if left:
        raise Refuse("以前的核对里这几条还欠着，这次要给个结论（name 照抄）：%s" % "、".join(sorted(left)))
    open_now = {t["name"] for t in ledger(book, last)[2].values() if t["open"]}
    left = open_now - {item["name"].strip() for item in threads}
    if left:
        raise Refuse("这些伏笔账上还开着，核对里没提：%s" % "、".join(sorted(left)))
    return value


# ---------- 走到哪一步 ----------

def where(book):
    """返回 (步骤, 章或卷)。"""
    state = book.state
    if state.get("blocked"):
        return "停", None
    changed = book.edited()
    if changed:
        return "重核", changed
    step, at = state["step"], state["at"]
    ahead = at if step == "章纲" else book.volume_range(at)[0] if step == "卷纲" else 0
    return ("本轮完", 0) if ahead > max(state["until"], 1) else (step, at)


def advance(book, step, at):
    state = book.state
    if step == "方向":
        state["step"] = "大纲"
    elif step == "大纲":
        state.update(step="卷纲", at=1)
    elif step == "卷纲":
        state.update(step="初始事实" if at == 1 else "章纲", at=0 if at == 1 else book.volume_range(at)[0])
    elif step == "初始事实":
        state.update(step="章纲", at=1)
    elif step == "入账":
        state["round"] = 0
        if at == state["chapters"]:
            state.update(step="完本", at=0)       # 最后一卷的卷末核对并进全书核对
        elif book.volume_end(at):
            state.update(step="卷末", at=book.volume(at))
        else:
            state.update(step="章纲", at=at + 1)
    elif step == "卷末":
        last = book.volume_range(at)[1]
        if last == state["chapters"]:
            state.update(step="完本", at=0)
        else:
            state.update(step="卷纲", at=at + 1)
    elif step == "完本":
        state["step"] = "写完"
    else:
        state["step"] = CHAPTER_STEPS[CHAPTER_STEPS.index(step) + 1]


CARD = {
    "方向": ("定方向", "同类作品里读者在期待什么，这本书靠什么不一样。定一个方向，不列一堆让人选。"),
    "大纲": ("排全书大纲", "主角长期要什么、主要转折、结局往哪走、每卷各兑现什么。"),
    "卷纲": ("排这一卷的卷纲", "这一卷承诺什么，每章发生什么、谁因此变了处境，卷末兑现什么。"),
    "初始事实": ("建初始事实账", "开写以前就成立的事：人、物、能力边界、谁知道什么。"),
    "章纲": ("写这一章的章纲", "这一章要发生的事、主角的选择、压住不说的信息。"),
    "V1": ("① 写初稿 V1", "只看章纲和事实摘要，一口气写完整章。"),
    "V2": ("② 补现场 V2", "让读者看清站位、视线、声音从哪来、东西怎样到了谁手里。结果、线索、先后不变。"),
    "V3": ("③ 磨对白与节奏 V3", "改接话、停顿、段落衔接、先看到什么。事件先后、承诺、证据、人物策略不变。"),
    "V4": ("④ 查硬伤 V4", "只读，不改正文，只交问题单。换一双眼睛：能开子代理或新对话的，交给它做，只给它下面这几个文件。"),
    "定稿": ("⑤ 定稿", "以 V3 为底，照问题单改；前版更好的句子可以换回来。拼接的地方连着前后段再读一遍。"),
    "复核": ("⑤ 定稿后的复核", "只读。看刚改过的地方改到没有，有没有改出新的硬伤。"),
    "入账": ("⑤ 事实入账", "只记定稿里真写出来的变化，每条附原句。"),
    "重核": ("定稿被改过，重新入账", "作者（或别人）改了已经入账的一章。以改后的为准，重写这一章的事实；不要把正文改回去。"),
    "卷末": ("卷末核对", "这一卷答应读者的，逐条看兑现没有。"),
    "完本": ("全书核对", "主线、结局、还开着的承诺，逐条交代。"),
}


def plan(book, step, at):
    """(要读的, 要写的)"""
    s, p = book.setting, book.part
    style = [f for f in (s("风格.md"),) if f.is_file()]
    samples = sorted(f for f in (book.root / "样本").glob("*") if f.is_file() and not f.name.startswith("."))
    sample = [samples[(at or 1) % len(samples)]] if samples else []
    if step == "方向":
        return [s("构想.md")], [s("方向.md")]
    if step == "大纲":
        return [s("构想.md"), s("方向.md")], [s("大纲.md")]
    if step == "卷纲":
        reads = [s("构想.md"), s("大纲.md")]
        if at > 1:
            reads += [book.closing(at - 1), p(book.volume_range(at)[0], "事实摘要")]
        return reads, [book.outline(at)]
    if step == "初始事实":
        return [s("构想.md"), s("大纲.md"), book.outline(1)], [book.root / "过程" / "初始事实.json"]
    if step == "卷末":
        return [book.outline(at), book.root / LEDGER, book.root / "正文"], [book.closing(at)]
    if step == "完本":
        return ([s("大纲.md"), book.outline(book.volume(book.state["chapters"])), book.root / LEDGER, book.root / "正文"],
                [book.root / "过程" / "完本核对.json"])
    if step == "重核":
        return [book.final(at), p(at, "事实")], [p(at, "事实")]
    card, facts = p(at, "章纲"), p(at, "事实摘要")
    return {
        "章纲": ([book.outline(book.volume(at)), facts], [card]),
        "V1": ([card, facts] + style + sample, [p(at, "V1")]),
        "V2": ([p(at, "V1"), card] + style, [p(at, "V2")]),
        "V3": ([p(at, "V2")] + style + sample, [p(at, "V3")]),
        "V4": ([card, facts] + ([book.final(at - 1)] if at > 1 else []) + [p(at, "V1"), p(at, "V2"), p(at, "V3")], [p(at, "V4")]),
        "定稿": ([p(at, "V3"), p(at, "复核" if book.state["round"] else "V4")] + ([book.final(at)] if book.state["round"] else [p(at, "V1"), p(at, "V2")]),
                [book.final(at), p(at, "处理")]),
        "复核": ([card, facts, p(at, "V3"), p(at, "处理"), book.final(at)], [p(at, "复核")]),
        "入账": ([book.final(at), facts], [p(at, "事实")]),
    }[step]


def shown(book, step, at):
    """直接印在卡上的材料：这一步非重新读不可的那几份。"""
    p = book.part
    return {"章纲": lambda: [p(at, "事实摘要")], "V1": lambda: [p(at, "事实摘要"), p(at, "章纲")],
            "V2": lambda: [p(at, "V1")], "V3": lambda: [p(at, "V2")],
            "V4": lambda: [p(at, "事实摘要"), p(at, "章纲"), p(at, "V3")],
            "复核": lambda: [p(at, "处理"), book.final(at)],
            "入账": lambda: [book.final(at)], "重核": lambda: [book.final(at)]}.get(step, list)()


def command(book, tail):
    return '%s "%s" %s' % ("python" if os.name == "nt" else "python3", HERE / "loop.py", tail.replace("BOOK", '"%s"' % book.root))


def attention(book):
    """要作者看的事。"""
    out = []
    for n in book.done_chapters():
        path = book.part(n, "处理")
        for item in (read_json(path).get("decisions", []) if path.is_file() else []):
            if item.get("action") == "留" and item.get("level") == "硬伤":
                out.append("第 %d 章有一处硬伤没改：“%s”，理由：%s" % (n, item["quote"][:30], item.get("reason", "")))
    out += ["%s：%s，%s" % (item["source"], name, item.get("note", ""))
            for name, item in carried(book).items() if item.get("status") == "需处理"]
    for row in ledger(book)[1]:
        if row.get("clash"):
            out.append("事实账打架：%s｜%s，第 %d 章是“%s”，第 %d 章是“%s”" % (
                row["entity"], row["attribute"], row["clash"]["chapter"], row["clash"]["value"], row["chapter"], row["value"]))
    return out


def print_card(book):
    state = book.state
    step, at = where(book)
    if step == "停":
        print("【停下来等作者】%s" % state["blocked"])
        print("把这件事用两三句话告诉作者，给出你建议的办法。作者回了话，运行：")
        print(command(book, 'resolve BOOK --said "作者原话"'))
        return 1
    if step == "写完":
        print("【全书写完】%d 章都定稿入账了，全书在：%s" % (state["chapters"], book.root / "全书_自动稿.md"))
        print_attention(book)
        print("这是 AI 自动定的稿，作者还没认可。跟作者报告时照这样说。")
        return 0
    if step == "本轮完":
        print("【本轮写到这里】已到第 %d 章，全书计划 %d 章。" % (max(book.done_chapters()), state["chapters"]))
        print_attention(book)
        print("作者说接着写，就运行：%s" % command(book, "set BOOK --until %d" % min(state["chapters"], state["until"] + 5)))
        return 0
    if step in CHAPTER_STEPS or (step == "卷纲" and at > 1):     # 每次重算：前面的章可能刚被作者改过
        chapter = at if step in CHAPTER_STEPS else book.volume_range(at)[0]
        write_text(book.part(chapter, "事实摘要"), summary(book, chapter))
    title, goal = CARD[step]
    label = "" if not at else ("第 %d 卷 · " % at if step in ("卷纲", "卷末") else "第 %d 章 · " % at)
    reads, writes = plan(book, step, at)
    print("【任务卡】%s%s（共 %d 章，每章约 %d 字）" % (label, title, state["chapters"], state["words"]))
    print(goal)
    print("\n—— 方法 ——\n%s\n—— 方法完 ——\n" % method(step))
    print("读这些材料（现在重新读，不凭印象）：")
    printed = shown(book, step, at)
    for path in reads:
        print("  %s%s" % (path, "　（全文印在下面，不用再打开）" if path in printed else ""))
    for path in printed:
        print("\n—— 材料：%s ——\n%s" % (path.name, read_text(path).strip()))
    if step in CEIL:
        print("\n字数：%d 到 %d 字（不算空白）。" % (round(state["words"] * FLOOR), round(state["words"] * CEIL[step])))
    print("\n写到：")
    for path in writes:
        print("  %s" % path)
    if step == "定稿" and not state["round"]:
        print("问题单里没有要改的、也不换回前版的，不用重抄：先写好处理.json，再在下面的命令后加 --use V3。")
    print("\n写完马上运行（不要停下来问，也不要先汇报）：\n%s" % command(book, "done BOOK"))
    return 0


def method(step):
    """这一步的方法页。一页管两步的，只取这一步要用的部分。"""
    text = read_text(HERE.parent / "references" / REFS[step])
    head, *sections = re.split(r"(?m)^(?=## )", text)
    wanted = ("重核", "入账") if step == "重核" else (step,)
    mine = [part for name in wanted for part in sections if re.match(r"## %s(?!\w)" % name, part)]
    return "".join(mine or [head] + sections).strip()


def print_attention(book):
    items = attention(book)
    if items:
        print("要作者看的 %d 处：" % len(items))
        for item in items:
            print("  - %s" % item)


# ---------- 交一步 ----------

def soft_gate(items, note, what):
    if items and not note:
        shown = "\n".join("  " + item for item in items[:25])
        more = "\n  另有 %d 处同类" % (len(items) - 25) if len(items) > 25 else ""
        raise Refuse("%s，有 %d 处要回去看：\n%s%s\n命中不等于写错。逐处回到上下文看，该改的改；看完重新交，用 --note 写明改了哪些、留了哪些、为什么。"
                     % (what, len(items), shown, more))


def submit(book, note, use):
    step, at = where(book)
    if step in ("停", "写完", "本轮完"):
        raise Refuse("现在没有要交的步骤。运行 next 看情况。")
    if use and not (step == "定稿" and not book.state["round"]):
        raise Bad("--use 只在第一次交定稿时用。")
    part, final = book.part, book.final
    if step in ("方向", "大纲", "卷纲", "章纲"):
        path = plan(book, step, at)[1][0]
        text = read_text(path)
        floor = {"方向": 150, "大纲": 400, "卷纲": 300, "章纲": 150}[step]
        if length(text) < floor:
            raise Refuse("%s 只有 %d 字，太粗，后面没法照着写。至少 %d 字。" % (path.name, length(text), floor))
        if step == "卷纲":
            first, last = book.volume_range(at)
            missing = [n for n in range(first, last + 1) if not re.search(r"第\s*0*%d\s*章" % n, text)]
            if missing:
                raise Refuse("卷纲里没找到这几章：%s。每章用“第N章”（阿拉伯数字）开头，写一两句。" % "、".join(map(str, missing)))
        if step == "章纲":
            missing = [key for key in ("目标", "选择", "压住") if key not in text]
            if missing:
                raise Refuse("章纲缺这几栏：%s。照方法页的格子写。" % "、".join(missing))
    elif step == "初始事实":
        check_facts(book, 0, book.root / "过程" / "初始事实.json", None)
    elif step in ("V1", "V2", "V3"):
        previous = {"V1": None, "V2": part(at, "V1"), "V3": part(at, "V2")}[step]
        soft = check_prose(book, at, part(at, step), note, previous, CEIL[step])
        if step == "V3":
            soft += lint_hits(part(at, "V3"))
        soft_gate(soft, note, "第 %d 章 %s" % (at, step))
    elif step == "V4":
        check_review(book, at, part(at, "V4"), part(at, "V3"))
    elif step == "定稿":
        submit_final(book, at, note, use)
    elif step == "复核":
        check_prose(book, at, final(at), "只看硬的几条", short_ok=bool(note))
        issues = check_review(book, at, part(at, "复核"), final(at), RECHECKS)
        kept = {squash(d["quote"]) for d in read_json(part(at, "处理")).get("decisions", []) if d.get("action") == "留"}
        hard = [i for i in issues if i["level"] == "硬伤" and squash(i["quote"]) not in kept]
        book.state["pending"] = digest(final(at))
        if hard:
            book.state["round"] += 1
            keep_copy(book, final(at), "第%03d章_返工前" % at)
            book.log(step, at=at, note=note, hard=len(hard))
            if book.state["round"] > MAX_ROUNDS:
                book.state["blocked"] = "第 %d 章返工 %d 轮，还有 %d 处硬伤：%s" % (
                    at, MAX_ROUNDS, len(hard), "；".join("“%s”，%s" % (i["quote"][:30], i["problem"]) for i in hard))
            book.state["step"] = "定稿"
            book.save()
            return
    elif step == "入账":
        if digest(final(at)) != book.state.get("pending"):
            if length(read_text(final(at))) < book.state["words"] * FLOOR and not note:
                raise Refuse("定稿被改短了，不到目标字数的七成。是作者删的，不要补回去，用 --note 写“作者删的”再交；是你自己动的，补回来。")
            check_prose(book, at, final(at), "入账前改过定稿", short_ok=bool(note))
            to_recheck(book, at)
            book.log("定稿又改过", at=at)
            book.save()
            raise Refuse("定稿交过以后又改了，先回到“复核”：只看刚改的地方。运行 next 拿任务卡。")
        check_facts(book, at, part(at, "事实"), read_text(final(at)))
        accept_final(book, at)
    elif step == "重核":
        if digest(part(at, "事实")) == book.state["finals"][str(at)].get("facts") and not note:
            raise Refuse("事实文件和改稿以前一字不差。先对着改后的全章核一遍；真的一条都不用动的，用 --note 写明作者改了什么、为什么不影响事实。")
        check_facts(book, at, part(at, "事实"), read_text(final(at)))
        accept_final(book, at)
        book.log(step, at=at, note=note)
        write_ledger(book)
        if book.state["step"] == "写完":
            export(book)
        book.save()
        return
    elif step == "卷末":
        check_closing(book, book.closing(at), book.volume_range(at)[1])
    elif step == "完本":
        check_closing(book, book.root / "过程" / "完本核对.json", book.state["chapters"])
        export(book)
    book.log(step, at=at, note=note)
    if step == "定稿":
        if book.state.pop("need_recheck", True):
            to_recheck(book, at)
        else:
            book.state["step"] = "入账"
    else:
        advance(book, step, at)
    if step in ("初始事实", "入账"):
        write_ledger(book)
    book.save()


def keep_copy(book, path, name):
    text = read_text(path)
    write_text(book.root / "过程" / "存底" / ("%s_%s.md" % (name, hashlib.sha256(text.encode("utf-8")).hexdigest()[:8])), text)


def to_recheck(book, at):
    """进“复核”：旧的复核单移进存底，不让它顶替这一次的。"""
    old = book.part(at, "复核")
    if old.is_file():
        keep = book.root / "过程" / "存底"
        keep.mkdir(parents=True, exist_ok=True)
        os.replace(old, keep / ("第%03d章_复核_%d.json" % (at, len(list(keep.glob("第%03d章_复核_*" % at))) + 1)))
    book.state.update(step="复核", pending=digest(book.final(at)))


def submit_final(book, at, note, use):
    review = book.part(at, "复核" if book.state["round"] else "V4")
    issues = [i for i in need_list(read_json(review), "issues", review.name)]
    decisions = need_list(read_json(book.part(at, "处理")), "decisions", "处理.json")
    chosen = {}
    for index, item in enumerate(decisions, 1):
        where_ = "处理.json 第 %d 条" % index
        if item.get("action") not in ("改", "留"):
            raise Refuse("%s 的 action 只能是“改”或“留”。" % where_)
        chosen[squash(need_text(item, "quote", where_))] = item
    missing = [i["quote"] for i in issues if squash(i["quote"]) not in chosen]
    if missing:
        raise Refuse("问题单里这几条还没处理（quote 要逐字一样）：\n" + "\n".join("- %s" % q[:60] for q in missing))
    for issue in issues:
        item = chosen[squash(issue["quote"])]
        if item["action"] == "留" and len(str(item.get("reason") or "").strip()) < 6:
            raise Refuse("“%s”选了留，reason 要写清为什么。" % issue["quote"][:40])
    changed = [i for i in issues if chosen[squash(i["quote"])]["action"] == "改"]
    if use:
        if changed:
            raise Refuse("有 %d 处写了要改，不能整版照搬。把改好的整章写进定稿。" % len(changed))
        if book.final(at).is_file() and squash(read_text(book.final(at))) != squash(read_text(book.part(at, use))):
            keep_copy(book, book.final(at), "第%03d章_被换下的定稿" % at)
        write_text(book.final(at), read_text(book.part(at, use)))
    text = read_text(book.final(at))
    before = sorted((book.root / "过程" / "存底").glob("第%03d章_返工前_*.md" % at), key=lambda f: f.stat().st_mtime_ns)
    fresh = {squash(i["quote"]) for i in changed}
    for item in (d for d in decisions if d["action"] == "改"):       # 前几轮说改了的也再对一遍，免得又退回去
        added = item.get("added")
        if isinstance(added, str) and added.strip():
            check_quote(added, text, "处理.json 里 added")
            old = before[-1] if book.state["round"] and before else book.part(at, "V3")
            if squash(item["quote"]) in fresh and squash(added) in squash(read_text(old)):
                raise Refuse("added 要写新补进去的那句，这句改之前本来就有：“%s”" % added[:40])
        elif squash(item["quote"]) in squash(text):
            raise Refuse("说了要改，原句还在定稿里：“%s”。改掉它；要是在旁边补一句解决的，在这一条加 \"added\": \"补进去的那句\"。"
                         % item["quote"][:60])
    soft = check_prose(book, at, book.final(at), note, None)
    soft_gate(soft, note, "第 %d 章定稿" % at)
    worst = {}
    for issue in need_list(read_json(book.part(at, "V4")), "issues", "V4核实单.json") + issues + decisions:
        key = squash(issue["quote"])
        if worst.get(key) != "硬伤":
            worst[key] = issue.get("level") or worst.get(key, "建议")
    for item in decisions:
        item["level"] = worst[squash(item["quote"])]
    record = read_json(book.part(at, "处理"))
    record["decisions"] = decisions
    write_json(book.part(at, "处理"), record)
    if book.state["round"]:
        same = digest(book.final(at)) == book.state.get("pending")       # 上次复核看过的就是这一版
    else:
        same = squash(text) == squash(read_text(book.part(at, "V3")))
    book.state.update(need_recheck=not same, pending=digest(book.final(at)))


def accept_final(book, n):
    path = book.final(n)
    sha = digest(path)
    keep_copy(book, path, "第%03d章" % n)
    old = book.state["finals"].get(str(n), {})
    book.state["finals"][str(n)] = {"sha256": sha, "facts": digest(book.part(n, "事实")), "status": "自动定稿" if not old else "改过，待作者认可", "at": now()}


def export(book):
    parts = ["# %s" % book.state["title"]]
    for n in book.done_chapters():
        text = read_text(book.final(n)).strip()
        if not re.match(r"#|第.{1,8}章", text):
            text = "## 第%d章\n\n%s" % (n, text)
        parts.append(re.sub(r"^# (?!#)", "## ", text))
    path = book.root / "全书_自动稿.md"
    if path.is_file() and digest(path) != book.state.get("export"):
        keep_copy(book, path, "全书_自动稿_有人改过")
        print("注意：%s 上次合好以后被人改过，那一份收进了 过程/存底/。要改稿请改 正文/ 里的定稿。" % path.name)
    write_text(path, "\n\n\n".join(parts) + "\n")
    book.state["export"] = digest(path)
    return path


# ---------- 命令 ----------

def positive(value):
    number = int(value)
    if number < 1:
        raise argparse.ArgumentTypeError("要是 1 或更大的整数")
    return number


def cmd_init(args):
    root = Path(args.book).expanduser().resolve()
    if (root / STATE).exists():
        raise Bad("这里已经有一本书在写了：%s。接着写用 next。" % root)
    idea = args.idea or (read_text(Path(args.idea_file)) if args.idea_file else "")
    if not idea.strip():
        raise Bad("要有构想：--idea 一句话，或 --idea-file 文件。")
    premise = root / "设定" / "构想.md"
    if premise.is_file() and squash(read_text(premise)) != squash(idea):
        raise Bad("已经有一份不一样的构想：%s。换个空的书目录，或者就用这一份。" % premise)
    if any((root / "正文").glob("*_定稿.md")):
        raise Bad("%s 里已经有定稿，新书会盖掉它们。换个空的书目录；旧稿想当写法参考的，放进 样本/。" % (root / "正文"))
    for name in ("设定", "过程", "正文", "样本"):
        (root / name).mkdir(parents=True, exist_ok=True)
    write_text(root / "设定" / "构想.md", idea.strip() + "\n")
    write_json(root / STATE, {
        "format": 1, "version": VERSION, "title": args.title, "chapters": args.chapters, "per_volume": args.per_volume,
        "words": args.words, "until": min(args.until or args.chapters, args.chapters), "step": "方向", "at": 0,
        "round": 0, "blocked": None, "finals": {}, "log": [{"at": now(), "step": "开书"}]})
    return print_card(Book(root))


def cmd_next(args):
    return print_card(Book(args.book))


def cmd_done(args):
    book = Book(args.book)
    step, at = where(book)
    submit(book, (args.note or "").strip(), args.use)
    kept = {"V1": "V1", "V2": "V2", "V3": "V3"}.get(step)
    size = "，%d 字，目标 %d 字" % (length(read_text(book.part(at, kept))), book.state["words"]) if kept else ""
    print("✓ 收下：%s%s%s\n" % ("第 %d %s " % (at, "卷" if step in ("卷纲", "卷末") else "章") if at else "", step, size))
    return print_card(book)


def cmd_status(args):
    book = Book(args.book)
    state = book.state
    step, at = where(book)
    total = sum(length(read_text(book.final(n))) for n in book.done_chapters())
    print("《%s》：定稿 %d / %d 章，共 %d 字。" % (state["title"], len(state["finals"]), state["chapters"], total))
    print("现在：%s%s；本轮写到第 %d 章。" % (step, "" if not at else " %d" % at, state["until"]))
    adopted = [n for n in book.done_chapters() if state["finals"][str(n)]["status"] == "作者定稿"]
    print("作者认可的：%s" % ("、".join("第%d章" % n for n in adopted) or "还没有，都是 AI 自动定的稿"))
    alone = 0
    for n in book.done_chapters():
        path = book.part(n, "V4")
        alone += path.is_file() and read_json(path).get("reviewer") == REVIEWERS[1]
    if alone:
        print("有 %d 章的 V4 是写稿的同一个 AI 自查，不算独立审稿。" % alone)
    print_attention(book)
    return 0


def cmd_facts(args):
    book = Book(args.book)
    names = [x.strip() for x in re.split(r"[,，、]", args.names or "") if x.strip()]
    rows = [r for r in ledger(book)[0].values() if not names or any(x in r["entity"] or r["entity"] in x for x in names)]
    print("\n".join(fact_line(r) for r in rows) or "账上没有。")
    return 0


def cmd_set(args):
    book = Book(args.book)
    state = book.state
    if args.per_volume and state["step"] not in ("方向", "大纲"):
        raise Bad("卷纲已经排了，不能再改每卷章数。")
    if args.chapters:
        resize(book, args.chapters)
    if args.per_volume:
        state["per_volume"] = args.per_volume
    if args.words:
        state["words"] = args.words
    if args.until:
        state["until"] = min(args.until, state["chapters"])
    book.log("改设置", until=state["until"], chapters=state["chapters"], words=state["words"])
    book.save()
    return print_card(book)


def resize(book, chapters):
    """改总章数。卷纲已经排好的那一卷要加章，先补卷纲；写完的书从下一章接着写；减到已经写完的地方，就去做全书核对。"""
    state, old = book.state, book.state["chapters"]
    step, at, last = state["step"], state["at"], max(book.done_chapters() or [0])
    begun = max(last, at if step in CHAPTER_STEPS and step != "章纲" else 0, 1)
    if chapters < begun:
        raise Bad("已经写到第 %d 章，总章数不能改成 %d。" % (begun, chapters))
    volume = book.volume(old)
    planned = step not in ("方向", "大纲") and not (step == "卷纲" and at <= volume)
    if chapters > old and planned and book.outline(volume).is_file():
        path, need = book.outline(volume), min(chapters, volume * state["per_volume"])
        missing = [n for n in range(old + 1, need + 1) if not re.search(r"第\s*0*%d\s*章" % n, read_text(path))]
        if missing:
            raise Bad("先在 %s 里补上这几章的卷纲，再加章：%s" % (path, "、".join("第%d章" % n for n in missing)))
    if chapters > old and step in ("完本", "写完"):
        whole = book.root / "过程" / "完本核对.json"
        if whole.is_file():                       # 还要往下写，这一份收进存底，里面欠着的照样要还
            keep = book.root / "过程" / "存底"
            keep.mkdir(parents=True, exist_ok=True)
            os.replace(whole, keep / ("完本核对_到第%03d章.json" % old))
        if old % state["per_volume"]:
            state.update(step="章纲", at=old + 1)
        else:
            state.update(step="卷纲" if book.closing(volume).is_file() else "卷末", at=volume + book.closing(volume).is_file())
    elif chapters == last and chapters < old and step in ("章纲", "卷纲", "卷末"):
        state.update(step="完本", at=0)
    everything = state["until"] == old
    state["chapters"] = chapters
    state["until"] = chapters if everything else min(state["until"], chapters)


def cmd_resolve(args):
    book = Book(args.book)
    if not book.state.get("blocked"):
        raise Bad("现在没有卡住。")
    said = args.said.strip()
    if not said:
        raise Bad("--said 要写作者的原话。")
    book.log("作者裁定", said=said, about=book.state["blocked"])
    book.state.update(blocked=None, round=1)
    book.save()
    print("记下了作者的话：%s\n照这句话改定稿。\n" % said)
    return print_card(book)


def cmd_adopt(args):
    book = Book(args.book)
    match = re.fullmatch(r"(\d+)(?:-(\d+))?", args.chapters)
    if not match or not args.said.strip():
        raise Bad("--chapters 写成 3 或 1-3，--said 写作者的原话。")
    if book.edited():
        raise Bad("第 %d 章改过还没重新入账，先运行 next。" % book.edited())
    first, last = int(match.group(1)), int(match.group(2) or match.group(1))
    wanted = list(range(first, last + 1))
    missing = [n for n in wanted if str(n) not in book.state["finals"]]
    if missing or not wanted:
        raise Bad("这几章还没有定稿：%s" % ("、".join(map(str, missing)) or args.chapters))
    for n in wanted:
        book.state["finals"][str(n)].update(status="作者定稿", said=args.said.strip())
    book.log("作者认可", chapters=args.chapters, said=args.said.strip())
    book.save()
    print("第 %s 章记成作者定稿。" % args.chapters)
    return 0


def cmd_export(args):
    book = Book(args.book)
    print("合好了：%s" % export(book))
    book.save()
    return 0


def cmd_pack(args):
    book = Book(args.book)
    target = book.root.parent / (book.root.name + "_进度包.zip")
    skill = HERE.parent
    try:
        step, _ = where(book)
    except Refuse as error:       # 缺了一章也照样打包，这时候最需要备份
        step = None
        print("注意：%s" % error)
    guide = START.format(book=book.root.name, skill=skill.name, note=(
        "这一轮的章数已经写完，先运行 `set \"{0}\" --until 新的章数`，再往下写。\n".format(book.root.name) if step == "本轮完" else ""))
    with zipfile.ZipFile(target, "w", zipfile.ZIP_DEFLATED, strict_timestamps=False) as archive:
        archive.writestr("先读我.md", guide)
        for path in sorted(skill.rglob("*")):
            if path.is_file() and "__pycache__" not in path.parts and path.suffix != ".pyc":
                archive.write(path, (Path(skill.name) / path.relative_to(skill)).as_posix())
        for path in sorted(book.root.rglob("*")):
            if path.is_file() and not path.name.startswith(".tmp-"):
                archive.write(path, (Path(book.root.name) / path.relative_to(book.root)).as_posix())
    print("打好了：%s\n里面有这本书和技能。换对话、换 AI 时只传这一个文件，说“解压，照先读我.md 接着写”，想写到第几章也一起说。" % target)
    return 0


def main(argv=None):
    for stream in (sys.stdout, sys.stderr):
        if hasattr(stream, "reconfigure"):
            stream.reconfigure(encoding="utf-8")
    parser = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    parser.add_argument("--version", action="version", version=VERSION)
    commands = parser.add_subparsers(dest="command", required=True)

    def add(name, run):
        sub = commands.add_parser(name)
        sub.add_argument("book")
        sub.set_defaults(run=run)
        return sub

    sub = add("init", cmd_init)
    sub.add_argument("--title", required=True)
    sub.add_argument("--idea")
    sub.add_argument("--idea-file")
    sub.add_argument("--chapters", type=positive, required=True)
    sub.add_argument("--per-volume", type=positive, default=10)
    sub.add_argument("--words", type=positive, default=2500)
    sub.add_argument("--until", type=positive)
    add("next", cmd_next)
    sub = add("done", cmd_done)
    sub.add_argument("--note")
    sub.add_argument("--use", choices=("V1", "V2", "V3"))
    add("status", cmd_status)
    add("facts", cmd_facts).add_argument("--names")
    sub = add("set", cmd_set)
    for name in ("--until", "--chapters", "--words", "--per-volume"):
        sub.add_argument(name, type=positive)
    add("resolve", cmd_resolve).add_argument("--said", required=True)
    sub = add("adopt", cmd_adopt)
    sub.add_argument("--chapters", required=True)
    sub.add_argument("--said", required=True)
    add("export", cmd_export)
    add("pack", cmd_pack)
    argv = list(sys.argv[1:] if argv is None else argv)
    for index in range(len(argv) - 1, 0, -1):     # --note "-删了两处"：理由以横线开头，也算理由
        if argv[index - 1] in ("--note", "--said") and argv[index].startswith("-"):
            argv[index - 1:index + 1] = ["%s=%s" % (argv[index - 1], argv[index])]
    args = parser.parse_args(argv)
    try:
        return args.run(args)
    except BrokenPipeError:       # 输出接到 head 之类的；进度已经先存好了
        sys.stdout = open(os.devnull, "w", encoding="utf-8")
        return 0
    except Refuse as error:
        print("✗ 这一步还没过：\n%s" % error)
        return 1
    except (KeyError, TypeError, AttributeError) as error:
        print("✗ 有一份 JSON 里的格子不对（%s：%s）。照方法页的样子核一遍刚写的文件。" % (type(error).__name__, error), file=sys.stderr)
        return 2
    except (Bad, OSError) as error:
        print("✗ %s" % error, file=sys.stderr)
        return 2


if __name__ == "__main__":
    raise SystemExit(main())
