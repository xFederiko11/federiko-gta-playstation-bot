"""Inventory every supplied lead and delivery hold, no publication or journal reset."""
import argparse,hashlib,json,re
from pathlib import Path
from urllib.parse import urlsplit
from community_editorial_queue_v1 import safe_md
SCHEMA='botx-editorial-recovery-v1'
PUBLISHERS={'editorial-autopilot-v137.json':'entries','editorial-bridge-v136.json':'entries','launch-watch-v134.json':'posts','launch-pulse-v133.json':'posts','special-campaign-v139.json':'entries','monitor-publication-v142.json':'entries','editorial-buffer-slots-v1.json':'entries'}
def public_url(url):
 try:
  u=urlsplit(str(url));return u.scheme=='https' and bool(u.hostname) and not u.username and not u.password
 except ValueError:return False
def inventory(digest,issues,root=Path('.state')):
 rows={}
 def add(key,**row):rows.setdefault(key,{'id':key,**row})
 for name,field in PUBLISHERS.items():
  p=root/name
  if not p.exists():continue
  records=json.loads(p.read_text()).get(field,{})
  if not isinstance(records,dict):raise ValueError('Unreadable journal '+name)
  for key,r in records.items():
   if r.get('status')=='sent':continue
   status=r.get('status','unknown');rejected=status=='rejected'
   add(name+':'+key,title=r.get('title') or r.get('url') or key,url=r.get('url') if public_url(r.get('url')) else '',state=status,owner='WORK 03',reason='Invio rifiutato: deduplica permanente, non reinviare.' if rejected else 'Esito non conclusivo: conservare prenotazione e verificare ricevuta per ID, senza nuova creazione.',next='Controllare ricevuta esistente; eventuale aggiornamento editoriale separato sul sito.',proof=str(p),buffer_id=r.get('buffer_id'))
 for issue in issues:
  if issue.get('pull_request') or not issue.get('title','').startswith('[REDDIT-LEAD]'):continue
  body=issue.get('body') or ''
  links=[u.rstrip(').,') for u in re.findall(r'https://[^\s<>\]]+',body)]
  original=next((u for u in links if public_url(u) and urlsplit(u).hostname in {'reddit.com','www.reddit.com'} and '/comments/' in u),'')
  key=hashlib.sha256((original or issue['html_url']).encode()).hexdigest()[:24]
  add(key,title=issue['title'].removeprefix('[REDDIT-LEAD] '),url=original,state='In revisione' if issue.get('state')=='open' else 'Archiviato (da verificare)',owner='WORK 02 → WORK 04; media WORK 01',reason='Segnalazione Community: affermazioni, piattaforma, patch e media non verificati da questa acquisizione.',next='Leggere originale; cercare riscontro indipendente, confrontare pagina esistente e diritti media.',proof=issue['html_url'])
 for item in digest.get('candidates',[]):
  if not public_url(item.get('url')):continue
  key=hashlib.sha256(item['url'].encode()).hexdigest()[:24]
  add(key,title=item['title'],url=item['url'],state='In revisione',owner='WORK 02 → WORK 04; media WORK 01',reason='Metadati di fonte: non prova delle affermazioni o licenza media.',next='Estrarre fatti verificabili; struttura e valore indipendenti; aggiornare pagina se già coperta.',proof=item['url'])
 return {'schema':SCHEMA,'items':list(rows.values()),'no_automatic_retry':True,'coverage':'Tutte le pagine Issues fornite e tutti i registri presenti. Un digest è limitato dalla scansione originaria, non rappresenta tutto il web.'}
def markdown(report):
 lines=['## Recupero permanente della coda — quattro WORK','',report['coverage'],'','| Elemento | Stato / causa | Responsabile | Prossima azione | Prova |','| --- | --- | --- | --- | --- |']
 for r in report['items'][:24]:
  link=r['proof']
  proof='[Registro/fonte]('+link+')' if public_url(link) else safe_md(link)
  lines.append('| '+safe_md(r['title'])+' | '+safe_md(r['state']+': '+r['reason'])+' | '+safe_md(r['owner'])+' | '+safe_md(r['next'])+' | '+proof+' |')
 lines+=['',f"Inventario completo: {len(report['items'])} elementi nel JSON editorial-recovery.json dell’artifact del workflow; qui sono mostrati solo 24 elementi per rispettare il limite del corpo Issue, non un limite editoriale.",'','Nessun elemento è promosso a Pronto o reinviato da questo inventario. Non rileggere verifiche chiuse auto/taxi/WAiNK/meditazione senza nuove prove. Notizie ufficiali urgenti continuano nel monitor separato; nessun backlog ne cambia la priorità.','']
 return '\n'.join(lines)
def main():
 p=argparse.ArgumentParser();p.add_argument('--digest',required=True);p.add_argument('--issues',required=True);p.add_argument('--json',required=True);p.add_argument('--append',required=True);a=p.parse_args()
 pages=json.loads(Path(a.issues).read_text());issues=[r for page in pages for r in page]
 report=inventory(json.loads(Path(a.digest).read_text()),issues)
 Path(a.json).write_text(json.dumps(report,ensure_ascii=False,indent=2)+'\n')
 with Path(a.append).open('a') as f:f.write('\n'+markdown(report))
 print('EDITORIAL_RECOVERY',len(report['items']),'NO_PUBLISH_NO_RETRY')
if __name__=='__main__':main()
