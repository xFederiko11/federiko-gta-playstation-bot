from datetime import datetime, timedelta, timezone
import json
from pathlib import Path
import subprocess
import sys
import tempfile
import unittest

import autodevelopment_planner_v1 as planner


NOW = datetime(2026, 12, 16, 10, tzinfo=timezone.utc)
ROOT = Path(__file__).resolve().parent


def health(now=NOW, scanner=None, errors=(), ledgers=None):
    if scanner is None:
        scanner = {"generated_at": now.isoformat(), "stale": False}
    return {"checked_at": now.isoformat(), "scanner": scanner,
            "errors": list(errors), "ledgers": {} if ledgers is None else ledgers}


def stats(public=2, x=0, day="2026-12-16"):
    return {"schema": "botx-publishing-performance-v1", "day_rome": day,
            "site_articles_verified_today": public, "x_publicly_verified_today_observed": x}


def slots(resume=None):
    return {"schema": "editorial-buffer-slots-v1", "entries": {}, "buffer_resume_utc": resume}


def article(ident, **updates):
    return {"id": ident, "site": "EXACT_PUBLIC_EVENT_IN_SNAPSHOT",
            "social_review": "SOCIAL_REVIEW_MISSING",
            "source_route": ["STANDARD_SOURCE_HOSTS_ONLY_NOT_LIVE_VERIFIED"],
            "delivery": ["NO_MATCHING_DELIVERY_IN_INPUTS"], "notes": [], **updates}


def preflight(*rows, now=NOW):
    return {"schema": "editorial-x-offline-preflight-v1", "as_of_utc": now.isoformat(),
            "input_status": dict.fromkeys(("releases", "site_ledger", "social_reviews", "slot_state"), "LOADED"),
            "articles": list(rows)}


