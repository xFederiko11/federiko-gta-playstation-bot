import json
import sqlite3
import tempfile
import unittest
from unittest.mock import Mock, patch
from pathlib import Path
from patch_history_v1 import OFFICIAL_ARTICLE, parse_patch_records
import history

NOW="2026-11-25T20:00:00Z"
HTML="""<article><h1 data-testid="page-title">Grand Theft Auto VI Launch Updates (PS5 / XBOX Series X|S)</h1>
<p>Last Updated: November 25, 2026</p>
<h2>[November 25, 2026] - General</h2><ul><li>Fixed a synthetic test issue</li><li>Improved a synthetic test feature</li></ul>
<p>[November 23, 2026] - General</p><ul><li><p>Fixed a previous synthetic test issue</p></li></ul>
<h3>Still need help?</h3><ul><li>Contact support</li></ul></article>"""

class PatchHistoryTests(unittest.TestCase):
    def test_official_metadata_separates_dates_and_never_mirrors_notes(self):
        records=parse_patch_records(HTML,OFFICIAL_ARTICLE,NOW)
        self.assertEqual([r["occurred_at"] for r in records],["2026-11-23","2026-11-25"])
        self.assertEqual([r["metadata"]["entry_count"] for r in records],[1,2])
        self.assertNotIn("synthetic test issue",json.dumps(records))
        self.assertTrue(all(r["verification"]=="verified" and r["source_tier"]=="primary" for r in records))
        self.assertTrue(all(r.get("version") is None for r in records))

    def test_no_source_or_unknown_format_is_not_evidence(self):
        for raw,url in [(HTML,"https://example.com/patch"),(HTML.replace("Auto VI","Auto V"),OFFICIAL_ARTICLE),
                        (HTML.replace("November 25, 2026]","November 26, 2026]"),OFFICIAL_ARTICLE),
                        (HTML.replace("Improved a synthetic test feature","Unrecognized item"),OFFICIAL_ARTICLE),
                        ("<article>Access unavailable</article>",OFFICIAL_ARTICLE)]:
            self.assertEqual(parse_patch_records(raw,url,NOW),[])
        self.assertEqual(parse_patch_records(HTML,OFFICIAL_ARTICLE,"2026-11-25"),[])

    def test_persistent_identity_updates_revision_without_duplicate_day(self):
        db=sqlite3.connect(":memory:")
        first=parse_patch_records(HTML,OFFICIAL_ARTICLE,NOW)
        self.assertEqual(history.import_history(db,first),2)
        second=parse_patch_records(HTML.replace("Improved a synthetic test feature","Improved another synthetic test feature"),
                                   OFFICIAL_ARTICLE,"2026-11-25T21:00:00Z")
        self.assertEqual(history.import_history(db,second),0)
        with tempfile.TemporaryDirectory() as tmp:
            output=history.export_history(db,Path(tmp)/"history.json")
        self.assertEqual(len(output["records"]),2)
        recent=output["records"][-1]
        self.assertEqual(recent["metadata"]["content_sha256"],second[-1]["metadata"]["content_sha256"])
        self.assertNotEqual(recent["metadata"]["content_sha256"],first[-1]["metadata"]["content_sha256"])
        self.assertEqual(recent["first_observed_at"],NOW)
        self.assertEqual(recent["last_observed_at"],"2026-11-25T21:00:00Z")
        db.close()



STANDALONE_URL = ("https://support.rockstargames.com/articles/2Xfk96a8GyQSMKFrogTzNL/"
                  "gtavi-title-update-930-087-001-notes-ps5-xbox-series-x-or-s")
LATER = "2026-12-03T22:00:00Z"
STANDALONE_HTML = f"""<html><head><link rel="canonical" href="{STANDALONE_URL}"></head>
<body><article><h1 data-testid="page-title">GTAVI Title Update 930.087.001 Notes (PS5 / XBOX Series X|S)</h1>
<p>Last Updated: December 2, 2026</p>
<p><strong>[November 30, 2026]</strong></p><h2>Headline Fixes:</h2>
<ul><li>Made a synthetic test improvement.</li><li><p>Fixed a synthetic test issue:</p>
<ul><li>Detail about the issue.</li><li>Another detail.</li></ul></li></ul>
<h3>Still need help?</h3><ul><li>Contact support.</li></ul></article></body></html>"""


