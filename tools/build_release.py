#!/usr/bin/env python3
"""Build clean public commercial ZIP, portable Markdown bundles, PACKAGE-MANIFEST.json, and SHA256SUMS.txt.

r5.62: the ZIP's README.md is tools/package/README.md (its relative links open inside the package; the repository's
front page links to docs/ and demo/, which the package does not carry), QUICKSTART.md goes into the ZIP root, and the
full single file (export_portable.py --portable-profile full) is a separate release asset,
portable-novel-workshop-full.md. It is not put into the ZIP: the default chat-core single file stays the small one.

r5.62: only files git tracks go into the ZIP (`git ls-files`); an untracked file lying in skills/ or optional/ is left
out, and a tracked file missing on disk stops the build. Outside a git work tree the build refuses unless
--allow-untracked is given (then every file under skills/ and optional/ goes in, as before r5.62, and the result says
so). Tracked files with uncommitted edits are packed as they are on disk; the result lists them under
"uncommitted_changes" so a local build does not pass for a build of the commit.
"""

import argparse
import hashlib
import importlib.util
import json
from pathlib import Path
import shutil
import subprocess
import sys
import tempfile
import zipfile

if __name__ == "__main__":
    sys.dont_write_bytecode = True

ROOT = Path(__file__).resolve().parents[1]
PACKAGE_README = ROOT / "tools" / "package" / "README.md"
FULL_PORTABLE = "portable-novel-workshop-full.md"
FORBIDDEN_SEGMENTS = frozenset({"project-packs", "_author", "__pycache__"})
FORBIDDEN_FRAGMENTS = (
    "learning-memory",
    "learning-blobs",
    "learning-history",
)


def _load_private_terms():
    # The private-term list (sha256 only) lives outside the repository; see tools/private_terms.py. Loaded by path so -I works.
    spec = importlib.util.spec_from_file_location("nw_private_terms", Path(__file__).resolve().with_name("private_terms.py"))
    module = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(module)
    return module


PRIVATE_TERMS = _load_private_terms()


def _sha256_bytes(data):
    return hashlib.sha256(data).hexdigest()


def _assert_clean_rel(rel_posix):
    parts = [p.lower() for p in rel_posix.split("/")]
    for seg in FORBIDDEN_SEGMENTS:
        if seg in parts:
            raise ValueError(f"Refusing forbidden path segment in public release: {rel_posix} (matched {seg})")
    low = rel_posix.lower()
    for bad in FORBIDDEN_FRAGMENTS:
        if bad in low:
            raise ValueError(f"Refusing forbidden path in public release: {rel_posix} (matched {bad})")
    if rel_posix.endswith((".pyc", ".pyo")):
        raise ValueError(f"Refusing compiled python artifact in release: {rel_posix}")
    if PRIVATE_TERMS.path_hits(rel_posix):
        raise ValueError(f"Refusing path with a private term in public release: {rel_posix}")


def _assert_no_private_text(stage, entries=None):
    rels = sorted(p.relative_to(stage).as_posix() for p in Path(stage).rglob("*") if p.is_file())
    problems = PRIVATE_TERMS.scan_files(stage, rels, entries)
    if problems:
        raise ValueError("Refusing release with private terms: " + "; ".join(problems[:10]))


def _git(*args):
    try:
        proc = subprocess.run(["git", "-C", str(ROOT), *args], capture_output=True)
    except OSError:
        return None
    if proc.returncode != 0:
        return None
    return proc.stdout


def tracked_files():
    """Repository-relative POSIX paths git tracks, or None outside a git work tree."""
    inside = _git("rev-parse", "--is-inside-work-tree")
    if inside is None or inside.strip() != b"true":
        return None
    top = _git("rev-parse", "--show-toplevel")
    if top is None or Path(top.decode("utf-8").strip()).resolve() != ROOT.resolve():
        return None
    out = _git("-c", "core.quotepath=off", "ls-files", "-z", "--cached")
    if out is None:
        return None
    return sorted({item.decode("utf-8") for item in out.split(b"\0") if item})


def uncommitted_changes(paths):
    if not paths:
        return []
    out = _git("-c", "core.quotepath=off", "status", "--porcelain", "-z", "--untracked-files=no", "--", *paths)
    if out is None:
        return []
    return sorted({item.decode("utf-8")[3:] for item in out.split(b"\0") if len(item) > 3 and item[2:3] == b" "})


