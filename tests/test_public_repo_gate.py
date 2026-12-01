"""Public repository release & privacy gate tests (cross-platform Linux + Windows)."""
import hashlib
import json
from pathlib import Path
import re
import subprocess
import sys
import tempfile
import unittest
from urllib.parse import unquote, urlsplit
import zipfile

sys.dont_write_bytecode = True

ROOT = Path(__file__).resolve().parents[1]
SKILL = ROOT / "skills" / "novel-workshop"
INLINE_LINK = re.compile(r"!?\[[^\]\n]+\]\(\s*(?:<([^>\n]+)>|([^\s)]+))(?:\s+(?:\"[^\"\n]*\"|'[^'\n]*'))?\s*\)")

# Exact SHA-256 of the locked r5.60 CONSTITUTION.md and assets/constitution-rules.json (LF normalized)
LOCKED_CONSTITUTION_SHA256 = "618105fb7e7d0885773b03b0a15774c10574490d6cbe95a41ef2b9680dfa1573"
LOCKED_RULES_SHA256 = "10bb9bd456a053eab0929270dfdb11ca736622c4584c0ce2c503e3e94be270bc"

PRIVATE_MARKERS = (
    "_author/",
    "huicheng-huishouzhe",
    "灰城回收者",
    "learning-memory.md",
    "learning-blobs",
    "learning-history",
    "sandbox:",
    "gemini-4-argon",
)


def _strip_fences(text):
    out = []
    fence = None
    for line in text.splitlines():
        m = re.match(r"^ {0,3}(`{3,}|~{3,})", line)
        if m:
            tok = m.group(1)
            if fence is None:
                fence = tok
            elif tok[0] == fence[0] and len(tok) >= len(fence):
                fence = None
            continue
        if fence is None:
            out.append(line)
    return "\n".join(out)


