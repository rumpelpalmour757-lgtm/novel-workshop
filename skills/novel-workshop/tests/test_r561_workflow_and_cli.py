"""Tests for r5.61 workflow fixes: demonstration task alias, workflow_guard digest/retract,
learning_loop multiline + archive-chapters, check_chapter_handoff, and nw_cli.
"""
import hashlib
import importlib.util
import json
from pathlib import Path
import subprocess
import sys
import tempfile
import unittest

sys.dont_write_bytecode = True

ROOT = Path(__file__).resolve().parents[1]
SCRIPTS = ROOT / "scripts"


def load_module(name):
    spec = importlib.util.spec_from_file_location("t_r561_" + name, SCRIPTS / (name + ".py"))
    mod = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(mod)
    return mod


class TestR561WorkflowAndCli(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.dm = load_module("demonstration_memory")
        cls.wg = load_module("workflow_guard")
        cls.ll = load_module("learning_loop")
        cls.cg = load_module("chapter_gate")

    def _run_py(self, script_name, *args):
        return subprocess.run(
            [sys.executable, "-I", "-B", str(SCRIPTS / script_name), *map(str, args)],
            capture_output=True,
            text=True,
            encoding="utf-8",
            errors="replace",
        )

    def test_demonstration_memory_task_alias_chapter_revision_and_rewrite(self):
        before = "旧句甲。旧句乙。"
        after = "新句甲。新句乙。"
        cases = {
            "case-rw": {
                "id": "case-rw",
                "project_id": "proj1",
                "group_id": "ch01",
                "task": "chapter_rewrite",
                "status": "author_accepted",
                "split": "development",
                "tags": ["节奏"],
                "decisions": ["保留主角判断"],
                "when": ["前文压迫不足"],
                "except": [],
                "before": before,
                "after": after,
                "why": "更贴合作者语气",
                "source": {
                    "ref": "ch01-v2",
                    "version": "v2",
                    "reviewer": "author",
                    "evidence": "第1句修改",
                },
                "author_acceptance": {"quote": "就按这个改", "ref": "msg-1"},
                "hashes": {"before": self.dm.digest(before), "after": self.dm.digest(after)},
            }
        }
        picked, rest, stale = self.dm.choose(cases, "proj1", "chapter_revision", [], ["ch02"], 3, data={})
        self.assertEqual([c["id"] for c in picked], ["case-rw"])
        self.assertEqual(rest, [])
        self.assertEqual(stale, {})

        # Reverse direction also works
        picked2, _, _ = self.dm.choose(cases, "proj1", "chapter_rewrite", [], ["ch02"], 3, data={})
        self.assertEqual([c["id"] for c in picked2], ["case-rw"])

    def test_workflow_guard_semantic_digest_and_retract(self):
        # 1. Pure note/comment change in constitution-rules.json does not alter semantic digest
        raw1 = (ROOT / "assets" / "constitution-rules.json").read_bytes()
        obj = json.loads(raw1.decode("utf-8"))
        obj["note"] = "纯粹编辑一条备注，不影响条文与上锁清单。"
        raw2 = json.dumps(obj, ensure_ascii=False, indent=2).encode("utf-8")
        self.assertEqual(self.wg.constitution_registry_digest(raw1), self.wg.constitution_registry_digest(raw2))

        # Substantive rule change DOES alter semantic digest
        obj["rules"][0]["title"] = "changed-title"
        raw3 = json.dumps(obj, ensure_ascii=False).encode("utf-8")
        self.assertNotEqual(self.wg.constitution_registry_digest(raw1), self.wg.constitution_registry_digest(raw3))

        # 2. accept -> retract lifecycle via CLI
        with tempfile.TemporaryDirectory() as tmp:
            td = Path(tmp)
            cand = td / "ch01.md"
            cand.write_text("第一章正文内容。他推开铁门走进院子。", encoding="utf-8")
            cand_sha = hashlib.sha256(cand.read_bytes()).hexdigest()
            spec = td / "spec.json"
            spec.write_text(json.dumps({
                "candidate": "ch01.md",
                "mode": "light",
                "checks": [{"id": "len1", "type": "length", "min": 5}],
            }, ensure_ascii=False), encoding="utf-8")
            state = td / "ch01.state.json"

            self.assertEqual(self._run_py("workflow_guard.py", "start", state, "--task-id", "t1", "--spec", spec).returncode, 0)
            dec = td / "decision.json"
            dec.write_text(json.dumps({
                "candidate_sha256": cand_sha,
                "source": "作者原话：先采用这一版",
                "scope": "整章定稿",
            }, ensure_ascii=False), encoding="utf-8")
            p_acc = self._run_py("workflow_guard.py", "accept", state, "--event-id", "ev-acc-1", "--decision", dec, "--skip-review")
            self.assertEqual(p_acc.returncode, 0, p_acc.stderr)
            st1 = json.loads(self._run_py("workflow_guard.py", "status", state).stdout)
            self.assertEqual(st1["gate"]["author"], "ACCEPTED")

            ret_dec = td / "retract.json"
            ret_dec.write_text(json.dumps({
                "candidate_sha256": cand_sha,
                "source": "作者原话：第一章收回采纳，按新思路重改",
                "scope": "收回整章采纳",
            }, ensure_ascii=False), encoding="utf-8")
            p_ret = self._run_py("workflow_guard.py", "retract", state, "--event-id", "ev-ret-1", "--decision", ret_dec)
            self.assertEqual(p_ret.returncode, 0, p_ret.stderr)
            # Idempotent retry
            self.assertEqual(self._run_py("workflow_guard.py", "retract", state, "--event-id", "ev-ret-1", "--decision", ret_dec).returncode, 0)
            st2 = json.loads(self._run_py("workflow_guard.py", "status", state).stdout)
            self.assertEqual(st2["gate"]["author"], "NOT_ACCEPTED (retracted by author)")

            # Cannot retract again when no active acceptance exists
            p_ret2 = self._run_py("workflow_guard.py", "retract", state, "--event-id", "ev-ret-2", "--decision", ret_dec)
            self.assertEqual(p_ret2.returncode, 2)

    def test_learning_loop_multiline_and_archive_chapters(self):
        with tempfile.TemporaryDirectory() as tmp:
            td = Path(tmp)
            store = td / "learning-memory.md"
            payload = {
                "schema_version": 1,
                "project_id": "proj-arch",
                "revision": 1,
                "data": {
                    "demonstration_learning": {"enabled": False, "loop_enabled": False},
                    "demonstrations": {},
                    "learning_runs": {},
                    "learning_events": {},
                    "chapter_confirmations": {},
                },
            }
            raw_json = json.dumps(payload, ensure_ascii=False, separators=(",", ":"))
            store.write_text(
                f"# 记录\n\n{self.dm.LEARNING_START}\n```json\n{raw_json}\n```\n{self.dm.LEARNING_END}\n",
                encoding="utf-8",
            )
            _, ver = self.ll.read_store(store)
            res = self.ll.apply_event(
                store,
                {
                    "event_id": "cfg-1",
                    "op": "chapter_gate",
                    "action": "configure",
                    "visual_required": False,
                    "teacher_handoff": "host",
                    "actor_role": "author",
                    "mode": "human",
                    "author_quote": "本书不看图，由工坊自己审。",
                    "source_ref": "msg-cfg",
                },
                "proj-arch",
                ver,
            )
            ver = res["version"]
            # Must now be multiline formatted
            text = store.read_text(encoding="utf-8")
            start = text.index("```json\n") + len("```json\n")
            end = text.index("\n```", start)
            self.assertIn("\n", text[start:end])

            # Drive two chapters (ch01 and ch02) to final confirmation
            draft_sha = hashlib.sha256("第一版初稿正文内容".encode("utf-8")).hexdigest()
            rev_sha = hashlib.sha256("第二版修订正文内容".encode("utf-8")).hexdigest()
            for ch in ("ch01", "ch02"):
                for idx, (st_name, extra_present, extra_confirm) in enumerate([
                    ("scope", {}, {}),
                    ("outline", {}, {}),
                    ("preparation", {}, {}),
                    ("draft", {"artifact_sha256": draft_sha}, {}),
                    ("review", {}, {}),
                    ("revision", {"artifact_sha256": rev_sha}, {}),
                    ("final", {"artifact_sha256": rev_sha}, {"decision": "accept_final_version"}),
                ]):
                    quote = "采纳当前稿。" if st_name == "final" else f"确认{st_name}"
                    pres = self.ll.apply_event(
                        store,
                        {
                            "event_id": f"{ch}-p-{idx}",
                            "op": "chapter_gate",
                            "action": "present",
                            "chapter_id": ch,
                            "stage": st_name,
                            "content": f"{ch} {st_name} 内容",
                            "source_ref": f"src-{ch}-p-{idx}",
                            **extra_present,
                        },
                        "proj-arch",
                        ver,
                    )
                    ver = pres["version"]
                    conf = self.ll.apply_event(
                        store,
                        {
                            "event_id": f"{ch}-c-{idx}",
                            "op": "chapter_gate",
                            "action": "confirm",
                            "chapter_id": ch,
                            "stage": st_name,
                            "presentation_id": pres["presentation_id"],
                            "presentation_version": pres["presentation_version"],
                            "actor_role": "author",
                            "mode": "human",
                            "author_quote": quote,
                            "source_ref": f"src-{ch}-c-{idx}",
                            **extra_confirm,
                        },
                        "proj-arch",
                        ver,
                    )
                    ver = conf["version"]

            arch = self.ll.archive_chapters(store, keep_recent=1)
            self.assertEqual(arch["archived_chapters"], ["ch01"])
            self.assertEqual(arch["kept_finalized_chapters"], ["ch02"])
            self.assertGreater(arch["events_archived"], 0)
            self.assertTrue((td / "learning-history" / "ch01.json").is_file())

            # Transparent status lookup on both archived ch01 and hot ch02 via CLI
            for ch in ("ch01", "ch02"):
                p = self._run_py("chapter_gate.py", "status", store, "--chapter-id", ch)
                self.assertEqual(p.returncode, 0, p.stderr)
                out = json.loads(p.stdout)
                self.assertEqual(out["status"], "final_confirmation_recorded")
                self.assertIsNone(out["current_stage"])

    def test_nw_cli_and_check_chapter_handoff(self):
        with tempfile.TemporaryDirectory() as tmp:
            td = Path(tmp)
            ms = td / "chapter.md"
            ms.write_text("他推开木门。\n\n“你来迟了。”周明说。\n", encoding="utf-8")
            p_scan = self._run_py("nw_cli.py", "scan-chapter", ms, "--deai", "--handoff")
            self.assertEqual(p_scan.returncode, 0, p_scan.stderr)
            report = json.loads(p_scan.stdout)
            self.assertEqual(report["command"], "scan-chapter")
            self.assertEqual(report["summary"]["handoff_status"], "passed")
            self.assertFalse(report["summary"]["hard_blocked"])
            self.assertIn("prose_findings", report["summary"])
            self.assertIn("punctuation_findings", report["summary"])

            # Hard merge conflict marker triggers handoff block (exit 2 -> hard_blocked True)
            bad = td / "bad.md"
            bad.write_text("<<<<<<< HEAD\n甲\n=======\n乙\n>>>>>>> branch\n", encoding="utf-8")
            p_bad = self._run_py("nw_cli.py", "scan-chapter", bad, "--handoff")
            self.assertEqual(p_bad.returncode, 1)
            bad_report = json.loads(p_bad.stdout)
            self.assertTrue(bad_report["summary"]["hard_blocked"])
            self.assertEqual(bad_report["summary"]["handoff_status"], "blocked")


if __name__ == "__main__":
    unittest.main()
