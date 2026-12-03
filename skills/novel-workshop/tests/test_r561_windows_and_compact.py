"""Tests for cross-platform locking (_platform_io), store compaction, and JSONL sample export."""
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
sys.path.insert(0, str(ROOT / "scripts"))
import chapter_gate as gate
import learning_loop as loop
import project_state


def _sha(text):
    return hashlib.sha256(text.encode("utf-8")).hexdigest()


class WindowsAndCompactTests(unittest.TestCase):
    def setUp(self):
        self.temp = tempfile.TemporaryDirectory()
        self.addCleanup(self.temp.cleanup)
        self.dir = Path(self.temp.name)

    def test_project_state_roundtrip_and_cas_on_current_os(self):
        store = self.dir / "state.json"
        res = project_state.init_state(store, "book-win", {
            "characters": {"A": {"name": "周砾"}},
            "settings": {},
            "chapters": {},
        })
        self.assertEqual(res["status"], "saved")
        self.assertEqual(res["warnings"], [])
        snap = project_state.read_state(store)
        v1 = snap["version"]
        new_data = {**snap["data"], "chapters": {"ch1": {"title": "第一章"}}}
        c_res = project_state.commit_state(store, v1, new_data)
        self.assertEqual(c_res["status"], "saved")
        self.assertEqual(c_res["warnings"], [])
        with self.assertRaises(project_state.StateError) as caught:
            project_state.commit_state(store, v1, new_data)
        self.assertEqual(caught.exception.code, "stale_version")

    def test_compact_deduplicates_blobs_and_preserves_gate_and_export(self):
        store = self.dir / "learning-memory.md"
        payload = {
            "schema_version": 1,
            "project_id": "book-compact",
            "revision": 0,
            "data": {
                "demonstration_learning": {"enabled": True, "loop_enabled": True, "max_revisions": 2},
                "demonstrations": {},
                "learning_runs": {},
                "learning_events": {},
            },
        }
        store.write_text(
            "# 合成记录\n\n<!-- NOVEL_WORKSHOP_LEARNING_START -->\n```json\n"
            + json.dumps(payload, ensure_ascii=False)
            + "\n```\n<!-- NOVEL_WORKSHOP_LEARNING_END -->\n",
            encoding="utf-8",
            newline="\n",
        )
        long_draft = ("她把铜扣按回桌角，听见外头铁门响了两声。" * 30).strip()
        long_return = ("教师批注：开场节奏稳，但第二段少了一个动作接缝，建议补人物视线。" * 25).strip()
        draft_sha = _sha(long_draft)
        author = {"actor_role": "author", "mode": "human"}

        def send(ev):
            _, ver = loop.read_store(store)
            return loop.apply_event(store, ev, "book-compact", ver)

        # Run through chapter_gate: scope -> outline -> preparation -> draft -> teacher_return -> review
        send({"event_id": "e1", "op": "chapter_gate", "action": "configure",
              "visual_required": False, "teacher_handoff": "user_return",
              "author_quote": "这本不看图，初稿交教师。", "source_ref": "msg#1", **author})
        for idx, st in enumerate(("scope", "outline", "preparation"), 2):
            p = send({"event_id": f"p-{st}", "op": "chapter_gate", "chapter_id": "ch1",
                      "action": "present", "stage": st, "content": f"内容{st}：" + ("甲乙丙丁" * 150),
                      "source_ref": f"src#{idx}"})
            send({"event_id": f"c-{st}", "op": "chapter_gate", "chapter_id": "ch1",
                  "action": "confirm", "stage": st, "presentation_id": p["presentation_id"],
                  "presentation_version": p["presentation_version"],
                  "author_quote": "继续。", "source_ref": f"ack#{idx}", **author})

        pd = send({"event_id": "p-draft", "op": "chapter_gate", "chapter_id": "ch1",
                   "action": "present", "stage": "draft", "content": long_draft,
                   "artifact_sha256": draft_sha, "source_ref": "draft#1"})
        send({"event_id": "c-draft", "op": "chapter_gate", "chapter_id": "ch1",
              "action": "confirm", "stage": "draft", "presentation_id": pd["presentation_id"],
              "presentation_version": pd["presentation_version"],
              "author_quote": "初稿可以。", "source_ref": "ack#draft", **author})
        tr = send({"event_id": "tr-1", "op": "chapter_gate", "chapter_id": "ch1",
                   "action": "teacher_return", "draft_presentation_id": pd["presentation_id"],
                   "draft_presentation_version": pd["presentation_version"],
                   "draft_sha256": draft_sha, "returned_text": long_return,
                   "source_ref": "teacher#1", "teacher_name": "synthetic"})

        # Start a learning run using the same long_draft text (to test deduplication)
        send({"event_id": "l-start", "op": "start", "run_id": "r1", "chapter_id": "ch1",
              "task": "chapter_revision", "tags": ["dialogue"], "group_id": "g1",
              "input_text": long_draft, "source_ref": "draft#1", "constraints": []})
        send({"event_id": "l-plan", "op": "plan", "run_id": "r1", "applications": [], "checks": []})
        send({"event_id": "l-draft", "op": "draft", "run_id": "r1", "text": long_draft,
              "source_ref": "draft#1", "actor": {"name": "w", "context_id": "ctx-w"}})

        before_size = store.stat().st_size
        comp = loop.compact_store(store, min_chars=400)
        self.assertEqual(comp["status"], "compacted")
        self.assertLess(comp["after_bytes"], before_size)
        self.assertGreater(comp["fields_compacted"], 0)
        self.assertGreater(comp["blobs_reused"], 0)

        # Idempotent second compact
        comp2 = loop.compact_store(store, min_chars=400)
        self.assertEqual(comp2["status"], "unchanged")

        # chapter_gate CLI and learning_loop CLI both validate compacted store cleanly
        cg_proc = subprocess.run(
            [sys.executable, "-I", "-B", str(ROOT / "scripts" / "chapter_gate.py"),
             "status", str(store), "--chapter-id", "ch1"],
            capture_output=True, text=True, encoding="utf-8",
        )
        self.assertEqual(cg_proc.returncode, 0, cg_proc.stderr)
        cg_status = json.loads(cg_proc.stdout)
        self.assertEqual(cg_status["current_stage"], "review")
        self.assertEqual(cg_status["valid_teacher_returns"][0]["teacher_return_id"], tr["teacher_return_id"])

        ll_proc = subprocess.run(
            [sys.executable, "-I", "-B", str(ROOT / "scripts" / "learning_loop.py"),
             "status", str(store)],
            capture_output=True, text=True, encoding="utf-8",
        )
        self.assertEqual(ll_proc.returncode, 0, ll_proc.stderr)

        # Finish learning_run on the compacted store and export JSONL samples
        send({"event_id": "l-rev", "op": "review", "run_id": "r1", "review_id": "t1",
              "draft_sha256": draft_sha, "teacher_return_id": tr["teacher_return_id"],
              "reviewer": {"name": "synthetic", "context_id": "ctx-t", "role": "teacher", "mode": "author_return"},
              "verdict": "pass", "findings": [], "source_ref": "teacher#1"})
        send({"event_id": "l-fin", "op": "finish", "run_id": "r1", "draft_sha256": draft_sha})

        out_jsonl = self.dir / "samples.jsonl"
        exp = loop.export_samples(store, out_path=out_jsonl)
        self.assertEqual(exp["status"], "ok")
        self.assertEqual(exp["runs_count"], 1)
        row = json.loads(out_jsonl.read_text(encoding="utf-8").splitlines()[0])
        self.assertEqual(row["before"], long_draft)
        self.assertEqual(row["after"], long_draft)


if __name__ == "__main__":
    unittest.main()
