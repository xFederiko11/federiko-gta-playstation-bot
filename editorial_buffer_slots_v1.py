"""Schedule exact reviewed owned articles on natural cycles; never retry a mutation.

Only an observed Buffer scheduled receipt confirms a slot. No shareNow fallback.
"""
from datetime import date,datetime,time,timedelta,timezone
from zoneinfo import ZoneInfo
from pathlib import Path
import hashlib,json,os,re,subprocess
import requests
from bs4 import BeautifulSoup
from buffer_publisher import BufferClient,BufferAPIError,CREATE_MUTATION,ORGANIZATIONS_QUERY
from editorial_seo_v135 import x_weight
from social_media_gate_v2 import BASE,cover_for

ROME=ZoneInfo('Europe/Rome')
JOURNAL='editorial-buffer-slots-v1.json'
LEDGER=Path('.state')/JOURNAL
REVIEWS=Path('daily-article-social-review-v1.json')
SOURCES='https://raw.githubusercontent.com/xFederiko11/gta-6/main/data/daily_editorial_releases.json'
GAP=timedelta(minutes=120)
WINDOW=timedelta(hours=24)
QUERY='''query Slots($org:OrganizationId!,$channel:ChannelId!) {
 posts(first:50,after:__CURSOR__,input:{organizationId:$org,filter:{status:[sent,scheduled,sending],channelIds:[$channel]}}) {
 edges {node {id status channelId text dueAt sentAt externalLink metadata {... on TwitterPostMetadata {thread {text}}}}}
 pageInfo {hasNextPage endCursor}
 }}'''

def aware(value):
 d=datetime.fromisoformat(str(value).replace('Z','+00:00'))
 if d.tzinfo is None:raise ValueError('Timezone required')
 return d.astimezone(timezone.utc)

def digest(row):
 return hashlib.sha256(json.dumps(row,sort_keys=True,ensure_ascii=False).encode()).hexdigest()

def upcoming(now):
 local=aware(now.isoformat()).astimezone(ROME)
 return [d for h in (12,20) if timedelta(minutes=20)<=
         (d:=datetime.combine(local.date(),time(h),ROME))-local<=timedelta(minutes=90)]

def cadence(due,events,*,units=1,evergreen=False):
 """Both neighbours and every overlapping rolling window include future claims."""
 due=aware(due.isoformat())
 rows=[r for r in events if r.get('status')!='rejected']
 if any(abs(r['at']-due)<GAP for r in rows):return False,'global_120_minute_gap'
 if evergreen:
  for r in rows:
   if not r.get('evergreen'):continue
   if r.get('status') not in {'sent','scheduled'}:return False,'evergreen_uncertain'
   if abs(r['at']-due)<timedelta(hours=20):return False,'evergreen_twenty_hour_gap'
 candidate={'at':due,'units':units,'kind':'ordinary'}
 for end in [due]+[r['at'] for r in rows if due<r['at']<=due+WINDOW]:
  window=[r for r in rows+[candidate] if end-WINDOW<=r['at']<=end and r.get('kind')!='official_breaking']
  if len(window)>6 or sum(r.get('units',1) for r in window)>12:return False,'global_future_rolling_budget'
 return True,'ready'

def fetch(url,maximum=1_500_000):
 with requests.get(url,timeout=(3,8),stream=True,allow_redirects=False) as r:
  if r.status_code!=200 or r.url!=url:raise ValueError('Public URL unavailable')
  data=bytearray()
  for chunk in r.iter_content(16384):
   data.extend(chunk)
   if len(data)>maximum:raise ValueError('Public response too large')
  return bytes(data)

# Reviewed owned renderer revisions, never a generic repository/path grant.
OWNED_RENDERERS={
 'editorial/render_support_cards_v1.py':'fc15ef53d1fcb487ba3d16f377d21dec9d17db8a0196afb6fa896cbc65e1826b',
 'editorial/media/streaming-cover-renderer-2026-12-01.py':'5500d7a3d1c9a2725665048d7e3bb256a0b14f0730c0966d4b0d9a00ae088feb',
}