def _copy_clean_tree(src, dst, tracked=None):
    """Copy src to dst. With `tracked` (repository-relative paths) only those files under src are copied."""
    if tracked is None:
        items = sorted(src.rglob("*"), key=lambda p: p.relative_to(src).as_posix())
    else:
        prefix = src.resolve().relative_to(ROOT.resolve()).as_posix() + "/"
        items = [ROOT / rel for rel in tracked if rel.startswith(prefix)]
    for item in items:
        rel = item.relative_to(src).as_posix()
        _assert_clean_rel(rel)
        if item.is_dir():
            continue
        if not item.is_file():
            raise FileNotFoundError(f"Tracked file missing on disk: {item.relative_to(ROOT).as_posix()}")
        target = dst / rel
        target.parent.mkdir(parents=True, exist_ok=True)
        shutil.copy2(item, target)


def _write_deterministic_zip(src_dir, out_zip):
    files = sorted([p for p in src_dir.rglob("*") if p.is_file()], key=lambda p: p.relative_to(src_dir).as_posix())
    with zipfile.ZipFile(out_zip, "w", compression=zipfile.ZIP_DEFLATED, compresslevel=9) as zf:
        for p in files:
            rel = p.relative_to(src_dir).as_posix()
            _assert_clean_rel(rel)
            zi = zipfile.ZipInfo(rel, date_time=(2026, 12, 1, 0, 0, 0))
            zi.compress_type = zipfile.ZIP_DEFLATED
            zi.flag_bits |= 0x800
            zi.external_attr = (0o644 & 0xFFFF) << 16
            zf.writestr(zi, p.read_bytes())
    with zipfile.ZipFile(out_zip, "r") as zf:
        bad = zf.testzip()
        if bad is not None:
            raise ValueError(f"Corrupt zip entry {bad} in {out_zip}")
        return len(zf.namelist())


