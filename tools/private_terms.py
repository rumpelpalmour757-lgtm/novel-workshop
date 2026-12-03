#!/usr/bin/env python3
"""Hashed private-term gate for the public repository and release packages.

r5.62: the list of forbidden terms (the author's private words, tool names) is NOT kept in the repository. Even
unsalted sha256 of short words can be guessed from a dictionary (a two-syllable pinyin word falls in well under a
second), so a public hash list would give the words away. The list lives outside the repository and is read from,
in this order:

  1. the environment variable NW_PRIVATE_TERMS_JSON (the list itself; CI reads it from a repository secret);
  2. the environment variable NW_PRIVATE_TERMS_FILE (path to the list);
  3. ~/.config/novel-workshop/private-terms.sha256.json (a local file on the author's machine).

A list placed inside the repository is refused. Without a list the gate cannot check private words: scan says so
(exit code 3 with --require, 0 otherwise), the repository test is skipped with that reason, and build_release.py
warns (or stops with --require-private-terms, which the release workflow uses).

Each entry keeps only the sha256 of the term after normalization and its normalized length. Normalization:
Unicode NFKC, lowercase, then keep only letters and digits (Unicode categories L* and N*), so spaces, hyphens,
underscores, dots, middle dots and zero-width characters between the characters of a term do not hide it.
Text files are read as UTF-8, UTF-16 (with BOM) or GB18030; a file that is none of these is reported, not skipped.

Usage:
  python -I tools/private_terms.py scan [--require] [PATH ...]   # default: every git-tracked file
  python -I tools/private_terms.py hash                          # read one term from stdin, print an entry
  python -I tools/private_terms.py where                         # say where the list was read from
"""

import getpass
import hashlib
import json
import os
from pathlib import Path
import subprocess
import sys
import unicodedata

if __name__ == "__main__":
    sys.dont_write_bytecode = True

ROOT = Path(__file__).resolve().parents[1]
ENV_JSON = "NW_PRIVATE_TERMS_JSON"
ENV_FILE = "NW_PRIVATE_TERMS_FILE"
LOCAL_FILE = Path("~/.config/novel-workshop/private-terms.sha256.json")
NORMALIZATION = "NFKC+lower+letters-and-digits-only"
BINARY_SNIFF_BYTES = 8192


class NoPrivateTermList(RuntimeError):
    pass


def _keep(ch):
    return unicodedata.category(ch)[:1] in ("L", "N")


def normalize(text):
    return "".join(ch for ch in unicodedata.normalize("NFKC", text).lower() if _keep(ch))


def term_entry(term, kind="作者私人词"):
    norm = normalize(term)
    if not norm:
        raise ValueError("empty term")
    return {"kind": kind, "length": len(norm), "sha256": hashlib.sha256(norm.encode("utf-8")).hexdigest()}


def _validate(data, origin):
    if not isinstance(data, dict) or data.get("normalization") != NORMALIZATION or not isinstance(data.get("entries"), list):
        raise ValueError(f"private-term list from {origin}: expected normalization {NORMALIZATION!r} and an entries list")
    for e in data["entries"]:
        if (not isinstance(e, dict) or not isinstance(e.get("length"), int) or e["length"] <= 0
                or not isinstance(e.get("sha256"), str) or len(e["sha256"]) != 64):
            raise ValueError(f"private-term list from {origin}: bad entry")
        bytes.fromhex(e["sha256"])
    return data["entries"]


def _inside_repo(path):
    try:
        Path(path).expanduser().resolve().relative_to(ROOT.resolve())
        return True
    except ValueError:
        return False


def list_source():
    """Return (origin, entries) for the configured list, or (None, []) when none is configured."""
    raw = os.environ.get(ENV_JSON, "")
    if raw.strip():
        return ENV_JSON, _validate(json.loads(raw), ENV_JSON)
    for origin, path in ((ENV_FILE, os.environ.get(ENV_FILE, "")), ("local file", str(LOCAL_FILE))):
        if not path.strip():
            continue
        p = Path(path).expanduser()
        if origin == ENV_FILE and not p.is_file():
            raise FileNotFoundError(f"{ENV_FILE} points to a missing file")
        if p.is_file():
            if _inside_repo(p):
                raise ValueError("the private-term list must not be kept inside the repository")
            return origin, _validate(json.loads(p.read_text(encoding="utf-8")), origin)
    return None, []


_DEFAULT = None


def load_entries(path=None, require=False):
    global _DEFAULT
    if path is not None:
        p = Path(path)
        return _validate(json.loads(p.read_text(encoding="utf-8")), str(p))
    if _DEFAULT is None:
        _DEFAULT = list_source()
    if require and _DEFAULT[0] is None:
        raise NoPrivateTermList("no private-term list configured (NW_PRIVATE_TERMS_JSON, NW_PRIVATE_TERMS_FILE or "
                                + str(LOCAL_FILE) + ")")
    return _DEFAULT[1]


def configured():
    load_entries()
    return _DEFAULT[0] is not None


