from datetime import datetime, timezone
from io import StringIO
from pathlib import Path
import contextlib
import json
from unittest import TestCase
from unittest.mock import patch

import next_articles_readiness_v1 as q

NOW = datetime(2026, 12, 4, 9, tzinfo=timezone.utc)
HOLD = "2026-12-17T20:44:21+00:00"


def article(ident):
    return {"id": ident, "title": ident.replace("-", " "), "kind": "evergreen",
            "cover": {"kind": "original_illustration", "sha256": q.digest(ident)}}


def review(row, until="2026-12-17"):
    url = q.OWNED_PREFIX + "editorial/media/" + row["id"] + ".jpg"
    return {"id": row["id"], "article_sha256": q.digest(row), "cover_sha256": row["cover"]["sha256"],
            "reviewed_on": "2026-12-02", "valid_through": until, "channels": ["site","x"],
            "rights": "Dichiarazione revisionata: asset originale, sito e social di proprietà.",
            "media_source": url, "renderer": q.OWNED_PREFIX + "editorial/render_support_cards_v1.py",
            "copy": "Una dritta verificata dentro l’articolo."}


def canonical(row):
    return q.BASE + "articoli/" + row["id"] + "/"


def event(row):
    return {"id": row["id"], "state": "PUBLISHED_SITE", "revision": q.digest(row),
            "cover_sha256": row["cover"]["sha256"], "url": canonical(row)}


def ledger(**overrides):
    return {"schema": "editorial-buffer-slots-v1", "entries": {}, "pending": {},
            "buffer_resume_utc": HOLD, **overrides}


def rowmap(report):
    return {row["id"]: row for row in report["rows"]}


class ReadinessTests(TestCase):
    def test_future_article_and_exact_public_event_stay_drafts(self):
        waiting, public = article("new-guide"), article("live-guide")
        released = {**public, "published":"2026-12-04"}
        report = q.build(NOW,[waiting, public],[released],[event(released)],
                         [review(waiting), review(public)],ledger(),[],[])
        self.assertEqual(["new-guide","live-guide"], [r["id"] for r in report["rows"]])
        rows = rowmap(report)
        self.assertEqual(rows["new-guide"]["stage"],"DRAFT_WAITING_SITE_PUBLIC_PROOF")
        self.assertEqual(rows["live-guide"]["stage"],"DRAFT_WAITING_BUFFER_HOLD")
        self.assertTrue(rows["live-guide"]["site_public_event"])
        self.assertIsNone(report["buffer_live_queue_count"])
        self.assertFalse(any("due_at" in row or "buffer_id" in row for row in rows.values()))
        self.assertIn("Nessuna prenotazione",q.markdown(report))

    def test_wrong_public_canonical_or_revision_is_not_evidence(self):
        guide = article("new-guide")
        release = {**guide, "published":"2026-12-04","release_slot":"2026-12-04T10:00:00+01:00"}
        bad = {**event(release), "url":q.BASE + "articoli/another/"}
        wrong_revision = {**event(release), "revision":q.digest(guide)}
        for candidate in (bad, wrong_revision):
            result = q.build(NOW,[guide],[release],[candidate],[review(guide)],ledger(),[],[])
            self.assertFalse(result["rows"][0]["site_public_event"])
            self.assertEqual(result["rows"][0]["stage"],"DRAFT_WAITING_SITE_PUBLIC_PROOF")

    def test_media_changes_or_expiry_with_hold_are_not_ready(self):
        old = article("old-guide")
        wrong = article("wrong-cover")
        bad = {**review(wrong), "cover_sha256":q.digest("wrong")}
        result = q.build(NOW,[old,wrong],[],[],[review(old,"2026-12-16"),bad],ledger(),[],[])
        rows = rowmap(result)
        self.assertEqual(rows["old-guide"]["stage"],"NEEDS_REVIEW_BEYOND_BUFFER_HOLD")
        self.assertEqual(rows["wrong-cover"]["stage"],"NEEDS_MATCHING_ARTICLE_AND_MEDIA_REVIEW")
        self.assertNotIn("draft_copy", rows["old-guide"])

    def test_already_attempted_manual_history_and_sent_do_not_recreate(self):
        lived, stale, pending, orphan = (article(name) for name in ("already-sent","attempted","pending","orphan"))
        st = ledger(entries={"already-sent":{"status":"sent"},"attempted":{"status":"attempted"}},
                    pending={"pending":{"reason":"evergreen_unresolved_delivery"}})
        rows = [lived, stale, pending, orphan]
        out = q.build(NOW, rows, [], [], [review(r) for r in rows], st, [], [], {canonical(orphan)})
        stages = {r["id"]:r["stage"] for r in out["rows"]}
        self.assertEqual(stages,{"already-sent":"SENT_NO_INDEPENDENT_X_PROOF","attempted":"ALREADY_RECORDED_DO_NOT_RECREATE",
                          "pending":"EXISTING_DELIVERY_HOLD","orphan":"STORED_SENT_WITH_X_LINK_DO_NOT_RECREATE"})
        self.assertEqual(out["existing_delivery_holds"],[{"id":"pending","reason":"evergreen_unresolved_delivery"}])
        self.assertNotIn("BUFFER_SCHEDULED",q.markdown(out))

    def test_natural_consumer_drops_orphan_new_article_not_reviewed_revision(self):
        orphan, good = article("orphan"), article("eligible")
        proposals = [review(orphan), review(good), {"id":"orphan-revision-2","publication_type":"substantial_update"}]
        with patch.object(q,"claimed_receipt_urls",return_value={canonical(orphan)}):
            self.assertEqual(q.filter_delivered_reviews(proposals,Path("."),NOW),proposals[1:])

    def test_only_exact_photo_review_can_make_a_future_draft(self):
        row = article("owned-photo")
        row["cover"]["kind"] = "approved_gameplay"
        sha = row["cover"]["sha256"]
        typed = {"url":canonical(row),"kind":"approved_gameplay","sha256":sha,
                 "scope":"site_and_social","review_status":"documented_reuse_reviewed"}
        for rights, stage in (([], "NEEDS_MATCHING_ARTICLE_AND_MEDIA_REVIEW"),
                               ([typed], "DRAFT_WAITING_SITE_PUBLIC_PROOF")):
            out = q.build(NOW,[row],[],[],[review(row)],ledger(),[],rights)
            self.assertEqual(out["rows"][0]["stage"],stage)

    def test_entrypoint_bad_public_access_does_not_infer_zero_inventory(self):
        with patch.object(q,"run",side_effect=OSError("public proof unavailable")), patch("sys.argv",["readiness"]), \
                contextlib.redirect_stdout(StringIO()) as stdout:
            q.main()
        val = json.loads(stdout.getvalue())
        self.assertFalse(val["data_available"])
        self.assertIsNone(val["buffer_live_queue_count"])
        self.assertIn("nessuna disponibilità dedotta",q.markdown(val))