class PublicRepoGateTests(unittest.TestCase):
    def test_zero_private_project_data_or_cache_files(self):
        self.assertFalse((SKILL / "assets" / "project-packs").exists(), "Private project-packs must not exist in public repo")
        cache_hits = [p for p in ROOT.rglob("*") if "__pycache__" in p.parts or p.suffix in (".pyc", ".pyo")]
        self.assertEqual(cache_hits, [], f"Cache files present: {cache_hits[:5]}")

        # Note: portable-novel-workshop.md legitimately describes `_author/` / `learning-memory.md` generically as protocol names,
        # whereas concrete book/sandbox/model hardcodes must NEVER appear anywhere in public files.
        strict_markers = ("huicheng-huishouzhe", "灰城回收者", "sandbox:", "gemini-4-argon")
        scan_roots = [ROOT / "skills", ROOT / "optional", ROOT / "tools", ROOT / "install.py",
                      ROOT / "portable-novel-workshop.md", ROOT / "portable-style-cards-directions.md"]
        for entry in scan_roots:
            targets = [entry] if entry.is_file() else [p for p in entry.rglob("*") if p.is_file()]
            for p in targets:
                if p.suffix.lower() not in {".md", ".py", ".json", ".txt", ".mjs", ".html", ".js", ".css", ".yaml", ".yml"}:
                    continue
                txt = p.read_text(encoding="utf-8", errors="replace")
                for marker in strict_markers:
                    self.assertNotIn(marker, txt, f"Forbidden marker {marker!r} found in {p.relative_to(ROOT)}")

    def test_locked_constitution_and_registry_references(self):
        c_lf = hashlib.sha256((SKILL / "CONSTITUTION.md").read_text(encoding="utf-8").replace("\r\n", "\n").encode("utf-8")).hexdigest()
        r_lf = hashlib.sha256((SKILL / "assets" / "constitution-rules.json").read_text(encoding="utf-8").replace("\r\n", "\n").encode("utf-8")).hexdigest()
        self.assertEqual(c_lf, LOCKED_CONSTITUTION_SHA256)
        self.assertEqual(r_lf, LOCKED_RULES_SHA256)
        reg = json.loads((SKILL / "assets" / "constitution-rules.json").read_text(encoding="utf-8"))
        self.assertEqual(len(reg.get("protected_sections", [])), 6)
        for sec in reg["protected_sections"]:
            target = (ROOT / "skills") / sec["file"]
            self.assertTrue(target.is_file(), sec["file"])
            self.assertIn(sec["section"], target.read_text(encoding="utf-8"))
        for rule in reg.get("rules", []):
            for item in rule.get("enforced_by") or []:
                if item.get("type") in ("doc", "script") and isinstance(item.get("file"), str):
                    target = (ROOT / "skills") / item["file"]
                    self.assertTrue(target.is_file(), f"Missing constitution ref: {item['file']}")

    def test_zero_broken_local_markdown_links(self):
        broken = []
        md_files = [ROOT / "README.md", *(ROOT / "docs").glob("*.md"), *SKILL.rglob("*.md")]
        for md in md_files:
            if not md.is_file():
                continue
            body = _strip_fences(md.read_text(encoding="utf-8"))
            for m in INLINE_LINK.finditer(body):
                target = m.group(1) or m.group(2)
                parsed = urlsplit(target)
                if parsed.scheme or parsed.netloc or not parsed.path:
                    continue
                path = unquote(parsed.path)
                if path.startswith("/"):
                    continue
                resolved = (md.parent / path).resolve()
                if not resolved.exists():
                    broken.append(f"{md.relative_to(ROOT).as_posix()} -> {target}")
        self.assertEqual(broken, [], f"Broken local Markdown links: {broken[:10]}")

    def test_sale_export_and_release_build_and_install_lifecycle(self):
        with tempfile.TemporaryDirectory() as tmp:
            td = Path(tmp)
            # 1. Sale portable export smoke
            sale_zip = td / "sale.zip"
            p_exp = subprocess.run(
                [sys.executable, "-I", "-B", str(SKILL / "scripts" / "export_portable.py"), "--mode", "sale", str(sale_zip)],
                capture_output=True, text=True, encoding="utf-8"
            )
            self.assertEqual(p_exp.returncode, 0, p_exp.stderr)
            with zipfile.ZipFile(sale_zip) as zf:
                portable = zf.read("portable-novel-workshop.md").decode("utf-8")
                styles = zf.read("portable-style-cards-directions.md").decode("utf-8")
                styles_cards_body = styles.split("\n## ", 1)[1] if "\n## " in styles else styles
                self.assertLess(len(portable.encode("utf-8")), 500 * 1024)
                self.assertNotIn("过量信号", styles_cards_body)
                self.assertNotIn("示例句", styles_cards_body)
                self.assertNotIn("示范段", styles_cards_body)
                self.assertFalse(any("project-packs" in n or "_author" in n for n in zf.namelist()))

            # 2. build_release.py produces clean commercial archive
            out_dir = td / "dist"
            p_bld = subprocess.run(
                [sys.executable, "-B", str(ROOT / "tools" / "build_release.py"), "--version", "r5.61-test", "--out-dir", str(out_dir)],
                capture_output=True, text=True, encoding="utf-8"
            )
            self.assertEqual(p_bld.returncode, 0, p_bld.stderr)
            comm_zip = out_dir / "novel-workshop-commercial-r5.61-test.zip"
            self.assertTrue(comm_zip.is_file())
            self.assertTrue((out_dir / "SHA256SUMS.txt").is_file())

            # 3. install.py works from repo root AND unpacked commercial release
            dest = td / "dest"
            for cmd in (
                [sys.executable, "-B", str(ROOT / "install.py"), "--dest", str(dest), "--dry-run"],
                [sys.executable, "-B", str(ROOT / "install.py"), "--dest", str(dest), "--include-style-packs"],
                [sys.executable, "-B", str(ROOT / "install.py"), "--dest", str(dest), "--status"],
            ):
                pr = subprocess.run(cmd, capture_output=True, text=True, encoding="utf-8")
                self.assertEqual(pr.returncode, 0, pr.stderr)
            self.assertTrue((dest / "novel-workshop" / "SKILL.md").is_file())
            self.assertTrue((dest / "novel-workshop" / "assets" / "style-packs").is_dir())
            self.assertTrue((dest / "darwin-novel-workshop" / "SKILL.md").is_file())

            # 4. Unpacked commercial zip passes install.py --status & --upgrade
            unpacked = td / "unpacked"
            with zipfile.ZipFile(comm_zip) as zf:
                zf.extractall(unpacked)
            p_up = subprocess.run(
                [sys.executable, "-B", str(unpacked / "install.py"), "--dest", str(dest), "--upgrade"],
                capture_output=True, text=True, encoding="utf-8"
            )
            self.assertEqual(p_up.returncode, 0, p_up.stderr)

            # 5. nw_cli scan-chapter + workflow_demo end-to-end
            demo_sample = ROOT / "demo" / "03-before-after" / "after.txt"
            if demo_sample.is_file():
                p_cli = subprocess.run(
                    [sys.executable, "-I", "-B", str(SKILL / "scripts" / "nw_cli.py"), "scan-chapter", str(demo_sample), "--deai", "--handoff"],
                    capture_output=True, text=True, encoding="utf-8"
                )
                self.assertEqual(p_cli.returncode, 0, p_cli.stderr)
            demo_work = td / "wf-demo"
            p_demo = subprocess.run(
                [sys.executable, "-I", "-B", str(SKILL / "scripts" / "workflow_demo.py"), str(demo_work)],
                capture_output=True, text=True, encoding="utf-8"
            )
            self.assertEqual(p_demo.returncode, 0, p_demo.stderr)


if __name__ == "__main__":
    unittest.main()
