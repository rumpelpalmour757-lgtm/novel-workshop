#!/usr/bin/env python3
"""只读检查交接稿。标准输出为 JSON；退出码 0 可交接，1 待复核，2 阻断。"""

import argparse
import json
from pathlib import Path
import re
import sys

if __name__ == "__main__":
    sys.dont_write_bytecode = True


def _utf8_stdio():
    for stream in (sys.stdout, sys.stderr):
        if hasattr(stream, "reconfigure"):
            stream.reconfigure(encoding="utf-8")



SOFT_RULES = (
    ("work-marker", re.compile(r"【待(?:补|写|核实)[^】]{0,32}】|\[\[(?:TODO|待补)[^\]]{0,32}\]\]"),
     "确认这处工作标记是否属于正文。"),
    ("stock-phrase", re.compile(r"空气仿佛凝固了?|真正的[^。！？\n]{1,16}不是[^。！？\n]{1,20}[，,]而是"),
     "连同上下文阅读，决定是否保留这个说法。"),
)


def finding(level, rule, message, line=None, excerpt=None):
    item = {"level": level, "rule": rule, "message": message}
    if line is not None:
        item["line"] = line
    if excerpt is not None:
        item["excerpt"] = excerpt[:120]
    return item


def conflict_blocks(lines):
    start = None
    has_divider = False
    for number, line in enumerate(lines, 1):
        if re.fullmatch(r"<{7}(?: .*)?", line):
            start, has_divider = number, False
        elif start is not None and line == "=======":
            has_divider = True
        elif re.fullmatch(r">{7}(?: .*)?", line):
            if start is not None and has_divider:
                yield finding("hard", "merge-conflict", f"第 {start}–{number} 行含完整合并冲突标记。",
                              start, lines[start - 1])
            start, has_divider = None, False


def repeated_passages(lines):
    # 中文稿常按一行一段保存。另查用空行分隔、内部有软换行的段落。
    previous_line = ""
    previous_block = []
    block = []
    block_start = 0
    for number, line in enumerate([*lines, ""], 1):
        value = line.strip()
        if value:
            if previous_line == value:
                yield finding("soft", "repeated-line", "与上一非空行相同，请核对是否有意重复。",
                              number, value)
            if not block:
                block_start = number
            block.append(value)
            previous_line = value
        elif block:
            if len(block) > 1 and block == previous_block:
                yield finding("soft", "repeated-paragraph", "与上一段相同，请核对是否重复粘贴。",
                              block_start, block[0])
            previous_block, block = block, []


def check(path):
    try:
        data = path.read_bytes()
    except OSError as error:
        return [finding("hard", "unreadable", f"无法读取文件：{error.strerror}")]
    try:
        text = data.decode("utf-8-sig")
    except UnicodeDecodeError as error:
        # 解码器会跳过 BOM，用解码器自己的输入定位出错行。
        line = len(re.findall(rb"\r\n|\r|\n", error.object[:error.start])) + 1
        return [finding("hard", "encoding", "此处无法按 UTF-8 解码。", line,
                        error.object[error.start:error.end].hex(" "))]
    if not text.strip():
        return [finding("hard", "empty", "文件只有空白或没有内容。")]
    lines = text.splitlines()
    for number, line in enumerate(lines, 1):
        if "\x00" in line:
            return [finding("hard", "null-byte", "文件含空字节，请核对文本格式与编码。", number)]
    results = list(conflict_blocks(lines))
    results.extend(repeated_passages(lines))
    for number, line in enumerate(lines, 1):
        for rule, pattern, message in SOFT_RULES:
            match = pattern.search(line)
            if match:
                excerpt = line[max(0, match.start() - 24):match.end() + 24]
                results.append(finding("soft", rule, message, number, excerpt))
    return sorted(results, key=lambda result: result["line"])


def main():
    _utf8_stdio()
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("manuscript", type=Path, help="V3 交接稿路径（UTF-8 文本，可带 BOM）")
    args = parser.parse_args()
    findings = check(args.manuscript)
    if any(item["level"] == "hard" for item in findings):
        status, code = "blocked", 2
    elif findings:
        status, code = "review_required", 1
    else:
        status, code = "passed", 0
    print(json.dumps({"file": str(args.manuscript), "status": status, "findings": findings},
                     ensure_ascii=False, indent=2))
    return code


if __name__ == "__main__":
    raise SystemExit(main())
