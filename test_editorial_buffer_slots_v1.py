from datetime import datetime,timedelta,timezone
from pathlib import Path
from tempfile import TemporaryDirectory
from unittest.mock import Mock,patch
import json,unittest
import editorial_buffer_slots_v1 as s
from buffer_publisher import BufferClient,BufferAPIError

class EditorialSlots(unittest.TestCase):
 def test_claimed_handoffs_skip_external_scan_without_reopening_any_status(self):
  entries={status:{'status':status,'due_at':'2099-12-01T11:00:00+00:00'} for status in ('scheduled','sent','attempted','uncertain','rejected')}
  state={'schema':'editorial-buffer-slots-v1','entries':entries}
  with TemporaryDirectory() as d,patch.object(s,'LEDGER',Path(d)/'state.json'),patch.object(s,'REVIEWS',Path(d)/'review.json'):
   s.LEDGER.write_text(json.dumps(state));s.REVIEWS.write_text(json.dumps({'items':[{'id':key} for key in entries]}))
   with patch.dict('os.environ',{'GITHUB_EVENT_NAME':'schedule','GITHUB_RUN_ID':'fixture'}),patch.object(s,'fetch') as fetch,patch.object(s,'BufferClient') as client,patch('editorial_director_v142.read_reservations') as reservations,patch.object(s,'persist') as persist:
    s.run(fast=True)
    fetch.assert_not_called();client.assert_not_called();reservations.assert_not_called();persist.assert_not_called()
   self.assertEqual(json.loads(s.LEDGER.read_text()),state)
 def test_idle_consumer_still_checks_due_receipt_and_visibility_separately(self):
  entry={'status':'scheduled','due_at':'2020-01-01T11:00:00+00:00','buffer_id':'buffer-123','url':s.BASE+'articoli/fixture/'}
  state={'schema':'editorial-buffer-slots-v1','entries':{'fixture':entry}}
  observed={'outcome':'sent_receipt','sent_at':'2026-12-02T11:00:00+00:00','external_url':'https://x.com/xFederiko11/status/123','image_present':True}
  with TemporaryDirectory() as d,patch.object(s,'LEDGER',Path(d)/'state.json'),patch.object(s,'REVIEWS',Path(d)/'review.json'):
   s.LEDGER.write_text(json.dumps(state));s.REVIEWS.write_text(json.dumps({'items':[{'id':'fixture'}]}))
   client=Mock(channel_id='channel-1');client._graphql.return_value={'post':{}};client._delivery.return_value=Mock(status='sent')
   def save(value,*a):s.LEDGER.write_text(json.dumps(value))
   with patch.dict('os.environ',{'GITHUB_EVENT_NAME':'schedule','GITHUB_RUN_ID':'fixture'}),patch.object(s,'BufferClient',return_value=client),patch.object(s,'verify'),patch('buffer_delivery_receipts_v1.receipt',return_value=observed),patch.object(s,'public_visible',return_value=False) as visible,patch.object(s,'persist',side_effect=save),patch.object(s,'fetch') as fetch,patch.object(s,'schedule') as mutation:
    s.run(fast=True)
    visible.assert_called_once_with(observed['external_url'],entry['url']);fetch.assert_not_called();mutation.assert_not_called()
   saved=json.loads(s.LEDGER.read_text())['entries']['fixture']
   self.assertEqual(saved['status'],'sent');self.assertEqual(saved['receipt'],observed)
   self.assertFalse(saved['public_x_independently_checked']);self.assertIsNone(saved['permalink'])
 def test_rome_slots_dst_and_no_late_share_now(self):
  for month,utc in [(1,10),(7,9)]:
   now=datetime(2026,month,5,utc,tzinfo=timezone.utc)+timedelta(minutes=30)
   self.assertEqual(s.upcoming(now)[0].hour,12)
  self.assertFalse(s.upcoming(datetime(2026,12,1,11,45,tzinfo=timezone.utc)))
  with self.assertRaises(ValueError):s.upcoming(datetime(2026,12,1,11))
 def test_both_neighbours_future_budget_and_evergreen(self):
  due=datetime(2026,12,1,11,tzinfo=timezone.utc)
  row=lambda t,**kw:dict(at=t,status='sent',units=1,**kw)
  for hours in [-1,1]:self.assertFalse(s.cadence(due,[row(due+timedelta(hours=hours))])[0])
  self.assertTrue(s.cadence(due,[row(due+timedelta(hours=2))])[0])
  future=[row(due+timedelta(hours=h)) for h in (2,4,6,8)]
  future.append(row(due+timedelta(hours=10),kind="official_breaking"))
  self.assertEqual(s.cadence(due,future)[1],'global_five_post_cap')
  self.assertFalse(s.cadence(due,[row(due+timedelta(hours=8),evergreen=True)],evergreen=True)[0])
  self.assertTrue(s.cadence(due,[row(due-timedelta(hours=21),evergreen=True)],evergreen=True)[0])
 def test_director_exposes_due_and_holds_other_publishers(self):
  import editorial_director_v142 as director
  now=datetime(2026,12,1,11,tzinfo=timezone.utc)
  with TemporaryDirectory() as d:
   p=Path(d)/s.JOURNAL
   p.write_text(json.dumps({'schema':'editorial-buffer-slots-v1','entries':{'one':{'due_at':(now+timedelta(minutes=60)).isoformat(),'reserved_utc':(now-timedelta(hours=2)).isoformat(),'status':'scheduled','buffer_id':'buffer-123'}}}))
   self.assertEqual(director.read_reservations(Path(d))[0]['at'],now+timedelta(hours=1))
   with patch.dict('os.environ',{'EDITORIAL_DIRECTOR_V142_ENABLED':'true'}):
    self.assertFalse(director.allowed(now,root=Path(d))[0])
 @patch.dict(s.OWNED_RENDERERS,{'editorial/render_support_cards_v1.py':s.hashlib.sha256(b'reviewed renderer').hexdigest()})
 def test_exact_article_canonical_and_media_fail_closed(self):
  row={'id':'license-ps5','cover':{'kind':'original_illustration','sha256':s.hashlib.sha256(b'owned').hexdigest()},'title':'A reviewed title','sources':[],'published':'2026-12-01'}
  review={'id':row['id'],'article_sha256':s.digest({k:v for k,v in row.items() if k!='published'}),'cover_sha256':row['cover']['sha256'],'channels':['site','x'],'reviewed_on':'2026-12-01','valid_through':'2026-12-15','copy':'Una procedura ufficiale della console PS5.','rights':'Schema originale del proprietario, autorizzato per questo articolo e relativo post X.','media_source':'https://github.com/xFederiko11/gta-6/blob/main/editorial/media/license-ps5.jpg','renderer':'https://github.com/xFederiko11/gta-6/blob/main/editorial/render_support_cards_v1.py'}
  url=s.BASE+'articoli/license-ps5/';media=s.cover_for(url)
  html='<link rel="canonical" href="'+url+'"><meta property="og:image" content="'+media+'"><meta name="twitter:image" content="'+media+'"><article data-daily-editorial="'+s.digest(row)+'"></article>'
  data={'https://raw.githubusercontent.com/xFederiko11/gta-6/main/editorial/render_support_cards_v1.py':b'reviewed renderer','https://raw.githubusercontent.com/xFederiko11/gta-6/main/editorial/media/license-ps5.jpg':b'owned',url:html.encode(),media:b'owned',s.BASE+'sitemap.xml':('<loc>'+url+'</loc>').encode()}
  fetch=lambda u,*a:data[u]
  now=datetime(2026,12,1,11,tzinfo=timezone.utc)
  self.assertIsNotNone(s.approved(review,row,now,fetch))
  self.assertIsNone(s.approved({**review,'rights':''},row,now,fetch))
  self.assertIsNone(s.approved({**review,'renderer':'https://example.com/unreviewed.py'},row,now,fetch))
  renderer='https://raw.githubusercontent.com/xFederiko11/gta-6/main/editorial/render_support_cards_v1.py'
  data[renderer]=b'changed';self.assertIsNone(s.approved(review,row,now,fetch));data[renderer]=b'reviewed renderer'
  source='https://raw.githubusercontent.com/xFederiko11/gta-6/main/editorial/media/license-ps5.jpg'
  data[source]=b'changed';self.assertIsNone(s.approved(review,row,now,fetch));data[source]=b'owned'
  data[media]=b'changed';self.assertIsNone(s.approved(review,row,now,fetch))
  data[media]=b'owned';data[url]=html.replace('canonical','other').encode();self.assertIsNone(s.approved(review,row,now,fetch))
  self.assertIsNone(s.approved(review,{**row,'title':'Unreviewed change'},now,fetch))
 def test_verified_text_only_requires_exact_public_article_and_source(self):
  row={'id':'fixture','title':'Guida verificata','sources':[{'url':'https://www.powerpyx.com/fixture/','evidence':'Passaggio verificato'}],'published':'2026-12-01'}
  review={'id':'fixture','article_sha256':s.digest({k:v for k,v in row.items() if k!='published'}),'channels':['site','x'],'reviewed_on':'2026-12-01','valid_through':'2026-12-15','copy':'Una guida verificata.'}
  url=s.BASE+'articoli/fixture/';media=s.cover_for(url)
  html='<link rel="canonical" href="'+url+'"><meta property="og:image" content="'+media+'"><meta name="twitter:image" content="'+media+'"><meta name="gta6:cover-kind" content="editorial_text_preview"><article data-daily-editorial="'+s.digest(row)+'"></article>'
  data={url:html.encode(),s.BASE+'sitemap.xml':('<loc>'+url+'</loc>').encode(),row['sources'][0]['url']:b'<p>Passaggio verificato</p>'}
  now=datetime(2026,12,1,11,tzinfo=timezone.utc)
  item=s.approved(review,row,now,lambda u,*a:data[u]);self.assertIsNotNone(item);self.assertIsNone(item['media_url'])
  self.assertIsNone(s.approved({**review,'cover_sha256':'invalid'},row,now,lambda u,*a:data[u]))
  data[url]=html.replace('editorial_text_preview','other').encode();self.assertIsNone(s.approved(review,row,now,lambda u,*a:data[u]))
 def test_xbox_wire_exact_reviewed_urls_with_source_proof_only(self):
  snippets={
   'https://news.xbox.com/en-us/2026/11/23/grand-theft-auto-vi-xbox-cloud-and-remote-play/':'The game uses XBOX Series S graphics settings when cloud-streamed with XBOX Cloud Gaming',
   'https://news.xbox.com/en-us/2026/11/10/grand-theft-auto-6-comes-to-xbox-cloud-gaming-november-19/':'Grand Theft Auto VI Comes to XBOX One and XBOX Series X|S Through XBOX Cloud Gaming on November 19',
  }
  path=s.BASE+'articoli/gta-vi-xbox-cloud-remote-play/'
  media=s.cover_for(path)
  now=datetime(2026,12,8,11,tzinfo=timezone.utc)
  def evaluate(sources,responses):
   row={'id':'gta-vi-xbox-cloud-remote-play','title':'GTA VI su Xbox','cover':None,'sources':[{'url':u,'evidence':text} for u,text in sources.items()],'published':'2026-12-08'}
   review={'id':row['id'],'article_sha256':s.digest({k:v for k,v in row.items() if k!='published'}),'channels':['site','x'],'reviewed_on':'2026-12-08','valid_through':'2026-12-10','copy':'Una guida Xbox verificata.'}
   page=f'<link rel="canonical" href="{path}"><meta property="og:image" content="{media}"><meta name="twitter:image" content="{media}"><meta name="gta6:cover-kind" content="editorial_text_preview"><article data-daily-editorial="{s.digest(row)}"></article>'
   data={path:page.encode(),s.BASE+'sitemap.xml':f'<loc>{path}</loc>'.encode(),**responses}
   fetch=Mock(side_effect=lambda u,*a:data[u])
   result=s.approved(review,row,now,fetch)
   self.assertNotIn(media,[call.args[0] for call in fetch.call_args_list])
   return result,fetch
  responses={u:f'<p>{text}</p>'.encode() for u,text in snippets.items()}
  candidate,fetch=evaluate(snippets,responses)
  self.assertIsNotNone(candidate)
  self.assertIsNone(candidate['media_url'])
  for u in snippets:
   fetch.assert_any_call(u,3_000_000)
  wrong='https://news.xbox.com/en-us/unreviewed/'
  candidate,fetch=evaluate({wrong:'Unreviewed source'}, {})
  self.assertIsNone(candidate)
  self.assertNotIn(wrong,[call.args[0] for call in fetch.call_args_list])
  bad={**responses,next(iter(snippets)):b'<p>Different source text</p>'}
  self.assertIsNone(evaluate(snippets,bad)[0])
 def test_one_custom_scheduled_mutation_and_unknown_receipt(self):
  due=datetime(2026,12,1,19,tzinfo=timezone.utc)
  c=BufferClient('fixture','channel-1','myfan');c._graphql=Mock(return_value={'createPost':{'post':{'id':'buffer-123','status':'scheduled','channelId':'channel-1','dueAt':due.isoformat()}}})
  item={'text':'Verified original copy','media_url':'https://example.com/owned.jpg'}
  self.assertEqual(s.schedule(c,item,due).post_id,'buffer-123')
  payload=c._graphql.call_args.args[1]['input'];self.assertEqual(payload['mode'],'customScheduled');self.assertEqual(payload['dueAt'],'2026-12-01T19:00:00Z')
  c._graphql.return_value['createPost']['post']['status']='sending'
  with self.assertRaises(BufferAPIError):s.schedule(c,item,due)
  self.assertEqual(c._graphql.call_count,2)
 def test_incomplete_remote_queue_never_means_empty(self):
  c=Mock(channel_id='channel-1')
  c._graphql.side_effect=[{'account':{'organizations':[{'id':'org'}]}},{'posts':{'edges':[],'pageInfo':{'hasNextPage':True,'endCursor':None}}}]
  with self.assertRaises(ValueError):s.remote_events(c)
 def test_failed_durable_claim_prevents_mutation_and_unknown_is_not_retried(self):
  now=datetime.now(timezone.utc);due=now+timedelta(minutes=45)
  item={'url':s.BASE+'articoli/fixture/','title':'Fixture','text':'Review fixture','cover_sha256':'owned','media_url':'https://example.com/owned.jpg','evergreen':True}
  with TemporaryDirectory() as d,patch.object(s,'LEDGER',Path(d)/'state.json'),patch.object(s,'REVIEWS',Path(d)/'review.json'):
   s.REVIEWS.write_text(json.dumps({'items':[{'id':'fixture','valid_through':(now+timedelta(days=2)).date().isoformat()}]}))
   client=Mock();client.channel_id='channel-1';client.verify_destination.return_value={'isQueuePaused':False}
   with patch.dict('os.environ',{'GITHUB_EVENT_NAME':'schedule','GITHUB_RUN_ID':'fixture'}),patch.object(s,'upcoming',return_value=[due]),patch.object(s,'exact_event',return_value={'source_commit':'fixture'}),patch.object(s,'successful_deploy',return_value=1),patch.object(s,'fetch',side_effect=lambda url,*args: b'{"events":{}}' if url==s.SITE_EVENTS else b'[{"id":"fixture"}]'),patch.object(s,'approved',return_value=item),patch.object(s,'BufferClient',return_value=client),patch.object(s,'remote_events',return_value=[]),patch('editorial_director_v142.read_reservations',return_value=[]),patch('editorial_director_v142.evergreen_allowed',return_value=(True,'ready')),patch.object(s,'schedule') as mutation:
    with patch.object(s,'persist',side_effect=RuntimeError('push rejected')):
     with self.assertRaises(RuntimeError):s.run()
    mutation.assert_not_called()
    def save(state,*a):s.LEDGER.write_text(json.dumps(state))
    mutation.side_effect=BufferAPIError('timeout',outcome_unknown=True)
    with patch.object(s,'persist',side_effect=save):s.run();s.run()
    self.assertEqual(mutation.call_count,1)
    self.assertEqual(json.loads(s.LEDGER.read_text())['entries']['fixture']['status'],'uncertain')
