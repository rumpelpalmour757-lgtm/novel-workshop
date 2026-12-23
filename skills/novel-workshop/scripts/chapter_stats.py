#!/usr/bin/env python3
"""Chapter length, short-paragraph share and repetition (degeneration) scan (r5.66). Read-only.

python3 chapter_stats.py CHAPTER.md [--rules RULES.json] [--paragraph-mode blank|line] [--format json|text]

Always reports the counts: Chinese characters, all non-space characters, paragraphs, short paragraphs and their share,
the share of characters inside quotation marks. Lists, as review items:
  - repeated-sentence: a sentence of repeat_min_chars (default 8) Chinese characters or more that the chapter already
    had, character for character (punctuation left out);
  - repeated-span: a stretch of span_min_chars (default 20) characters or more, punctuation and spaces left out, that
    stands twice in the chapter and is not already listed there as a repeated sentence (a passage pasted twice, a model
    looping);
  - stutter: the same clause of two characters or more three times in a row on one line, with ，、；。！？… between them
    ("他看着她，他看着她，他看着她"); the same short line as paragraphs or quotations of their own is not found;
  - length: Chinese characters below min_chars or above max_chars, only when the rules file gives them;
  - short-paragraphs: the share of short paragraphs above max_short_paragraph_ratio, only when the rules file gives it
    (what counts as short: short_paragraph_max_chars, default 12, non-space characters).
Length and short paragraphs are a book's own choice, so nothing is listed for them unless that book's rules file sets
the numbers. A hit is a place to re-read: change it, or keep it and say why in "ignore" ({rule, line, text, reason},
text being the reported text); an ignore that fits no hit any more, because the chapter changed, is listed under
unused_ignores. A rule turned off for the book goes under "off" ({rule, reason}). Exit 0 when it ran, 2 when the input
or the rules cannot be read. nw_cli.py scan-chapter --strict counts what is left open, length and short-paragraphs
excepted: a number never judges by itself.
"""
import argparse
from bisect import bisect_right
import json
from pathlib import Path
import re
import sys

if __name__ == "__main__":
    sys.dont_write_bytecode = True

SCHEMA = "chapter-stats-rules/1"
RULES = ("repeated-sentence", "repeated-span", "stutter", "length", "short-paragraphs")
DEFAULTS = {"repeat_min_chars": 8, "span_min_chars": 20, "short_paragraph_max_chars": 12}
NUMBERS = ("min_chars", "max_chars", "max_short_paragraph_ratio") + tuple(DEFAULTS)
HAN = re.compile(r"[㐀-䶿一-鿿豈-﫿]")
# Sentence ends: a mark of the end, then any closing quotes or brackets that belong to it.
SENTENCE = re.compile(r"[^。！？!?…\n]+(?:[。！？!?…]+[”’」』）)]*)?")
# What repeated-span leaves out before comparing: punctuation of either width, quote marks, spaces.
BEGINS = re.compile(r"[。！？!?…：:“「『\n]")  # between two compared characters: a sentence, a speech or a line begins
NOT_COMPARED = re.compile(r"[\s，。、；：！？…—·‘’“”「」『』（）《》〈〉【】,.;:!?'\"()\[\]<>-]")
STUTTER = re.compile(r"([^，。！？、；：…\s“”「」]{2,20})(?:[，、；。！？…]+\1){2,}")
QUOTED = re.compile(r"“[^”]*”|「[^」]*」|『[^』]*』")


def _utf8_stdio():
    for stream in (sys.stdout, sys.stderr):
        if hasattr(stream, "reconfigure"):
            stream.reconfigure(encoding="utf-8")


def load_rules(path):
    rules = {"off": [], "ignore": []}
    if path is None:
        return rules
    data = json.loads(Path(path).read_bytes().decode("utf-8-sig"))
    if not isinstance(data, dict) or data.get("schema") != SCHEMA:
        raise ValueError("rules schema must be " + SCHEMA)
    unknown = set(data) - {"schema", "note", "off", "ignore"} - set(NUMBERS)
    if unknown:
        raise ValueError("unknown rules keys: " + ", ".join(sorted(unknown)))
    for key in NUMBERS:
        if key in data:
            value = data[key]
            if isinstance(value, bool) or not isinstance(value, (int, float)) or not 0 <= value < float("inf"):
                raise ValueError("%s must be a number, 0 or more" % key)
            if key != "max_short_paragraph_ratio":
                if value != int(value):
                    raise ValueError("%s must be a whole number" % key)
                value = int(value)
            rules[key] = value
    if rules.get("max_short_paragraph_ratio", 0) > 1:
        raise ValueError("max_short_paragraph_ratio is a share between 0 and 1")
    if rules.get("span_min_chars") == 0:
        raise ValueError("span_min_chars must be 1 or more; a check that does not suit the book goes under off, with a reason")
    if "min_chars" in rules and "max_chars" in rules and rules["min_chars"] > rules["max_chars"]:
        raise ValueError("min_chars must not be above max_chars")
    for key in ("off", "ignore"):
        if not isinstance(data.get(key, []), list):
            raise ValueError("%s must be a list" % key)
    for item in data.get("off", []):
        if not isinstance(item, dict) or set(item) != {"rule", "reason"} or item["rule"] not in RULES \
                or not (isinstance(item["reason"], str) and item["reason"].strip()):
            raise ValueError("each off needs rule (one of %s) and a reason" % ", ".join(RULES))
        rules["off"].append(item)
    for item in data.get("ignore", []):
        if not isinstance(item, dict) or set(item) != {"rule", "line", "text", "reason"} or item["rule"] not in RULES \
                or type(item["line"]) is not int or item["line"] < 1 or not (isinstance(item["reason"], str) and item["reason"].strip()):
            raise ValueError("each ignore needs rule, line (a whole number from 1), text and reason")
        rules["ignore"].append(item)
    return rules


