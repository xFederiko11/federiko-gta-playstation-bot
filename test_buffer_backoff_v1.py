from datetime import datetime, timedelta, timezone
import json
from pathlib import Path
from tempfile import TemporaryDirectory
import unittest

from buffer_backoff_v1 import local_buffer_ready


class LocalBufferBackoffTests(unittest.TestCase):
    def setUp(self):
        directory = TemporaryDirectory()
        self.addCleanup(directory.cleanup)
        self.ledger = Path(directory.name) / "slots.json"
        self.now = datetime(2026, 12, 3, 21, tzinfo=timezone.utc)

    def save(self, **fields):
        self.ledger.write_text(json.dumps({"schema": "editorial-buffer-slots-v1", **fields}))

    def test_monthly_hold_blocks_both_legacy_preflights_until_reset(self):
        resume = self.now + timedelta(days=14)
        self.save(buffer_resume_utc=resume.isoformat())
        self.assertEqual(local_buffer_ready(self.now, self.ledger), (False, "buffer_rate_limit_hold"))
        self.assertTrue(local_buffer_ready(resume, self.ledger)[0])

    def test_absence_initializes_but_invalid_data_fail_closed(self):
        self.assertTrue(local_buffer_ready(self.now, self.ledger)[0])
        self.save()
        self.assertTrue(local_buffer_ready(self.now, self.ledger)[0])
        for bad in (None, {}, "", "2026-12-17T20:44:00", "tomorrow"):
            self.save(buffer_resume_utc=bad)
            self.assertEqual(local_buffer_ready(self.now, self.ledger), (False, "buffer_hold_unreadable"))
        self.ledger.write_text('broken')
        self.assertFalse(local_buffer_ready(self.now, self.ledger)[0])
        self.ledger.write_text('{"schema":"other"}')
        self.assertFalse(local_buffer_ready(self.now, self.ledger)[0])

    def test_workflow_gates_preflight_and_reservation_before_network(self):
        wf = Path(".github/workflows/gta6-editorial-autopilot-v137.yml").read_text()
        self.assertIn("ready=buffer_ready and (ordinary[0] or urgent[0])", wf)
        self.assertLess(wf.index("local_buffer_ready(now)"), wf.index("python editorial_autopilot_v137.py --mode reserve"))
        self.assertEqual(wf.count("steps.cadence.outputs.ready == 'true'"), 1)


if __name__ == "__main__":
    unittest.main()
