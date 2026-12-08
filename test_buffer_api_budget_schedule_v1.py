"""Network-free regression tests for Buffer API-budget scheduling.

Protect scarce quota while leaving separate official breaking-news scanning
and the 07:00-23:00 Europe/Rome editorial delivery policy unchanged.
"""
from pathlib import Path
import re
import unittest

ROOT = Path(__file__).parent / ".github" / "workflows"


def schedule_times(name):
    text = (ROOT / name).read_text(encoding="utf-8")
    crons = re.findall(r"(?m)^\s+- cron: '([^']+)'", text)
    return text, crons


class BufferApiBudgetScheduleTests(unittest.TestCase):
    def test_editorial_checks_frequently_but_skips_buffer_when_cadence_closed(self):
        text, expressions = schedule_times("gta6-editorial-autopilot-v137.yml")
        self.assertEqual(expressions, ["*/15 7-22 * * *"])
        self.assertIn("timezone: Europe/Rome",text)
        self.assertIn("vars.AUTO_PUBLISH == 'true'",text)
        self.assertLess(text.index("id: cadence"),text.index("python editorial_autopilot_v137.py --mode reserve"))
        self.assertNotIn("python buffer_status_summary_v151.py", text)
        self.assertEqual(text.count("steps.cadence.outputs.ready == 'true'"),1)

    def test_read_only_buffer_workflows_one_daily_scan_each(self):
        for name in (
            "gta6-x-permalinks-v1.yml",
            "gta6-bot-health-v1.yml",
        ):
            with self.subTest(name=name):
                text, expressions = schedule_times(name)
                self.assertEqual(len(expressions), 1)
                self.assertEqual(text.count("timezone: Europe/Rome"), 1)
                self.assertEqual(expressions[0].split()[2:], ["*", "*", "*"])

    def test_queue_stays_daily_without_daily_experimental_insights(self):
        text, expressions = schedule_times("gta6-buffer-queue-health-v1.yml")
        self.assertEqual(expressions, ["27 22 * * 0,2-6", "27 22 * * 1"])
        self.assertEqual(text.count("timezone: Europe/Rome"), 2)
        self.assertIn("AUDIT_INSIGHTS: ${{ github.event_name == 'workflow_dispatch' || github.event.schedule == '27 22 * * 1' }}", text)
        self.assertIn('if [[ "$AUDIT_INSIGHTS" == true ]]; then', text)
        self.assertIn("github.event_name != 'schedule' || github.event.schedule == '27 22 * * 1'", text)

    def test_urgent_news_monitor_still_separate(self):
        text, expressions = schedule_times("launch-watch-v134.yml")
        self.assertGreaterEqual(len(expressions), 1)
        self.assertIn("LAUNCH_WATCH_V134_AUTOPUBLISH", text)


if __name__ == "__main__":
    unittest.main()
