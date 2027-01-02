from datetime import datetime,timezone,timedelta
from unittest.mock import patch
import unittest
from editorial_buffer_slots_v1 import first_opportunity
from publishing_status_v1 import phase,report
from publishing_event_wait_v1 import ready
class Consumer(unittest.TestCase):
 def test_rate_limit_survives_next_natural_cycle(self):
  import json, tempfile
  from pathlib import Path
  import editorial_buffer_slots_v1 as slots
  with tempfile.TemporaryDirectory() as tmp:
   ledger=Path(tmp)/'journal.json'
   error=slots.BufferAPIError('rate limit',status=429,retry_after=7200)
   start=datetime.now(timezone.utc)
   with patch.dict('os.environ',{'GITHUB_EVENT_NAME':'workflow_run','GITHUB_RUN_ID':'fixture'}),patch.object(slots,'LEDGER',ledger),patch.object(slots,'consume',side_effect=error) as consume,patch.object(slots,'persist',side_effect=lambda state,_:ledger.write_text(json.dumps(state))):
    slots.run(fast=True)
    slots.run(fast=True)
   self.assertEqual(consume.call_count,1)
   self.assertGreaterEqual(slots.aware(json.loads(ledger.read_text())['buffer_resume_utc']),start+timedelta(hours=2))
 def test_first_opportunity_obeys_both_neighbours_without_base_slot_wait(self):
  now=datetime(2026,12,1,13,tzinfo=timezone.utc)
  with patch.dict('os.environ',{'EDITORIAL_DIRECTOR_V142_ENABLED':'true'}),patch('editorial_director_v142.read_reservations',return_value=[]),patch('editorial_director_v142.evergreen_allowed',return_value=(True,'ready')):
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
 def test_latency_includes_polling_delay_only_with_exact_public_revision_proof(self):
  now=datetime(2026,12,1,16,55,tzinfo=timezone.utc)
  entry={'status':'sent','sent_at':now.isoformat(),'site_verified_utc':(now-timedelta(minutes=8)).isoformat(),'publication_revision':'revision','url':'https://example.com/one/','cover_sha256':'owned'}
  event={'state':'PUBLISHED_SITE','id':'one','revision':'revision','url':entry['url'],'cover_sha256':'owned','first_verified_at':(now-timedelta(minutes=83)).isoformat()}
  result=report({'revision':event},{'entries':{'one':entry}},now)
  self.assertEqual(result['site_to_x_seconds_mean'],83*60)
  self.assertEqual(result['entries']['one']['site_time_basis'],'exact_site_publication_event')
  event['revision']='different'
  self.assertEqual(report({'different':event},{'entries':{'one':entry}},now)['site_to_x_seconds_mean'],8*60)
 def test_no_waiter_permission_from_unverified_event(self):
  reviews=[{'id':'one','cover_sha256':'owned'}]
  self.assertFalse(ready({'rev':{'id':'one','cover_sha256':'owned','state':'READY'}},reviews))
  self.assertTrue(ready({'rev':{'id':'one','cover_sha256':'owned','state':'PUBLISHED_SITE'}},reviews))
 def test_fast_consumer_processes_each_distinct_ready_article_and_never_resends(self):
  import json,os
  from pathlib import Path
  from tempfile import TemporaryDirectory
  from unittest.mock import Mock
  import editorial_buffer_slots_v1 as s
  now=datetime.now(timezone.utc)
  with TemporaryDirectory() as d,patch.object(s,'LEDGER',Path(d)/'state.json'),patch.object(s,'REVIEWS',Path(d)/'reviews.json'):
   s.REVIEWS.write_text(json.dumps({'items':[{'id':'one','valid_through':(now+timedelta(days=2)).date().isoformat()},{'id':'two','valid_through':(now+timedelta(days=2)).date().isoformat()}]}))
   client=Mock();client.verify_destination.return_value={'isQueuePaused':False}
   def approved(review,row,stamp):
    ident=review['id'];return {'url':s.BASE+'articoli/'+ident+'/','text':'Distinct '+ident,'cover_sha256':ident,'media_url':'https://example.com/'+ident+'.jpg'}
   def save(state,*a):s.LEDGER.write_text(json.dumps(state))
   with patch.dict(os.environ,{'GITHUB_EVENT_NAME':'workflow_run','GITHUB_RUN_ID':'fixture'}),patch.object(s,'exact_event',return_value={'source_commit':'fixture'}),patch.object(s,'successful_deploy',return_value=1),patch.object(s,'fetch',side_effect=lambda url,*args: b'{"events":{}}' if url==s.SITE_EVENTS else b'[{"id":"one","kind":"news"},{"id":"two","kind":"news"}]'),patch.object(s,'approved',side_effect=approved),patch.object(s,'BufferClient',return_value=client),patch.object(s,'remote_events',return_value=[]),patch('editorial_director_v142.read_reservations',return_value=[]),patch.object(s,'first_opportunity',return_value=(now+timedelta(days=1),'ready')),patch.object(s,'persist',side_effect=save),patch.object(s,'schedule',side_effect=[Mock(post_id='first',status='scheduled'),Mock(post_id='second',status='scheduled')]) as mutation:
    s.run(fast=True);s.run(fast=True)
    self.assertEqual(mutation.call_count,2)
    self.assertEqual(set(json.loads(s.LEDGER.read_text())['entries']),{'one','two'})
 def test_public_x_requires_owned_oembed_and_exact_short_link_target(self):
  from unittest.mock import Mock
  from editorial_buffer_slots_v1 import public_visible
  url='https://x.com/xFederiko11/status/2127779101603721386';article='https://xfederiko11.github.io/gta-6/guide/'
  body={'author_url':'https://x.com/xFederiko11','html':'<a href="https://t.co/owned">article</a><a href="'+url+'">date</a>'}
  embed=Mock(status_code=200);embed.json.return_value=body
  redirect=Mock(status_code=301,headers={'Location':article})
  with patch('editorial_buffer_slots_v1.requests.get',side_effect=[embed,redirect]) as get:
   self.assertTrue(public_visible(url,article));self.assertEqual(get.call_count,2)
   self.assertFalse(get.call_args.kwargs['allow_redirects'])
  redirect.headers['Location']='https://example.com/unrelated'
  with patch('editorial_buffer_slots_v1.requests.get',side_effect=[embed,redirect]):self.assertFalse(public_visible(url,article))
  body['author_url']='https://x.com/another'
  with patch('editorial_buffer_slots_v1.requests.get',return_value=embed) as get:
   self.assertFalse(public_visible(url,article));self.assertEqual(get.call_count,1)
 def test_final_buffer_barrier_accepts_only_exact_durable_review_and_never_rejected_history(self):
  import os,json
  from pathlib import Path
  from tempfile import TemporaryDirectory
  from unittest.mock import Mock
  import editorial_buffer_slots_v1 as s
  from buffer_publisher import BufferClient,BufferAPIError,CREATE_MUTATION
  now=datetime.now(timezone.utc);review={'id':'one','valid_through':(now+timedelta(days=2)).date().isoformat()}
  item={'url':s.BASE+'articoli/one/','title':'One','text':'Exact review','media_url':'https://example.com/owned.jpg','cover_sha256':'owned'}
  entry={**item,'media_mode':'approved_reviewed_article','article_review_sha256':s.digest(review),'run_id':'fixture','status':'attempted','due_at':(now+timedelta(days=1)).isoformat()}
  message={'text':item['text'],'assets':[{'image':{'url':item['media_url']}}]}
  response=Mock(status_code=200,headers={});response.json.return_value={'data':{'createPost':{'post':{'id':'confirmed','status':'scheduled','channelId':'channel-1'}}}}
  session=Mock();session.post.return_value=response;client=BufferClient('fixture','channel-1','xFederiko11',session=session)
  with TemporaryDirectory() as d,patch.object(s,'LEDGER',Path(d)/'state.json'),patch.object(s,'REVIEWS',Path(d)/'reviews.json'),patch.dict(os.environ,{'GITHUB_RUN_ID':'fixture'}),patch.object(s,'fetch',return_value=b'[{"id":"one"}]'),patch.object(s,'approved',return_value=item),patch('photo_rights_v1.message_attachments_allowed',return_value=False),patch('infographic_policy_v1.message_allowed',return_value=False):
   s.REVIEWS.write_text(json.dumps({'items':[review]}))
   def save(row):s.LEDGER.write_text(json.dumps({'schema':'editorial-buffer-slots-v1','entries':{'one':row}}))
   save(entry);self.assertTrue(s.owned_article_message_allowed(message,now=now))
   client._graphql(CREATE_MUTATION,{'input':message},mutation=True);session.post.assert_called_once()
   session.post.reset_mock()
   for changed in ({**entry,'status':'rejected'},{**entry,'text':'Changed'},{**entry,'article_review_sha256':'unreviewed'}):
    save(changed)
    with self.assertRaises(BufferAPIError):client._graphql(CREATE_MUTATION,{'input':message},mutation=True)
   session.post.assert_not_called()
   save(entry);s.REVIEWS.write_text(json.dumps({'items':[{**review,'valid_through':'2020-01-01'}]}))
   self.assertFalse(s.owned_article_message_allowed(message,now=now))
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

class DeployOrder(unittest.TestCase):
 def test_public_event_waits_for_matching_success_and_caches_run(self):
  import json
  from unittest.mock import Mock
  from site_deploy_evidence_v1 import successful_deploy
  sha='a'*40
  event={'source_commit':sha}
  wrong={'id':2,'head_sha':'b'*40,'head_branch':'main','event':'push','conclusion':'success'}
  right={**wrong,'id':3,'head_sha':sha}
  fetch=Mock(side_effect=[json.dumps({'workflow_runs':[wrong]}),
                          json.dumps({'workflow_runs':[wrong,right]})])
  self.assertFalse(successful_deploy(event,fetch,{}))
  cache={}
  self.assertEqual(successful_deploy(event,fetch,cache),3)
  self.assertEqual(successful_deploy(event,fetch,cache),3)
  self.assertEqual(fetch.call_count,2)
