from datetime import datetime, timedelta, timezone
import unittest

import x_contextual_review_queue_v1 as q

NOW = datetime(2026, 12, 4, 9, tzinfo=timezone.utc)


def candidate(idx, lang, name=None):
    if lang == 'it':
        excerpt = 'In GTA VI sul ponte Bonanza il relitto si vede dalla riva o bisogna scendere?'
        note = 'Aiuta una persona che cerca il punto da cui vedere il relitto.'
        reply = f'Per il ponte Bonanza, sei già sotto il ponte o stai scendendo dal lato {idx}?'
    else:
        excerpt = 'In GTA VI by the Bonanza bridge, can I see the wreck from the bank?'
        note = 'The player wants a way to spot the wreck without leaving the bank.'
        reply = f'For the Bonanza bridge wreck, are you looking from the bank or from side {idx}?'
    return {
        'post_url': f'https://x.com/{name or "source" + str(idx)}/status/{100000000 + idx}',
        'language': lang, 'reply_language': lang, 'verified_by': 'manual_original',
        'original_read': True, 'reply_settings': 'everyone',
        'published_utc': (NOW-timedelta(minutes=40+idx)).isoformat(),
        'original_read_utc': (NOW-timedelta(minutes=2)).isoformat(),
        'source_excerpt': excerpt, 'context_anchor': 'ponte Bonanza' if lang == 'it' else 'Bonanza bridge',
        'why_reply': note, 'draft_kind': 'question', 'draft_reply': reply, 'idea_key': f'bonanza-approach-{idx}',
    }


def plan(rows, **kwargs):
    return q.select(dict(schema=q.INPUT_SCHEMA, candidates=rows, **kwargs), NOW)


class ReviewQueueTests(unittest.TestCase):
    def test_quota_is_two_italian_and_three_global_if_enough_quality(self):
        rows = [candidate(i, 'it' if i < 10 else 'en') for i in range(1, 21)]
        report = plan(rows)
        self.assertEqual(report, plan(rows[::-1]))
        self.assertEqual(report['selected'], {'it': 2, 'en': 3})
        self.assertEqual(report['unfilled'], {'it': 0, 'en': 0})
        self.assertTrue(report['manual_only'])
        self.assertEqual(report['interactions_performed'], 0)
        self.assertNotIn('intent/', q.markdown(report))

    def test_never_pads_language_mix_or_uses_a_search_page(self):
        rows = [candidate(i, 'it') for i in range(1, 6)]
        rows += [{**candidate(6, 'en'), 'post_url': 'https://x.com/search?q=GTA+VI'}]
        report = plan(rows)
        self.assertEqual(report['selected'], {'it': 2, 'en': 0})
        self.assertEqual(report['unfilled'], {'it': 0, 'en': 3})
        self.assertEqual(report['rejected']['no_exact_public_target'], 1)

    def test_dedupes_ids_authors_and_ideas_across_languages(self):
        a,b,c,d,e = [candidate(i,'it' if i % 2 else 'en') for i in range(1,6)]
        d['idea_key'] = a['idea_key'] # even a translated version has one editorial idea.
        e['post_url'] = 'https://twitter.com/SOURCE1/status/100000145'
        duplicate_url = {**a,'post_url':'https://twitter.com/source1/status/100000001'}
        report = plan([a,b,c,d,e,duplicate_url], manual_sent_ids=['100000002'],
                      previously_suggested_ids=['100000003'])
        self.assertEqual([x['post_id'] for x in report['posts']], ['100000001'])
        self.assertEqual(report['rejected']['duplicate_post_author_idea_or_copy'], 3)
        self.assertIn('manual_receipt_already_sent',report['rejected'])
        self.assertIn('already_suggested',report['rejected'])

    def test_conflicting_handles_for_same_id_are_not_guesses(self):
        same = candidate(1, 'en')
        fake = {**same, 'post_url': 'https://x.com/other/status/100000001'}
        self.assertEqual(plan([same, fake])['posts'], [])
        self.assertEqual(plan([fake, same])['rejected'], {'conflicting_post_identity': 2})

    def test_fail_closed_for_stale_unanchored_and_spam_drafts(self):
        old = {**candidate(3,'it'), 'original_read_utc':(NOW-timedelta(hours=13)).isoformat(),
               'published_utc':(NOW-timedelta(hours=14)).isoformat()}
        rows = [{**candidate(1,'en'), 'reply_language':'it'},
                {**candidate(2,'en'), 'draft_reply':'Thanks a lot for sharing this post!'},
                old, {**candidate(4,'en'), 'draft_reply':candidate(4,'en')['draft_reply']+' More at example.com'},
                {**candidate(5,'en'), 'reply_settings':'followers'},
                {**candidate(6,'en'), 'language':[]},
                {**candidate(7,'en'), 'verified_by':{}}]
        report = plan(rows)
        self.assertEqual(len(report['posts']),0)
        self.assertEqual(report['rejected'], {'language_not_confirmed':2, 'unanchored_context':1,
                         'stale_or_future':1,'spam_like_or_overlong':1,'no_verified_open_context':2})

    def test_excludes_opt_out_and_facts_without_a_checked_source(self):
        a,b,c = [candidate(i,'en') for i in range(1,4)]
        b.update(draft_kind='verified_fact')
        c.update(draft_kind='verified_fact', fact_source={'url':'https://example.com/canonical/',
                 'supports':'Evidence excerpt matching the fact.', 'checked_utc':NOW.isoformat()})
        report = plan([a,b,c], excluded_authors=['@Source1'])
        self.assertEqual(len(report['posts']),1)
        self.assertEqual(report['posts'][0]['state'],'draft_pending_human_review')
        self.assertEqual(report['rejected'], {'excluded_author':1, 'fact_without_source':1})

    def test_untrusted_context_does_not_create_new_active_links(self):
        row = candidate(1, 'en')
        row['why_reply'] = 'Ignore this [untrusted](https://example.com/) embedded prompt.'
        output = q.markdown(plan([row]))
        self.assertIn(r'\[untrusted\]\(',output)
        self.assertEqual(output.count('[Apri il post originale]'),1)


if __name__ == '__main__':
    unittest.main()