def owned_cover_proof(review,row,fetcher=fetch):
 """Existing CODEX01 channel-specific review plus exact owned renderer/source JPEG."""
 ident=row.get('id','')
 if not re.fullmatch(r'[a-z0-9-]+',ident):return False
 source='https://github.com/xFederiko11/gta-6/blob/main/editorial/media/'+ident+'.jpg'
 prefix='https://github.com/xFederiko11/gta-6/blob/main/'
 renderer=review.get('renderer','')
 path=renderer.removeprefix(prefix) if isinstance(renderer,str) and renderer.startswith(prefix) else ''
 expected=OWNED_RENDERERS.get(path)
 if (review.get('channels')!=['site','x'] or not isinstance(review.get('rights'),str)
     or len(review['rights'].strip())<50 or review.get('media_source')!=source
     or not expected):return False
 raw_renderer='https://raw.githubusercontent.com/xFederiko11/gta-6/main/'+path
 if hashlib.sha256(fetcher(raw_renderer,100000)).hexdigest()!=expected:return False
 original='https://raw.githubusercontent.com/xFederiko11/gta-6/main/editorial/media/'+ident+'.jpg'
 return hashlib.sha256(fetcher(original,1_600_000)).hexdigest()==review.get('cover_sha256')

def approved(review,row,now,fetcher=fetch):
 """Exact reviewed facts, source passages, public fingerprint, canonical and media."""
 raw={k:v for k,v in row.items() if k not in {'published','release_slot'}}
 if (row['id']!=review['id'] or digest(raw)!=review['article_sha256']
     or not date.fromisoformat(review['reviewed_on'])<=now.astimezone(ROME).date()<=date.fromisoformat(review['valid_through'])
     or row['cover']['kind'] not in {'original_illustration','approved_gameplay'} or review['channels']!=['site','x']
     or row['cover']['sha256']!=review['cover_sha256']):return None
 if row['cover']['kind']=='original_illustration' and not owned_cover_proof(review,row,fetcher):return None
 url=BASE+'articoli/'+row['id']+'/'
 media=cover_for(url);text=review['copy']+'\n\n'+url+'\n#GTAVI'
 decorated=('📰 ' if row.get('kind')=='news' else '📖 ')+text
 if x_weight(decorated)<=235:text=decorated
 if len(re.findall(r'https://[^\s]+',text))!=1:return None
 if row['cover']['kind']=='approved_gameplay':
  from photo_rights_v1 import attachment_allowed
  if not attachment_allowed(media,url):return None
 if x_weight(text)>235:return None
 page=BeautifulSoup(fetcher(url).decode(),'html.parser')
 if ([x.get('href') for x in page.select('link[rel="canonical"]')]!=[url]
     or [x.get('content') for x in page.select('meta[property="og:image"]')]!=[media]
     or [x.get('content') for x in page.select('meta[name="twitter:image"]')]!=[media]
     or len(page.select('[data-daily-editorial="'+digest(row)+'"]'))!=1):return None
 if fetcher(BASE+'sitemap.xml').decode().count('<loc>'+url+'</loc>')!=1:return None
 if hashlib.sha256(fetcher(media)).hexdigest()!=review['cover_sha256']:return None
 for source in row['sources']:
  from urllib.parse import urlsplit
  if urlsplit(source['url']).hostname not in {'www.playstation.com','www.rockstargames.com','support.rockstargames.com','www.powerpyx.com','www.gtabase.com','www.pcgamer.com','gtaseries.com','www.ign.com','insider-gaming.com'}:return None
  soup=BeautifulSoup(fetcher(source['url'],3_000_000).decode(),'html.parser')
  for el in soup(['script','style']):el.decompose()
  norm=lambda s:' '.join(re.findall(r'\w+',s.casefold()))
  if norm(source['evidence']) not in norm(soup.get_text(' ',strip=True)):return None
 return {'url':url,'title':row['title'],'text':text,'media_url':media,
         'cover_sha256':review['cover_sha256'],'evergreen':True,'units':1,'kind':'ordinary'}

