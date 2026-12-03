#!/usr/bin/env python3
"""Print a release note body for the GitHub release page (r5.62).

The first line (the title) is dropped. Relative Markdown links are resolved against the note's own folder and
rewritten to absolute links under BASE (https://github.com/<owner>/<repo>/blob/<commit>), because a release page does
not resolve relative links the way a file view in the repository does. Links inside code spans or fences, absolute
links and links that start with # are left as they are.

Usage: python -I tools/release_notes.py docs/releases/rX.md BASE_URL
"""

from pathlib import PurePosixPath
import posixpath
import re
import sys

if __name__ == "__main__":
    sys.dont_write_bytecode = True

LINK = re.compile(r"(\]\()([^)\s]+)(\))")
CODE = re.compile(r"(`+)(?:(?!\1).)*?\1")


def rewrite_line(line, note_dir, base):
    spans = [(m.start(), m.end()) for m in CODE.finditer(line)]

    def repl(m):
        if any(a <= m.start() < b for a, b in spans):
            return m.group(0)
        target = m.group(2)
        if re.match(r"^[a-zA-Z][a-zA-Z0-9+.-]*:", target) or target.startswith(("#", "/")):
            return m.group(0)
        path, _, frag = target.partition("#")
        resolved = posixpath.normpath(posixpath.join(note_dir, path))
        if resolved.startswith(".."):
            return m.group(0)
        return m.group(1) + base.rstrip("/") + "/" + resolved + ("#" + frag if frag else "") + m.group(3)

    return LINK.sub(repl, line)


def body(text, note_path, base):
    note_dir = str(PurePosixPath(note_path).parent)
    out, fence = [], None
    for line in text.splitlines(keepends=True)[1:]:
        m = re.match(r"^ {0,3}(`{3,}|~{3,})", line)
        if m:
            tok = m.group(1)
            fence = tok if fence is None else (None if tok[0] == fence[0] and len(tok) >= len(fence) else fence)
            out.append(line)
            continue
        out.append(line if fence else rewrite_line(line, note_dir, base))
    return "".join(out)


def main(argv=None):
    argv = sys.argv[1:] if argv is None else argv
    if len(argv) != 2:
        print(__doc__, file=sys.stderr)
        return 2
    note, base = argv
    with open(note, encoding="utf-8") as f:
        text = f.read()
    sys.stdout.reconfigure(encoding="utf-8")
    sys.stdout.write(body(text, note.replace("\\", "/"), base))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