def build_release(version, out_dir, allow_untracked=False, require_private_terms=False):
    PRIVATE_TERMS.load_entries(require=require_private_terms)
    private_terms_checked = PRIVATE_TERMS.configured()
    if not private_terms_checked:
        print("warning: no private-term list configured (see tools/private_terms.py); private words were NOT checked",
              file=sys.stderr)
    tracked = tracked_files()
    if tracked is None and not allow_untracked:
        raise RuntimeError(
            "Not a git work tree: cannot tell tracked files from untracked ones. "
            "Build from a git checkout, or pass --allow-untracked to pack every file under skills/ and optional/."
        )
    out_dir = Path(out_dir).resolve()
    out_dir.mkdir(parents=True, exist_ok=True)
    skill_root = ROOT / "skills" / "novel-workshop"
    export_script = skill_root / "scripts" / "export_portable.py"
    if not export_script.is_file():
        raise FileNotFoundError(f"Missing export script: {export_script}")

    with tempfile.TemporaryDirectory(prefix="nw-release-") as tmp:
        td = Path(tmp)
        exported = {}
        for profile in ("chat-core", "full"):
            portable_zip = td / f"sale-portable-{profile}.zip"
            proc = subprocess.run(
                [sys.executable, "-I", "-B", str(export_script), "--mode", "sale", "--portable-profile", profile,
                 str(portable_zip)],
                capture_output=True,
                text=True,
                encoding="utf-8",
                errors="replace",
            )
            if proc.returncode != 0:
                raise RuntimeError(f"export_portable.py failed ({proc.returncode}): {proc.stdout}\n{proc.stderr}")
            exported[profile] = portable_zip

        portable_md = out_dir / "portable-novel-workshop.md"
        full_md = out_dir / FULL_PORTABLE
        style_md = out_dir / "portable-style-cards-directions.md"
        with zipfile.ZipFile(exported["chat-core"], "r") as zf:
            portable_md.write_bytes(zf.read("portable-novel-workshop.md"))
            style_md.write_bytes(zf.read("portable-style-cards-directions.md"))
        with zipfile.ZipFile(exported["full"], "r") as zf:
            full_md.write_bytes(zf.read("portable-novel-workshop.md"))
        problems = PRIVATE_TERMS.scan_files(out_dir, [FULL_PORTABLE])
        if problems:
            raise ValueError("Refusing release with private terms: " + "; ".join(problems[:10]))

        stage = td / "commercial"
        stage.mkdir(parents=True, exist_ok=True)
        _copy_clean_tree(ROOT / "skills", stage / "skills", tracked)
        if (ROOT / "optional").is_dir():
            _copy_clean_tree(ROOT / "optional", stage / "optional", tracked)
        tracked_set = None if tracked is None else set(tracked)
        if tracked_set is not None and PACKAGE_README.relative_to(ROOT).as_posix() not in tracked_set:
            raise FileNotFoundError(f"Package README is not tracked by git: {PACKAGE_README}")
        for root_file in ("install.py", "LICENSE", "THIRD-PARTY-NOTICES.md", "QUICKSTART.md"):
            src_f = ROOT / root_file
            if not src_f.is_file():
                raise FileNotFoundError(f"Missing required root file: {src_f}")
            if tracked_set is not None and root_file not in tracked_set:
                raise FileNotFoundError(f"Required root file is not tracked by git: {root_file}")
            shutil.copy2(src_f, stage / root_file)
        if not PACKAGE_README.is_file():
            raise FileNotFoundError(f"Missing package README: {PACKAGE_README}")
        shutil.copy2(PACKAGE_README, stage / "README.md")
        shutil.copy2(portable_md, stage / "portable-novel-workshop.md")
        shutil.copy2(style_md, stage / "portable-style-cards-directions.md")

        _assert_no_private_text(stage)

        files_map = {}
        nw_cnt = dw_cnt = ts_cnt = 0
        for p in sorted(stage.rglob("*"), key=lambda x: x.relative_to(stage).as_posix()):
            if not p.is_file():
                continue
            rel = p.relative_to(stage).as_posix()
            _assert_clean_rel(rel)
            files_map[rel] = _sha256_bytes(p.read_bytes())
            if rel.startswith("skills/novel-workshop/"):
                nw_cnt += 1
            elif rel.startswith("skills/darwin-novel-workshop/"):
                dw_cnt += 1
            elif rel.startswith("optional/typesafe-ai/"):
                ts_cnt += 1

        manifest = {
            "schema_version": 1,
            "product": "小说写作工坊｜公开商业版",
            "version": version,
            "components": {
                "novel-workshop": {"path": "skills/novel-workshop", "optional": False, "file_count": nw_cnt},
                "darwin-novel-workshop": {"path": "skills/darwin-novel-workshop", "optional": False, "file_count": dw_cnt},
                "typesafe-ai": {"path": "optional/typesafe-ai", "optional": True, "file_count": ts_cnt},
            },
            "files": files_map,
        }
        (stage / "PACKAGE-MANIFEST.json").write_bytes((json.dumps(manifest, ensure_ascii=False, indent=2) + "\n").encode("utf-8"))

        zip_name = f"novel-workshop-commercial-{version}.zip"
        out_zip = out_dir / zip_name
        entry_count = _write_deterministic_zip(stage, out_zip)

    shutil.copy2(ROOT / "LICENSE", out_dir / "LICENSE")
    shutil.copy2(ROOT / "THIRD-PARTY-NOTICES.md", out_dir / "THIRD-PARTY-NOTICES.md")

    release_assets = [
        zip_name,
        "portable-novel-workshop.md",
        FULL_PORTABLE,
        "portable-style-cards-directions.md",
        "LICENSE",
        "THIRD-PARTY-NOTICES.md",
    ]
    sums = [f"{_sha256_bytes((out_dir / name).read_bytes())}  {name}" for name in release_assets]
    (out_dir / "SHA256SUMS.txt").write_bytes(("\n".join(sums) + "\n").encode("utf-8"))

    if tracked is None:
        file_source = "every file under skills/ and optional/ (not a git work tree; --allow-untracked)"
        dirty = []
    else:
        file_source = "git ls-files"
        dirty = uncommitted_changes(["skills", "optional", "install.py", "LICENSE", "THIRD-PARTY-NOTICES.md",
                                     "QUICKSTART.md", PACKAGE_README.relative_to(ROOT).as_posix()])
        if dirty:
            print(f"warning: {len(dirty)} tracked file(s) have uncommitted changes and were packed as on disk",
                  file=sys.stderr)
    return {
        "status": "built",
        "file_source": file_source,
        "uncommitted_changes": dirty,
        "private_terms_checked": private_terms_checked,
        "version": version,
        "out_dir": str(out_dir),
        "zip": str(out_zip),
        "zip_entries": entry_count,
        "zip_bytes": out_zip.stat().st_size,
        "portable_bytes": portable_md.stat().st_size,
        "portable_full_bytes": full_md.stat().st_size,
        "style_directions_bytes": style_md.stat().st_size,
    }


def main(argv=None):
    for stream in (sys.stdout, sys.stderr):
        if hasattr(stream, "reconfigure"):
            stream.reconfigure(encoding="utf-8", errors="replace")
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--version", required=True, help="Release version label, e.g. r5.61")
    parser.add_argument("--out-dir", type=Path, default=ROOT / "dist", help="Output directory (default: dist)")
    parser.add_argument("--allow-untracked", action="store_true",
                        help="Outside a git work tree, pack every file under skills/ and optional/ (default: refuse)")
    parser.add_argument("--require-private-terms", action="store_true",
                        help="Stop when no private-term list is configured (the release workflow passes this)")
    args = parser.parse_args(argv)
    try:
        result = build_release(args.version, args.out_dir, allow_untracked=args.allow_untracked,
                               require_private_terms=args.require_private_terms)
    except PRIVATE_TERMS.NoPrivateTermList as exc:
        print(f"Refusing release: {exc}", file=sys.stderr)
        return 3
    print(json.dumps(result, ensure_ascii=False, indent=2))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