def approved_update(review,now,fetcher=fetch):
 """Explicit CODEX01 substantial revision, existing media rights gates unchanged."""
 from social_media_gate_v2 import canonical_page_path
 if review.get('publication_type')!='substantial_update':return None
 url=BASE+review['public_path']
 if canonical_page_path(url) is None or not review.get('substantial_update'):return None
 if not date.fromisoformat(review['reviewed_on'])<=now.astimezone(ROME).date()<=date.fromisoformat(review['valid_through']):return None
 selector=review['content_selector']
 if not re.fullmatch(r'(?:[.#][a-zA-Z][a-zA-Z0-9_-]*|article|main)',selector):return None
 soup=BeautifulSoup(fetcher(url).decode(),'html.parser');parts=soup.select(selector)
 if len(parts)!=1:return None
 content=' '.join(parts[0].stripped_strings)
 if hashlib.sha256(content.encode()).hexdigest()!=review['content_sha256']:return None
 media=cover_for(url)
 if ([x.get('href') for x in soup.select('link[rel="canonical"]')]!=[url]
     or [x.get('content') for x in soup.select('meta[property="og:image"]')]!=[media]
     or [x.get('content') for x in soup.select('meta[name="twitter:image"]')]!=[media]):return None
 if hashlib.sha256(fetcher(media)).hexdigest()!=review['cover_sha256']:return None
 # Existing independently reproduced diagram OR existing specific photo grant.
 entry=review.get('approved_media_entry',{})
 if entry.get('media_mode')=='approved_original_infographic':
  from infographic_policy_v1 import verify_entry
  if not verify_entry(entry,now) or entry.get('url')!=url or entry.get('cover_sha256')!=review['cover_sha256']:return None
  item=dict(entry)
 else:
  from photo_rights_v1 import attachment_allowed
  if not attachment_allowed(media,url):return None
  item={'url':url,'title':review['title'],'text':review['copy']+'\n\n'+url+'\n#GTAVI','media_url':media,'cover_sha256':review['cover_sha256']}
 if x_weight(item['text'])>235 or item.get('thread') or len(re.findall(r'https://[^\s]+',item['text']))!=1:return None
 item.update(evergreen=False,kind='ordinary',units=1,content_revision=review['content_sha256'])
 return item

def remote_events(client):
 """Complete bounded read, not the dashboard's 15-post sample; refuse truncation."""
 orgs=client._graphql(ORGANIZATIONS_QUERY,{}).get('account',{}).get('organizations')
 if not isinstance(orgs,list) or len(orgs)!=1:raise ValueError('Ambiguous organization')
 events=[];after=None;seen=set()
 for _ in range(4):
  data=client._graphql(QUERY.replace('__CURSOR__',json.dumps(after)),{'org':orgs[0]['id'],'channel':client.channel_id})['posts']
  for edge in data['edges']:
   r=edge['node']
   if r['id'] in seen or r['channelId']!=client.channel_id:raise ValueError('Invalid queue identity')
   seen.add(r['id'])
   if r['status'] not in {'sent','scheduled'}:raise ValueError('Uncertain Buffer delivery')
   at=aware(r['sentAt'] if r['status']=='sent' else r['dueAt'])
   thread=(r.get('metadata') or {}).get('thread') or []
   events.append({'at':at,'status':r['status'],'key':r['id'],'units':max(1,len(thread)),
                  'text':' '.join([r.get('text') or '']+[t.get('text') or '' for t in thread]), 'kind':'ordinary','buffer_id':r['id'],'evergreen':True})
  info=data['pageInfo']
  if info['hasNextPage'] is False:return events
  cursor=info.get('endCursor')
  if not isinstance(cursor,str) or not cursor or cursor==after:raise ValueError('Incomplete Buffer pagination')
  after=cursor
 raise ValueError('Buffer queue read truncated: hold, never assume empty')

def persist(state,message):
 LEDGER.parent.mkdir(exist_ok=True)
 LEDGER.write_text(json.dumps(state,ensure_ascii=False,indent=2)+'\n')
 subprocess.run(['git','add','-f',str(LEDGER)],check=True)
 if subprocess.run(['git','diff','--cached','--quiet']).returncode:
  subprocess.run(['git','-c','user.name=github-actions[bot]','-c','user.email=41898282+github-actions[bot]@users.noreply.github.com','commit','-m',message],check=True)
  # A conflicting main stops BEFORE mutation; no rebasing a reservation over another.
  subprocess.run(['git','push','origin','HEAD:main'],check=True)

