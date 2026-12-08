from datetime import date, datetime, timezone
from unittest import TestCase
from unittest.mock import patch

import requests
import launch_watch_v134 as watch
from official_newswire_fallback_v1 import parse_featured, review_notes


TODAY = date(2026, 12, 8)
GOOD = "/newswire/article/new123/official-gta-vi-news"


def card(url=GOOD, title="Grand Theft Auto VI: official news", published="December 8, 2026"):
    return f'<a href="{url}"><h4>{title}</h4><p>{published}</p></a>'


def page(*cards):
    return '<main><section><div><h5>Featured News</h5></div>' + "".join(cards) + '</section></main>'


class FeaturedFallbackTests(TestCase):
    def test_only_exact_game_and_official_article_hosts(self):
        html = page(card(), card('/newswire/article/other1', 'GTA Online: weekly news'),
                    card('/newswire/article/other2', 'Grand Theft Auto VII announced'),
                    card('https://www.rockstargames.com.example/newswire/article/abc123'),
                    card('https://name@www.rockstargames.com/newswire/article/abc123'),
                    card('https://www.rockstargames.com:444/newswire/article/abc123'))
        self.assertEqual([x.article_id for x in parse_featured(html)], ['new123'])

    def test_same_id_tracks_short_and_canonical_paths(self):
        rows = parse_featured(page(card(), card('/newswire/article/new123?tracking=1')))
        self.assertEqual(len(rows), 1)
        self.assertEqual(rows[0].date_label, TODAY)
        notes = review_notes(TODAY, ['https://www.rockstargames.com' + GOOD], fetch=lambda: page(card()))
        self.assertEqual(notes, ['featured_partial_coverage cards=1 review_only=0'])

    def test_malformed_date_ambiguous_date_and_changed_duplicate_fail_closed(self):
        self.assertEqual(parse_featured(page(card(published='November 31, 2026'))), ())
        self.assertEqual(parse_featured(page(card().replace('</p>', '</p><p>December 7, 2026</p>'))), ())
        self.assertEqual(parse_featured(page(card(), card(title='Grand Theft Auto VI: different'))), ())

    def test_missing_layout_not_reported_as_no_news(self):
        self.assertEqual(review_notes(TODAY, fetch=lambda: card()), ['featured_fallback_missing_or_unrecognized'])
        with patch('official_newswire_fallback_v1.fetch_featured', side_effect=requests.Timeout):
            self.assertEqual(review_notes(TODAY), ['featured_fallback_unavailable'])

    def test_stale_and_future_not_drafted(self):
        html = page(card(published='December 4, 2026'),
                    card('/newswire/article/future1', published='December 9, 2026'))
        self.assertEqual(review_notes(TODAY, fetch=lambda: html), ['featured_partial_coverage cards=2 review_only=0'])

    def test_failure_fallback_cannot_reserve_even_with_fresh_featured_card(self):
        with patch.object(watch, 'official_listing', side_effect=ValueError('shell')), \
             patch('official_newswire_fallback_v1.fetch_featured', return_value=page(card())):
            candidates, notes = watch.select(datetime(2026, 12, 8, 10, tzinfo=timezone.utc), {'posts': {}})
        self.assertEqual(candidates, [])
        self.assertIn('newswire_unavailable_nonfatal', notes)
        self.assertTrue(any(x.startswith('featured_review_only listed=2026-12-08') for x in notes))

    def test_working_primary_listing_never_fetches_fallback(self):
        with patch('official_newswire_fallback_v1.fetch_featured') as fetch:
            watch.select(datetime(2026, 12, 8, 10, tzinfo=timezone.utc), {'posts': {}}, listing=[])
        fetch.assert_not_called()


class BreakingWatchHoldTests(TestCase):
    def test_scheduled_reserve_checks_hold_after_reading_sources(self):
        with patch.object(watch, 'select', return_value=([{'id': 'new'}], [])) as select:
            # Give the existing log formatter a complete candidate.
            select.return_value[0][0].update(tier='OFFICIAL_ROCKSTAR', topic='rockstar-official', text='example')
            with patch.object(watch, 'ledger_load', return_value={'posts': {}}), \
                 patch.object(watch, 'local_buffer_ready', return_value=(False, 'buffer_rate_limit_hold')), \
                 patch.object(watch, 'reserve') as reserve:
                self.assertEqual(watch.main(['--mode', 'reserve']), 0)
                select.assert_called_once()
                reserve.assert_not_called()

    def test_late_hold_does_not_open_client_or_mutate_reservation(self):
        for reason in ('buffer_rate_limit_hold', 'buffer_hold_unreadable'):
            with self.subTest(reason=reason):
                ledger = {'posts': {'news': {'status': 'reserved', 'run_id': '42'}}}
                with patch.object(watch, 'local_buffer_ready', return_value=(False, reason)), \
                     patch.object(watch, 'ledger_save') as save, \
                     patch('buffer_publisher.BufferClient') as client:
                    self.assertEqual(watch.deliver(ledger, run_id='42', client_factory=client), 0)
                    client.assert_not_called()
                    save.assert_not_called()
                    self.assertEqual(ledger['posts']['news']['status'], 'reserved')
