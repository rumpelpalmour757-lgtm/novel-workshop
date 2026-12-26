#!/usr/bin/env python3
"""Pack optional/novel-auto-loop for GPT, Gemini and Antigravity.

Writes two files into --out-dir:
  novel-auto-loop.zip         one folder with SKILL.md at its root (unzip into a skills folder, or upload as it is)
  novel-auto-loop-单文件版.md  the method pages in one file, for a chat window that takes neither a skill nor a script
"""
import argparse
from pathlib import Path
import re
import sys
import zipfile

if __name__ == "__main__":
    sys.dont_write_bytecode = True

SKILL = Path(__file__).resolve().parents[1] / "optional" / "novel-auto-loop"
SINGLE_HEAD = """# 小说自动循环（单文件版）

把这个文件传给任何一个聊天 AI，接着发：

> 照这份文件，从头自动写一本小说，中间不要停下来问我。构想：（写你的）

你（AI）在这里没有脚本和任务卡可用，照“没有 Python 时”一节手工走。文中提到运行 done、脚本会核对的地方，都改成你自己核。
"""


def skill_files():
    return sorted(p for p in SKILL.rglob("*") if p.is_file() and "__pycache__" not in p.parts and p.suffix != ".pyc")


def single_file():
    skill = (SKILL / "SKILL.md").read_text(encoding="utf-8")
    rules = re.search(r"(?ms)^## 规矩\n.*?(?=^## )", skill).group(0)
    steps = re.search(r"(?ms)^一章的五步.*?(?=^## )", skill).group(0)
    pages = [(SKILL / "references" / "no-python.md")] + sorted((SKILL / "references").glob("[0-9]-*.md"))
    parts = [SINGLE_HEAD, "## 五步\n\n" + steps, rules] + [p.read_text(encoding="utf-8") for p in pages]
    return "\n\n---\n\n".join(part.strip() for part in parts) + "\n"


def build(out_dir):
    out_dir = Path(out_dir)
    out_dir.mkdir(parents=True, exist_ok=True)
    package, single = out_dir / "novel-auto-loop.zip", out_dir / "novel-auto-loop-单文件版.md"
    with zipfile.ZipFile(package, "w", zipfile.ZIP_DEFLATED) as archive:
        for path in skill_files():
            info = zipfile.ZipInfo((Path(SKILL.name) / path.relative_to(SKILL)).as_posix(), (2026, 1, 1, 0, 0, 0))
            info.compress_type, info.external_attr = zipfile.ZIP_DEFLATED, 0o644 << 16
            archive.writestr(info, path.read_bytes())
    single.write_bytes(single_file().encode("utf-8"))
    return package, single


def main():
    parser = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    parser.add_argument("--out-dir", default="dist")
    for path in build(parser.parse_args().out_dir):
        print("%s  %d 字节" % (path, path.stat().st_size))


if __name__ == "__main__":
    main()
