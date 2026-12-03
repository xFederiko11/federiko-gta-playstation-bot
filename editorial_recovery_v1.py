"""Inventory every supplied lead and delivery hold, no publication or journal reset."""
import argparse,base64,hashlib,json,os,re,subprocess
from pathlib import Path
from urllib.parse import urlsplit
from community_editorial_queue_v1 import safe_md
SCHEMA='botx-editorial-recovery-v1'
STORE=Path('data/editorial-recovery-state-v1.json')
PUBLISHERS={'editorial-autopilot-v137.json':'entries','editorial-bridge-v136.json':'entries','launch-watch-v134.json':'posts','launch-pulse-v133.json':'posts','special-campaign-v139.json':'entries','monitor-publication-v142.json':'entries','editorial-buffer-slots-v1.json':'entries'}
def public_url(url):
 try:
  u=urlsplit(str(url));return u.scheme=='https' and bool(u.hostname) and not u.username and not u.password
 except ValueError:return False
def inventory(digest,issues,root=Path('.state')):
 prior=json.loads(STORE.read_text()).get('items',[]) if STORE.exists() else []
 rows={r['id']:r for r in prior}
 def add(key,*,recheck_on_metadata_change=False,**row):
  if key not in rows:
   aliased=next((k for k,v in rows.items() if key in v.get('lead_aliases',[])),None)
   if aliased is not None:
    key=aliased
    if str(rows[key].get('proof','')).startswith('https://github.com/xFederiko11/federiko-gta-playstation-bot/issues/'):
     row['proof']=rows[key]['proof']
  proof=str(row.get('proof',''))
  if re.fullmatch(r'https://github\.com/xFederiko11/federiko-gta-playstation-bot/issues/[0-9]+',proof):
   existing=next((k for k,v in rows.items() if v.get('proof')==proof and v.get('owner')!='WORK 03'),None)
   if existing is not None and existing!=key:
    aliases=set(rows[existing].get('lead_aliases',[]));aliases.add(key)
    rows[existing]['lead_aliases']=sorted(aliases);key=existing
   if key in rows and not row.get('url') and rows[key].get('url'):row['url']=rows[key]['url']
  previous=rows.get(key,{})
  rows[key]={'id':key,**row}
  if previous.get('lead_aliases'):rows[key]['lead_aliases']=previous['lead_aliases']
  # A refreshed headline/date is not a new factual review. Keep the evidence
  # pointer without changing publisher state or promoting the lead.
  if 'editorial_review' in previous:
   review=previous['editorial_review']
   if (recheck_on_metadata_change and isinstance(review,dict)
       and any(previous.get(field)!=row.get(field) for field in ('title','published_utc'))):
    review={**review,'needs_recheck':True}
   rows[key]['editorial_review']=review
 for name,field in PUBLISHERS.items():
  p=root/name
  if not p.exists():continue
  records=json.loads(p.read_text()).get(field,{})
  if not isinstance(records,dict):raise ValueError('Unreadable journal '+name)
  for key,r in records.items():
   if r.get('status')=='sent':
    old=rows.get(name+':'+key)
    if old:old.update(state='Inviato',reason='Registro aggiornato a Sent; visibilità pubblica non dedotta.',next='Verificare permalink e visibilità; nessun reinvio.')
    continue
   status=r.get('status','unknown');rejected=status=='rejected'
   add(name+':'+key,title=r.get('title') or r.get('url') or key,url=r.get('url') if public_url(r.get('url')) else '',state=status,owner='WORK 03',reason='Invio rifiutato: deduplica permanente, non reinviare.' if rejected else 'Esito non conclusivo: conservare prenotazione e verificare ricevuta per ID, senza nuova creazione.',next='Controllare ricevuta esistente; eventuale aggiornamento editoriale separato sul sito.',proof=str(p),buffer_id=r.get('buffer_id'))
 for issue in issues:
  if issue.get('pull_request') or not issue.get('title','').startswith('[REDDIT-LEAD]'):continue
  body=issue.get('body') or ''
  links=[u.rstrip(').,') for u in re.findall(r'https://[^\s<>\]]+',body)]
  original=next((u for u in links if public_url(u) and urlsplit(u).hostname in {'reddit.com','www.reddit.com'} and '/comments/' in u),'')
  key=hashlib.sha256((original or issue['html_url']).encode()).hexdigest()[:24]
  add(key,title=issue['title'].removeprefix('[REDDIT-LEAD] '),url=original,state='In revisione' if issue.get('state')=='open' else 'Archiviato (da verificare)',owner='WORK 02 → WORK 04; media WORK 01',reason='Segnalazione Community: affermazioni, piattaforma, patch e media non verificati da questa acquisizione.',next='Leggere originale; cercare riscontro indipendente, confrontare pagina esistente e diritti media.',proof=issue['html_url'],published_utc=issue.get('created_at',''))
 for item in digest.get('candidates',[]):
  if not public_url(item.get('url')):continue
  key=hashlib.sha256(item['url'].encode()).hexdigest()[:24]
  add(key,recheck_on_metadata_change=True,title=item['title'],url=item['url'],state='In revisione',owner='WORK 02 → WORK 04; media WORK 01',reason='Metadati di fonte: non prova delle affermazioni o licenza media.',next='Estrarre fatti verificabili; struttura e valore indipendenti; aggiornare pagina se già coperta.',proof=item['url'],published_utc=item.get('published_utc',''))
 from dossier_batch_v1 import annotate
 return {'schema':SCHEMA,'items':annotate(list(rows.values())),'no_automatic_retry':True,'coverage':'Tutte le pagine Issues fornite e tutti i registri presenti. Un digest è limitato dalla scansione originaria, non rappresenta tutto il web.'}