class StandalonePatchHistoryTests(unittest.TestCase):
    def test_exact_official_version_date_and_nested_detail(self):
        records = parse_patch_records(STANDALONE_HTML, STANDALONE_URL + "?pubDate=20261130", LATER)
        self.assertEqual(len(records), 1)
        record = records[0]
        self.assertEqual(record["version"], "930.087.001")
        self.assertEqual(record["occurred_at"], "2026-11-30")
        self.assertEqual(record["source_url"], STANDALONE_URL)
        self.assertEqual(record["metadata"]["platforms"], ["PS5", "Xbox Series X|S"])
        self.assertEqual(record["metadata"]["entry_count"], 2)
        self.assertEqual(record["metadata"]["detail_count"], 2)
        self.assertNotIn("Detail about the issue", json.dumps(record))
        self.assertIsNone(record.get("size_bytes"))

    def test_conflicting_title_url_date_and_naked_digest_fail_closed(self):
        cases = [
            (STANDALONE_HTML.replace("930.087.001", "930.087.002"), STANDALONE_URL),
            (STANDALONE_HTML.replace("PS5 / XBOX Series X|S", "PS4 / XBOX Series X|S"), STANDALONE_URL),
            (STANDALONE_HTML.replace("[November 30, 2026]", "[December 4, 2026]"), STANDALONE_URL),
            (STANDALONE_HTML.replace("[November 30, 2026]", "November 30, 2026"), STANDALONE_URL),
            (STANDALONE_HTML.replace(STANDALONE_URL, STANDALONE_URL.replace("2Xfk", "WRNG")), STANDALONE_URL),
            (STANDALONE_HTML, STANDALONE_URL.replace("support.rockstargames.com", "support.rockstargames.com.evil.example")),
            (STANDALONE_HTML, STANDALONE_URL + "?redirect=1"),
            (STANDALONE_HTML.replace("Made a synthetic test improvement.", "d41d8cd98f00b204e9800998ecf8427e"), STANDALONE_URL),
            (STANDALONE_HTML.replace("Headline Fixes:", "[December 2, 2026]"), STANDALONE_URL),
        ]
        for raw, url in cases:
            with self.subTest(url=url, body=raw[:90]):
                self.assertEqual(parse_patch_records(raw, url, LATER), [])

    def test_nested_amendment_changes_digest_not_history_identity(self):
        first = parse_patch_records(STANDALONE_HTML, STANDALONE_URL, LATER)
        second = parse_patch_records(STANDALONE_HTML.replace("Another detail.", "A revised detail."),
                                     STANDALONE_URL, "2026-12-03T23:00:00Z")
        self.assertNotEqual(first[0]["metadata"]["content_sha256"], second[0]["metadata"]["content_sha256"])
        with sqlite3.connect(":memory:") as db:
            self.assertEqual(history.import_history(db, first), 1)
            self.assertEqual(history.import_history(db, second), 0)

    def test_two_body_dates_preserve_prior_digest_and_export_both(self):
        new_section = """<p><strong>[December 8, 2026]</strong></p><h2>Headline Fixes:</h2>
<p>Fixed several synthetic mission issues, including:</p>
<ul><li>Example One: progression restored.</li><li>Example Two: objective restored.</li></ul>
<h2>General</h2><ul><li>Improved an autosave test.</li></ul>"""
        dated = STANDALONE_HTML.replace("<p><strong>[November 30", new_section + "<p><strong>[November 30", 1)
        now = "2026-12-08T12:00:00Z"
        first = parse_patch_records(STANDALONE_HTML, STANDALONE_URL, LATER)
        revised = parse_patch_records(dated, STANDALONE_URL, now)
        self.assertEqual([r["occurred_at"] for r in revised], ["2026-11-30", "2026-12-08"])
        self.assertEqual(revised[0]["metadata"], first[0]["metadata"])
        self.assertEqual(revised[1]["metadata"]["entry_count"], 2)
        self.assertEqual(revised[1]["metadata"]["detail_count"], 2)
        self.assertNotEqual(revised[0]["metadata"]["content_sha256"], revised[1]["metadata"]["content_sha256"])
        self.assertNotIn("Example One", json.dumps(revised))
        nested_revision = parse_patch_records(dated.replace("progression restored", "progression corrected"),
                                             STANDALONE_URL, now)
        self.assertEqual(revised[0], nested_revision[0])
        self.assertNotEqual(revised[1]["metadata"]["content_sha256"], nested_revision[1]["metadata"]["content_sha256"])
        with tempfile.TemporaryDirectory() as tmp, sqlite3.connect(":memory:") as db:
            self.assertEqual(history.import_history(db, first), 1)
            self.assertEqual(history.import_history(db, revised), 1)
            output = history.export_history(db, Path(tmp) / "history.json")
        self.assertEqual([r["occurred_at"] for r in output["records"]], ["2026-11-30", "2026-12-08"])
        self.assertEqual(output["records"][0]["first_observed_at"], LATER)
        self.assertEqual(output["records"][1]["first_observed_at"], now)

    def test_second_section_does_not_weaken_validation(self):
        for suffix in (
            "<h2>[November 30, 2026]</h2><ul><li>Fixed a duplicate section.</li></ul>",
            "<h2>[December 9, 2026]</h2><ul><li>Fixed a future section.</li></ul>",
            "<h2>[December 8, 2026]</h2>",
            "<h2>[December 8, 2026]</h2><ul><li>Unexpected format.</li></ul>",
            "<h2>[December 8, 2026]</h2><ul><li>Fixed an issue." + "<ul><li>details<ul><li>deep</li></ul></li></ul></li></ul>",
        ):
            with self.subTest(suffix=suffix):
                dated = STANDALONE_HTML.replace("<h3>Still need help?", suffix + "<h3>Still need help?")
                self.assertEqual(parse_patch_records(dated, STANDALONE_URL, "2026-12-08T12:00:00Z"), [])

    def test_collector_reuses_reads_and_keeps_launch_and_standalone_records(self):
        from sources import collect_links
        source = next(row for row in json.loads(Path("sources.free.json").read_text())["sources"]
                      if row["id"] == "support-gta6")
        listing = f'<a href="{OFFICIAL_ARTICLE}">GTA VI Launch Updates</a><a href="{STANDALONE_URL}">GTAVI Title Update</a>'
        with (patch("sources.get_html", side_effect=[listing, HTML, STANDALONE_HTML]) as fetch,
              patch("history.utc_now", return_value=LATER)):
            events, state = collect_links(source, {})
        self.assertEqual(events, []) # baseline, not a breaking/publishing event
        self.assertEqual(len(state["patch_history_records"]), 3)
        self.assertEqual(state["patch_history_records"][-1]["version"], "930.087.001")
        self.assertEqual(fetch.call_count, 3) # exactly listing plus the two article reads

    def test_exact_article_http_redirect_does_not_yield_evidence(self):
        from sources import get_html
        source = next(row for row in json.loads(Path("sources.free.json").read_text())["sources"]
                      if row["id"] == "support-gta6")
        response = Mock(status_code=302, url=STANDALONE_URL, text=STANDALONE_HTML)
        with patch("sources.requests.get", return_value=response) as request:
            with self.assertRaisesRegex(ValueError, "official patch article redirect"):
                get_html(source, STANDALONE_URL, source["article_selector"])
        self.assertFalse(request.call_args.kwargs["allow_redirects"])