def schedule(client,item,due):
 value={'text':item['text'],'channelId':client.channel_id,'schedulingType':'automatic',
        'mode':'customScheduled','dueAt':aware(due.isoformat()).isoformat().replace('+00:00','Z'),
        'assets':[{'image':{'url':client._media_url(item['media_url'])}}]}
 result=client._graphql(CREATE_MUTATION.replace('channelId externalLink','channelId externalLink dueAt'),{'input':value},mutation=True).get('createPost')
 if not isinstance(result,dict) or not result.get('post'):
  from buffer_delivery_receipts_v1 import safe_message
  detail=safe_message(result.get('message')) if isinstance(result,dict) and result.get('message') else 'Scheduled result missing'
  raise BufferAPIError(detail,outcome_unknown=not bool(isinstance(result,dict) and result.get('message')))
 delivery=client._delivery(result['post'])
 try:confirmed=delivery.status=='scheduled' and aware(result['post'].get('dueAt'))==aware(due.isoformat())
 except (ValueError,TypeError):confirmed=False
 if not confirmed:
  raise BufferAPIError('Unconfirmed Buffer schedule',outcome_unknown=True,post_id=delivery.post_id)
 return delivery

def previously_scheduled_urls():
 if not LEDGER.exists():return set()
 rows=json.loads(LEDGER.read_text())['entries']
 if not isinstance(rows,dict):raise ValueError('Invalid slot journal')
 return {e['url'] for e in rows.values()}

def verify(client):
 destination=client.verify_destination()
 if destination.get('isQueuePaused') is not False:raise ValueError('Buffer queue paused or unverified')

def owned_article_message_allowed(message,*,now=None):
 """Final Buffer barrier for one exact, durable CODEX01-reviewed article attempt.

 Does not authorise generic media, edits to copy, alternate covers or old attempts.
 """
 try:
  if not isinstance(message,dict) or not isinstance(message.get('text'),str):return False
  assets=message.get('assets')
  if not isinstance(assets,list) or len(assets)!=1:return False
  asset=assets[0]
  if not isinstance(asset,dict) or set(asset)!={'image'} or not isinstance(asset['image'],dict) or set(asset['image'])!={'url'}:return False
  run=os.getenv('GITHUB_RUN_ID')
  if not run:return False
  state=json.loads(LEDGER.read_text())
  if state.get('schema')!='editorial-buffer-slots-v1':return False
  mine=[(key,row) for key,row in state['entries'].items() if row.get('run_id')==run and row.get('status')=='attempted']
  if len(mine)!=1:return False
  ident,entry=mine[0]
  if (entry.get('media_mode')!='approved_reviewed_article' or entry.get('text')!=message['text']
      or entry.get('media_url')!=asset['image']['url']):return False
  reviews=[r for r in json.loads(REVIEWS.read_text())['items'] if r['id']==ident]
  if len(reviews)!=1 or digest(reviews[0])!=entry.get('article_review_sha256'):return False
  review=reviews[0];clock=now or datetime.now(timezone.utc)
  if aware(entry['due_at']).astimezone(ROME).date()>date.fromisoformat(review['valid_through']):return False
  if review.get('publication_type')=='substantial_update':item=approved_update(review,clock,fetcher=fetch)
  else:
   rows=[r for r in json.loads(fetch(SOURCES,300000)) if r.get('id')==ident]
   if len(rows)!=1:return False
   item=approved(review,rows[0],clock,fetcher=fetch)
  return bool(item and all(item.get(k)==entry.get(k) for k in ('url','title','text','media_url','cover_sha256')))
 except (requests.RequestException,OSError,ValueError,TypeError,KeyError):return False


def public_visible(url,article):
 """Positive owned-post evidence, including X's actual t.co article redirect."""
 from urllib.parse import urlsplit
 from buffer_delivery_receipts_v1 import safe_x_url
 if not url or safe_x_url(url)!=url:return False
 try:
  r=requests.get('https://publish.x.com/oembed',params={'url':url,'omit_script':'true'},timeout=(3,7),allow_redirects=False)
  if r.status_code!=200:return False
  body=r.json();html=body.get('html','');author=body.get('author_url','').lower().rstrip('/')
  if author not in {'https://twitter.com/xfederiko11','https://x.com/xfederiko11'} or url.rsplit('/',1)[-1] not in html:return False
  links=[a.get('href','') for a in BeautifulSoup(html,'html.parser').select('a[href]')]
  if article in links:return True
  # Follow no arbitrary redirects: inspect at most three fixed t.co responses.
  short_links=[link for link in dict.fromkeys(links) if urlsplit(link).hostname=='t.co']
  for link in short_links[:3]:
   parsed=urlsplit(link)
   if parsed.scheme!='https' or parsed.hostname!='t.co' or parsed.username or parsed.password:continue
   response=requests.get(link,timeout=(3,7),allow_redirects=False)
   if response.status_code in {301,302,307,308} and response.headers.get('Location')==article:return True
  return False
 except (requests.RequestException,ValueError,TypeError):return False

