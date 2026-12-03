#!/usr/bin/env python3
"""Build clean public commercial ZIP, portable Markdown bundles, PACKAGE-MANIFEST.json, and SHA256SUMS.txt."""

import argparse
import hashlib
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
FORBIDDEN_SEGMENTS = frozenset({"project-packs", "_author", "__pycache__"})
FORBIDDEN_FRAGMENTS = (
    "huicheng",
    "learning-memory",
    "learning-blobs",
    "learning-history",
)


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


def _copy_clean_tree(src, dst):
    for item in sorted(src.rglob("*"), key=lambda p: p.relative_to(src).as_posix()):
        rel = item.relative_to(src).as_posix()
        _assert_clean_rel(rel)
        if item.is_dir():
            continue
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


def build_release(version, out_dir):
    out_dir = Path(out_dir).resolve()
    out_dir.mkdir(parents=True, exist_ok=True)
    skill_root = ROOT / "skills" / "novel-workshop"
    export_script = skill_root / "scripts" / "export_portable.py"
    if not export_script.is_file():
        raise FileNotFoundError(f"Missing export script: {export_script}")

    with tempfile.TemporaryDirectory(prefix="nw-release-") as tmp:
        td = Path(tmp)
        portable_zip = td / "sale-portable.zip"
        proc = subprocess.run(
            [sys.executable, "-I", "-B", str(export_script), "--mode", "sale", str(portable_zip)],
            capture_output=True,
            text=True,
            encoding="utf-8",
            errors="replace",
        )
        if proc.returncode != 0:
            raise RuntimeError(f"export_portable.py failed ({proc.returncode}): {proc.stdout}\n{proc.stderr}")

        portable_md = out_dir / "portable-novel-workshop.md"
        style_md = out_dir / "portable-style-cards-directions.md"
        with zipfile.ZipFile(portable_zip, "r") as zf:
            portable_md.write_bytes(zf.read("portable-novel-workshop.md"))
            style_md.write_bytes(zf.read("portable-style-cards-directions.md"))

        stage = td / "commercial"
        stage.mkdir(parents=True, exist_ok=True)
        _copy_clean_tree(ROOT / "skills", stage / "skills")
        if (ROOT / "optional").is_dir():
            _copy_clean_tree(ROOT / "optional", stage / "optional")
        for root_file in ("install.py", "LICENSE", "THIRD-PARTY-NOTICES.md", "README.md"):
            src_f = ROOT / root_file
            if not src_f.is_file():
                raise FileNotFoundError(f"Missing required root file: {src_f}")
            shutil.copy2(src_f, stage / root_file)
        shutil.copy2(portable_md, stage / "portable-novel-workshop.md")
        shutil.copy2(style_md, stage / "portable-style-cards-directions.md")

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
        "portable-style-cards-directions.md",
        "LICENSE",
        "THIRD-PARTY-NOTICES.md",
    ]
    sums = [f"{_sha256_bytes((out_dir / name).read_bytes())}  {name}" for name in release_assets]
    (out_dir / "SHA256SUMS.txt").write_bytes(("\n".join(sums) + "\n").encode("utf-8"))

    return {
        "status": "built",
        "version": version,
        "out_dir": str(out_dir),
        "zip": str(out_zip),
        "zip_entries": entry_count,
        "zip_bytes": out_zip.stat().st_size,
        "portable_bytes": portable_md.stat().st_size,
        "style_directions_bytes": style_md.stat().st_size,
    }


def main(argv=None):
    for stream in (sys.stdout, sys.stderr):
        if hasattr(stream, "reconfigure"):
            stream.reconfigure(encoding="utf-8", errors="replace")
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--version", required=True, help="Release version label, e.g. r5.61")
    parser.add_argument("--out-dir", type=Path, default=ROOT / "dist", help="Output directory (default: dist)")
    args = parser.parse_args(argv)
    result = build_release(args.version, args.out_dir)
    print(json.dumps(result, ensure_ascii=False, indent=2))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