def _index(entries):
    by_len = {}
    for e in entries:
        by_len.setdefault(int(e["length"]), {})[bytes.fromhex(e["sha256"])] = e.get("kind", "")
    return by_len


def _normalized_with_map(text):
    """Normalize per original character, keeping each normalized char's source index."""
    out, src = [], []
    for i, ch in enumerate(text):
        for n in unicodedata.normalize("NFKC", ch).lower():
            if _keep(n):
                out.append(n)
                src.append(i)
    return "".join(out), src


def find_hits(text, entries=None):
    """Return a list of (line_number, kind) for every private-term hit in text."""
    by_len = _index(load_entries() if entries is None else entries)
    if not by_len:
        return []
    norm = normalize(text)
    sha = hashlib.sha256
    found = []
    for length, table in by_len.items():
        for i in range(len(norm) - length + 1):
            kind = table.get(sha(norm[i:i + length].encode("utf-8")).digest())
            if kind is not None:
                found.append((i, length, kind))
    if not found:
        return []
    # Map hits back to line numbers. Per-character NFKC can differ from whole-text NFKC,
    # so re-scan the mapped text; a hit that only shows up whole-text is reported as line 0.
    mapped, src = _normalized_with_map(text)
    hits = set()
    for length, table in by_len.items():
        for i in range(len(mapped) - length + 1):
            kind = table.get(sha(mapped[i:i + length].encode("utf-8")).digest())
            if kind is not None:
                hits.add((text.count("\n", 0, src[i]) + 1, kind))
    return sorted(hits) or sorted({(0, k) for _, _, k in found})


UNDECODABLE = object()


def read_text_or_none(path):
    """Decode a text file (UTF-8, UTF-16 with BOM, GB18030). None for binary files; UNDECODABLE otherwise."""
    data = Path(path).read_bytes()
    if data.startswith((b"\xff\xfe", b"\xfe\xff")):
        try:
            return data.decode("utf-16")
        except UnicodeDecodeError:
            return UNDECODABLE
    if b"\0" in data[:BINARY_SNIFF_BYTES]:
        return None
    for enc in ("utf-8-sig", "gb18030"):
        try:
            return data.decode(enc)
        except UnicodeDecodeError:
            continue
    return UNDECODABLE


def path_hits(rel_posix, entries=None):
    return [k for _, k in find_hits(rel_posix, entries)]


def scan_files(root, rel_paths, entries=None):
    """Scan file names and text contents. Returns a list of 'path:line: kind' strings."""
    entries = load_entries() if entries is None else entries
    if not entries:
        return []
    problems = []
    for rel in rel_paths:
        for kind in path_hits(rel, entries):
            problems.append(f"{rel}: 文件名含{kind}")
        p = Path(root) / rel
        if not p.is_file():
            continue
        text = read_text_or_none(p)
        if text is None:
            continue
        if text is UNDECODABLE:
            problems.append(f"{rel}: 无法按文本解码，没有扫到，要人工看")
            continue
        for line, kind in find_hits(text, entries):
            problems.append(f"{rel}:{line}: {kind}")
    return problems


def public_files(root=ROOT):
    """Every git-tracked file; without git, every file outside .git."""
    root = Path(root)
    try:
        out = subprocess.run(["git", "ls-files", "-z"], cwd=root, capture_output=True, check=True).stdout
        files = [f for f in out.decode("utf-8").split("\0") if f]
        if files:
            return files
    except (OSError, subprocess.CalledProcessError):
        pass
    return [p.relative_to(root).as_posix() for p in root.rglob("*") if p.is_file() and ".git" not in p.relative_to(root).parts]


def main(argv=None):
    for stream in (sys.stdout, sys.stderr):
        if hasattr(stream, "reconfigure"):
            stream.reconfigure(encoding="utf-8", errors="replace")
    argv = list(sys.argv[1:] if argv is None else argv)
    cmd = argv.pop(0) if argv else "scan"
    if cmd == "hash":
        term = getpass.getpass("term: ") if sys.stdin.isatty() else sys.stdin.readline().rstrip("\r\n")
        print(json.dumps(term_entry(term), ensure_ascii=False))
        return 0
    if cmd == "where":
        origin, entries = list_source()
        print(f"private-term list: {origin or 'not configured'} ({len(entries)} entries)")
        return 0 if origin else 3
    if cmd == "scan":
        require = "--require" in argv
        argv = [a for a in argv if a != "--require"]
        if not configured():
            print("private-term list not configured: private words were NOT checked", file=sys.stderr)
            return 3 if require else 0
        if argv:
            rels = []
            for a in argv:
                p = Path(a).resolve()
                targets = [p] if p.is_file() else [q for q in p.rglob("*") if q.is_file()]
                rels += [q.relative_to(ROOT).as_posix() if q.is_relative_to(ROOT) else str(q) for q in targets]
            problems = scan_files(ROOT, rels)
        else:
            problems = scan_files(ROOT, public_files())
        for line in problems:
            print(line)
        print(f"private-term hits: {len(problems)}")
        return 1 if problems else 0
    print(__doc__)
    return 2


if __name__ == "__main__":
    raise SystemExit(main())