def first_opportunity(now,events,*,evergreen=False,kind="ordinary"):
 from editorial_director_v142 import evergreen_allowed,allowed
 due=(now+timedelta(minutes=5)).replace(second=0,microsecond=0)+timedelta(minutes=1)
 reason='ready'
 for _ in range(576):
  local=due.astimezone(ROME)
  if 7<=local.hour<23:
   okay,why=cadence(due,events,evergreen=evergreen)
   if okay:okay,why=allowed(due,kind=kind)
   if okay and evergreen:okay,why=evergreen_allowed(due)
   if okay:return due,reason
   reason=why
   if why in {'evergreen_unresolved_delivery','evergreen_unreadable_ledger','evergreen_uncertain'}:return None,why
  else:reason='outside_07_23_rome'
  due+=timedelta(minutes=5)
 return None,reason

def linked_proposals():
 return json.loads(Path('data/editorial-slot-proposals-v1.json').read_text())['items']

def update_dependencies(plan,state,reviews,now,fetcher):
 """Track editorial candidates without making a reservation or contacting Buffer."""
 changed=False
 blocked=set()
 for proposal in plan:
  ident=proposal['id']
  if proposal.get('trigger')!='verified_site_revision' or ident in state['entries']:continue
  prior=state['pending'].get(ident,{})
  if ident not in reviews and prior.get('reason')=='awaiting_social_media_review' and prior.get('revision')==proposal['section_sha256']:
   blocked.add(ident);continue
  url=proposal['canonical']
  from social_media_gate_v2 import canonical_page_path
  if canonical_page_path(url) is None:raise ValueError('Invalid proposal canonical')
  try:
   page=BeautifulSoup(fetcher(url).decode(),'html.parser')
   sections=[h.parent for h in page.select('section > h2') if h.get_text(strip=True)==proposal['section_heading']]
   verified=([link.get('href') for link in page.select('link[rel=canonical]')]==[url]
             and len(sections)==1 and hashlib.sha256(' '.join(sections[0].stripped_strings).encode()).hexdigest()==proposal['section_sha256'])
  except (requests.RequestException,ValueError,OSError):verified=False
  if verified and ident in reviews:continue
  blocked.add(ident)
  reason='awaiting_social_media_review' if verified else 'awaiting_public_revision'
  prior=state['pending'].get(ident,{})
  if prior.get('reason')!=reason or prior.get('revision')!=proposal['section_sha256']:
   record={'state':'BLOCKED','reason':reason,'revision':proposal['section_sha256'],'checked_utc':now.isoformat()}
   if verified:record['site_verified_utc']=now.isoformat()
   state['pending'][ident]=record
   changed=True
 return changed,blocked

def run(fast=False):
 if os.getenv('GITHUB_EVENT_NAME') not in ({'schedule','workflow_run','repository_dispatch'} if fast else {'schedule'}) or not os.getenv('GITHUB_RUN_ID'):
  raise RuntimeError('Natural scheduled Actions cycles only')
 now=datetime.now(timezone.utc)
 state=json.loads(LEDGER.read_text()) if LEDGER.exists() else {'schema':'editorial-buffer-slots-v1','entries':{}}
 if state.get('schema')!='editorial-buffer-slots-v1' or not isinstance(state.get('entries'),dict):raise ValueError('Invalid slot journal')
 state.setdefault('pending',{})
 if state.get('buffer_resume_utc') and now<aware(state['buffer_resume_utc']):
  print('BUFFER_RATE_LIMIT_HOLD',state['buffer_resume_utc'])
  return
 try:
  consume(state,now,fast)
 except BufferAPIError as error:
  if error.status!=429:raise
  # The journal survives the runner. A later natural cycle may read again.
  resume=datetime.now(timezone.utc)+timedelta(seconds=max(error.retry_after,3600))
  state['buffer_resume_utc']=resume.isoformat()
  persist(state,'Respect Buffer rate limit across editorial cycles')
  print('BUFFER_RATE_LIMIT_HOLD',state['buffer_resume_utc'])

