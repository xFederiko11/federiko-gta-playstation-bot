"""Network-free Buffer queue health audit tests."""
from datetime import datetime,timezone
from unittest.mock import Mock, patch
from pathlib import Path
from tempfile import TemporaryDirectory
import json
import unittest
import buffer_queue_health_v1 as h

NOW=datetime(2026,11,19,20,0,tzinfo=timezone.utc)


def payload(sent=1,scheduled=2,errors=0):
    def records(state,n):
        return {"edges":[{"node":{"id":"buffer-"+str(i),
                   "status":state,
                   "dueAt":"2026-11-19T20:00:00Z",
                   "externalLink":"https://x.com/xFederiko11/status/1234567890"
                                  if state=="sent" else None}} for i in range(n)]}
    return {"sent":records("sent",sent),
            "scheduled":records("scheduled",scheduled),
            "error":records("error",errors)}


class BufferQueueAuditTests(unittest.TestCase):
    def test_graphql_query_is_read_only_and_status_specific(self):
        self.assertIn("sent:posts(",h.POST_QUERY)
        self.assertIn("scheduled:posts(",h.POST_QUERY)
        self.assertIn("error:posts(",h.POST_QUERY)
        self.assertIn("organizationId:$orgId",h.POST_QUERY)
        self.assertNotIn("mutation",h.POST_QUERY.lower())
        self.assertNotIn("createPost",h.POST_QUERY)

    def test_summary_and_report_are_about_real_buffer_state(self):
        report=h.summarize(payload(),paused=True)
        self.assertEqual(len(report["sent"]),1)
        self.assertEqual(len(report["scheduled"]),2)
        self.assertEqual(report["scheduled"][0]["id"],"buffer-0")
        self.assertEqual(report["sent"][0]["id"],"buffer-0")
        self.assertEqual(len(report["error"]),0)
        self.assertTrue(report["is_queue_paused"])
        body=h.render(report,NOW)
        self.assertIn("Sent: 1",body)
        self.assertIn("Scheduled: 2",body)
        self.assertIn("Coda sospesa: sì",body)
        self.assertIn("Apri collegamento Buffer al post su X",body)
        self.assertIn("non invia, ritenta o rischedula post",body)
        self.assertNotIn("Buffer: 0 follower",body)

    def test_numeric_account_id_is_not_misrepresented_as_verified_public_x_link(self):
        data=h.summarize(payload(),paused=False)
        data["sent"][0]["externalLink"]="https://x.com/2122776704191995904/status/2123425658265104635"
        body=h.render(data,NOW)
        self.assertIn("handle non verificabile",body)
        self.assertNotIn("[Apri collegamento Buffer al post su X]",body)
        self.assertIsNone(h.verified_account_post_link(data["sent"][0]["externalLink"]))
        self.assertIsNone(h.verified_account_post_link("https://x.com.evil.test/xFederiko11/status/1234567890"))
        self.assertIsNone(h.verified_account_post_link("https://x.com/xFederiko11/status/1234567890?redirect=yes"))
        self.assertIsNone(h.verified_account_post_link("https://x.com/@xFederiko11/status/1234567890"))
        self.assertEqual(h.verified_account_post_link(
            "https://x.com/xFederiko11/status/1234567890"),
            "https://x.com/xFederiko11/status/1234567890")

    def test_actual_dispatch_and_image_states_are_not_inferred_from_due_time(self):
        data=payload(sent=3,scheduled=0)
        sent=[r["node"] for r in data["sent"]["edges"]]
        sent[0].update(sentAt="2026-11-19T19:00:00Z",assets=[{"mimeType":"image/jpeg","source":"https://example.com/photo.jpg"}],metadata=None)
        sent[1].update(sentAt="2026-11-18T23:30:00Z",assets=[],metadata={})
        sent[2].update(sentAt=None)
        report=h.summarize(data)
        days,missing=h.sent_sample_by_day(report["sent"],NOW)
        self.assertEqual(days[NOW.date()],{"sent":2,"image":1,"no_image":1,"unknown_image":0})
        self.assertEqual(missing,1)
        body=h.render(report,NOW)
        self.assertIn("| 2026-11-19 | 2 | 1 | 1 | 0 |",body)
        self.assertIn("non sulla timeline pubblica X",body)
        self.assertNotIn("https://example.com/photo.jpg",body)
        self.assertIn("Record Sent con orario assente",body)

    def test_thread_first_image_and_unknown_metadata(self):
        asset={"mimeType":"image/png","source":"https://example.com/a.png"}
        self.assertIs(h.observed_image({"assets":[],"metadata":{"thread":[{"assets":[asset]}]}}),True)
        self.assertIsNone(h.observed_image({"assets":[]}))
        self.assertIs(h.observed_image({"assets":[],"metadata":None}),False)
        self.assertIs(h.observed_image({"assets":[],"metadata":{"thread":[{"assets":[]},{"assets":[asset]}]}}),False)
        self.assertIn("sentAt",h.POST_QUERY)
        self.assertIn("mimeType",h.POST_QUERY)

    def test_photo_readiness_is_independent_of_buffer_sent(self):
        from unittest.mock import patch
        with patch("photo_rights_v1.load",return_value={}):
            self.assertEqual(h.photo_readiness(),(0,0))
            self.assertIn("Allegati fotografici bloccati",h.render_photo_readiness())
            report=h.render_photo_readiness()
            self.assertIn("source_link_only non autorizza la pubblicazione",report)
            self.assertIn("official_video_link",report)
            self.assertIn("una tantum",report)
            self.assertNotIn("source_link_only / official_video_link",report)
        with patch("photo_rights_v1.load",return_value={("https://example.org/a/","official_game_photo","a"*64):{}}):
            self.assertEqual(h.photo_readiness(),(1,1))
            self.assertIn("non sono post pronti",h.render_photo_readiness())
            self.assertNotIn("example.org",h.render_photo_readiness())
            self.assertIn("source_link_only non autorizza la pubblicazione",h.render_photo_readiness())

    def test_queue_audit_does_not_consume_buffer_quota_on_push(self):
        from pathlib import Path
        workflow=(Path(__file__).parent/".github/workflows/gta6-buffer-queue-health-v1.yml").read_text(encoding="utf-8")
        self.assertIn("27 22 * * 0,2-6",workflow)
        self.assertIn("27 22 * * 1",workflow)
        self.assertIn("timezone: Europe/Rome",workflow)
        self.assertEqual(workflow.count("if: (github.event_name == 'schedule' || github.event_name == 'workflow_dispatch')"),4)
        self.assertNotIn("if: github.event_name != 'pull_request'",workflow)

    def _nightly_client(self):
        from buffer_insights_probe_v1 import POST_METRICS
        fake = Mock()
        fake.channel_id = "chan"
        fake.verify_destination.return_value = {"service": "twitter", "isQueuePaused": False}
        fake.list_channels.return_value = [{"id": "chan", "service": "twitter", "organization_id": "org"}]
        responses = {
            h.ORGANIZATIONS_QUERY: {"account": {"organizations": [{"id": "org"}]}},
            h.POST_QUERY: payload(),
            POST_METRICS: {"posts": {"edges": []}},
        }
        fake._graphql.side_effect = lambda query, variables: responses[query]
        return fake

    def test_nightly_reuses_verification_without_combining_fragile_queries(self):
        fake = self._nightly_client()
        with TemporaryDirectory() as tmp:
            queue, metrics = h.nightly_snapshots(NOW, client=fake, buffer_slot_ledger=Path(tmp)/"absent")
        self.assertEqual((queue["status"], metrics["status"]), ("ok", "not_reported"))
        fake.verify_destination.assert_called_once_with()
        fake.list_channels.assert_called_once_with(organization_id="org")
        self.assertEqual(fake._graphql.call_count, 3)

    def test_nightly_active_or_bad_hold_constructs_no_client(self):
        with TemporaryDirectory() as tmp:
            ledger = Path(tmp)/"slots.json"
            for raw, expected in ((json.dumps({"schema":"editorial-buffer-slots-v1",
                                 "buffer_resume_utc":"2026-12-17T20:44:21+00:00"}), "buffer_rate_limit_hold"),
                                  ("{", "buffer_hold_unreadable")):
                ledger.write_text(raw, encoding="utf-8")
                with patch.object(h, "BufferClient") as factory:
                    queue, metrics = h.nightly_snapshots(NOW, buffer_slot_ledger=ledger)
                self.assertEqual((queue["reason"], metrics["reason"]), (expected, expected))
                factory.assert_not_called()

    def test_nightly_stops_immediately_on_queue_http_429(self):
        fake = self._nightly_client()
        fake._graphql.side_effect = [
            {"account":{"organizations":[{"id":"org"}]}},
            h.BufferAPIError("limit", status=429),
        ]
        with TemporaryDirectory() as tmp:
            queue, metrics = h.nightly_snapshots(NOW, client=fake, buffer_slot_ledger=Path(tmp)/"absent")
        self.assertEqual((queue["reason"], metrics["reason"]), ("buffer_api_rate_limited",)*2)
        fake.list_channels.assert_not_called()
        self.assertEqual(fake._graphql.call_count, 2)

    def test_bad_metrics_never_invalidate_queue(self):
        fake = self._nightly_client()
        fake.list_channels.return_value = [{"id":"chan","service":"twitter","organization_id":"wrong"}]
        with TemporaryDirectory() as tmp:
            queue, metrics = h.nightly_snapshots(NOW, client=fake, buffer_slot_ledger=Path(tmp)/"absent")
        self.assertEqual((queue["status"],metrics["status"]), ("ok","unavailable"))
        self.assertEqual(fake._graphql.call_count, 2)

    def test_api_diagnostic_has_no_post_mutations(self):
        fake=Mock()
        fake.channel_id="real_channel_id"
        fake.verify_destination.return_value={"isQueuePaused":False}
        def graphql(query,params):
            if query == h.ORGANIZATIONS_QUERY:
                return {"account":{"organizations":[{"id":"org1"}]}}
            self.assertEqual(query,h.POST_QUERY)
            self.assertEqual(params,{"orgId":"org1","channelId":"real_channel_id"})
            return payload(sent=4,scheduled=3,errors=1)
        fake._graphql.side_effect=graphql
        data=h.snapshot(client=fake)
        self.assertEqual(data["status"],"ok")
        self.assertEqual(len(data["sent"]),4)
        self.assertEqual(len(data["scheduled"]),3)
        self.assertEqual(len(data["error"]),1)
        fake.verify_destination.assert_called_once()
        self.assertEqual(fake._graphql.call_count,2)

    def test_fail_closed_on_ambiguous_org_or_graphql_error(self):
        fake=Mock()
        fake.channel_id="real_channel_id"
        fake.verify_destination.return_value={}
        fake._graphql.return_value={"account":{"organizations":[]}}
        self.assertEqual(h.snapshot(client=fake)["status"],"unavailable")
        fake._graphql.return_value={"account":{"organizations":[{"id":"1"},{"id":"2"}]}}
        self.assertEqual(h.snapshot(client=fake)["status"],"unavailable")
        for bad in ({"sent":{"edges":[]}},{"sent":{"edges":[{"node":{"status":"wrong"}}]},
                   "scheduled":{"edges":[]},"error":{"edges":[]}}):
            with self.assertRaises(ValueError):
                h.summarize(bad)
        bad=payload()
        bad["scheduled"]["edges"][0]["node"]["id"]="invalid#internal"
        with self.assertRaises(ValueError):
            h.summarize(bad)
        self.assertIn("Dati Buffer non disponibili",h.render(
            {"status":"unavailable","reason":"BufferConfigurationError"},NOW))

if __name__=="__main__":
    unittest.main()
