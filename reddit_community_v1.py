"""Owner-confirmed community review. No Reddit client, credentials or writes."""
import argparse, json, re
from datetime import datetime, timezone, timedelta
from pathlib import Path
from html import escape
from urllib.parse import urlsplit

STATE=Path('data/reddit-community-v1.json')
NAMES=('GTA6','GTAVI','GTA','gtaglitches','GTADupe','CyberLeekk','GTA6unmoderated','GTA6_News','Trophies','italygames','GTASeries')
DEDICATED={'gta6','gtavi','gta6unmoderated','gta6_news'}

def load():
 return json.loads(STATE.read_text())

def identity(url):
 from reddit_intake_v1 import canonical_url
 value=canonical_url(url)
 if not value:raise ValueError('Invalid approved Reddit post')
 return urlsplit(value).path.split('/')[4].lower()

def confirm(state,post,comment,actor,now):
 """Explicit CLI confirmation AFTER a manual comment; never sends a comment."""
 key=identity(post);u=urlsplit(comment)
 if not isinstance(actor,str) or actor.lower()!='xfederiko11' or u.scheme!='https' or u.netloc!='www.reddit.com' or u.query or u.fragment:
  raise ValueError('Owner and canonical comment permalink required')
 parts=u.path.strip('/').split('/')
 if len(parts)!=6 or parts[2]!='comments' or parts[3].lower()!=key or parts[1].lower()!=urlsplit(post).path.split('/')[2].lower() or not re.fullmatch('[a-zA-Z0-9]+',parts[5]):
  raise ValueError('Comment does not identify this post')
 state['interactions'][key]={'post':post,'comment':comment,'confirmed_by':actor,'confirmed_utc':now.isoformat(),'verification':'owner_manual_attestation; not independently observed'}
 return state

def opportunities(rows,now,state):
 from reddit_intake_v1 import parse_issue
 day=now.astimezone(timezone.utc).date().isoformat()
 candidates={}
 for row in rows:
  item=parse_issue(row,now)
  if not item or now-datetime.fromisoformat(item['created_at'])>timedelta(days=1):continue
  key=identity(item['reddit_url'])
  if key not in state['interactions']:candidates[key]=item
 chosen=state.setdefault('days',{}).setdefault(day,[])
 # Stable daily budget across scheduled runs, not ten new items per run.
 for key,item in sorted(candidates.items(),key=lambda x:(x[1]['review_priority'],-datetime.fromisoformat(x[1]['created_at']).timestamp())):
  if key not in chosen and len(chosen)<10:chosen.append(key)
 result=[]
 for key in chosen:
  if key not in candidates:continue
  item=candidates[key];sub=item['subreddit'].lower();rules=state['communities'][sub];review=state.get('post_reviews',{}).get(key,{})
  verified=(rules.get('status')=='reviewed' and rules.get('comments_allowed') is True
    and rules.get('reviewed_by')=='xFederiko11' and rules.get('evidence')
    and 0<=(now.date()-datetime.fromisoformat(rules['checked_on']).date()).days<=30
    and review.get('context_read') is True and review.get('reviewed_by')=='xFederiko11'
    and review.get('post_url')==item['reddit_url'] and review.get('text')
    and review.get('checked_on')==day and len(review['text'])<=800
    and not re.search(r'https?://',review['text'],re.I))
  result.append({**item,'post_id':key,'rules_url':rules['url'],
   'date_basis':'GitHub intake time, not Reddit publication date','post_date':review.get('post_date'),
   'copy_allowed':bool(verified),'suggested_contribution':review.get('text','') if verified else '',
   'next':'Read post and rules; then add a specific original contribution to post_reviews. No promotional links.'})
 return result

def render(items):
 cards=[]
 for r in items:
  text=escape(r['suggested_contribution']);cards.append('<section><h2>'+escape(r['title'])+'</h2><p>'+escape(r['created_at'])+' · data ricezione GitHub · '+escape(', '.join(r['topics']))+'</p><a href="'+escape(r['reddit_url'],quote=True)+'">Apri discussione</a> · <a href="'+escape(r['rules_url'],quote=True)+'">Regole</a><p>'+escape(r['next'])+'</p><textarea readonly>'+text+'</textarea><button '+('' if r['copy_allowed'] else 'disabled')+'>Copia contributo revisionato</button></section>')
 return '<!doctype html><html lang="it"><meta charset="utf-8"><meta name="viewport" content="width=device-width"><title>Control Room · Reddit</title><style>body{font:18px system-ui;max-width:900px;margin:auto;padding:20px}section{border:1px solid #aaa;padding:18px;margin:12px 0}textarea{display:block;width:95%;min-height:80px}a{overflow-wrap:anywhere}button{padding:12px}</style><h1>Reddit · revisione manuale</h1><p>Massimo10 opportunità al giorno UTC. Nessuna interazione automatica. Copia abilitata solo dopo attestazione di regole e lettura del post. La conferma persistente avviene nel registro GitHub, non in questo browser.</p><a href="https://github.com/xFederiko11/federiko-gta-playstation-bot/edit/main/data/reddit-community-v1.json">Apri registro e conferme</a>'+''.join(cards)+'<script>document.querySelectorAll("button").forEach(b=>b.onclick=()=>navigator.clipboard.writeText(b.previousElementSibling.value).then(()=>b.textContent="Copiato"));</script></html>'

def handoff(rows):
 """Append community leads to the existing factual-review register, never READY."""
 import hashlib
 from reddit_intake_v1 import parse_issue
 from editorial_recovery_v1 import STORE
 report=json.loads(STORE.read_text());now=datetime.now(timezone.utc)
 known={r.get('proof'):r for r in report['items']};urls={r.get('url') for r in report['items']}
 for raw in rows:
  r=parse_issue(raw,now)
  if not r:continue
  if r['issue_url'] in known or r['reddit_url'] in urls:continue
  report['items'].append({'id':hashlib.sha256(r['reddit_url'].encode()).hexdigest()[:24],
   'title':r['title'],'url':r['reddit_url'],'proof':r['issue_url'],'state':'In revisione',
   'owner':'CODEX01','reason':'Community, solo metadati ricevuti; nessuna affermazione verificata.',
   'next':'Verificare originale, piattaforma, patch, riscontri e media; aggiornare pagina se esistente.',
   'published_utc':r['created_at'],'date_basis':'GitHub intake, not Reddit publication date'})
  urls.add(r['reddit_url'])
 STORE.write_text(json.dumps(report,ensure_ascii=False,indent=2)+'\n')

def main():
 p=argparse.ArgumentParser();p.add_argument('--input');p.add_argument('--output');p.add_argument('--confirm-post');p.add_argument('--comment');p.add_argument('--actor');a=p.parse_args();state=load();now=datetime.now(timezone.utc)
 if a.confirm_post:confirm(state,a.confirm_post,a.comment or '',a.actor,now)
 else:
  rows=json.loads(Path(a.input).read_text());items=opportunities(rows,now,state);Path(a.output).write_text(render(items))
  handoff(rows)
  Path(a.output).with_suffix('.json').write_text(json.dumps({'items':items,'verified':False,'auto_publish':False},ensure_ascii=False,indent=2)+'\n')
 raw=json.dumps(state,ensure_ascii=False,indent=2)+'\n'
 if len(raw.encode())>900000:raise ValueError('Archive explicitly before exceeding registry bound; never delete history')
 STATE.write_text(raw)
if __name__=='__main__':main()
