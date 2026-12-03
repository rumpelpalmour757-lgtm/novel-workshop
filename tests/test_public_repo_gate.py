"""Public repository release & privacy gate tests (cross-platform Linux + Windows)."""
import hashlib
import importlib.util
import json
import os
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

# Private words (the author's own words, tool names) are never written here in plain text, and the list of their
# sha256 is not kept in the repository either (short words can be guessed from a hash): see tools/private_terms.py.
PLAIN_MARKERS = ("sandbox:",)


def _load_tool(name):
    spec = importlib.util.spec_from_file_location(f"nw_tool_{name}", ROOT / "tools" / f"{name}.py")
    module = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(module)
    return module


PRIVATE_TERMS = _load_tool("private_terms")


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

        # Note: portable-novel-workshop.md legitimately describes `_author/` / `learning-memory.md` generically as protocol names.
        # Private words are checked by hash over every public file in test_no_private_terms_in_any_public_file.
        strict_markers = PLAIN_MARKERS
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

    def test_private_term_list_is_not_in_the_repository(self):
        # r5.62: a public hash list of short words gives the words away (a two-syllable pinyin word is found from
        # its sha256 in under a second), so no such list may be tracked, under any name.
        files = PRIVATE_TERMS.public_files(ROOT)
        self.assertNotIn("tools/private-terms.sha256.json", files)
        hex64 = re.compile(r'"sha256"\s*:\s*"[0-9a-f]{64}"')
        for rel in files:
            if rel.endswith(".json"):
                text = (ROOT / rel).read_text(encoding="utf-8", errors="replace")
                self.assertFalse(hex64.search(text) and '"length"' in text and "normalization" in text,
                                 f"{rel} looks like a private-term hash list")
        with tempfile.TemporaryDirectory(dir=ROOT / "tests") as tmp:
            inside = Path(tmp) / "list.json"
            inside.write_bytes(json.dumps({"normalization": PRIVATE_TERMS.NORMALIZATION, "entries": []}).encode("utf-8"))
            env_before = {k: os.environ.get(k) for k in (PRIVATE_TERMS.ENV_JSON, PRIVATE_TERMS.ENV_FILE)}
            try:
                os.environ.pop(PRIVATE_TERMS.ENV_JSON, None)
                os.environ[PRIVATE_TERMS.ENV_FILE] = str(inside)
                with self.assertRaises(ValueError):
                    PRIVATE_TERMS.list_source()
            finally:
                for k, v in env_before.items():
                    if v is None:
                        os.environ.pop(k, None)
                    else:
                        os.environ[k] = v

    def test_no_private_terms_in_any_public_file(self):
        # Every git-tracked file (docs/, demo/, README, tests/, .github/ included); binary files are skipped.
        if not PRIVATE_TERMS.configured():
            self.skipTest("no private-term list configured on this machine (NW_PRIVATE_TERMS_JSON / NW_PRIVATE_TERMS_FILE); "
                          "private words NOT checked")
        files = PRIVATE_TERMS.public_files(ROOT)
        self.assertIn("docs/usage.md", files)
        self.assertIn("demo/README.md", files)
        self.assertEqual(PRIVATE_TERMS.scan_files(ROOT, files), [])

    def test_hashed_gate_catches_variants_and_non_utf8_text(self):
        entries = [PRIVATE_TERMS.term_entry("示例私词"), PRIVATE_TERMS.term_entry("shilisici"),
                   PRIVATE_TERMS.term_entry("Demo-Term", "工具名")]
        self.assertEqual(PRIVATE_TERMS.find_hits("前言\n这里有示 例\n私词。", entries), [(2, "作者私人词")])
        self.assertEqual(PRIVATE_TERMS.find_hits("用了 ＤＥＭＯ－ｔｅｒｍ 一次", entries), [(1, "工具名")])
        # separators between the characters do not hide a term
        for variant in ("示·例·私·词", "示\u200b例私词", "示-例私词", "shi-li-si-ci", "shi_li_si_ci", "shi.li.si.ci",
                        "ShiLi SiCi", "demo term", "demo_term"):
            self.assertTrue(PRIVATE_TERMS.find_hits(f"一行 {variant} 结束", entries), variant)
        self.assertEqual(PRIVATE_TERMS.find_hits("示范的例子，私下的词", entries), [])
        self.assertEqual(PRIVATE_TERMS.path_hits("assets/demo-term/x.md", entries), ["工具名"])
        with tempfile.TemporaryDirectory() as tmp:
            td = Path(tmp)
            (td / "a.md").write_bytes("示例私词".encode("utf-8"))
            (td / "b.bin").write_bytes(b"\0" + "示例私词".encode("utf-8"))
            (td / "c.md").write_bytes("第一行\n示例私词".encode("gbk"))
            (td / "d.md").write_bytes("示例私词".encode("utf-16"))
            self.assertEqual(PRIVATE_TERMS.scan_files(td, ["a.md", "b.bin", "c.md", "d.md"], entries),
                             ["a.md:1: 作者私人词", "c.md:2: 作者私人词", "d.md:1: 作者私人词"])
            build_release = _load_tool("build_release")
            with self.assertRaises(ValueError):
                build_release._assert_no_private_text(td, entries)
            for name in ("a.md", "c.md", "d.md"):
                (td / name).write_bytes("干净的文字".encode("utf-8"))
            build_release._assert_no_private_text(td, entries)

    def test_without_a_list_the_gate_says_it_did_not_check(self):
        env = {k: v for k, v in os.environ.items() if k not in (PRIVATE_TERMS.ENV_JSON, PRIVATE_TERMS.ENV_FILE)}
        with tempfile.TemporaryDirectory() as home:
            env["HOME"] = home
            env["USERPROFILE"] = home
            scan = subprocess.run([sys.executable, "-I", "-B", str(ROOT / "tools" / "private_terms.py"), "scan", "--require",
                                   str(ROOT / "README.md")], capture_output=True, text=True, encoding="utf-8", env=env)
            self.assertEqual(scan.returncode, 3, scan.stderr)
            self.assertIn("NOT checked", scan.stderr)
            with tempfile.TemporaryDirectory() as out:
                build = subprocess.run([sys.executable, "-B", str(ROOT / "tools" / "build_release.py"), "--version", "t",
                                        "--out-dir", out, "--require-private-terms"],
                                       capture_output=True, text=True, encoding="utf-8", env=env)
                self.assertEqual(build.returncode, 3, build.stderr)
                self.assertIn("Refusing release", build.stderr)
                self.assertEqual(list(Path(out).iterdir()), [])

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
            unpacked_check = td / "unpacked-check"
            with zipfile.ZipFile(comm_zip) as zf:
                zf.extractall(unpacked_check)
            members = sorted(p.relative_to(unpacked_check).as_posix() for p in unpacked_check.rglob("*") if p.is_file())
            self.assertEqual(PRIVATE_TERMS.scan_files(unpacked_check, members), [])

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