def paragraphs_of(text, mode):
    """(first line number, paragraph text) of every nonempty paragraph."""
    out = []
    if mode == "line":
        for number, line in enumerate(text.split("\n"), 1):
            if line.strip():
                out.append((number, line.strip()))
        return out
    start, block = None, []
    for number, line in enumerate(text.split("\n") + [""], 1):
        if line.strip():
            if start is None:
                start = number
            block.append(line.strip())
        elif block:
            out.append((start, "".join(block)))
            start, block = None, []
    return out


def _line_at(text, offset):
    return text.count("\n", 0, offset) + 1


def inspect(text, rules=None, paragraph_mode="blank"):
    rules = rules or {"off": [], "ignore": []}
    if paragraph_mode not in ("blank", "line"):
        raise ValueError("paragraph_mode must be blank or line")
    text = text.replace("\r\n", "\n").replace("\r", "\n")
    limits = dict(DEFAULTS, **{k: rules[k] for k in NUMBERS if k in rules})
    off = {item["rule"] for item in rules.get("off", [])}
    findings = []

    def add(rule, line, found, message, **extra):
        if rule not in off:
            findings.append(dict({"rule": rule, "line": line, "text": found, "message": message}, **extra))

    paragraphs = paragraphs_of(text, paragraph_mode)
    short = [p for p in paragraphs if len(re.sub(r"\s", "", p[1])) <= limits["short_paragraph_max_chars"]]
    han = len(HAN.findall(text))
    quoted = sum(len(re.sub(r"\s", "", m.group())) for m in QUOTED.finditer(text))
    visible = len(re.sub(r"\s", "", text))
    stats = {"han_chars": han, "chars": visible, "paragraphs": len(paragraphs), "short_paragraphs": len(short),
             "short_paragraph_ratio": round(len(short) / len(paragraphs), 4) if paragraphs else 0.0,
             "short_paragraph_max_chars": limits["short_paragraph_max_chars"],
             "quoted_share": round(quoted / visible, 4) if visible else 0.0}

    if "min_chars" in limits and han < limits["min_chars"]:
        add("length", 1, "%d 字" % han, "正文 %d 个汉字，少于本书定的 %d" % (han, limits["min_chars"]))
    if "max_chars" in limits and han > limits["max_chars"]:
        add("length", 1, "%d 字" % han, "正文 %d 个汉字，多于本书定的 %d" % (han, limits["max_chars"]))
    if "max_short_paragraph_ratio" in limits and paragraphs and \
            stats["short_paragraph_ratio"] > limits["max_short_paragraph_ratio"]:
        add("short-paragraphs", short[0][0], "%d/%d" % (len(short), len(paragraphs)),
            "短段（%d 字以内）占 %.1f%%，高于本书定的 %.1f%%" % (
                limits["short_paragraph_max_chars"], stats["short_paragraph_ratio"] * 100,
                limits["max_short_paragraph_ratio"] * 100),
            lines=[p[0] for p in short])

    seen, listed_from, listed_to = {}, [], []  # where the repeated sentences stand that are listed
    for match in SENTENCE.finditer(text):
        sentence = match.group().strip()
        key = NOT_COMPARED.sub("", sentence)
        if not key or len(HAN.findall(sentence)) < limits["repeat_min_chars"]:
            continue
        line = _line_at(text, match.start())
        if key in seen:
            add("repeated-sentence", line, sentence, "这句和第 %d 行的一句字全相同（不计标点）" % seen[key], first_line=seen[key])
            if "repeated-sentence" not in off:
                listed_from.append(match.start())
                listed_to.append(match.end())
        else:
            seen[key] = line

    compact, where = [], []
    for offset, char in enumerate(text):
        if not NOT_COMPARED.match(char):
            compact.append(char)
            where.append(offset)
    compact = "".join(compact)
    size = limits["span_min_chars"]

    def begins(at):
        return at == 0 or bool(BEGINS.search(text, where[at - 1] + 1, where[at]))

    def lead_in(one, other, length):
        """How many characters at the head of a hit belong to what stands before it: the sentences before a passage
        pasted twice may happen to end alike (他走了。 and 雨停了。). Without them the hit names the line it begins on."""
        if begins(one) and begins(other):
            return 0
        return next((n for n in range(1, min(length - size, limits["repeat_min_chars"] - 1) + 1)
                     if begins(one + n) and begins(other + n)), 0)

    if size and len(compact) >= 2 * size:
        first = {}
        covered_until = -1
        index = 0
        while index + size <= len(compact):
            window = compact[index:index + size]
            earlier = first.get(window)
            if earlier is not None and earlier + size <= index and index > covered_until:
                length = size
                while index + length < len(compact) and earlier + length < index \
                        and compact[earlier + length] == compact[index + length]:
                    length += 1
                lead = lead_in(earlier, index, length)
                earlier, index, length = earlier + lead, index + lead, length - lead
                piece = compact[index:index + length]
                sentence = bisect_right(listed_from, where[index]) - 1
                inside = sentence >= 0 and where[index + length - 1] < listed_to[sentence]
                if sum(map(str.isalnum, piece)) >= size and not inside:
                    add("repeated-span", _line_at(text, where[index]), piece,
                        "这一段（%d 字，不计标点）和第 %d 行起的一段相同" % (length, _line_at(text, where[earlier])),
                        first_line=_line_at(text, where[earlier]), length=length)
                covered_until = index + length - 1
                for later in range(index + length - size + 1, index + length):
                    first.setdefault(compact[later:later + size], later)
                index += length
                continue
            first.setdefault(window, index)
            index += 1

    for match in STUTTER.finditer(text):
        add("stutter", _line_at(text, match.start()), match.group(),
            "“%s”接连出现 %d 次" % (match.group(1), len(re.findall(re.escape(match.group(1)), match.group()))))

    kept = []
    ignore = list(rules.get("ignore", []))
    open_items, used = [], set()
    for finding in findings:
        at = next((n for n, i in enumerate(ignore) if i["rule"] == finding["rule"] and i["line"] == finding["line"]
                   and i["text"] == finding["text"]), None)
        if at is None:
            open_items.append(finding)
        else:
            used.add(at)
            kept.append(dict(finding, reason=ignore[at]["reason"]))
    open_items.sort(key=lambda f: (f["line"], f["rule"]))
    return {"tool": "chapter_stats", "paragraph_mode": paragraph_mode, "stats": stats,
            "checks_run": [r for r in RULES if r not in off and (r not in ("length", "short-paragraphs") or
                           (r == "length" and ("min_chars" in limits or "max_chars" in limits)) or
                           (r == "short-paragraphs" and "max_short_paragraph_ratio" in limits))],
            "turned_off": rules.get("off", []), "findings": open_items, "kept_with_reason": kept,
            "unused_ignores": [i for n, i in enumerate(ignore) if n not in used and i["rule"] not in off],
            "limits": ("命中是要回去重读的地方，不是结论：改掉，或者在规则文件的 ignore 里写明理由留下。字数和短段比例是"
                       "每本书自己定的，规则文件没写数字就只报统计。重复只比字面，换了说法的重复查不出来。")}


