"""Network-free tests of scheduled GTA VI bot workflow/Buffer health check."""
from datetime import datetime, timedelta, timezone
import unittest
import json
import requests
import sys
import tempfile
from pathlib import Path
from unittest.mock import patch
from bot_health_v1 import summarize_runs, buffer_health, assess, REQUIRED, summarize_sources, SOURCE_MAX_AGE_MINUTES

NOW = datetime(2026, 11, 19, 12, 0, tzinfo=timezone.utc)

def run(name, minutes_ago, conclusion="success", event="schedule"):
    at=(NOW - timedelta(minutes=minutes_ago)).isoformat()
    return {"name":name,"event":event,"status":"completed","conclusion":conclusion,
            "created_at":at,"html_url":"https://github.com/xFederiko11/federiko-gta-playstation-bot/actions/runs/12"}

def heartbeat():
    return {"schema_version": 1, "generated_at": NOW.isoformat(),
            "monitors": [{"id": ident, "last_success": NOW.timestamp() - 300,
                          "last_error": None} for ident in SOURCE_MAX_AGE_MINUTES]}


class BotHealthTests(unittest.TestCase):
    def test_source_failure_overrides_green_workflows_and_buffer(self):
        data = heartbeat()
        data["monitors"][0]["last_error"] = "ReadTimeout"
        result = assess([run(x, 60) for x in REQUIRED], "BUFFER_PREFLIGHT_OK", 0, NOW, data)
        self.assertEqual(result["overall"], "degraded")
        self.assertEqual(result["source_coverage"]["sources"][0]["reason"], "ReadTimeout")

    def test_stale_source_and_heartbeat_cannot_report_healthy(self):
        data = heartbeat()
        data["monitors"][0]["last_success"] = (NOW - timedelta(hours=5)).timestamp()
        self.assertEqual(summarize_sources(data, NOW)["status"], "degraded")
        data = heartbeat()
        data["generated_at"] = (NOW - timedelta(hours=3)).isoformat()
        self.assertEqual(summarize_sources(data, NOW)["reason"], "stale_heartbeat")

    def test_missing_duplicate_future_and_invalid_source_evidence(self):
        self.assertEqual(summarize_sources(None, NOW)["status"], "unknown")
        for modify in (
                lambda d: d["monitors"].pop(),
                lambda d: d["monitors"].append(d["monitors"][0]),
                lambda d: d["monitors"][0].update(last_success=float("nan")),
                lambda d: d.update(generated_at=(NOW + timedelta(hours=1)).isoformat())):
            data = heartbeat()
            modify(data)
            self.assertEqual(summarize_sources(data, NOW)["status"], "unknown")

    def test_legacy_ps4_is_not_required_and_raw_errors_are_not_exported(self):
        data = heartbeat()
        data["monitors"].append({"id": "system:PS4", "last_error": "old"})
        self.assertEqual(summarize_sources(data, NOW)["status"], "healthy")
        data["monitors"][0]["last_error"] = "token=secret"
        self.assertNotIn("secret", json.dumps(summarize_sources(data, NOW)))
        self.assertEqual(summarize_sources(data, NOW)["sources"][0]["reason"], "SourceError")

    def test_no_source_heartbeat_is_not_healthy(self):
        result = assess([run(x, 60) for x in REQUIRED], "BUFFER_PREFLIGHT_OK", 0, NOW)
        self.assertEqual(result["overall"], "unknown")


    def test_all_workflows_healthy_and_connected(self):
        rows=[run(x,60) for x in REQUIRED]
        check=assess(rows,"BUFFER_PREFLIGHT_OK account=@xFederiko11\nQUICK_TIPS_READY",0,NOW,heartbeat())
        self.assertEqual(check["overall"],"healthy")
        self.assertEqual(len(check["workflows"]),5)

    def test_failed_recent_workflow_overrides_past_success(self):
        rows=[run(x,60) for x in REQUIRED]
        rows += [run(REQUIRED[0],10,"failure")]
        check=assess(rows,"BUFFER_PREFLIGHT_OK\nQUICK_TIPS_READY",0,NOW)
        self.assertEqual(check["overall"],"degraded")
        self.assertEqual(check["workflows"][0]["conclusion"],"failure")

    def test_missing_stale_and_pr_runs_are_not_false_successes(self):
        rows=[run(REQUIRED[0],1,event="pull_request"),run(REQUIRED[0],48*60)]
        check=summarize_runs(rows,NOW)
        self.assertEqual(check[0]["health"],"stale")
        self.assertTrue(any(x["health"]=="unknown" for x in check[1:]))

    def test_editorial_push_qa_is_not_production_evidence(self):
        name="GTA VI - Editorial Autopilot v13.7"
        rows=[run(name,2,event="push"),run(name,60,"failure",event="schedule")]
        result=next(x for x in summarize_runs(rows,NOW) if x["name"]==name)
        self.assertEqual(result["health"],"degraded")
        rows=[run(name,2,event="push")]
        result=next(x for x in summarize_runs(rows,NOW) if x["name"]==name)
        self.assertEqual(result["health"],"unknown")

    def test_inactive_site_with_last_successful_deploy_is_not_stale(self):
        rows=[run(x,60) for x in REQUIRED[:-1]]
        rows.append(run("GTA 6 Italia - Website", 14*24*60, event="push"))
        result=assess(rows,"BUFFER_PREFLIGHT_OK\nQUICK_TIPS_READY",0,NOW,heartbeat())
        self.assertEqual(result["overall"],"healthy")

    def test_buffer_hold_report_preserves_source_and_workflow_checks(self):
        marker = "BUFFER_PREFLIGHT_RATE_LIMIT_HOLD; no Buffer requests; no posts created"
        report = assess([run(x, 60) for x in REQUIRED], marker, 4, NOW, heartbeat())
        self.assertEqual(report["buffer"], {"status": "degraded", "reason": "buffer_rate_limit_hold"})
        self.assertEqual(report["overall"], "degraded")
        self.assertEqual(report["source_coverage"]["status"], "healthy")
        self.assertTrue(report["workflows"])
        self.assertEqual(buffer_health(marker, 2)["reason"], "buffer_preflight_failed")
        self.assertEqual(buffer_health("BUFFER_PREFLIGHT_HOLD_UNREADABLE; no Buffer requests", 4)["reason"], "buffer_hold_unreadable")

    def test_buffer_read_only_status_never_claims_delivery(self):
        self.assertEqual(buffer_health("BUFFER_PREFLIGHT_OK\nQUICK_TIPS_PAUSED",0)["status"],"degraded")
        self.assertEqual(buffer_health("BUFFER_PREFLIGHT_FAILED",2)["status"],"degraded")
        self.assertEqual(buffer_health("",0)["status"],"unknown")
        self.assertEqual(buffer_health("BUFFER_PREFLIGHT_OK\nQUICK_TIPS_STATUS_UNKNOWN",0)["status"],"unknown")


    def test_github_api_outage_generates_persistent_health_report(self):
        from bot_health_v1 import main
        with tempfile.TemporaryDirectory() as root:
            d=Path(root)
            (d/"buffer.log").write_text("BUFFER_PREFLIGHT_OK\nQUICK_TIPS_READY",encoding="utf-8")
            (d/"buffer.exit").write_text("0",encoding="utf-8")
            report=d/"health.json"
            note=d/"health.md"
            args=["bot_health_v1.py","--buffer-log",str(d/"buffer.log"),
                  "--buffer-exit",str(d/"buffer.exit"),
                  "--output",str(report),"--issue-output",str(note)]
            with patch("sys.argv",args), patch("bot_health_v1.fetch_runs",
                                                side_effect=requests.ConnectionError("offline")):
                with self.assertRaises(SystemExit) as exit_status:
                    main()
            self.assertEqual(exit_status.exception.code,2)
            result=json.loads(report.read_text(encoding="utf-8"))
            self.assertEqual(result["overall"],"degraded")
            self.assertEqual(result["api_error"],"github_runs_api_ConnectionError")
            self.assertIn("GitHub API",note.read_text(encoding="utf-8"))

    def test_green_workflows_do_not_prove_delivery(self):
        from bot_health_v1 import apply_publication_evidence
        for status,expected in (("recent_owned_receipt","healthy"),
                                ("no_recent_owned_receipt","unknown"),
                                ("unavailable","unknown"),
                                ("unresolved_attempts","degraded")):
            check=assess([run(x,60) for x in REQUIRED],"BUFFER_PREFLIGHT_OK",0,NOW,heartbeat())
            result=apply_publication_evidence(check,{"status":status})
            self.assertEqual(result["overall"],expected)
            self.assertFalse(result["autonomy"]["full_editorial_target_verified"])
            self.assertFalse(result["autonomy"]["automatic_retry_uncertain_posts"])

    def test_owned_receipts_are_bounded_evidence_and_unresolved_attempts_alert(self):
        from bot_health_v1 import assess_publication_evidence
        with tempfile.TemporaryDirectory() as temp:
            root=Path(temp)
            receipt=root/"receipts.json"
            ledger=root/"editorial-autopilot-v137.json"
            self.assertEqual(assess_publication_evidence(NOW,root,receipt)["status"],"unavailable")
            now=datetime(2026,11,29,18,tzinfo=timezone.utc)
            receipt.write_text(json.dumps({"schema":"verified-buffer-x-permalinks-v1","posts":[{
                "buffer_id":"6afffbef738ce4635f9850a7",
                "article_url":"https://xfederiko11.github.io/gta-6/trofei/",
                "x_url":"https://x.com/xFederiko11/status/2123685579590139924",
                "sent_at":(now-timedelta(hours=26)).isoformat(),
                "verified_by":"Buffer sent Post.externalLink on verified @xFederiko11 channel"}]}))
            ledger.write_text('{"entries":{}}')
            result=assess_publication_evidence(now,root,receipt)
            self.assertEqual(result["status"],"no_recent_owned_receipt")
            ledger.write_text(json.dumps({"entries":{"pending":{"status":"uncertain",
                "reserved_utc":(now-timedelta(hours=1)).isoformat()}}}))
            self.assertEqual(assess_publication_evidence(now,root,receipt)["status"],"unresolved_attempts")

    def test_timezone_required(self):
        with self.assertRaises(ValueError):
            assess([],"BUFFER_PREFLIGHT_OK",0,datetime(2026,11,19,12))

if __name__=="__main__":
    unittest.main()
