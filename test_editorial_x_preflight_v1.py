from copy import deepcopy
from datetime import datetime
import hashlib
import json
from pathlib import Path
import subprocess
import sys
import tempfile
import unittest
from unittest.mock import patch

import editorial_x_preflight_v1 as pre


IDENT = "game-guide"
AS_OF = datetime.fromisoformat("2026-12-16T10:00:00+00:00")
PAGE = pre.article_url(IDENT)
HASH = "a" * 64
SOURCE = "https://www.playstation.com/example/"
X_PERMALINK = "https://x.com/xFederiko11/status/1234567890"
HOLD = "2026-12-17T20:44:21.221206+00:00"
PRIVATE_TEXT = "PRIVATE_PAYLOAD_TOKEN_OR_COPY"
PATH = Path(pre.__file__)


def row(ident=IDENT, *, text_only=False, source=SOURCE):
    return {
        "id": ident, "kind": "evergreen", "status": "Community", "published": "2026-12-08",
        "sources": [{"url": source, "evidence": PRIVATE_TEXT}],
        "title": PRIVATE_TEXT, "cover": None if text_only else {
            "sha256": HASH, "kind": "original_illustration", "review_by": "2026-12-16",
        },
    }


def event(item):
    return {
        "id": item["id"], "state": "PUBLISHED_SITE", "url": pre.article_url(item["id"]),
        "cover_sha256": (item["cover"] or {}).get("sha256"), "revision": pre.digest(item),
        "first_verified_at": "2026-12-08T14:00:00+01:00",
    }


def review(item):
    raw = {key: value for key, value in item.items() if key != "published"}
    return {
        "id": item["id"], "channels": ["site", "x"], "reviewed_on": "2026-12-08",
        "valid_through": "2026-12-16", "copy": PRIVATE_TEXT,
        "cover_sha256": (item["cover"] or {}).get("sha256"), "article_sha256": pre.digest(raw),
    }