def report_text(report):
    s = report["stats"]
    out = ["汉字 %d，非空白字符 %d，段落 %d，短段（%d 字以内）%d，占 %.1f%%；引号内的文字（连引号和标点）占 %.1f%%。" % (
        s["han_chars"], s["chars"], s["paragraphs"], s["short_paragraph_max_chars"], s["short_paragraphs"],
        s["short_paragraph_ratio"] * 100, s["quoted_share"] * 100)]
    if not report["findings"]:
        out.append("没有待处理的命中。")
    for f in report["findings"]:
        out.append("第 %d 行【%s】%s：%s" % (f["line"], f["rule"], f["message"], f["text"]))
    for f in report["kept_with_reason"]:
        out.append("留下的：第 %d 行【%s】%s（%s）" % (f["line"], f["rule"], f["text"], f["reason"]))
    for i in report["unused_ignores"]:
        out.append("ignore 里对不上的（稿子改过、行号或文字变了，重写或删掉）：第 %d 行【%s】%s" % (i["line"], i["rule"], i["text"]))
    out.append(report["limits"])
    return "\n".join(out)


def main(argv=None):
    _utf8_stdio()
    parser = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    parser.add_argument("chapter", type=Path)
    parser.add_argument("--rules", type=Path)
    parser.add_argument("--paragraph-mode", choices=("blank", "line"), default="blank")
    parser.add_argument("--format", choices=("json", "text"), default="json")
    args = parser.parse_args(argv)
    try:
        rules = load_rules(args.rules)
        text = args.chapter.read_bytes().decode("utf-8-sig")
        report = inspect(text, rules, args.paragraph_mode)
    except (OSError, UnicodeError, ValueError, RecursionError) as exc:
        print(json.dumps({"status": "error", "message": str(exc)}, ensure_ascii=False))
        return 2
    report["chapter"] = str(args.chapter)
    print(report_text(report) if args.format == "text" else json.dumps(report, ensure_ascii=False, indent=2))
    return 0


if __name__ == "__main__":
    sys.exit(main())
