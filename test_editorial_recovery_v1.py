import json,unittest
from unittest.mock import patch
import editorial_recovery_v1 as module
from pathlib import Path
from tempfile import TemporaryDirectory
from editorial_recovery_v1 import inventory,markdown
class Recovery(unittest.TestCase):
 def test_persist_keeps_latest_editorial_backlog(self):
  import base64
  import subprocess
  with TemporaryDirectory() as d:
   store=Path(d)/'store.json'
   store.write_text(json.dumps({'items':[],'coverage_2026_12_02':{'queue':['old']}}))
   with patch.object(module,'STORE',store):
    report=inventory({'candidates':[]},[],Path(d))
    self.assertEqual(report['coverage_2026_12_02']['queue'],['old'])
    remote={**report,'coverage_2026_12_02':{'queue':['new']}}
    response={'sha':'abc','content':base64.b64encode(json.dumps(remote).encode()).decode()}
    with patch.dict(module.os.environ,{'GITHUB_EVENT_NAME':'schedule','GITHUB_REPOSITORY':'example/repo'}), patch.object(module.subprocess,'run',return_value=subprocess.CompletedProcess([],0,json.dumps(response),'')) as run:
     module.persist(report)
    payload=json.loads(run.call_args.kwargs['input'])
    saved=json.loads(base64.b64decode(payload['content']))
    self.assertEqual(saved['coverage_2026_12_02'],remote['coverage_2026_12_02'])
 def test_no_retry_dedup_and_no_cutoff(self):
  with TemporaryDirectory() as d:
   p=Path(d)/'editorial-autopilot-v137.json';p.write_text(json.dumps({'entries':{'x':{'status':'rejected','title':'Rifiutato','url':'https://example.com/a'},'y':{'status':'uncertain','title':'Incerto'}}}))
   issues=[{'title':'[REDDIT-LEAD] Lead '+str(i),'state':'open','html_url':'https://github.com/o/r/issues/'+str(i),'body':'https://www.reddit.com/r/GTA6/comments/id'+str(i)+'/title/'} for i in range(120)]
   issues.append(issues[0])
   with patch.object(module,'STORE',Path(d)/'absent-store.json'):
    r=inventory({'candidates':[]},issues,Path(d))
   self.assertEqual(len(r['items']),122);self.assertEqual(json.loads(p.read_text())['entries']['x']['status'],'rejected')
   self.assertNotIn('| Pronto',markdown(r));self.assertTrue(r['no_automatic_retry'])
 def test_lead_survives_feed_expiry_and_delivery_state_updates(self):
  from unittest.mock import patch
  import editorial_recovery_v1 as module
  with TemporaryDirectory() as d:
   store=Path(d)/'store.json';root=Path(d)/'state';root.mkdir()
   store.write_text(json.dumps({'items':[{'id':'expired-feed','state':'In revisione','title':'Lead non più nel feed'},{'id':'editorial-autopilot-v137.json:one','state':'uncertain'}]}))
   (root/'editorial-autopilot-v137.json').write_text(json.dumps({'entries':{'one':{'status':'sent'}}}))
   with patch.object(module,'STORE',store):r=inventory({'candidates':[]},[],root)
   self.assertEqual(len(r['items']),2)
   self.assertEqual(r['items'][1]['state'],'Inviato')
 def test_feed_refresh_preserves_review_evidence_but_updates_metadata(self):
  with TemporaryDirectory() as d:
   store=Path(d)/'store.json';root=Path(d)/'state';root.mkdir()
   candidate={'title':'Titolo iniziale','url':'https://www.gtabase.com/gta-6/articles/example','published_utc':'2026-11-30T10:00:00Z'}
   with patch.object(module,'STORE',store):
    first=inventory({'candidates':[candidate]},[],root)
    evidence={'path':'reviews/lead.md','sha256':'a'*64,'status':'HOLD','missing':['patch','media_rights']}
    first['items'][0]['editorial_review']=evidence
    store.write_text(json.dumps(first))
    refreshed={**candidate,'title':'Titolo rettificato dalla fonte','published_utc':'2026-12-01T10:00:00Z'}
    result=inventory({'candidates':[refreshed]},[],root)
   self.assertEqual(len(result['items']),1)
   row=result['items'][0]
   self.assertEqual(row['id'],first['items'][0]['id'])
   self.assertEqual(row['editorial_review'],{**evidence,'needs_recheck':True})
   self.assertEqual(row['title'],refreshed['title'])
   self.assertEqual(row['published_utc'],refreshed['published_utc'])
   self.assertEqual(row['state'],'In revisione')
   self.assertFalse(row['dossier']['auto_publish'])
   self.assertFalse(row['dossier']['gameplay_publishable'])
 def test_unchanged_feed_metadata_does_not_request_new_review(self):
  with TemporaryDirectory() as d:
   store=Path(d)/'store.json';root=Path(d)/'state';root.mkdir()
   candidate={'title':'Titolo invariato','url':'https://www.gtabase.com/gta-6/articles/unchanged','published_utc':'2026-12-01T10:00:00Z'}
   with patch.object(module,'STORE',store):
    first=inventory({'candidates':[candidate]},[],root)
    evidence={'path':'reviews/unchanged.md','sha256':'b'*64,'status':'HOLD','missing':['patch']}
    first['items'][0]['editorial_review']=evidence
    store.write_text(json.dumps(first))
    result=inventory({'candidates':[candidate]},[],root)
   row=result['items'][0]
   self.assertEqual(row['editorial_review'],evidence)
   self.assertNotIn('needs_recheck',row['editorial_review'])
   self.assertEqual(row['state'],'In revisione')
   self.assertFalse(row['dossier']['auto_publish'])

 def test_reddit_redirect_resolution_keeps_origin_id_and_resolved_url(self):
  import hashlib
  with TemporaryDirectory() as d:
   store=Path(d)/'store.json';root=Path(d)/'state';root.mkdir()
   issue={'title':'[REDDIT-LEAD] GTA 6 trophies','html_url':'https://github.com/xFederiko11/federiko-gta-playstation-bot/issues/312','body':'Reddit source: https://ift.tt/abc123','state':'open'}
   with patch.object(module,'STORE',store):
    first=inventory({'candidates':[]},[issue],root);original=first['items'][0]['id'];store.write_text(json.dumps(first))
    url='https://www.reddit.com/r/GTAVI/comments/1yab0w2/'
    resolved=inventory({'candidates':[]},[{**issue,'body':'Reddit source: '+url}],root)
    self.assertEqual(len(resolved['items']),1);self.assertEqual(resolved['items'][0]['id'],original)
    self.assertIn(hashlib.sha256(url.encode()).hexdigest()[:24],resolved['items'][0]['lead_aliases'])
    store.write_text(json.dumps(resolved));again=inventory({'candidates':[]},[issue],root)
    self.assertEqual(len(again['items']),1);self.assertEqual(again['items'][0]['url'],url)
    self.assertEqual(again['items'][0]['lead_aliases'],resolved['items'][0]['lead_aliases'])
    self.assertFalse(again['items'][0]['dossier']['auto_publish'])
    store.write_text(json.dumps(again));feed=inventory({'candidates':[{'title':'GTA 6 trophies','url':url}]},[],root)
    self.assertEqual(len(feed['items']),1);self.assertEqual(feed['items'][0]['id'],original)
    self.assertEqual(feed['items'][0]['proof'],issue['html_url'])