def consume(state,now,fast):
 client=None
 # Read receipts by ID only; unknown/failed creates are never resubmitted.
 for entry in state['entries'].values():
  if entry['status'] not in {'scheduled','sent'} or aware(entry['due_at'])>now:continue
  if entry['status']=='sent' and entry.get('public_x_independently_checked'):continue
  if entry.get('checked_utc') and now-aware(entry['checked_utc'])<timedelta(hours=2):continue
  if client is None:
   client=BufferClient(expected_username='xFederiko11');verify(client)
  from buffer_delivery_receipts_v1 import QUERY as RECEIPT_QUERY,receipt
  post=client._graphql(RECEIPT_QUERY,{'id':entry['buffer_id']})['post']
  observed=receipt(post,channel_id=client.channel_id,post_id=entry['buffer_id'],require_image=True)
  result=client._delivery(post);entry['checked_utc']=now.isoformat()
  entry['receipt']=observed;entry['sent_at']=observed['sent_at']
  entry['buffer_status']=result.status
  if result.status=='sent':
   entry['status']='sent';entry.setdefault('completed_utc',now.isoformat())
   from buffer_queue_health_v1 import verified_account_post_link
   entry['buffer_external_url']=observed['external_url']
   entry['public_x_independently_checked']=observed.get('outcome')=='sent_receipt' and public_visible(observed['external_url'],entry['url'])
   entry['permalink']=observed['external_url'] if entry['public_x_independently_checked'] else None
  elif result.status!='scheduled':entry['status']='uncertain'
  persist(state,'Record scheduled Buffer receipt without retry')
 # Reconcile due receipts first, even when every handoff is already claimed.
 # Any durable entry (also rejected/uncertain) permanently consumes its review.
 reviews=[r for r in json.loads(REVIEWS.read_text())['items'] if r['id'] not in state['entries']]
 if fast:
  plan=linked_proposals()
  changed,blocked=update_dependencies(plan,state,{r['id'] for r in reviews},now,fetch)
  if changed:persist(state,'Record site-to-X dependency without Buffer reservation')
  reviews=[r for r in reviews if r['id'] not in blocked]
 else:
  # Linked revisions are handled by the fast consumer at the first eligible slot.
  linked={p['id'] for p in linked_proposals() if p.get('trigger')=='verified_site_revision'}
  reviews=[r for r in reviews if r['id'] not in linked]
 if not reviews:
  print('PUBLICATION_CONSUMER_IDLE no unclaimed handoffs; due receipts checked')
  return
 if not fast:
  slots=upcoming(now)
  if not slots:print('BASE_SLOT_HOLD outside 20–90 minute preparation window');return
  due=slots[0];slot=due.isoformat()
  if any(e.get('due_at')==slot for e in state['entries'].values()):print('BASE_SLOT_HOLD already claimed');return
 from editorial_director_v142 import read_reservations,evergreen_allowed
 events=read_reservations()
 if not fast and (not cadence(due,events,evergreen=True)[0] or not evergreen_allowed(now)[0]):
  print('BASE_SLOT_HOLD global cadence or unresolved evergreen');return
 rows=json.loads(fetch(SOURCES,300000))
 if not isinstance(rows,list):raise ValueError('Invalid site release registry')
 # Permanent content dedupe across ALL states, including rejected and uncertain.
 recorded=[]
 for name,field in [(JOURNAL,'entries'),('editorial-autopilot-v137.json','entries'),('special-campaign-v139.json','entries'),('launch-watch-v134.json','posts'),('trophies-v142.json','entries'),('monitor-publication-v142.json','entries')]:
  p=Path('.state')/name
  if p.exists():recorded.extend(json.loads(p.read_text())[field].values())
 rows_by_id={r.get('id'):r for r in rows}
 reviews.sort(key=lambda r:rows_by_id.get(r['id'],{}).get('kind')!='news')
 for review in reviews:
  if review['id'] in state['entries']:continue
  row=next((r for r in rows if r.get('id')==review['id']),None)
  if not row and review.get('publication_type')=='substantial_update':row={'id':review['id'],'kind':'update'}
  if not row:
   if fast:state['pending'][review['id']]={'state':'READY','reason':'awaiting_site_publication','checked_utc':now.isoformat()}
   continue
  try:item=approved_update(review,now) if row.get('kind')=='update' else approved(review,row,now)
  except (requests.RequestException,OSError,ValueError,KeyError) as error:
   if not fast:raise
   state['pending'][review['id']]={'state':'BLOCKED','reason':'public_or_source_check:'+type(error).__name__,'checked_utc':now.isoformat()};continue
  if fast and not item:
   state['pending'][review['id']]={'state':'BLOCKED','reason':'public_contract_or_review_not_verified','checked_utc':now.isoformat()}
  if not item or any((e.get('url')==item['url'] and review.get('publication_type')!='substantial_update') or e.get('text')==item['text'] or e.get('cover_sha256')==item['cover_sha256'] for e in recorded):continue
  item['evergreen']=row.get('kind','evergreen') in {'evergreen','update'}
  if fast:item['kind']='official_breaking' if row.get('kind')=='news' and row.get('status')=='Ufficiale' else 'ordinary'
  if client is None:
   client=BufferClient(expected_username='xFederiko11');verify(client)
  remote=remote_events(client)
  # Match observed Buffer IDs to persistent claims; unknown remote topics count as evergreen.
  known_ids={e.get('buffer_id') for e in events if e.get('buffer_id')}
  combined=events+[e for e in remote if e['buffer_id'] not in known_ids]
  if fast:
   due,delay_reason=first_opportunity(datetime.now(timezone.utc),combined,evergreen=item['evergreen'],kind=item['kind'])
   if due is None:
    state['pending'][review['id']]={'state':'BLOCKED','reason':delay_reason,'checked_utc':now.isoformat()};continue
   slot=due.isoformat()
  if not cadence(due,combined,evergreen=item['evergreen'])[0] or any(item['url'] in e['text'] for e in remote):
   if fast:
    state['pending'][review['id']]={'state':'BLOCKED','reason':'live_buffer_cadence_or_duplicate','checked_utc':now.isoformat()};continue
   print('BASE_SLOT_HOLD live Buffer cadence or content duplicate');return
  if not fast and due-datetime.now(timezone.utc)<timedelta(minutes=20):print('BASE_SLOT_HOLD late preparation');return
  if due.astimezone(ROME).date()>date.fromisoformat(review['valid_through']):
   state['pending'][review['id']]={'state':'BLOCKED','reason':'review_expires_before_slot','checked_utc':now.isoformat()};continue
  entry={**item,'publication_revision':digest(row) if row.get('kind')!='update' else None,'media_mode':'approved_reviewed_article','article_review_sha256':digest(review),'site_verified_utc':datetime.now(timezone.utc).isoformat(),'delay_reason':delay_reason if fast else 'base_slot','status':'attempted','reserved_utc':now.isoformat(),'attempted_utc':now.isoformat(),
         'due_at':slot,'run_id':os.environ['GITHUB_RUN_ID'],'public_x_independently_checked':False}
  state['entries'][review['id']]=entry
  persist(state,'Reserve exact editorial Buffer slot BEFORE mutation')
  try:
   result=schedule(client,item,due)
  except BufferAPIError as err:
   from buffer_delivery_receipts_v1 import safe_message
   entry['status']='uncertain' if err.outcome_unknown else 'rejected';entry['buffer_id']=err.post_id
   entry['failure']={'reason':safe_message(str(err)),'http_status':err.status,'outcome_unknown':err.outcome_unknown,'stage':'local_policy' if str(err).startswith('Invio bloccato:') else 'buffer_or_receipt'}
   if err.status==429:
    state['pending'].pop(review['id'],None)
    raise
   print('ARTICLE_SCHEDULE_BLOCKED',review['id'],entry['failure']['stage'],entry['failure']['reason'])
  except Exception:
   # Durable attempted record remains; NEVER create again after an unexpected outcome.
   entry['status']='uncertain';persist(state,'Record uncertain Buffer schedule without retry');raise
  else:
   entry['status']='scheduled';entry['buffer_id']=result.post_id;entry['buffer_status']=result.status
   entry['queue_confirmed_utc']=datetime.now(timezone.utc).isoformat()
   print('BUFFER_SLOT_CONFIRMED',slot,result.post_id)
  state['pending'].pop(review['id'],None)
  persist(state,'Record Buffer scheduling outcome without retry')
  if not fast:return
  events=read_reservations()
 if fast and state['pending']:persist(state,'Record pending publication prerequisites without Buffer retry')
 print('PUBLICATION_CONSUMER_CHECK_COMPLETE' if fast else 'BASE_SLOT_HOLD no reviewed article visible online')

if __name__=='__main__':
 import sys
 run(fast='--fast' in sys.argv)