class PartialSupportScanTests(unittest.TestCase):
    def setUp(self):
        from sources import load_config
        self.source = next(row for row in load_config("sources.free.json")["sources"]
                           if row["id"] == "support-gta6")
        self.listing = (f'<a href="{OFFICIAL_ARTICLE}">GTA VI Launch Updates</a>'
                        f'<a href="{STANDALONE_URL}">GTAVI Title Update</a>')

    def test_partial_read_retains_verified_sibling_and_retries_unread_link_at_regular_poll(self):
        from sources import collect_links
        from requests import HTTPError, Response
        unavailable = Response()
        unavailable.status_code = 503
        with (patch("sources.get_html", side_effect=[self.listing, HTML, HTTPError(response=unavailable),
                                                    self.listing, HTML, STANDALONE_HTML]) as fetch,
              patch("history.utc_now", return_value=LATER)):
            events, initial = collect_links(self.source, {})
            self.assertEqual(events, [])
            self.assertEqual(initial["partial_article_failures"], 1)
            self.assertEqual(len(initial["patch_history_records"]), 2)
            self.assertNotIn(STANDALONE_URL, initial["links"])
            self.assertTrue(initial["link_baseline_incomplete"])
            events, complete = collect_links(self.source, initial)
        self.assertEqual(events, [], "a recovered initial baseline is not breaking news")
        self.assertIn(STANDALONE_URL, complete["links"])
        self.assertNotIn("partial_article_failures", complete)
        self.assertNotIn("link_baseline_incomplete", complete)
        self.assertEqual(fetch.call_count, 6)

    def test_rate_limit_stops_sibling_reads_and_obeys_retry_after(self):
        from requests import HTTPError, Response
        from sources import poll
        limited = Response()
        limited.status_code = 429
        limited.headers["Retry-After"] = "3600"
        with sqlite3.connect(":memory:") as db:
            db.row_factory = sqlite3.Row
            with (patch("sources.get_html", side_effect=[self.listing, HTTPError(response=limited)]) as fetch,
                  patch("sources.time.time", return_value=100)):
                self.assertEqual(poll(db, {"sources": [self.source]}), 1)
            monitor = db.execute("SELECT * FROM monitors").fetchone()
        self.assertEqual(fetch.call_count, 2)
        self.assertEqual(monitor["next_due"], 3700)
        self.assertIsNone(monitor["last_success"])

    def test_polls_preserve_last_success_when_a_patch_claim_is_unverified(self):
        from sources import poll
        bad = STANDALONE_HTML.replace("930.087.001", "930.087.900")
        with sqlite3.connect(":memory:") as db:
            db.row_factory = sqlite3.Row
            with (patch("sources.get_html", side_effect=[self.listing, HTML, STANDALONE_HTML,
                                                        self.listing, HTML, bad]),
                  patch("history.utc_now", return_value=LATER),
                  patch("sources.time", Mock(time=Mock(side_effect=[100, 2000])))):
                self.assertEqual(poll(db, {"sources": [self.source]}), 0)
                self.assertEqual(poll(db, {"sources": [self.source]}), 1)
            monitor = db.execute("SELECT * FROM monitors").fetchone()
        self.assertEqual(monitor["last_success"], 100)
        self.assertEqual(monitor["last_error"], "rockstar_support_partial_articles:1")
        self.assertIn(STANDALONE_URL, json.loads(monitor["state_json"])["article_hashes"])


if __name__=="__main__":
    unittest.main()
