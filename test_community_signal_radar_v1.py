from datetime import datetime, timezone
from pathlib import Path
import copy
import json
import unittest

from community_signal_radar_v1 import build, render, score, source_key

NOW = datetime(2026, 12, 8, 11, 5, tzinfo=timezone.utc)
A = 'https://www.youtube.com/watch?v=7usvV8HY3DU'
B = 'https://www.reddit.com/r/GTAVI/comments/1yftu8x/description/'
DIGEST = {'schema': 'gta6-research-digest-v1', 'candidates': []}


def metric(url, kind, value, stamp=NOW.isoformat()):
    return {'kind': kind, 'url': url, 'value': value, 'observed_utc': stamp}


def row(url, author, origin, views=None):
    value = {'claim_id': 'garage', 'url': url, 'author_id': author, 'origin_id': origin,
             'first_hand': True, 'stance': 'supports'}
    if views is not None:
        value['audience'] = metric(url, 'views', views)
    return value


class CommunityRadar(unittest.TestCase):
    def setUp(self):
        self.topic = {'id': 'garage', 'claim': 'Si apre un garage.',
                      'reports': [row(A, 'a', 'test-a', 50), row(B, 'b', 'test-b')]}

    def status(self):
        return score(self.topic, DIGEST, NOW)['status']

    def test_exact_threshold_and_independent_pair(self):
        d = score(self.topic, DIGEST, NOW)
        self.assertEqual(d['status'], 'COMMUNITY')
        self.assertFalse(d['official'])
        self.assertFalse(d['auto_publish'])

    def test_same_author_origin_or_url_cannot_supply_second_testimony(self):
        for field in ('author_id', 'origin_id', 'url'):
            with self.subTest(field=field):
                t = copy.deepcopy(self.topic)
                t['reports'][1][field] = t['reports'][0][field]
                self.assertEqual(score(t, DIGEST, NOW)['status'], 'SEGNALAZIONE')

    def test_views_are_neither_summed_nor_taken_from_derivative_content(self):
        self.topic['reports'] = [row(A, 'a', 'test-a', 30), row(B, 'b', 'test-b', 30)]
        self.topic['reports'].append({**row('https://x.com/clip/status/1234567890', 'c', 'rerun', 500),
                                      'first_hand': False})
        self.assertEqual(self.status(), 'REVISIONE_METRICHE')

    def test_unrelated_high_reach_does_not_count_for_claim(self):
        self.topic['reports'][0]['claim_id'] = 'another'
        self.assertEqual(self.status(), 'SEGNALAZIONE')

    def test_unknown_stale_future_or_different_post_counters_do_not_count(self):
        for bad in ({'kind': 'votes'}, {'kind': ['likes']}, {'kind': 'interactions'},
                    {'count_type': 'estimated'},
                    {'observed_utc': '2026-11-29T11:00:00+00:00'},
                    {'observed_utc': '2026-12-09T11:00:00+00:00'}, {'url': B},
                    {'value': True}, {'value': '50'}, {'value': -1},
                    {'observed_utc': '2026-12-08T11:00:00'}):
            with self.subTest(bad=bad):
                t = copy.deepcopy(self.topic)
                t['reports'][0]['audience'].update(bad)
                result = score(t, DIGEST, NOW)
                self.assertEqual(result['status'], 'REVISIONE_METRICHE')
                self.assertIsNone(result['evidence'][0]['views'])
                self.assertEqual(result['evidence'][0]['metrics'], {})

    def test_alternative_thresholds_are_inclusive_and_two_digits(self):
        self.topic['reports'][0].pop('audience')
        for kind, floor in {'views': 50, 'reposts': 10, 'comments': 10, 'likes': 10}.items():
            for value, expected in ((floor - 1, 'REVISIONE_METRICHE'), (floor, 'COMMUNITY')):
                with self.subTest(kind=kind, value=value):
                    obs = metric(B, kind, value)
                    self.topic['reports'][1]['audience_metrics'] = [obs]
                    result = score(self.topic, DIGEST, NOW)
                    self.assertEqual(result['status'], expected)
                    self.assertEqual(result['audience_thresholds'], {'views': 50, 'interactions': 10})
                    if value < floor:
                        self.assertIsNone(result['qualifying_signal'])
                    elif kind == 'views':
                        self.assertEqual(result['qualifying_signal'], obs)
                    else:
                        self.assertEqual(result['qualifying_signal'],
                                         {**obs, 'kind': 'interactions', 'components': [obs],
                                          'count_type': 'at_least'})
                    self.assertFalse(result['official'])
                    self.assertFalse(result['auto_publish'])

    def test_a_sum_can_cross_the_threshold_on_one_original_without_unknown_zeros(self):
        report = self.topic['reports'][0]
        report['audience']['value'] = 49
        alias = 'https://youtu.be/7usvV8HY3DU?feature=shared'
        oldest = '2026-12-07T11:00:00+00:00'
        report['audience_metrics'] = [
            metric(alias, 'likes', 4, oldest),
            metric(A, 'comments', 6),
            metric(A, 'reposts', 200, '2026-11-29T11:00:00+00:00'),
        ]
        result = score(self.topic, DIGEST, NOW)
        self.assertEqual(result['status'], 'COMMUNITY')
        self.assertEqual(result['qualifying_signal'], {
            'kind': 'interactions', 'value': 10, 'url': A, 'observed_utc': oldest,
            'count_type': 'at_least', 'components': [metric(A, 'comments', 6),
                                                    metric(A, 'likes', 4, oldest)]})
        self.assertEqual(result['evidence'][0]['metrics']['likes']['url'], alias)
        self.assertEqual(result['evidence'][0]['views'], 49)
        self.assertNotIn('reposts', result['evidence'][0]['metrics'])

    def test_measured_zero_is_not_the_same_as_a_missing_metric(self):
        report = self.topic['reports'][0]
        report.pop('audience')
        report['audience_metrics'] = [metric(A, 'likes', 4), metric(A, 'comments', 6),
                                      metric(A, 'reposts', 0)]
        result = score(self.topic, DIGEST, NOW)
        self.assertEqual(result['status'], 'COMMUNITY')
        self.assertNotIn('count_type', result['qualifying_signal'])
        self.assertIn(metric(A, 'reposts', 0), result['qualifying_signal']['components'])

    def test_mixing_posts_or_adding_views_to_interactions_never_qualifies(self):
        self.topic['reports'][0]['audience']['value'] = 49
        self.topic['reports'][0]['audience_metrics'] = [metric(A, 'comments', 4),
                                                        metric(A, 'reposts', 5)]
        self.topic['reports'][1]['audience_metrics'] = [metric(B, 'views', 25), metric(B, 'likes', 6)]
        self.assertEqual(self.status(), 'REVISIONE_METRICHE')

    def test_newest_same_metric_replaces_old_not_other_kinds(self):
        report = self.topic['reports'][0]
        report['audience']['observed_utc'] = '2026-12-07T11:00:00+00:00'
        report['audience_metrics'] = [metric(A, 'views', 49), metric(A, 'likes', 10)]
        result = score(self.topic, DIGEST, NOW)
        self.assertEqual(result['qualifying_signal']['components'], [metric(A, 'likes', 10)])
        self.assertEqual(result['evidence'][0]['views'], 49)
        report['audience_metrics'].append(metric(A, 'likes', 9))
        # The previous 10 and current 9 are two observations of one counter, not 19.
        self.assertEqual(self.status(), 'REVISIONE_METRICHE')

    def test_reddit_comment_counter_cannot_borrow_its_thread_or_other_comment_counter(self):
        report = self.topic['reports'][1]
        report['url'] = B + 'a123/'
        self.topic['reports'][0].pop('audience')
        for foreign_url in (B, B + 'b456/'):
            with self.subTest(foreign_url=foreign_url):
                report['audience'] = metric(foreign_url, 'likes', 15)
                self.assertEqual(self.status(), 'REVISIONE_METRICHE')
        report['audience'] = metric(report['url'], 'likes', 15)
        self.assertEqual(self.status(), 'COMMUNITY')

    def test_high_metric_must_belong_to_one_source_of_the_independent_pair(self):
        self.topic['reports'][0].pop('audience')
        self.topic['reports'].append(row('https://x.com/clip/status/1234567890', 'a', 'test-b'))
        self.topic['reports'][2]['audience'] = metric(self.topic['reports'][2]['url'], 'comments', 100)
        result = score(self.topic, DIGEST, NOW)
        self.assertTrue(result['independent_pair'])
        self.assertEqual(result['status'], 'REVISIONE_METRICHE')

    def test_render_shows_policy_and_observed_signal(self):
        result = score(self.topic, DIGEST, NOW)
        output = render({'decisions': [result]})
        self.assertIn('50 visualizzazioni oppure 10 interazioni (repost + commenti + like)', output)
        self.assertIn('Soglia raggiunta: 50 visualizzazioni', output)

    def test_working_requires_scope_steps_and_verified_current_version(self):
        self.topic['reports'][0]['audience']['value'] = 1_000_000
        self.topic['reproduction'] = {'claim_id': 'garage', 'platform':'PS5',
                                      'evidence_url':A, 'steps':['Controlla la serranda'],
                                      'outcome':'reproduced','repeatable': True}
        self.assertEqual(self.status(), 'COMMUNITY')
        self.topic['reproduction'].update(version='930.087.001', current_version_verified=True)
        self.assertEqual(self.status(), 'WORKING_DA_REVISIONARE')
        self.topic['reproduction']['current_version_verified'] = False
        self.assertEqual(self.status(), 'COMMUNITY')

    def test_contradiction_goes_to_review(self):
        self.topic['reports'][1]['stance'] = 'contradicts'
        self.assertEqual(self.status(), 'RISCONTRI_CONTRASTANTI')

    def test_url_aliases(self):
        self.assertEqual(source_key(A), source_key('https://youtu.be/7usvV8HY3DU?feature=shared'))
        self.assertEqual(source_key(B), source_key('https://old.reddit.com/r/GTAVI/comments/1yftu8x/x/'))
        self.assertIsNone(source_key('https://youtube.com.evil.example/watch?v=7usvV8HY3DU'))

    def test_feed_title_only_adds_a_lead_never_a_second_report(self):
        self.topic['reports'].pop()
        self.topic['lead_terms'] = ['garage']
        digest = {**DIGEST, 'candidates': [{'title':'GTA 6 garage', 'url':B, 'views':5000}]}
        result = score(self.topic, digest, NOW)
        self.assertEqual(result['status'], 'SEGNALAZIONE')
        self.assertEqual(result['unreviewed_leads'], [B])

    def test_live_pilot_keeps_derivative_high_counter_out(self):
        p = json.loads(Path('data/community-signal-pilot-v1.json').read_text())
        d = build(p, DIGEST, NOW)['decisions'][0]
        self.assertEqual(d['status'], 'REVISIONE_METRICHE')
        self.assertTrue(d['independent_pair'])
        self.assertEqual([x['views'] for x in d['evidence']], [None,15])
        self.assertEqual(len(d['excluded']), 1)

    def test_southside_missing_post_is_separate_and_counts_visible_comments_as_a_minimum(self):
        pilot = json.loads(Path('data/community-signal-pilot-v1.json').read_text())
        decisions = build(pilot, DIGEST, NOW)['decisions']
        self.assertEqual(decisions[0]['status'], 'REVISIONE_METRICHE')
        symptom = next(item for item in decisions if item['topic_id'] == 'southside-post-1010-assente')
        self.assertEqual(symptom['status'], 'COMMUNITY')
        self.assertEqual(symptom['qualifying_signal']['value'], 10)
        self.assertEqual(symptom['qualifying_signal']['count_type'], 'at_least')
        self.assertEqual([x['kind'] for x in symptom['qualifying_signal']['components']], ['comments'])
        self.assertFalse(symptom['official'])
        self.assertFalse(symptom['auto_publish'])
        self.assertIn('Soglia raggiunta: almeno 10 commenti', render({'decisions': [symptom]}))
        after_expiry = datetime(2026, 12, 16, 11, tzinfo=timezone.utc)
        self.assertEqual(build(pilot, DIGEST, after_expiry)['decisions'][1]['status'],
                         'REVISIONE_METRICHE')

    def test_atom_counter_can_refresh_same_reviewed_video_only(self):
        self.topic['reports'][0]['audience']['value'] = 15
        self.topic['reports'][0]['audience']['observed_utc'] = '2026-12-07T11:00:00+00:00'
        vid = {'url': A, 'tier': 'specialist_video', 'audience': {
            'kind': 'views', 'value': 70, 'observed_utc': NOW.isoformat(),
            'url': A, 'origin': 'youtube_public_atom'}}
        digest = {**DIGEST, 'candidates': [vid]}
        self.assertEqual(score(self.topic, digest, NOW)['status'], 'COMMUNITY')
        forged = {**vid, 'audience': {**vid['audience'], 'kind': 'likes'}}
        self.assertEqual(score(self.topic, {**DIGEST, 'candidates': [forged]}, NOW)['status'],
                         'REVISIONE_METRICHE')
        self.topic['reports'].pop(1)
        self.assertEqual(score(self.topic, digest, NOW)['status'], 'SEGNALAZIONE')
