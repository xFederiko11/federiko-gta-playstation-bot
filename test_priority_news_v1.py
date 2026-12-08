"""Offline regressions: news priority never bypasses source, queue or dedupe."""
import unittest
from datetime import datetime,timezone,timedelta
from unittest.mock import patch
import patch_social_v1 as p
from quality_publish_policy_v1 import is_evergreen,is_priority_news
from infographic_policy_v1 import eligible
NOW=datetime(2026,11,30,16,tzinfo=timezone.utc)
class Queue:
 channel_id='channel'
 def __init__(self,**posts):self.posts=posts
 def verify_destination(self):return {'isQueuePaused':False}
 def _graphql(self,q,v):
  if not v:return {'account':{'organizations':[{'id':'org'}]}}
  return {k:{'edges':[{'node':r} for r in self.posts.get(k,[])]} for k in ('sent','scheduled','error')}
def post(at,**kw):return {'text':'Altra notizia','sentAt':at.isoformat(),'dueAt':at.isoformat(),**kw}
class PriorityNews(unittest.TestCase):
 def test_editorial_class_not_media(self):
  self.assertTrue(is_priority_news(p.item()));self.assertFalse(is_evergreen(p.item()))
  self.assertTrue(is_evergreen({'media_mode':p.item()['media_mode']}))
  self.assertFalse(is_priority_news({'trust':'official','source_url':'https://example.com/patch','title':'Patch GTA VI'}))
 def test_news_does_not_inherit_other_diagram_cooldown(self):
  old={'media_mode':'approved_original_infographic','status':'sent','reserved_utc':(NOW-timedelta(hours=3)).isoformat()}
  self.assertTrue(eligible(p.item(),{'entries':{'old':old}},NOW))
  ordinary={**p.item(),'trust':None}
  self.assertFalse(eligible(ordinary,{'entries':{'old':old}},NOW))
  self.assertFalse(eligible(p.item(),{'entries':{p.item()['key']:p.item()}},NOW))
 def test_unrelated_queue_and_error_do_not_block(self):
  self.assertTrue(p.queue_clear(Queue(sent=[post(NOW-timedelta(hours=3))],scheduled=[post(NOW+timedelta(hours=3))],error=[post(NOW)]),NOW))
 def test_duplicate_in_every_state_blocks(self):
  for state in ('sent','scheduled','error'):
   with self.subTest(state=state):self.assertFalse(p.queue_clear(Queue(**{state:[post(NOW+timedelta(hours=3),text=p.COPY)]}),NOW))
 def test_global_queue_spacing_in_both_directions(self):
  for state,offset in [('sent',-119),('scheduled',119)]:
   self.assertFalse(p.queue_clear(Queue(**{state:[post(NOW+timedelta(minutes=offset))]}),NOW))
  self.assertTrue(p.queue_clear(Queue(sent=[post(NOW-timedelta(minutes=120))],scheduled=[post(NOW+timedelta(minutes=120))]),NOW))
 def test_unknown_queue_time_holds(self):
  self.assertFalse(p.queue_clear(Queue(scheduled=[{'text':'Other','dueAt':None}]),NOW))
 def test_reservation_prioritizes_patch_despite_evergreen_hold(self):
  import editorial_autopilot_v137 as a,os
  state={'entries':{},'run_history':[]}
  with patch.dict(os.environ,{'GITHUB_RUN_ID':'priority-test'}),patch.object(a,'load_state',return_value=state),patch.object(a,'read_feeds',return_value=([],[])),patch.object(a,'load_sources',return_value=[]),patch.object(a,'director_allowed',return_value=(True,'ready')),patch.object(a,'evergreen_allowed',return_value=(False,'evergreen_twenty_hour_gap')),patch.object(p,'candidate',return_value=p.item()),patch.object(a,'media_thread_preflight',return_value=True),patch.object(a,'save_state'),patch.object(a,'powerpyx_spotlight',return_value=None),patch('quick_tips_v146.candidate',return_value=None),patch('site_evergreen_posts_v1.candidate',return_value=None),patch('trophy_posts_v142.candidate',return_value=None),patch('site_article_rotation_v1.candidate',return_value=None),patch.object(a,'select',return_value=[]):
   a.reserve(check_destination=lambda: 0)
  row=state['entries'][p.item()['key']];self.assertFalse(row['evergreen']);self.assertEqual(row['kind'],'official_breaking');self.assertEqual(row['source_url'],p.OFFICIAL)

 def test_ordinary_after_urgent_respects_global_spacing(self):
  import os,json
  from tempfile import TemporaryDirectory
  from pathlib import Path
  from editorial_director_v142 import allowed
  with TemporaryDirectory() as tmp,patch.dict(os.environ,{'EDITORIAL_DIRECTOR_V142_ENABLED':'true'}):
   root=Path(tmp);(root/'monitor-publication-v142.json').write_text(json.dumps({'entries':{'urgent':{'reserved_utc':(NOW-timedelta(minutes=119)).isoformat(),'kind':'official_breaking','status':'sent'}}}))
   self.assertEqual(allowed(NOW,root=root),(False,'ordinary_minimum_gap'))

 def test_actual_reviewed_photo_copy_fits_existing_budget(self):
  from editorial_autopilot_v137 import media_thread_preflight
  import json
  from pathlib import Path
  self.assertTrue(media_thread_preflight(p.item()))
  self.assertEqual(json.loads(Path('patch-social-review-v1.json').read_text())['exact_copy'],p.COPY)
