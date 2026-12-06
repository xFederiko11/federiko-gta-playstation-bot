import json
import unittest
from datetime import timedelta

from ps5_editorial_review_v1 import BASELINE, COVERAGE, SONY, select

NOW = BASELINE + timedelta(hours=20)
VERSION = "26.08-14.41.00"
KEY = f"sony-system:PS5:{VERSION}"


def row(version=VERSION, first=BASELINE, last=NOW, **override):
    return {"game": "PlayStation", "platform": "PS5", "version": version, "metric_kind": "availability",
            "event_type": "system_software_available", "verification": "verified", "source_tier": "primary",
            "source_url": SONY, "first_observed_at": first.isoformat(), "last_observed_at": last.isoformat(), **override}


def report(*rows, entries=None, now=NOW):
    return select({"schema_version": 1, "records": list(rows)},
                  {"schema": "ps5-editorial-coverage-v1", "entries": entries or {}}, now)


class ReviewTests(unittest.TestCase):
    def test_duplicates_use_earliest_observation_and_same_key(self):
        actual = report(row(first=BASELINE + timedelta(hours=1)), row())
        self.assertEqual(actual["status"], "needs_editorial_review")
        self.assertEqual(actual["first_observed_utc"], BASELINE.isoformat())
        self.assertEqual(actual["key"], KEY)
        self.assertIsNone(actual["release_time"])
        self.assertEqual(report(row(last=NOW - timedelta(hours=1)))["key"], KEY)

    def test_verified_firmware_already_covered(self):
        known = "26.08-14.40.00"
        fixture = {"schema_version": 1, "records": [row(known, first=BASELINE - timedelta(days=3))]}
        result = select(fixture, json.loads(COVERAGE.read_text()), NOW)
        self.assertEqual(result["status"], "article_verified")
        self.assertEqual(result["key"], "sony-system:PS5:26.08-14.40.00")

    def test_reviewed_draft_suppresses_duplicate_but_wrong_article_does_not(self):
        existing = {KEY: {"status": "reviewed_draft", "url": "https://github.com/xFederiko11/gta-6/pull/42"}}
        self.assertEqual(report(row(), entries=existing)["status"], "reviewed_draft")
        existing[KEY]["status"] = "article_verified"
        self.assertEqual(report(row(), entries=existing)["status"], "needs_editorial_review")

    def test_filters_ps4_gta_untrusted_and_noncanonical_sources(self):
        self.assertEqual(report(row(platform="PS4"), row(game="GTA VI"), row(verification="unverified"),
                                row(source_url=SONY+"?ref=test"), row(version="14.04"),
                                row(last=NOW + timedelta(seconds=1)))["status"], "no_verified_signal")

    def test_prebaseline_observed_again_and_old_versions_are_not_repromoted(self):
        self.assertEqual(report(row(first=BASELINE - timedelta(seconds=1)), row())["status"],
                         "baseline_or_stale")
        self.assertEqual(report(row(), now=BASELINE + timedelta(days=4))["status"], "baseline_or_stale")

    def test_only_latest_current_version_and_no_fallback_to_already_replaced_version(self):
        previous = row("26.08-14.40.00", last=NOW-timedelta(seconds=1))
        self.assertEqual(report(previous, row())["key"], KEY)
        self.assertEqual(report(previous, row(), entries={KEY: {"status": "reviewed_draft",
                         "url": "https://github.com/xFederiko11/gta-6/pull/42"}})["status"],
                         "reviewed_draft")
