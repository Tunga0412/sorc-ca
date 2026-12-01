"""Monthly boundaries, catch-up decisions and actual deployment failure paths."""
from datetime import datetime
import hashlib
import json
import os
from pathlib import Path
import subprocess
import sys
import tempfile
import unittest
from urllib.error import URLError
from unittest.mock import patch

ROOT = Path(__file__).absolute().parents[1]
sys.path.insert(0, str(ROOT))
from automation.shortages_refresh_due import assess
from automation.verify_shortages_deployment import check, verify


def accepted(snapshot):
    return {'schema_version': 2, 'latest_snapshot': snapshot, 'records': [{}] * 20000,
            'summary': {'total_reports': 20000},
            'source_audit': {'passed': True, 'source_records': 20000}}


class RefreshDecisions(unittest.TestCase):
    clock = datetime.fromisoformat('2026-12-01T09:17:00+00:00')

    def test_missed_month_is_due_on_later_daily_attempt(self):
        self.assertTrue(assess(accepted('2026-11-16'), now=self.clock)['due'])
        later = datetime.fromisoformat('2026-12-06T17:43:00+00:00')
        self.assertTrue(assess(accepted('2026-11-16'), now=later)['due'])

    def test_skip_repeated_collection_after_accepted_month(self):
        self.assertFalse(assess(accepted('2026-12-01'), now=self.clock)['due'])

    def test_new_year_and_edmonton_midnight(self):
        before = datetime.fromisoformat('2027-01-01T02:00:00+00:00')
        after = datetime.fromisoformat('2027-01-01T09:17:00+00:00')
        self.assertFalse(assess(accepted('2026-12-01'), now=before)['due'])
        self.assertTrue(assess(accepted('2026-12-01'), now=after)['due'])

    def test_old_snapshot_cannot_be_hidden_by_new_generation_time(self):
        data = accepted('2026-11-16');data['generated_at'] = '2026-12-01T09:00:00Z'
        self.assertTrue(assess(data, now=self.clock)['due'])

    def test_manual_or_changed_publisher_can_force_fresh_month(self):
        self.assertTrue(assess(accepted('2026-12-01'), now=self.clock, force=True)['due'])

    def test_failed_or_partial_audit_never_counts_as_current(self):
        for key, value in [('passed', False), ('source_records', 19999)]:
            data = accepted('2026-12-01');data['source_audit'][key] = value
            self.assertTrue(assess(data, now=self.clock)['due'])

    def test_absent_data_is_due(self):
        self.assertTrue(assess({}, now=self.clock)['due'])

    def test_future_or_naive_date_fails(self):
        with self.assertRaises(ValueError):assess(accepted('2026-12-02'), now=self.clock)
        with self.assertRaises(ValueError):assess(accepted('2026-12-01'), now=datetime(2026,12,1))

    def test_failed_due_check_cannot_write_a_skip_output(self):
        with tempfile.TemporaryDirectory() as temp:
            root = Path(temp);data=root/'data.json';data.write_text(json.dumps(accepted('2026-12-02')))
            output=root/'output';output.write_text('sentinel\n')
            result=subprocess.run([sys.executable,'-B',str(ROOT/'automation/shortages_refresh_due.py'),
                '--dataset',str(data),'--event','schedule','--now','2026-12-01T09:17:00Z'],
                env={**os.environ,'GITHUB_OUTPUT':str(output)},capture_output=True,text=True)
            self.assertNotEqual(result.returncode,0)
            self.assertIn('Published snapshot is in the future',result.stderr)
            self.assertEqual(output.read_text(),'sentinel\n')


class DeploymentProof(unittest.TestCase):
    raw=json.dumps({'schema_version':2,'latest_snapshot':'2026-12-01',
                    'source_audit':{'passed':True},'records':[{'report_id':'source-fixture'}]}).encode()

    def test_exact_accepted_artifact(self):
        sha=hashlib.sha256(self.raw).hexdigest()
        self.assertEqual(check(self.raw,sha)['snapshot'],'2026-12-01')

    def test_stale_public_file_must_retry(self):
        sha=hashlib.sha256(self.raw).hexdigest()
        get=unittest.mock.Mock(side_effect=[b'older published file',self.raw])
        sleep=unittest.mock.Mock()
        self.assertEqual(verify(sha,get=get,sleep=sleep)['snapshot'],'2026-12-01')
        self.assertEqual(get.call_count,2);sleep.assert_called_once_with(10)

    def test_persistent_mismatch_is_failure(self):
        with self.assertRaisesRegex(RuntimeError,'did not match'):
            verify(hashlib.sha256(self.raw).hexdigest(),attempts=2,get=lambda _:b'old',sleep=lambda _:None)

    def test_network_failure_cannot_be_reported_as_success(self):
        with self.assertRaises(RuntimeError):
            verify(hashlib.sha256(self.raw).hexdigest(),attempts=1,get=unittest.mock.Mock(side_effect=URLError('unavailable')))

    def test_failed_audit_cannot_pass_even_with_matching_bytes(self):
        raw=json.dumps({'schema_version':2,'source_audit':{'passed':False}}).encode()
        with self.assertRaisesRegex(ValueError,'no accepted source audit'):
            check(raw,hashlib.sha256(raw).hexdigest())


if __name__ == '__main__':unittest.main()
