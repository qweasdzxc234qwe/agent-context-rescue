import json
import tempfile
import unittest
from pathlib import Path

from acrt.core import backup, doctor, recovery_plan, report, support_report, verify


class CoreTests(unittest.TestCase):
    def test_scan_backup_and_verify(self):
        with tempfile.TemporaryDirectory() as directory:
            root = Path(directory) / ".codex"
            session = root / "sessions" / "2026" / "rollout-example.jsonl"
            session.parent.mkdir(parents=True)
            session.write_text(json.dumps({"session_id": "abc", "cwd": "D:/work/demo"}) + "\nnot json", encoding="utf-8")
            result = report(root)
            self.assertEqual(result["sessions_found"], 1)
            self.assertEqual(result["workspaces"][0]["path"], "D:/work/demo")
            diagnosis = doctor(root)
            self.assertEqual(diagnosis["status"], "degraded")
            self.assertEqual(diagnosis["malformed_files"][0]["invalid_lines"], 1)
            safe = support_report(root)
            self.assertNotIn("D:/work/demo", json.dumps(safe))
            self.assertNotEqual(safe["missing_workspace_tokens"], support_report(root)["missing_workspace_tokens"])
            relocated = Path(directory) / "repos" / "demo"
            (relocated / ".git").mkdir(parents=True)
            plan = recovery_plan(root, [relocated.parent])
            self.assertEqual(plan["matches"][0]["candidates"], [str(relocated)])
            archive = Path(directory) / "backup.zip"
            backup(root, archive)
            self.assertTrue(verify(archive)[0])


if __name__ == "__main__":
    unittest.main()