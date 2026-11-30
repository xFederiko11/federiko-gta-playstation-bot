"""Verify that X engagement numbers are never fabricated from Buffer receipts."""
from pathlib import Path
from datetime import datetime, timezone
import json
import tempfile
import unittest
import growth_metrics_v142 as m

class GrowthMetricTests(unittest.TestCase):
    def test_rome_calendar_and_reserved_states_do_not_invent_reach(self):
        with tempfile.TemporaryDirectory() as td:
            root=Path(td)
            (root/"editorial-autopilot-v137.json").write_text(json.dumps({"entries":{
                "p":{"reserved_utc":"2026-11-29T23:30:00+00:00","status":"reserved"}}}))
            summary=m.report(root,root/"missing.csv",now=datetime(2026,11,30,8,tzinfo=timezone.utc))
            window=summary["seven_day_metrics"]
            self.assertEqual(window["start"],"2026-11-24")
            self.assertEqual(window["end"],"2026-11-30")
            today=window["daily"][-1]
            self.assertEqual(today["reservations_by_status"],{"reserved":1})
            self.assertTrue(today["partial_day"])
            for row in window["daily"]:
                for field in (*m.POST_FIELDS,"followers","net_followers","engagement_rate_percent"):
                    self.assertIsNone(row[field])
            self.assertIsNone(window["rolling_7_days"]["impressions"])
            self.assertIn("non disponibile",m.seven_day_markdown(window))

    def test_partial_metrics_and_zero_impressions_never_produce_rate(self):
        self.assertEqual(m.engagement({"impressions":100,"likes":4,"replies":1,"reposts":0}),5)
        for values in ({"impressions":100,"likes":4,"replies":None,"reposts":0},
                       {"impressions":0,"likes":0,"replies":0,"reposts":0}):
            self.assertIsNone(m.engagement(values))

    def test_rolling_totals_require_every_day_and_do_not_average_rates(self):
        actual=[{"post_url":f"https://x.com/example/status/{i}","date":f"2026-11-{24+i}",
                 "impressions":100 if i else 1000,"likes":10,"replies":0,"reposts":0,
                 "link_clicks":0} for i in range(7)]
        now=datetime(2026,11,30,8,tzinfo=timezone.utc)
        window=m.seven_day_metrics(actual,[],now)
        self.assertEqual(window["rolling_7_days"]["impressions"],1600)
        self.assertEqual(window["rolling_7_days"]["engagement_rate_percent"],4.375)
        self.assertEqual(window["daily"][0]["link_clicks"],0)
        self.assertEqual(len(window["best_observed_posts_by_engagement_rate"]),3)
        incomplete=m.seven_day_metrics(actual[1:],[],now)
        self.assertIsNone(incomplete["daily"][0]["impressions"])
        self.assertIsNone(incomplete["rolling_7_days"]["impressions"])

    def test_duplicate_observations_rejected_to_prevent_double_count(self):
        with tempfile.TemporaryDirectory() as td:
            root=Path(td);csv=root/"x.csv"
            row="https://x.com/example/status/123,2026-11-30,100,1,0,0\n"
            csv.write_text("post_url,date,impressions,likes,replies,reposts\n"+row+row)
            with self.assertRaises(ValueError):m.report(root,csv)
            csv.write_text("post_url,date,impressions,likes,replies,reposts\n"+row+row.replace("2026-11-30","2026-11-29"))
            with self.assertRaises(ValueError):m.report(root,csv)

    def test_no_external_metrics_are_claimed_from_buffer_ledger(self):
        with tempfile.TemporaryDirectory() as td:
            root=Path(td)
            (root/"editorial-autopilot-v137.json").write_text(json.dumps({"entries":{
                "p":{"reserved_utc":"2026-11-18T12:00:00+00:00","status":"sent"}}}))
            summary=m.report(root,manual_path=root/"not-there.csv")
            self.assertEqual(summary["delivery_reservations"],1)
            self.assertFalse(summary["actual_x_metrics_available"])
            self.assertEqual(summary["x_metrics"],[])
            self.assertEqual(summary["by_status"]["sent"],1)
            self.assertIn("NOT X reach",summary["warning"])

    def test_manual_metrics_are_only_loaded_from_specific_x_urls(self):
        with tempfile.TemporaryDirectory() as td:
            root=Path(td)
            template=root/"x.csv"
            template.write_text("post_url,date,impressions,likes,reposts,replies,profile_visits,new_followers\n"
                                "https://x.com/example/status/123,2026-11-18,120,4,1,2,8,0\n"
                                "https://invalid.example/a,2026-11-18,999,999,,,,\n",encoding="utf-8")
            summary=m.report(root,manual_path=template)
            self.assertTrue(summary["actual_x_metrics_available"])
            self.assertEqual(len(summary["x_metrics"]),1)
            self.assertEqual(summary["x_metrics"][0]["impressions"],120)

if __name__=='__main__':
    unittest.main()
