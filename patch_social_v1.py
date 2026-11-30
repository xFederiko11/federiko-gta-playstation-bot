"""Exact reviewed patch card; read-only Buffer reconciliation before eligibility."""
from datetime import datetime,timezone,date,timedelta
import hashlib
import requests
from site_article_rotation_v1 import ArticleCover
from game_photo_policy_v1 import probe_cover_digest
from social_media_gate_v2 import cover_for
URL='https://xfederiko11.github.io/gta-6/patch/2026-11-30/'
OFFICIAL='https://support.rockstargames.com/articles/2Xfk96a8GyQSMKFrogTzNL/gtavi-title-update-930-087-001-notes-ps5-xbox-series-x-or-s'
VERSION='930.087.001'
DIGEST='eb4a59292cf6fb583649858408db23d5778c9ec7e9026b51ae1d3715021d69e2'
ID='patch-930-087-001'
COPY="GTA VI · Patch 930.087.001\nStatus|Nome Glitch|Link\n🟢*|Valore borse|https://xfederiko11.github.io/gta-6/patch/2026-11-30/#duplicazione-borse\n🟡|Auto vendita|https://xfederiko11.github.io/gta-6/patch/2026-11-30/#glitch-dopo-patch\n🔴|Blocco prima persona|https://xfederiko11.github.io/gta-6/patch/2026-11-30/#glitch-dopo-patch\n🔴|FPS Xbox ripresa|https://xfederiko11.github.io/gta-6/patch/2026-11-30/#glitch-dopo-patch\n*Segnalato community. 🟡Non verificato; 🔴corretto."

def item():
 return dict(key=hashlib.sha256(('official-patch:'+VERSION+URL).encode()).hexdigest()[:24],sig='',url=URL,source='Patch ufficiali GTA VI Italia',title='Patch GTA VI '+VERSION,trust='official',source_url=OFFICIAL,text=COPY,thread=None,media_url=cover_for(URL),media_mode='approved_original_infographic',infographic_id=ID,infographic_revision=DIGEST,cover_sha256=DIGEST)

def live(row,now):
 try:
  if now.tzinfo is None or not date(2026,11,30)<=now.date()<=date(2026,12,7):return False
  expected=item()
  if any(row.get(k)!=v for k,v in expected.items() if k not in ('sig','thread')):return False
  r=requests.get(URL,timeout=(3,7),allow_redirects=False)
  if r.status_code!=200 or r.url!=URL or len(r.content)>1500000:return False
  p=ArticleCover();p.feed(r.text)
  if not p.valid(URL) or VERSION not in r.text or OFFICIAL not in r.text:return False
  if 'class="patch-glitch-table"' not in r.text or any(label not in r.text for label in ('Status','Nome Glitch','Descrizione Glitch','Link Articolo')):return False
  return probe_cover_digest(expected['media_url'],DIGEST)
 except (ValueError,TypeError,requests.RequestException):return False

def queue_clear(client=None,now=None):
 """Read-only duplicate and 120-minute checks; unrelated queue entries may coexist."""
 try:
  from buffer_publisher import BufferClient,ORGANIZATIONS_QUERY
  from buffer_queue_health_v1 import POST_QUERY
  now=now or datetime.now(timezone.utc)
  if now.tzinfo is None:return False
  c=client or BufferClient(expected_username='xFederiko11');dest=c.verify_destination()
  if dest.get('isQueuePaused'):return False
  orgs=c._graphql(ORGANIZATIONS_QUERY,{})['account']['organizations']
  if len(orgs)!=1:return False
  q=POST_QUERY.replace('id status dueAt sentAt externalLink','id status dueAt sentAt externalLink text').replace('id status dueAt externalLink','id status dueAt externalLink text')
  data=c._graphql(q,{'orgId':orgs[0]['id'],'channelId':c.channel_id})
  for state in ('scheduled','error','sent'):
   posts=[e['node'] for e in data[state]['edges']]
   # A full scheduled/error sample cannot prove absence of this version.
   if state!='sent' and len(posts)>=15:
    print('PATCH_QUEUE_HOLD incomplete_'+state+'_coverage');return False
   for p in posts:
    if not isinstance(p.get('text'),str):return False
    if VERSION in p['text'] or URL in p['text'] or OFFICIAL in p['text']:
     print('PATCH_QUEUE_HOLD duplicate_'+state);return False
    if state=='error':continue # unrelated definitive errors are not new deliveries
    at=datetime.fromisoformat(str(p['sentAt'] if state=='sent' else p['dueAt']).replace('Z','+00:00'))
    if at.tzinfo is None:return False
    if (state=='sent' and at>now) or (state=='scheduled' and at<now):return False
    if abs(now-at)<timedelta(minutes=120):
     print('PATCH_QUEUE_HOLD spacing_'+state);return False
   if state=='sent' and len(posts)>=15 and not any(datetime.fromisoformat(p['sentAt'].replace('Z','+00:00')).date()<date(2026,11,30) for p in posts):
    print('PATCH_QUEUE_HOLD incomplete_sent_coverage');return False
  print('PATCH_QUEUE_CLEAR no_duplicate_and_120min_spacing')
  return True
 except Exception as exc:
  print('PATCH_QUEUE_HOLD',type(exc).__name__);return False

def candidate(state,now):
 from infographic_policy_v1 import eligible
 row=item()
 if eligible(row,state,now) and live(row,now) and queue_clear(now=now):return row
 return None

def verify(row,now):return live(row,now) and queue_clear(now=now)
