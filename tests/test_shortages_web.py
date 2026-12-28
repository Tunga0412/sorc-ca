"""Regression tests for the optional Pages download. No network access."""
import json
import tempfile
import unittest
from pathlib import Path

from automation.shortages_web import compact, expand, package, serialize


class WebDownloadTests(unittest.TestCase):
    def test_full_round_trip(self):
        rows = [
            {"record_key": f"shortage:{i}", "status": "résolu", "din": "00001234",
             "description": "a\nb" if i % 2 else None, "flag": bool(i % 2),
             "value": i, "history": [{"status": "résolu", "updated": str(i)}]}
            for i in range(20)
        ]
        data = {"records": rows, "summary": {"total_reports": len(rows)}, "other": "metadata"}
        for versions in (1, 2):
            if versions == 2:
                rows[0]["history"].append({"status": "updated"})
            bundle = json.loads(serialize(compact(data)))
            self.assertEqual(serialize(expand(bundle)), serialize(data))

    def test_distinct_history_not_inferred(self):
        data = {"records": [{"record_key": "x", "status": "end", "history": [{"status": "start"}]}],
                "summary": {"total_reports": 1}}
        self.assertEqual(expand(compact(data)), data)

    def test_duplicate_keys_rejected(self):
        with self.assertRaisesRegex(ValueError, "Duplicate"):
            compact({"records": [{"record_key": "x"}] * 2})

    def test_incomplete_audit_publishes_nothing(self):
        with tempfile.TemporaryDirectory() as directory:
            root = Path(directory) / "data"
            root.mkdir()
            data = root / "consolidated.json"
            data.write_text('{"schema_version":2,"source_audit":{"passed":false}}')
            with self.assertRaisesRegex(ValueError, "source audit"):
                package(directory)
            self.assertEqual(list(root.iterdir()), [data])