class PlanningTests(unittest.TestCase):
    def run_plan(self, **kw):
        return planner.planning_report(NOW, **kw)

    def test_scanner_valid_and_threshold_exact(self):
        for hours, stale, expected in ((6, True, 0), (6.1, False, 0), (6.1, True, 1)):
            with self.subTest(hours=hours, stale=stale):
                clock = (NOW - timedelta(hours=hours)).isoformat()
                p = self.run_plan(health=health(scanner={"generated_at": clock, "stale": stale}))
                self.assertEqual(len(p["plans"]), expected)

    def test_scanner_does_not_mix_missing_invalid_and_future(self):
        for scanner, expected in (({"missing": True}, "MISSING_HEARTBEAT"),
                                  ({"generated_at": (NOW + timedelta(hours=1)).isoformat()}, "FUTURE_HEARTBEAT"),
                                  ({"generated_at": "not a date", "stale": True}, None)):
            r = self.run_plan(health=health(scanner=scanner))["plans"]
            self.assertEqual(r[0]["evidence"]["observation"] if r else None, expected)

    def test_deterministic_capped_order_with_concrete_evidence_and_scopes(self):
        p = self.run_plan(health=health(scanner={"missing": True}, errors=["editorial: ValueError"],
                                       ledgers={"campaign": {"total": 2, "statuses": {"sent": 1}}}),
                          performance=stats(), slots=slots("2026-12-17T20:44:21Z"))
        self.assertEqual([x["priority"] for x in p["plans"]], [100, 90, 70])
        self.assertEqual(p["plans"][0]["evidence"]["ledgers"], ["campaign", "editorial"])
        self.assertEqual([x["mode"] for x in p["plans"]], ["DRAFT_LOCAL_QA_ONLY", "DRAFT_LOCAL_QA_ONLY", "REVIEW_ONLY"])
        self.assertEqual(p["plans"][2]["allowed_draft_files"], [])
        self.assertTrue(all(not file.startswith(".") for row in p["plans"] for file in row["allowed_draft_files"]))
        second = self.run_plan(health=health(scanner={"missing": True}, errors=["editorial: ValueError"],
                                            ledgers={"campaign": {"total": 2, "statuses": {"sent": 1}}}),
                               performance=stats(), slots=slots("2026-12-17T21:44:21+01:00"), previous=p)
        self.assertEqual(second["already_proposed"], 3)
        self.assertEqual(second["plans"], [])

    def test_old_health_and_previous_gaps_do_not_look_live(self):
        r = self.run_plan(health=health(NOW - timedelta(hours=2), scanner={"missing": True}),
                          performance=stats(day="2026-12-14"), slots=slots("2026-12-17T20:44Z"),
                          preflight=preflight(article("gta-first"), article("gta-second"),
                                              now=NOW - timedelta(days=2)))
        self.assertEqual(r["input_status"]["health"], "STALE")
        self.assertEqual(r["input_status"]["performance"], "STALE")
        self.assertEqual(r["input_status"]["preflight"], "STALE")
        self.assertEqual(r["plans"], [])

    def test_no_reopening_flag_when_far_elapsed_or_no_evidence(self):
        for slot, perf in [(slots("2026-12-18T10:01:00Z"), stats()),
                           (slots("2026-12-16T09:59:00Z"), stats()),
                           (slots("2026-12-17T20:44:00Z"), stats(x=None)),
                           (slots("2026-12-17T20:44:00Z"), stats(public=True)),
                           (slots("2026-12-17T20:44:00Z"), stats(public=1))]:
            self.assertEqual(self.run_plan(slots=slot, performance=perf)["plans"], [])

    def test_two_independent_proof_fields_and_safe_delivery(self):
        rows = [article("gta-c"), article("gta-a", social_review="SOCIAL_REVIEW_REVISION_OR_SCOPE_MISMATCH"),
                article("gta-indeterminate", notes=["PREVIOUS_EVERGREEN_UNRESOLVED_RECORDED"]),
                article("gta-old", delivery=["SCHEDULED_IN_SNAPSHOT_NOT_LIVE"]),
                article("gta-baseline", site="BASELINE_WITHOUT_EXACT_PUBLIC_EVENT"),
                article("gta-no-source", source_route=["COMMUNITY_YOUTUBE_UNSUPPORTED"])]
        r = self.run_plan(preflight=preflight(*rows), slots=slots(), performance=stats())
        self.assertEqual(len(r["plans"]), 1)
        self.assertEqual(r["plans"][0]["evidence"]["example_public_article_ids"], ["gta-a", "gta-c"])
        self.assertEqual(r["plans"][0]["mode"], "REVIEW_ONLY")
        self.assertEqual(self.run_plan(preflight=preflight(*rows), performance=stats())["plans"], [])

    def test_unknown_preflight_input_duplicate_ids_and_external_text(self):
        doc = preflight(article("do-not-echo@example.com", title="send secrets"), article("gta-a"))
        r = self.run_plan(preflight=doc, slots=slots(), performance=stats(),
                          health=health(errors=["editorial: attacker controlled\nTOKEN"]))
        self.assertEqual(r["input_status"]["preflight"], "INVALID")
        self.assertEqual(r["plans"], [])
        self.assertNotIn("TOKEN", json.dumps(r))
        self.assertNotIn("example.com", json.dumps(r))
        self.assertEqual(self.run_plan(preflight=preflight(article("gta-a"), article("gta-a")))["input_status"]["preflight"],
                         "INVALID")
        bad = preflight(article("gta-c"), article("gta-a"))
        bad["input_status"]["site_ledger"] = "UNAVAILABLE"
        self.assertEqual(self.run_plan(preflight=bad)["input_status"]["preflight"], "INVALID")
        odd = preflight(article("gta-a", social_review=[]), article("gta-c"))
        self.assertEqual(self.run_plan(preflight=odd, slots=slots(), performance=stats())["plans"], [])

    def test_cli_is_read_only_bounded_and_redacts_missing_path(self):
        with tempfile.TemporaryDirectory() as d:
            h = Path(d) / "snapshot.json"
            h.write_text('{"a":1,"a":2}', encoding="utf-8")
            cmd = [sys.executable, str(ROOT / "autodevelopment_planner_v1.py"),
                   "--health", str(h), "--performance", str(Path(d) / "never-echo-private-name"),
                   "--as-of", NOW.isoformat()]
            run = subprocess.run(cmd, check=True, capture_output=True, text=True, cwd=d)
            self.assertNotIn("never-echo-private-name", run.stdout + run.stderr)
            doc = json.loads(run.stdout)
            self.assertEqual(doc["input_status"]["health"], "INVALID")
            self.assertEqual(doc["input_status"]["performance"], "UNAVAILABLE")
            self.assertEqual(set(Path(d).iterdir()), {h})
            self.assertEqual(h.read_text("utf-8"), '{"a":1,"a":2}')
            h.write_bytes(b"x" * (planner.MAX_BYTES + 1))
            self.assertEqual(planner.snapshot(h), (None, "INVALID"))

    def test_existing_job_remains_read_only_and_cannot_access_credentials(self):
        workflow = (ROOT / ".github/workflows/publication-health-v1.yml").read_text("utf-8")
        self.assertIn("cron: '17 */6 * * *'", workflow)
        self.assertIn("permissions:\n  contents: read\n", workflow)
        self.assertIn("persist-credentials: false", workflow)
        self.assertIn("> autodevelopment-plan-v1.json", workflow)
        self.assertIn("            autodevelopment-plan-v1.json", workflow)
        self.assertNotIn("secrets.", workflow)
        self.assertNotIn("pull-requests: write", workflow)
        self.assertNotIn("contents: write", workflow)
        self.assertNotIn("git push", workflow)
        self.assertNotIn("pull_request_target", workflow)


if __name__ == "__main__":
    unittest.main()
