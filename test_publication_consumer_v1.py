from datetime import datetime,timezone,timedelta
from unittest.mock import patch
import unittest
from editorial_buffer_slots_v1 import first_opportunity
from publishing_status_v1 import phase,report
from publishing_event_wait_v1 import ready
class Consumer(unittest.TestCase):
 def test_first_opportunity_obeys_both_neighbours_without_base_slot_wait(self):
  now=datetime(2026,12,1,13,tzinfo=timezone.utc)
  with patch('editorial_director_v142.evergreen_allowed',return_value=(True,'ready')):
   due,why=first_opportunity(now,[])
   self.assertLessEqual(due-now,timedelta(minutes=15))
   due,why=first_opportunity(now,[{'at':now,'status':'sent','units':1}])
   self.assertGreaterEqual(due-now,timedelta(minutes=120))
 def test_sent_receipt_is_not_publication_and_latencies_use_sent_at(self):
  now=datetime(2026,12,1,13,tzinfo=timezone.utc)
  entry={'status':'sent','sent_at':now.isoformat(),'site_verified_utc':(now-timedelta(minutes=8)).isoformat()}
  self.assertEqual(phase(entry),'SENT_X_UNVERIFIED')
  result=report(None,{'entries':{'one':entry}},now)
  self.assertEqual(result['site_to_x_seconds_mean'],480);self.assertIsNone(result['account_total_posts_today'])
  entry.update(public_x_independently_checked=True,permalink='https://x.com/xFederiko11/status/123456789')
  self.assertEqual(phase(entry),'SENT_X_UNVERIFIED')
  entry['receipt']={'outcome':'sent_receipt'}
  self.assertEqual(phase(entry),'PUBLISHED_X')
 def test_no_waiter_permission_from_unverified_event(self):
  reviews=[{'id':'one','cover_sha256':'owned'}]
  self.assertFalse(ready({'rev':{'id':'one','cover_sha256':'owned','state':'READY'}},reviews))
  self.assertTrue(ready({'rev':{'id':'one','cover_sha256':'owned','state':'PUBLISHED_SITE'}},reviews))
 def test_update_never_bypasses_photo_rights_or_exact_content_revision(self):
  import hashlib
  from editorial_buffer_slots_v1 import approved_update,BASE,cover_for
  now=datetime(2026,12,1,13,tzinfo=timezone.utc);url=BASE+'guide-e-tutorial/example/'
  media=cover_for(url);body='Testo originale della revisione sostanziale verificata.'
  review={'publication_type':'substantial_update','substantial_update':True,'public_path':'guide-e-tutorial/example/','content_selector':'article','content_sha256':hashlib.sha256(body.encode()).hexdigest(),'cover_sha256':hashlib.sha256(b'owned').hexdigest(),'reviewed_on':'2026-12-01','valid_through':'2026-12-15','title':'Example guide','copy':'📖 Nuovi controlli nella guida, con fonti.'}
  html=('<link rel="canonical" href="'+url+'"><meta property="og:image" content="'+media+'"><meta name="twitter:image" content="'+media+'"><article>'+body+'</article>').encode()
  fetch=lambda u,*a:b'owned' if u==media else html
  with patch('photo_rights_v1.attachment_allowed',return_value=False):self.assertIsNone(approved_update(review,now,fetch))
  with patch('photo_rights_v1.attachment_allowed',return_value=True):
   self.assertIsNotNone(approved_update(review,now,fetch))
   self.assertIsNone(approved_update({**review,'content_sha256':'changed'},now,fetch))
