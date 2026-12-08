from datetime import datetime, timezone
from pathlib import Path
import copy
import json
import unittest

from community_signal_radar_v1 import build, score, source_key

NOW = datetime(2026, 12, 8, 11, tzinfo=timezone.utc)
A = 'https://www.youtube.com/watch?v=7usvV8HY3DU'
B = 'https://www.reddit.com/r/GTAVI/comments/1yftu8x/description/'
DIGEST = {'schema': 'gta6-research-digest-v1', 'candidates': []}


def row(url, author, origin, views=None):
    value = {'claim_id': 'garage', 'url': url, 'author_id': author, 'origin_id': origin,
             'first_hand': True, 'stance': 'supports'}
    if views is not None:
        value['audience'] = {'kind': 'views', 'url': url, 'value': views,
                             'observed_utc': NOW.isoformat()}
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

    def test_no_likes_stale_counter_or_count_from_a_different_url(self):
        for bad in ({'kind': 'likes'}, {'observed_utc': '2026-11-29T11:00:00+00:00'},
                    {'observed_utc': '2026-12-09T11:00:00+00:00'}, {'url':B}, {'value':True}):
            with self.subTest(bad=bad):
                t = copy.deepcopy(self.topic)
                t['reports'][0]['audience'].update(bad)
                result = score(t, DIGEST, NOW)
                self.assertEqual(result['status'], 'REVISIONE_METRICHE')
                self.assertIsNone(result['evidence'][0]['views'])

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

    def test_atom_counter_can_refresh_same_reviewed_video_only(self):
        self.topic['reports'][0]['audience']['value'] = 15
        self.topic['reports'][0]['audience']['observed_utc'] = '2026-12-07T11:00:00+00:00'
        vid = {'url': A, 'tier': 'specialist_video', 'audience': {
            'kind': 'views', 'value': 70, 'observed_utc': NOW.isoformat(),
            'url': A, 'origin': 'youtube_public_atom'}}
        digest = {**DIGEST, 'candidates': [vid]}
        self.assertEqual(score(self.topic, digest, NOW)['status'], 'COMMUNITY')
        self.topic['reports'].pop(1)
        self.assertEqual(score(self.topic, digest, NOW)['status'], 'SEGNALAZIONE')
