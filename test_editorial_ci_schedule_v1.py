from pathlib import Path
import unittest
class EditorialCIScheduleTests(unittest.TestCase):
    def test_push_and_pr_are_qa_only_and_night_slots_bounded(self):
        raw=Path(".github/workflows/gta6-editorial-autopilot-v137.yml").read_text(encoding="utf-8")
        self.assertNotIn("workflow_run:",raw)
        self.assertIn("- cron: '*/15 7-22 * * *'",raw)
        self.assertEqual(raw.count("- cron:"),1)
        self.assertIn("timezone: Europe/Rome",raw)
        self.assertIn("steps.cadence.outputs.ready == 'true'",raw)
        qa,production=raw.split("\n  editorial:\n",1)
        self.assertIn("if: github.event_name == 'pull_request' || github.event_name == 'push'",qa)
        self.assertNotIn("BUFFER_API_KEY",qa)
        self.assertNotIn("github.event_name == 'push'",production)
        self.assertIn("gta-v142-publication-global",raw)
        self.assertIn("cancel-in-progress: false",raw)
        self.assertNotIn("GTA6_REQUIRE_ALL_POST_PHOTOS: 'true'",production)
if __name__=="__main__":unittest.main()