def markdown(report):
 lines=['## Recupero permanente della coda — quattro WORK','',report['coverage'],'','| Elemento | Stato / causa | Responsabile | Prossima azione | Prova |','| --- | --- | --- | --- | --- |']
 holds=[r for r in report['items'] if r.get('owner')=='WORK 03']
 leads=sorted((r for r in report['items'] if r.get('owner')!='WORK 03'),key=lambda r:r.get('published_utc',''),reverse=True)
 completed=sum(r.get('dossier',{}).get('status')=='source_comparison_completed' for r in report['items'])
 lines+=['Confronti fonti completati: '+str(completed)+'; non equivalgono a metodi verificati dopo patch.','']
 # Report the full snapshot even when the issue body displays only a sample.
 from collections import Counter
 counts=Counter(r['state'] for r in leads)
 lines+=['Piste nel registro: '+str(len(leads))+'. Stati editoriali: '+(', '.join(safe_md(k)+' '+str(v) for k,v in sorted(counts.items())) or 'nessuna pista')+'.',
         'Questo inventario non misura i nuovi arrivi del giorno. Pubblicazioni sito, Scheduled, Sent, permalink, visibilità X e metriche: non disponibile in questo report.','']
 for r in (holds+leads)[:24]:
  link=r['proof']
  proof='[Registro/fonte]('+link+')' if public_url(link) else safe_md(link)
  lines.append('| '+safe_md(r['title'])+' | '+safe_md(r['state']+': '+r['reason'])+' | '+safe_md(r['owner'])+' | '+safe_md(r['next'])+' | '+proof+' |')
 lines+=['',f"Inventario completo: {len(report['items'])} elementi nel JSON editorial-recovery.json dell’artifact del workflow; qui sono mostrati solo 24 elementi per rispettare il limite del corpo Issue, non un limite editoriale.",'','Nessun elemento è promosso a Pronto o reinviato da questo inventario. Non rileggere verifiche chiuse auto/taxi/WAiNK/meditazione senza nuove prove. Notizie ufficiali urgenti continuano nel monitor separato; nessun backlog ne cambia la priorità.','']
 return '\n'.join(lines)
def persist(report):
 if os.getenv('GITHUB_EVENT_NAME') not in {'schedule','push'}:raise RuntimeError('Automatic research cycles only')
 repo=os.environ['GITHUB_REPOSITORY'];endpoint='repos/'+repo+'/contents/'+str(STORE)
 result=subprocess.run(['gh','api',endpoint],capture_output=True,text=True)
 payload={'message':'Persist complete editorial recovery inventory without publication','branch':'main'}
 if result.returncode:
  if 'HTTP 404' not in result.stderr:raise RuntimeError('Recovery store unavailable, no overwrite')
  previous=[]
 else:
  data=json.loads(result.stdout);payload['sha']=data['sha'];previous=json.loads(base64.b64decode(data['content']))['items']
 merged={r['id']:r for r in previous};merged.update({r['id']:r for r in report['items']})
 saved={**report,'items':list(merged.values())}
 raw=json.dumps(saved,ensure_ascii=False,indent=2).encode()
 if len(raw)>900000:raise RuntimeError('Recovery store exceeds technical bound; archive without dropping leads')
 payload['content']=base64.b64encode(raw).decode()
 subprocess.run(['gh','api',endpoint,'--method','PUT','--input','-'],input=json.dumps(payload),text=True,check=True,stdout=subprocess.DEVNULL)
 print('PERSISTED_RECOVERY',len(merged))

def main():
 p=argparse.ArgumentParser();p.add_argument('--digest',required=True);p.add_argument('--issues',required=True);p.add_argument('--json',required=True);p.add_argument('--append',required=True);p.add_argument('--persist',action='store_true');a=p.parse_args()
 if not STORE.exists():
  initial=Path('data/editorial-recovery-2026-12-01.json')
  if initial.exists():STORE.write_text(initial.read_text())
 pages=json.loads(Path(a.issues).read_text());issues=[r for page in pages for r in page]
 report=inventory(json.loads(Path(a.digest).read_text()),issues)
 Path(a.json).write_text(json.dumps(report,ensure_ascii=False,indent=2)+'\n')
 with Path(a.append).open('a') as f:f.write('\n'+markdown(report))
 if a.persist:persist(report)
 print('EDITORIAL_RECOVERY',len(report['items']),'NO_PUBLISH_NO_RETRY')
if __name__=='__main__':main()