class OfflinePreflight(unittest.TestCase):
    def setUp(self):
        item = row()
        self.inputs = {
            "releases": [item],
            "site_ledger": {"schema": "botx-publication-events-v1", "events": {"e": event(item)}},
            "social_reviews": {"schema": "daily-article-social-review-v1", "items": [review(item)]},
            "slot_state": {"schema": "editorial-buffer-slots-v1", "entries": {}, "pending": {},
                           "buffer_resume_utc": HOLD},
        }

    def run_audit(self, when=AS_OF):
        with patch("socket.socket", side_effect=AssertionError("network not allowed")):
            return pre.audit(when, **self.inputs)

    def only(self):
        return self.run_audit()["articles"][0]

    def test_dec16_snapshot_and_separate_resume_projection(self):
        initial = deepcopy(self.inputs)
        data = self.run_audit()
        current = data["articles"][0]
        self.assertEqual(self.inputs, initial)
        self.assertEqual(data["buffer_hold"], {"status": "BUFFER_RATE_LIMIT_HOLD", "resume_utc": HOLD})
        self.assertEqual(current["site"], "EXACT_PUBLIC_EVENT_IN_SNAPSHOT")
        self.assertEqual(current["social_review"], "SOCIAL_REVIEW_MATCHES_LIVE_CHECKS_NOT_RUN")
        self.assertEqual(current["social_review_at_recorded_resume"], "SOCIAL_REVIEW_EXPIRED")
        self.assertEqual(current["cover_review_at_recorded_resume"], "SITE_COVER_REVIEW_EXPIRED")
        self.assertEqual(current["delivery"], ["NO_MATCHING_DELIVERY_IN_INPUTS"])
        self.assertNotIn(PRIVATE_TEXT, json.dumps(data))
        self.assertNotIn(HASH, json.dumps(data))
        self.assertNotIn(SOURCE, json.dumps(data))

    def test_missing_ledger_and_baseline_are_distinct(self):
        self.inputs["site_ledger"]["events"] = {}
        self.assertEqual(self.only()["site"], "EXACT_PUBLIC_EVENT_MISSING")
        self.inputs["site_ledger"]["baseline_release_ids"] = [IDENT]
        self.assertEqual(self.only()["site"], "BASELINE_WITHOUT_EXACT_PUBLIC_EVENT")
        self.inputs["site_ledger"] = None
        self.assertEqual(self.only()["site"], "PUBLIC_LEDGER_UNAVAILABLE")

    def test_site_proof_requires_right_digest_cover_and_event_time(self):
        actual = self.inputs["site_ledger"]["events"]["e"]
        for field, value in (("revision", "other"), ("url", PAGE[:-1]), ("cover_sha256", None),
                             ("first_verified_at", "2026-12-18T10:00:00Z"),
                             ("first_verified_at", "2026-12-08T14:00:00")):
            with self.subTest(field=field, value=value):
                self.inputs["site_ledger"]["events"]["e"] = {**actual, field: value}
                self.assertEqual(self.only()["site"], "EXACT_PUBLIC_EVENT_MISSING")

    def test_exact_text_only_proof_with_youtube_is_not_standard_route(self):
        article = row(text_only=True, source="https://youtu.be/QmzQbhdCLwI")
        self.inputs["releases"] = [article]
        self.inputs["social_reviews"]["items"] = [review(article)]
        self.inputs["site_ledger"]["events"]["e"] = event(article)
        item = self.only()
        self.assertEqual(item["site"], "EXACT_PUBLIC_EVENT_IN_SNAPSHOT")
        self.assertEqual(item["cover_review"], "TEXT_ONLY_NO_COVER_REVIEW")
        self.assertEqual(item["source_route"], ["COMMUNITY_YOUTUBE_UNSUPPORTED"])
        self.assertEqual(item["social_review"], "SOCIAL_REVIEW_MATCHES_LIVE_CHECKS_NOT_RUN")
        del self.inputs["site_ledger"]["events"]["e"]["cover_sha256"]
        self.assertEqual(self.only()["site"], "EXACT_PUBLIC_EVENT_MISSING")

    def test_standard_hints_allow_only_two_exact_xbox_wire_paths(self):
        article = self.inputs["releases"][0]
        url = sorted(pre.XBOX_WIRE_PROOFS)[0]
        article["sources"] = [{"url": url}]
        self.assertEqual(self.only()["source_route"], ["STANDARD_SOURCE_HOSTS_ONLY_NOT_LIVE_VERIFIED"])
        article["sources"].extend([{"url": url + "?extra=1"}, {"url": "https://user:pw@youtube.com/x"}])
        self.assertEqual(self.only()["source_route"],
                         ["SOURCE_OUTSIDE_STANDARD_ALLOWLIST", "SOURCE_URL_INVALID"])

    def test_matching_review_is_independent_of_cover_editorial_review_by_date(self):
        self.inputs["social_reviews"]["items"][0]["valid_through"] = "2026-12-22"
        item = self.only()
        self.assertEqual(item["cover_review_at_recorded_resume"], "SITE_COVER_REVIEW_EXPIRED")
        self.assertEqual(item["social_review_at_recorded_resume"], "SOCIAL_REVIEW_MATCHES_LIVE_CHECKS_NOT_RUN")
        self.inputs["social_reviews"]["items"][0]["cover_sha256"] = None
        self.assertEqual(self.only()["social_review"], "SOCIAL_REVIEW_REVISION_OR_SCOPE_MISMATCH")
        self.inputs["social_reviews"]["items"] = []
        self.assertEqual(self.only()["social_review"], "SOCIAL_REVIEW_MISSING")
        self.inputs["social_reviews"] = {"schema": "not-the-registry"}
        self.assertEqual(self.only()["social_review"], "SOCIAL_REVIEW_REGISTRY_UNAVAILABLE")

    def test_pause_unknown_is_not_elapsed_and_rome_calendar_is_used(self):
        self.inputs["slot_state"]["buffer_resume_utc"] = "2026-12-17T20:44:00"
        self.assertEqual(self.run_audit()["buffer_hold"]["status"], "BUFFER_HOLD_UNKNOWN")
        self.inputs["slot_state"]["buffer_resume_utc"] = HOLD
        at_rome_dec17 = datetime.fromisoformat("2026-12-16T23:30:00+00:00")
        self.assertEqual(self.run_audit(at_rome_dec17)["articles"][0]["social_review"], "SOCIAL_REVIEW_EXPIRED")
        elapsed = self.run_audit(datetime.fromisoformat(HOLD))
        self.assertEqual(elapsed["buffer_hold"]["status"], "RECORDED_HOLD_ELAPSED")
        self.assertNotIn("social_review_at_recorded_resume", elapsed["articles"][0])

    def test_delivery_never_calls_scheduled_sent_or_rejected_retryable(self):
        entry = {"url": PAGE, "status": "uncertain", "buffer_id": PRIVATE_TEXT}
        self.inputs["slot_state"]["entries"][IDENT] = entry
        self.assertEqual(self.only()["delivery"], ["UNCERTAIN_OR_ATTEMPTED_RECORD_DO_NOT_RETRY"])
        entry.update(status="scheduled", buffer_status="scheduled",
                     queue_confirmed_utc="2026-12-02T10:00:00Z")
        self.assertEqual(self.only()["delivery"], ["SCHEDULED_IN_SNAPSHOT_NOT_LIVE"])
        entry.update(status="rejected")
        self.assertEqual(self.only()["delivery"], ["REJECTED_RECORD_DO_NOT_RETRY"])
        entry.update(status="sent")
        self.assertEqual(self.only()["delivery"], ["UNCERTAIN_OR_ATTEMPTED_RECORD_DO_NOT_RETRY"])
        entry["receipt"] = {"outcome": "sent_receipt", "sent_at": "2026-12-02T10:00:00Z"}
        self.assertEqual(self.only()["delivery"], ["BUFFER_SENT_RECEIPT_IN_SNAPSHOT"])
        entry.update(permalink=X_PERMALINK, public_x_independently_checked=True)
        self.assertEqual(self.only()["delivery"], ["PUBLIC_X_VERIFIED_IN_SNAPSHOT"])
        entry["receipt"]["buffer_id"] = "mismatched-id"
        self.assertEqual(self.only()["delivery"], ["UNCERTAIN_OR_ATTEMPTED_RECORD_DO_NOT_RETRY"])
        entry["url"] = pre.article_url("different-article")
        self.assertEqual(self.only()["delivery"], ["SLOT_KEY_CLAIMED_WITHOUT_MATCHING_URL_DO_NOT_RETRY"])

    def test_permalink_snapshot_is_not_independent_public_x_or_a_live_queue(self):
        self.inputs["x_permalinks"] = {"schema": "verified-buffer-x-permalinks-v1", "posts": [{
            "verified_by": pre.PERMALINK_PROOF, "article_url": PAGE, "x_url": X_PERMALINK,
            "sent_at": "2026-12-10T10:00:00Z"}]}
        self.assertEqual(self.only()["delivery"], ["BUFFER_SENT_PERMALINK_IN_SNAPSHOT_NOT_INDEPENDENT_X_CHECK"])
        self.assertNotIn(X_PERMALINK, json.dumps(self.only()))

    def test_stored_prior_hold_and_asset_match_not_same_article_delivery(self):
        self.inputs["slot_state"]["pending"][IDENT] = {"reason": "evergreen_unresolved_delivery"}
        self.inputs["histories"] = [{"entries": {"k": {
            "url": pre.article_url("other-article"), "cover_sha256": HASH, "status": "sent",
        }}}]
        self.assertEqual(self.only()["notes"], ["PREVIOUS_EVERGREEN_UNRESOLVED_RECORDED",
                                                 "SAME_COVER_CLAIMED_BY_OTHER_RECORD_IN_INPUTS"])
        self.assertEqual(self.only()["delivery"], ["NO_MATCHING_DELIVERY_IN_INPUTS"])

    def test_bad_rows_do_not_emit_a_secret_or_invalid_id(self):
        self.inputs["releases"].append({"id": "secret=PRIVATE_PAYLOAD_TOKEN_OR_COPY"})
        output = self.run_audit()
        self.assertEqual(output["input_status"]["releases"], "UNAVAILABLE_OR_INVALID")
        self.assertEqual(output["articles"][0]["notes"], ["DAILY_RELEASE_LIST_UNAVAILABLE"])
        self.assertNotIn(PRIVATE_TEXT, json.dumps(output))

    def test_cli_writes_no_input_and_redacts_missing_path_or_bad_clock(self):
        with tempfile.TemporaryDirectory() as work:
            folder = Path(work)
            cmd = [sys.executable, "-B", str(PATH)]
            files = {}
            for k, body in self.inputs.items():
                target = folder / k
                target.write_text(json.dumps(body), encoding="utf-8")
                files[target] = hashlib.sha256(target.read_bytes()).digest()
                cmd += ["--" + k.replace("_", "-"), str(target)]
            p = subprocess.run(cmd + ["--as-of", AS_OF.isoformat()], check=True,
                               text=True, capture_output=True)
            out = json.loads(p.stdout)
            self.assertEqual(out["articles"][0]["site"], "EXACT_PUBLIC_EVENT_IN_SNAPSHOT")
            self.assertNotIn(PRIVATE_TEXT, p.stdout + p.stderr)
            for path, digest in files.items():
                self.assertEqual(hashlib.sha256(path.read_bytes()).digest(), digest)
            self.assertEqual(set(folder.iterdir()), set(files))
            p = subprocess.run(cmd + ["--as-of", PRIVATE_TEXT], text=True, capture_output=True)
            self.assertEqual(p.returncode, 2)
            self.assertNotIn(PRIVATE_TEXT, p.stdout + p.stderr)
            (folder / "site_ledger").write_text('{"schema":"botx-publication-events-v1",'
                                                '"events":{}, "events":{}}', encoding="utf-8")
            p = subprocess.run(cmd + ["--as-of", AS_OF.isoformat()], check=True,
                               text=True, capture_output=True)
            self.assertEqual(json.loads(p.stdout)["articles"][0]["site"], "PUBLIC_LEDGER_UNAVAILABLE")


if __name__ == "__main__":
    unittest.main()
